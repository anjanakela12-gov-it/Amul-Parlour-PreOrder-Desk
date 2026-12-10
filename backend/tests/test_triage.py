from fastapi.testclient import TestClient

from app import models
from app.security import hash_password


def create_complaint_test_data(db_session):
    parlour = models.Parlour(
        name="Test Amul Parlour",
        city="Patna"
    )

    db_session.add(parlour)
    db_session.commit()
    db_session.refresh(parlour)

    customer = models.User(
        full_name="Complaint Customer",
        email="complaint_test@example.com",
        role="customer",
        parlour_id=None,
        hashed_password=hash_password("TestPass@123")
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    return parlour, customer


def get_complaint_token(client: TestClient):
    response = client.post(
        "/auth/login",
        json={
            "email": "complaint_test@example.com",
            "password": "TestPass@123"
        }
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def test_create_complaint_success(client, db_session):
    parlour, customer = create_complaint_test_data(db_session)
    token = get_complaint_token(client)

    response = client.post(
        "/complaints",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "parlour_id": parlour.id,
            "text": "The milk packet was damaged and leaking."
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["parlour_id"] == parlour.id
    assert data["category"]
    assert data["priority"] in ["P1", "P2", "P3"]
    assert data["sentiment"]
    assert data["summary"]
    assert isinstance(data["needs_review"], bool)


def test_complaint_requires_authentication(client, db_session):
    parlour, customer = create_complaint_test_data(db_session)

    response = client.post(
        "/complaints",
        json={
            "parlour_id": parlour.id,
            "text": "The milk packet was damaged and leaking."
        }
    )

    assert response.status_code in [401, 403]


def test_complaint_rejects_invalid_parlour(client, db_session):
    parlour, customer = create_complaint_test_data(db_session)
    token = get_complaint_token(client)

    response = client.post(
        "/complaints",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "parlour_id": 99999,
            "text": "The milk packet was damaged and leaking."
        }
    )

    assert response.status_code == 404


def test_complaint_is_saved_in_database(client, db_session):
    parlour, customer = create_complaint_test_data(db_session)
    token = get_complaint_token(client)

    response = client.post(
        "/complaints",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "parlour_id": parlour.id,
            "text": "The product quality was not satisfactory."
        }
    )

    assert response.status_code == 201

    complaint = db_session.query(
        models.Complaint
    ).filter(
        models.Complaint.customer_id == customer.id
    ).first()

    assert complaint is not None
    assert complaint.parlour_id == parlour.id
    assert complaint.status == "open"
    assert complaint.embedding