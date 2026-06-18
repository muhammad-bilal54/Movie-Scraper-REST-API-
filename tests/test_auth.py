"""Authentication endpoint tests."""

from fastapi.testclient import TestClient


def test_login_success(client: TestClient) -> None:
    """Valid credentials return a bearer token."""
    response = client.post(
        "/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_root_redirects_to_docs(client: TestClient) -> None:
    """The site root should send browsers to the API docs."""
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/docs"


def test_favicon_returns_no_content(client: TestClient) -> None:
    """Browsers requesting favicon should not receive a 404."""
    response = client.get("/favicon.ico")
    assert response.status_code == 204


def test_login_form_success(client: TestClient) -> None:
    """Swagger-compatible form login returns a bearer token."""
    response = client.post(
        "/auth/login/form",
        data={"username": "admin", "password": "admin123"},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_invalid_credentials(client: TestClient) -> None:
    """Invalid credentials return 401."""
    response = client.post(
        "/auth/login",
        json={"username": "admin", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_protected_route_without_token(client: TestClient) -> None:
    """Protected routes reject unauthenticated requests."""
    response = client.get("/movies")
    assert response.status_code == 401


def test_protected_route_with_token(client: TestClient, auth_headers: dict[str, str]) -> None:
    """Protected routes accept valid JWT tokens."""
    response = client.get("/movies", headers=auth_headers)
    assert response.status_code == 200
