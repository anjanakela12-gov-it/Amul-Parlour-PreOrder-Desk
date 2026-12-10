import os
from pathlib import Path

from dotenv import load_dotenv


# -------------------------
# LOAD ENVIRONMENT VARIABLES
# -------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


# -------------------------
# DATABASE SETTINGS
# -------------------------

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./desk.db"
)


# -------------------------
# JWT SETTINGS
# -------------------------

JWT_SECRET = os.getenv("JWT_SECRET")

if not JWT_SECRET:
    raise RuntimeError(
        "JWT_SECRET is missing in .env file"
    )

TOKEN_MINUTES = int(
    os.getenv("TOKEN_MINUTES", "30")
)

if TOKEN_MINUTES <= 0:
    raise ValueError(
        "TOKEN_MINUTES must be greater than zero"
    )


# -------------------------
# AI SETTINGS
# -------------------------

LLM_MODE = os.getenv("LLM_MODE", "mock")

if LLM_MODE != "mock":
    raise ValueError(
        "Only offline mock mode is supported"
    )


# -------------------------
# FILE UPLOAD SETTINGS
# -------------------------

UPLOAD_DIR = os.getenv(
    "UPLOAD_DIR",
    "uploads"
)

UPLOAD_PATH = BASE_DIR / UPLOAD_DIR

UPLOAD_PATH.mkdir(
    parents=True,
    exist_ok=True
)


# -------------------------
# NOTIFICATION SETTINGS
# -------------------------

NOTIFY_LOG = os.getenv(
    "NOTIFY_LOG",
    "notifications.log"
)

NOTIFY_PATH = BASE_DIR / NOTIFY_LOG