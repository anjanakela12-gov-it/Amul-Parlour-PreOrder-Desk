from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Query
)

from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import func

import os
import json

from app.database import engine, Base
from app import models
from app.deps import get_db, get_current_user, require_role
from app.models import User

from app.schemas import (
    UserCreate,
    UserLogin,
    TokenResponse,
    ProductCreate,
    ProductResponse,
    OrderCreate,
    OrderResponse,
    OrderStatusUpdate,
    ComplaintCreate,
    ComplaintStatusUpdate
)

from app.security import (
    hash_password,
    verify_password,
    create_access_token
)

from app.config import UPLOAD_DIR, NOTIFY_LOG


# ==========================================
# 1. CREATE APPLICATION
# ==========================================

app = FastAPI(
    title="Amul Pre-Order Desk",
    description="Amul Parlour Pre-Order Management API",
    version="1.0.0"
)

Base.metadata.create_all(bind=engine)


# ==========================================
# 2. CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==========================================
# 3. HOME AND HEALTH
# ==========================================

@app.get("/")
def home():
    return {
        "message": "Welcome to Amul Pre-Order Desk API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# ==========================================
# 4. CUSTOMER REGISTRATION
# ==========================================

@app.post("/register", status_code=201)
@app.post("/auth/register", status_code=201)
def register_user(
    user: UserCreate,
    db: Session = Depends(get_db)
):

    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    # Public registration always creates a customer.
    # Admin and manager accounts must be created securely.

    new_user = User(
        full_name=user.full_name,
        email=user.email,
        role="customer",
        parlour_id=None,
        hashed_password=hash_password(user.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "Customer registered successfully",
        "user_id": new_user.id,
        "role": new_user.role
    }


# ==========================================
# 5. LOGIN
# ==========================================

@app.post("/login", response_model=TokenResponse)
@app.post("/auth/login", response_model=TokenResponse)
def login_user(
    user: UserLogin,
    db: Session = Depends(get_db)
):

    db_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if not db_user or not verify_password(
        user.password,
        db_user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token({
        "sub": str(db_user.id),
        "role": db_user.role
    })

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# ==========================================
# 6. USER PROFILE
# ==========================================

@app.get("/profile")
@app.get("/users/me")
def get_profile(
    current_user: User = Depends(get_current_user)
):

    return {
        "message": "Authentication successful",
        "user_id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email,
        "role": current_user.role,
        "parlour_id": current_user.parlour_id
    }


# ==========================================
# 7. ADMIN DASHBOARD
# ==========================================

@app.get("/admin/dashboard")
def admin_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"]))
):

    return {
        "message": "Welcome to Admin Dashboard",
        "user": current_user.full_name,
        "role": current_user.role,
        "statistics": {
            "total_customers": db.query(models.User).filter(
                models.User.role == "customer"
            ).count(),

            "total_managers": db.query(models.User).filter(
                models.User.role == "parlour_manager"
            ).count(),

            "total_parlours": db.query(models.Parlour).count(),

            "total_products": db.query(models.Product).count(),

            "total_orders": db.query(models.Order).count(),

            "total_complaints": db.query(models.Complaint).count()
        }
    }


# ==========================================
# 8. MANAGER DASHBOARD
# ==========================================

@app.get("/manager/dashboard")
def manager_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role(["parlour_manager"])
    )
):

    if current_user.parlour_id is None:
        raise HTTPException(
            status_code=403,
            detail="Manager is not assigned to a parlour"
        )

    return {
        "message": "Welcome to Manager Dashboard",
        "user": current_user.full_name,
        "role": current_user.role,
        "parlour_id": current_user.parlour_id,
        "statistics": {
            "total_orders": db.query(models.Order).filter(
                models.Order.parlour_id == current_user.parlour_id
            ).count(),

            "total_complaints": db.query(models.Complaint).filter(
                models.Complaint.parlour_id == current_user.parlour_id
            ).count()
        }
    }


# ==========================================
# 9. CUSTOMER DASHBOARD
# ==========================================

@app.get("/customer/dashboard")
def customer_dashboard(
    current_user: User = Depends(require_role(["customer"]))
):

    return {
        "message": "Welcome to Customer Dashboard",
        "user": current_user.full_name,
        "role": current_user.role
    }


# ==========================================
# 10. CREATE PRODUCT
# ==========================================

@app.post("/products", response_model=ProductResponse, status_code=201)
def create_product(
    product: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"]))
):

    parlour = db.query(models.Parlour).filter(
        models.Parlour.id == product.parlour_id
    ).first()

    if not parlour:
        raise HTTPException(
            status_code=404,
            detail="Parlour not found"
        )

    new_product = models.Product(
        parlour_id=product.parlour_id,
        name=product.name,
        category=product.category,
        price_inr=product.price_inr,
        stock=product.stock
    )

    db.add(new_product)
    db.commit()
    db.refresh(new_product)

    return new_product


