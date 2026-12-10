# Amul Parlour Pre-Order Desk

A full-stack pre-order management system for Amul parlours using FastAPI, SQLAlchemy, SQLite, JWT authentication, and HTML/CSS/JavaScript.

## Project Structure

- backend/app - FastAPI application
- backend/tests - Automated tests
- backend/seed_data - CSV seed data
- backend/sql - Analytics SQL query
- backend/uploads - Uploaded files
- frontend - HTML, CSS and JavaScript
- backend/requirements.txt - Python dependencies

## Technologies

- Python 3.11+
- FastAPI
- SQLAlchemy
- SQLite
- JWT Authentication
- Pydantic
- HTML, CSS and JavaScript
- Pytest

## User Roles

1. Admin - Manages analytics, orders and complaints.
2. Parlour Manager - Manages orders for their parlour.
3. Customer - Views products, places orders and submits complaints.

Public registration creates customer accounts only.

## Main Features

- User registration and login
- JWT-based authentication
- Role-based access control
- Product listing and management
- Order placement and stock management
- Order status updates
- Parlour revenue analytics
- Complaint submission and offline triage
- File upload and download endpoints
- Automated backend tests

## Order Status Flow

placed -> accepted -> preparing -> ready -> collected

A customer can cancel an order while it is still in the placed state. Stock is restored when an eligible order is cancelled.

## Main API Endpoints

- POST /register - Customer registration
- POST /login - Login
- GET /products - List products
- POST /products - Add product (admin)
- POST /orders - Place order
- GET /orders - View permitted orders
- GET /orders/{order_id} - View order details
- PATCH /orders/{order_id}/status - Update order status
- GET /admin/analytics/parlours - Revenue analytics
- POST /complaints - Submit complaint
- GET /complaints - View permitted complaints
- POST /parlours/{parlour_id}/files - Upload file
- GET /parlours/{parlour_id}/files/{filename} - Download file

## Offline Complaint Triage

The complaint triage feature uses the supplied mock_desk_ai.py module. It works in mock mode without an external AI API, network request or API key.

## Revenue Analytics SQL

The SQL query is available at backend/sql/analytics.sql. It calculates completed-order count, total revenue and average order value for each parlour.

## Installation and Setup

1. Create virtual environment: python -m venv venv
2. Activate: .\venv\Scripts\Activate.ps1
3. Install dependencies: python -m pip install -r backend/requirements.txt
4. Create backend/.env using backend/.env.example as a template.
5. Set a strong private JWT_SECRET in backend/.env.

### Start Backend

cd backend
python -m uvicorn app.main:app --reload

Backend: http://127.0.0.1:8000
API Docs: http://127.0.0.1:8000/docs

### Start Frontend

Open another PowerShell terminal in the project root and run:
python -m http.server 5500 --directory frontend

Open http://127.0.0.1:5500

## Automated Tests

Run tests from the backend directory:

python -m pytest -v

The automated test suite passed 11 tests in the development environment.

## Security and Important Notes

- Passwords are hashed before storage.
- JWT tokens protect authenticated endpoints.
- Role checks restrict protected operations.
- Uploaded filenames are handled safely.
- Keep backend/.env private. Never upload it to GitHub.
- Database files and runtime uploads should not be committed.
- The seed script resets database tables. Run it only when you intentionally want to recreate the database.
- File upload and download endpoints are implemented, but should be tested separately before relying on them.

## Future Improvements

- Add database migrations.
- Add pagination and filtering.
- Improve frontend validation and error messages.
- Add more automated integration tests.
