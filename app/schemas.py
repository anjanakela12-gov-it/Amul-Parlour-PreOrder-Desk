from pydantic import BaseModel, Field, ConfigDict, model_validator
from typing import Literal


# -------------------------
# USER SCHEMAS
# -------------------------

class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=150)
    password: str = Field(min_length=8, max_length=64)


class UserLogin(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 1800


# -------------------------
# PRODUCT SCHEMAS
# -------------------------

class ProductCreate(BaseModel):
    parlour_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=100)
    category: str = Field(min_length=2, max_length=50)
    price_inr: int = Field(gt=0)
    stock: int = Field(ge=0)


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    parlour_id: int
    name: str
    category: str
    price_inr: int
    stock: int


# -------------------------
# ORDER SCHEMAS
# -------------------------

class OrderItemCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=5)


class OrderCreate(BaseModel):
    parlour_id: int = Field(gt=0)

    pickup_slot: Literal[
        "09:00",
        "11:00",
        "13:00",
        "16:00",
        "18:00"
    ]

    items: list[OrderItemCreate] = Field(
        min_length=1,
        max_length=6
    )

    @model_validator(mode="after")
    def check_duplicate_products(self):
        product_ids = [
            item.product_id for item in self.items
        ]

        if len(product_ids) != len(set(product_ids)):
            raise ValueError(
                "Duplicate product IDs are not allowed"
            )

        return self


class OrderItemResponse(BaseModel):
    product_id: int
    name: str
    quantity: int
    unit_price_inr: int


class OrderResponse(BaseModel):
    id: int
    customer_id: int
    parlour_id: int
    pickup_slot: str
    status: str
    placed_on: str
    total_inr: int
    items: list[OrderItemResponse]


class OrderStatusUpdate(BaseModel):
    status: Literal[
        "accepted",
        "preparing",
        "ready",
        "collected",
        "cancelled"
    ]


# -------------------------
# COMPLAINT SCHEMAS
# -------------------------

class ComplaintCreate(BaseModel):
    parlour_id: int = Field(gt=0)
    text: str = Field(
        min_length=10,
        max_length=500
    )


class ComplaintStatusUpdate(BaseModel):
    status: Literal[
        "open",
        "in_progress",
        "resolved"
    ]