# ==========================================
# 11. GET PRODUCTS
# ==========================================

@app.get("/products", response_model=list[ProductResponse])
def get_products(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["customer"]))
):

    return db.query(models.Product).order_by(
        models.Product.id
    ).all()


# ==========================================
# 12. ORDER RESPONSE HELPER
# ==========================================

def format_order(order):

    items = []

    for item in sorted(
        order.items,
        key=lambda x: x.product_id
    ):

        items.append({
            "product_id": item.product_id,
            "name": item.product.name,
            "quantity": item.quantity,
            "unit_price_inr": item.unit_price_inr
        })

    return {
        "id": order.id,
        "customer_id": order.customer_id,
        "parlour_id": order.parlour_id,
        "pickup_slot": order.pickup_slot,
        "status": order.status,
        "placed_on": order.placed_on,
        "total_inr": order.total_inr,
        "items": items
    }


# ==========================================
# 13. CREATE ORDER WITH STOCK RESERVATION
# ==========================================

@app.post(
    "/orders",
    response_model=OrderResponse,
    status_code=201
)
def create_order(
    order: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["customer"]))
):

    parlour = db.query(models.Parlour).filter(
        models.Parlour.id == order.parlour_id
    ).first()

    if not parlour:
        raise HTTPException(
            status_code=404,
            detail="Parlour not found"
        )

    total = 0
    order_items = []

    # Validate all products and stock first.

    for item in order.items:

        product = db.query(models.Product).filter(
            models.Product.id == item.product_id
        ).first()

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        if product.parlour_id != order.parlour_id:
            raise HTTPException(
                status_code=400,
                detail="Product belongs to another parlour"
            )

        if product.stock < item.quantity:
            raise HTTPException(
                status_code=409,
                detail="Insufficient stock"
            )

        total += product.price_inr * item.quantity

        order_items.append({
            "product": product,
            "quantity": item.quantity
        })

    new_order = models.Order(
        customer_id=current_user.id,
        parlour_id=order.parlour_id,
        pickup_slot=order.pickup_slot,
        status="placed",
        placed_on=datetime.now().isoformat(),
        total_inr=total
    )

    try:

        db.add(new_order)
        db.flush()

        for item in order_items:

            product = item["product"]

            product.stock -= item["quantity"]

            new_item = models.OrderItem(
                order_id=new_order.id,
                product_id=product.id,
                quantity=item["quantity"],
                unit_price_inr=product.price_inr
            )

            db.add(new_item)

        db.commit()
        db.refresh(new_order)

    except Exception:
        db.rollback()
        raise

    return format_order(new_order)


# ==========================================
# 14. GET ORDERS
# ==========================================

