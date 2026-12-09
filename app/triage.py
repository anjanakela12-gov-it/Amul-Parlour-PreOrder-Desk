import json
import os
from enum import Enum

from pydantic import BaseModel, Field, ValidationError

import mock_desk_ai
from app.config import LLM_MODE


# -------------------------
# COMPLAINT CATEGORIES
# -------------------------

class Category(str, Enum):
    quality = "quality"
    delay = "delay"
    billing = "billing"
    staff = "staff"
    hygiene = "hygiene"
    other = "other"


# -------------------------
# COMPLAINT PRIORITIES
# -------------------------

class Priority(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"


# -------------------------
# SENTIMENT
# -------------------------

class Sentiment(str, Enum):
    negative = "negative"
    neutral = "neutral"
    positive = "positive"


# -------------------------
# TRIAGE RESPONSE MODEL
# -------------------------

class ComplaintTriage(BaseModel):
    category: Category
    priority: Priority
    sentiment: Sentiment
    summary: str = Field(min_length=3, max_length=200)


# -------------------------
# MOCK AI CHAT
# -------------------------

def chat(messages):
    # This project uses offline mock AI only.
    return mock_desk_ai.mock_chat(messages)


# -------------------------
# COMPLAINT TRIAGE
# -------------------------

def triage_complaint(text):

    messages = [
        {
            "role": "system",
            "content": (
                "Analyze the customer complaint and return only valid JSON. "
                "Required keys: category, priority, sentiment, summary. "
                "Category must be one of: quality, delay, billing, staff, hygiene, other. "
                "Priority must be one of: P1, P2, P3. "
                "Sentiment must be one of: negative, neutral, positive. "
                "Summary must contain 3 to 200 characters."
            )
        },
        {
            "role": "user",
            "content": text
        }
    ]

    needs_review = False
    reply = ""

    try:
        # First attempt
        reply = chat(messages)
        result = ComplaintTriage.model_validate_json(reply)

    except Exception:

        try:
            # Retry with correction instruction
            messages.append({
                "role": "assistant",
                "content": str(reply)
            })

            messages.append({
                "role": "user",
                "content": (
                    "Your previous JSON was invalid. "
                    "Return corrected JSON with all required fields."
                )
            })

            reply = chat(messages)
            result = ComplaintTriage.model_validate_json(reply)

        except Exception:
            # Safe fallback
            summary = " ".join(text.split()[:12])[:200]

            result = ComplaintTriage(
                category=Category.other,
                priority=Priority.P3,
                sentiment=Sentiment.neutral,
                summary=(
                    summary
                    if len(summary) >= 3
                    else "Invalid complaint"
                )
            )

            needs_review = True

    # Optional extra rule
    if os.getenv("TRIAGE_EXTRA_RULE") == "1":

        lower_text = text.lower()

        if "counter" in lower_text and (
            "help" in lower_text or "ignored" in lower_text
        ):
            result.category = Category.staff

    return {
        "category": result.category.value,
        "priority": result.priority.value,
        "sentiment": result.sentiment.value,
        "summary": result.summary,
        "needs_review": needs_review
    }


# -------------------------
# MOCK EMBEDDING
# -------------------------

def get_embedding(text):
    return mock_desk_ai.mock_embed(text)


# -------------------------
# COSINE SIMILARITY
# -------------------------

def cosine_similarity(a, b):

    dot_product = sum(
        x * y for x, y in zip(a, b)
    )

    magnitude_a = sum(
        x * x for x in a
    ) ** 0.5

    magnitude_b = sum(
        y * y for y in b
    ) ** 0.5

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (
        magnitude_a * magnitude_b
    )