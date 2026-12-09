# Amul Parlour Pre-Order Desk

A role-based pre-order management system for Amul Parlours, built using FastAPI, SQLAlchemy, SQLite, and HTML, CSS, and JavaScript.

## 1. Project Overview

The Amul Parlour Pre-Order Desk helps customers place orders in advance, allows parlour managers to manage orders and complaints, and gives administrators control over products, stock, and business analytics.

### Main Features

- User registration and token-based login.
- Role-based access control.
- Product and stock management.
- Customer pre-order placement.
- Order status tracking.
- Complaint submission and offline AI-based triage.
- Admin analytics and revenue reporting.
- File upload and download.
- Browser-based web console.

## 2. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API |
| SQLAlchemy | Database ORM |
| SQLite | Database |
| PyJWT | Token authentication |
| Passlib / Bcrypt | Password hashing |
| Pydantic | Data validation |
| HTML | Web page structure |
| CSS | Web page styling |
| JavaScript | Frontend functionality |
| Pytest | Automated testing |

## 3. Project Architecture

### High-Level Design (HLD)

The project has three main layers:

1. Frontend: HTML, CSS, and JavaScript web console.
2. Backend: FastAPI handles authentication, orders, products, complaints, and analytics.
3. Database: SQLite stores users, parlours, products, orders, and complaints.

### Low-Level Design (LLD)

- API routes receive and validate requests.
- Dependencies manage database sessions and authentication.
- SQLAlchemy models represent database tables.
- Pydantic schemas validate incoming and outgoing data.
- Security module handles password hashing and JWT tokens.
- Triage module processes complaints using the offline mock AI.

## 4. Project Structure

```text
Amul_PreOrder_Project/
│
├── app/
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   ├── database.py
│   ├── config.py
│   ├── security.py
│   ├── deps.py
│   ├── seed.py
│   └── triage.py
│
├── seed_data/
├── sql/
│   └── analytics.sql
├── static/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── tests/
├── uploads/
│
├── .env.example
├── .gitignore
├── requirements.txt
├── make_seed.py
└── README.md
```

## 5. User Roles

| Role | Responsibilities |
|---|---|
| Admin | Manage products, view analytics, manage orders and complaints |
| Parlour Manager | Manage orders and complaints for their parlour |
| Customer | Register, log in, view products, place orders, and submit complaints |

## 6. Database Tables

| Table | Description |
|---|---|
| parlours | Stores parlour information |
| users | Stores user details and roles |
| products | Stores product and stock information |
| orders | Stores customer orders |
| order_items | Stores products and quantities in each order |
| complaints | Stores customer complaints and triage results |

## 7. Order Status Flow

```text
Placed
  |
  v
Accepted
  |
  v
Preparing
  |
  v
Ready
  |
  v
Collected
```

An order can also be cancelled when the applicable role and order status permit it.

When an eligible order is cancelled, reserved stock is restored.

## 8. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /register | Register customer |
| POST | /auth/register | Registration alias |
| POST | /auth/login | User login |
| POST | /login | Login alias |
| GET | /products | View products |
| POST | /products | Add product |
| POST | /orders | Create order |
| GET | /orders | List accessible orders |
| GET | /orders/{order_id} | Get order details |
| PATCH | /orders/{order_id}/status | Update order status |
| POST | /complaints | Submit complaint |
| GET | /complaints | View accessible complaints |
| PATCH | /complaints/{complaint_id}/status | Update complaint status |
| GET | /admin/analytics/parlours | Parlour revenue analytics |

## 9. Complaint AI Triage

The complaint triage module uses an offline mock AI implementation.

It processes complaint text and returns:

- Category
- Priority
- Sentiment
- Summary
- Review requirement
- Embedding

The project uses mock mode and does not require an external AI API key or network request for complaint triage.

## 10. SQL Analytics

The file `sql/analytics.sql` calculates:

- Completed orders per parlour.
- Total revenue.
- Average order value.

Only orders with `collected` status are included in revenue calculations.

Parlours without completed orders are also included.

## 11. Installation and Setup

### Step 1: Create Virtual Environment

```bash
python -m venv venv
```

### Step 2: Activate Virtual Environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment

Create a `.env` file in the project root using `.env.example` as a reference.

Set a secure JWT_SECRET before running the application.

### Step 5: Run FastAPI Server

```bash
python -m uvicorn app.main:app --reload
```

### Step 6: Open API Documentation

```text
http://127.0.0.1:8000/docs
```

## 12. Testing

The project includes automated tests using Pytest.

Test modules:

- `test_auth.py`
- `test_orders.py`
- `test_triage.py`

Run tests using:

```bash
pytest -v
```

## 13. Security

- Passwords are stored as hashes.
- JWT tokens are used for authentication.
- Role-based access control protects restricted operations.
- Environment secrets are stored in `.env`.
- Database files and uploaded files are excluded from Git.

## 14. Future Improvements

- Better order notifications.
- Advanced inventory reporting.
- Improved complaint classification.
- More detailed admin dashboard.
- Production database support.

## 15. Project Goal

The goal of this project is to build a practical pre-order management system that improves customer experience, stock management, complaint handling, and parlour operations.