@app.get("/orders", response_model=list[OrderResponse])
def get_orders(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    query = db.query(models.Order)

    if current_user.role == "customer":

        query = query.filter(
            models.Order.customer_id == current_user.id
        )

    elif current_user.role == "parlour_manager":

        if current_user.parlour_id is None:
            raise HTTPException(
                status_code=403,
                detail="Manager is not assigned to a parlour"
            )

        query = query.filter(
            models.Order.parlour_id == current_user.parlour_id
        )

    elif current_user.role != "admin":

        raise HTTPException(
            status_code=403,
            detail="Permission denied"
        )

    orders = query.order_by(
        models.Order.id.desc()
    ).limit(limit).all()

    return [
        format_order(order)
        for order in orders
    ]


# ==========================================
# 15. GET SINGLE ORDER
# ==========================================

@app.get("/orders/{order_id}", response_model=OrderResponse)
def get_single_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    order = db.query(models.Order).filter(
        models.Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if current_user.role == "customer":

        if order.customer_id != current_user.id:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

    elif current_user.role == "parlour_manager":

        if order.parlour_id != current_user.parlour_id:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

    elif current_user.role != "admin":

        raise HTTPException(
            status_code=403,
            detail="Permission denied"
        )

    return format_order(order)


# ==========================================
# 16. UPDATE ORDER STATUS
# ==========================================

@app.patch("/orders/{order_id}/status")
def update_order_status(
    order_id: int,
    data: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    order = db.query(models.Order).filter(
        models.Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if current_user.role == "customer":

        if order.customer_id != current_user.id:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if data.status != "cancelled":
            raise HTTPException(
                status_code=403,
                detail="Customers can only cancel orders"
            )

    elif current_user.role == "parlour_manager":

        if current_user.parlour_id is None:
            raise HTTPException(
                status_code=403,
                detail="Manager is not assigned to a parlour"
            )

        if order.parlour_id != current_user.parlour_id:
            raise HTTPException(
                status_code=403,
                detail="Permission denied"
            )

    elif current_user.role != "admin":

        raise HTTPException(
            status_code=403,
            detail="Permission denied"
        )

    # Cancellation

    if data.status == "cancelled":

        if order.status != "placed":
            raise HTTPException(
                status_code=409,
                detail="Only placed orders can be cancelled"
            )

        try:

            for item in order.items:

                product = db.query(models.Product).filter(
                    models.Product.id == item.product_id
                ).first()

                if product:
                    product.stock += item.quantity

            order.status = "cancelled"
            db.commit()

        except Exception:
            db.rollback()
            raise

        return {
            "message": "Order cancelled successfully",
            "order_id": order.id,
            "status": order.status
        }

    # Normal status flow

    status_flow = {
        "placed": "accepted",
        "accepted": "preparing",
        "preparing": "ready",
        "ready": "collected"
    }

    if status_flow.get(order.status) != data.status:
        raise HTTPException(
            status_code=409,
            detail="Invalid order status transition"
        )

    if (
        current_user.role == "parlour_manager"
        and data.status == "collected"
    ):
        raise HTTPException(
            status_code=403,
            detail="Only admin can collect orders"
        )

    order.status = data.status

    try:

        if data.status == "ready":

            notification = (
                f"ORDER {order.id} READY notify "
                f"{order.customer.email}\n"
            )

            with open(
                NOTIFY_LOG,
                "a",
                encoding="utf-8"
            ) as file:

                file.write(notification)

        db.commit()
        db.refresh(order)

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Order status updated successfully",
        "order_id": order.id,
        "status": order.status
    }


# ==========================================
# 17. PARLOUR ANALYTICS
# ==========================================

@app.get("/admin/analytics/parlours")
def parlour_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"]))
):

    results = (
        db.query(
            models.Parlour.id.label("parlour_id"),

            func.count(
                models.Order.id
            ).label("completed_orders"),

            func.coalesce(
                func.sum(models.Order.total_inr),
                0
            ).label("revenue_inr"),

            func.avg(
                models.Order.total_inr
            ).label("average_order_value")

        )
        .outerjoin(
            models.Order,
            (
                models.Order.parlour_id == models.Parlour.id
            ) & (
                models.Order.status == "collected"
            )
        )
        .group_by(models.Parlour.id)
        .order_by(
            func.coalesce(
                func.sum(models.Order.total_inr),
                0
            ).desc(),
            models.Parlour.id.asc()
        )
        .all()
    )

    return [
        {
            "parlour_id": row.parlour_id,
            "completed_orders": row.completed_orders,
            "revenue_inr": row.revenue_inr,
            "average_order_value": (
                round(row.average_order_value, 1)
                if row.average_order_value is not None
                else None
            )
        }
        for row in results
    ]


# ==========================================
# 18. SECURE FILE UPLOAD
# ==========================================

@app.post("/parlours/{parlour_id}/files", status_code=201)
@app.post("/parlours/{parlour_id}/uploads", status_code=201)
def upload_file(
    parlour_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role(["admin", "parlour_manager"])
    )
):

    if current_user.role == "parlour_manager":
        if current_user.parlour_id != parlour_id:
            raise HTTPException(
                status_code=403,
                detail="You cannot upload files for another parlour"
            )

    parlour = db.query(models.Parlour).filter(
        models.Parlour.id == parlour_id
    ).first()

    if not parlour:
        raise HTTPException(
            status_code=404,
            detail="Parlour not found"
        )

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename required"
        )

    safe_filename = os.path.basename(
        file.filename.replace("\\", "/")
    )

    if safe_filename in ("", ".", ".."):
        raise HTTPException(
            status_code=400,
            detail="Invalid filename"
        )

    upload_path = (
        Path(UPLOAD_DIR).resolve()
        / f"parlour_{parlour_id}"
    )

    upload_path.mkdir(
        parents=True,
        exist_ok=True
    )

    destination = upload_path / safe_filename

    try:
        with destination.open("wb") as output:
            while chunk := file.file.read(1024 * 1024):
                output.write(chunk)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="File upload failed"
        )

    finally:
        file.file.close()

    return {
        "message": "File uploaded successfully",
        "parlour_id": parlour_id,
        "filename": safe_filename
    }


# ==========================================
# 19. SECURE FILE DOWNLOAD
# ==========================================

