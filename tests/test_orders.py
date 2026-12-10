from fastapi.testclient import TestClient

from app import models
from app.security import hash_password


def create_test_data(db_session):
    parlour = models.Parlour(
        name="Test Amul Parlour",
        city="Patna"
    )

    db_session.add(parlour)
    db_session.commit()
    db_session.refresh(parlour)

    customer = models.User(
        full_name="Test Customer",
        email="order_test@example.com",
        role="customer",
        parlour_id=None,
        hashed_password=hash_password("TestPass@123")
    )

    product = models.Product(
        parlour_id=parlour.id,
        name="Amul Milk",
        category="Milk",
        price_inr=60,
        stock=10
    )

    db_session.add_all([customer, product])
    db_session.commit()

    db_session.refresh(customer)
    db_session.refresh(product)

    return parlour, customer, product


def get_customer_token(client: TestClient):
    response = client.post(
        "/auth/login",
        json={
            "email": "order_test@example.com",
            "password": "TestPass@123"
        }
    )

    assert response.status_code == 200

    return response.json()["access_token"]


def test_create_order_and_reduce_stock(client, db_session):
    parlour, customer, product = create_test_data(db_session)
    token = get_customer_token(client)

    response = client.post(
        "/orders",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "parlour_id": parlour.id,
            "pickup_slot": "09:00",
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 2
                }
            ]
        }
    )

    assert response.status_code == 201
    assert response.json()["total_inr"] == 120
    assert response.json()["status"] == "placed"

    db_session.refresh(product)
    assert product.stock == 8


def test_order_rejected_when_stock_is_insufficient(
    client, db_session
):
    parlour, customer, product = create_test_data(db_session)

    # Stock is 3, but customer requests 5.
    product.stock = 3
    db_session.commit()

    token = get_customer_token(client)

    response = client.post(
        "/orders",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "parlour_id": parlour.id,
            "pickup_slot": "09:00",
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 5
                }
            ]
        }
    )

    assert response.status_code == 409

    db_session.refresh(product)
    assert product.stock == 3


def test_cancel_order_restores_stock(client, db_session):
    parlour, customer, product = create_test_data(db_session)
    token = get_customer_token(client)

    headers = {"Authorization": f"Bearer {token}"}

    order_response = client.post(
        "/orders",
        headers=headers,
        json={
            "parlour_id": parlour.id,
            "pickup_slot": "09:00",
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 3
                }
            ]
        }
    )

    assert order_response.status_code == 201

    order_id = order_response.json()["id"]

    cancel_response = client.patch(
        f"/orders/{order_id}/status",
        headers=headers,
        json={"status": "cancelled"}
    )

    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "cancelled"

    db_session.refresh(product)
    assert product.stock == 10


def test_customer_cannot_access_another_customer_order(
    client, db_session
):
    parlour, customer, product = create_test_data(db_session)
    first_token = get_customer_token(client)

    order_response = client.post(
        "/orders",
        headers={
            "Authorization": f"Bearer {first_token}"
        },
        json={
            "parlour_id": parlour.id,
            "pickup_slot": "09:00",
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 1
                }
            ]
        }
    )

    assert order_response.status_code == 201
    order_id = order_response.json()["id"]

    second_customer = models.User(
        full_name="Another Customer",
        email="another_customer@example.com",
        role="customer",
        parlour_id=None,
        hashed_password=hash_password("AnotherPass@123")
    )

    db_session.add(second_customer)
    db_session.commit()

    second_login = client.post(
        "/auth/login",
        json={
            "email": "another_customer@example.com",
            "password": "AnotherPass@123"
        }
    )

    assert second_login.status_code == 200

    second_token = second_login.json()["access_token"]

    response = client.get(
        f"/orders/{order_id}",
        headers={
            "Authorization": f"Bearer {second_token}"
        }
    )

    assert response.status_code == 404