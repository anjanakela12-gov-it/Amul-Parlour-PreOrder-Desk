from fastapi.testclient import TestClient


def test_register_customer(client: TestClient):
    response = client.post(
        "/register",
        json={
            "full_name": "Test Customer",
            "email": "customer_test@example.com",
            "password": "TestPass@123"
        }
    )

    assert response.status_code == 201


def test_login_success(client: TestClient):
    client.post(
        "/register",
        json={
            "full_name": "Login Customer",
            "email": "login_test@example.com",
            "password": "TestPass@123"
        }
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "login_test@example.com",
            "password": "TestPass@123"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password(client: TestClient):
    client.post(
        "/register",
        json={
            "full_name": "Wrong Password Customer",
            "email": "wrong_test@example.com",
            "password": "TestPass@123"
        }
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "wrong_test@example.com",
            "password": "WrongPass@123"
        }
    )

    assert response.status_code == 401