@app.get("/parlours/{parlour_id}/files/{filename}")
@app.get("/parlours/{parlour_id}/uploads/{filename}")
def download_file(
    parlour_id: int,
    filename: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role(["admin", "parlour_manager"])
    )
):

    if current_user.role == "parlour_manager":
        if current_user.parlour_id != parlour_id:
            raise HTTPException(
                status_code=403,
                detail="Permission denied"
            )

    parlour = db.query(models.Parlour).filter(
        models.Parlour.id == parlour_id
    ).first()

    if not parlour:
        raise HTTPException(
            status_code=404,
            detail="Parlour not found"
        )

    safe_filename = os.path.basename(
        filename.replace("\\", "/")
    )

    if safe_filename != filename or safe_filename in ("", ".", ".."):
        raise HTTPException(
            status_code=400,
            detail="Invalid filename"
        )

    file_path = (
        Path(UPLOAD_DIR).resolve()
        / f"parlour_{parlour_id}"
        / safe_filename
    )

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="File not found"
        )

    return FileResponse(
        path=str(file_path),
        filename=safe_filename
    )


# ==========================================
# 20. CREATE COMPLAINT
# ==========================================

@app.post("/complaints", status_code=201)
def create_complaint(
    complaint: ComplaintCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["customer"]))
):

    parlour = db.query(models.Parlour).filter(
        models.Parlour.id == complaint.parlour_id
    ).first()

    if not parlour:
        raise HTTPException(
            status_code=404,
            detail="Parlour not found"
        )

    from app.triage import triage_complaint, get_embedding

    result = triage_complaint(complaint.text)
    embedding = get_embedding(complaint.text)

    new_complaint = models.Complaint(
        customer_id=current_user.id,
        parlour_id=complaint.parlour_id,
        text=complaint.text,
        true_category=None,
        true_priority=None,
        category=result["category"],
        priority=result["priority"],
        sentiment=result["sentiment"],
        summary=result["summary"],
        needs_review=result["needs_review"],
        embedding=json.dumps(embedding),
        created_on=datetime.now().date().isoformat()
    )

    db.add(new_complaint)
    db.commit()
    db.refresh(new_complaint)

    return {
        "id": new_complaint.id,
        "parlour_id": new_complaint.parlour_id,
        "text": new_complaint.text,
        "category": new_complaint.category,
        "priority": new_complaint.priority,
        "sentiment": new_complaint.sentiment,
        "summary": new_complaint.summary,
        "needs_review": new_complaint.needs_review
    }


# ==========================================
# 21. GET COMPLAINTS
# ==========================================

@app.get("/complaints")
def get_complaints(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role(["admin", "parlour_manager"])
    )
):

    query = db.query(models.Complaint)

    if current_user.role == "parlour_manager":

        if current_user.parlour_id is None:
            raise HTTPException(
                status_code=403,
                detail="Manager is not assigned to a parlour"
            )

        query = query.filter(
            models.Complaint.parlour_id == current_user.parlour_id
        )

    complaints = query.order_by(
        models.Complaint.id.desc()
    ).all()

    return [
        {
            "id": c.id,
            "customer_id": c.customer_id,
            "parlour_id": c.parlour_id,
            "text": c.text,
            "category": c.category,
            "priority": c.priority,
            "status": c.status,
            "created_on": c.created_on
        }
        for c in complaints
    ]


# ==========================================
# 22. UPDATE COMPLAINT STATUS
# ==========================================

@app.patch("/complaints/{complaint_id}/status")
def update_complaint_status(
    complaint_id: int,
    data: ComplaintStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role(["admin", "parlour_manager"])
    )
):

    if current_user.role == "parlour_manager":
        if current_user.parlour_id is None:
            raise HTTPException(
                status_code=403,
                detail="Manager is not assigned to a parlour"
            )

    query = db.query(models.Complaint).filter(
        models.Complaint.id == complaint_id
    )

    if current_user.role == "parlour_manager":
        query = query.filter(
            models.Complaint.parlour_id == current_user.parlour_id
        )

    complaint = query.first()

    if not complaint:
        raise HTTPException(
            status_code=404,
            detail="Complaint not found"
        )

    complaint.status = data.status

    db.commit()
    db.refresh(complaint)

    return {
        "message": "Complaint status updated",
        "complaint_id": complaint.id,
        "status": complaint.status
    }


# ==========================================
# 23. CUSTOMER COMPLAINT HISTORY
# ==========================================

@app.get("/customer/complaints")
def get_customer_complaints(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role(["customer"])
    )
):

    complaints = db.query(models.Complaint).filter(
        models.Complaint.customer_id == current_user.id
    ).order_by(
        models.Complaint.id.desc()
    ).all()

    return [
        {
            "id": c.id,
            "order_id": None,
            "text": c.text,
            "category": c.category,
            "priority": c.priority,
            "status": c.status,
            "created_on": c.created_on
        }
        for c in complaints
    ]
