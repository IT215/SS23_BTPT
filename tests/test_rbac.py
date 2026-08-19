"""Test RBAC — hệ thống thi trực tuyến.

Coverage theo yêu cầu đề bài:
  2 test token      (invalid + expired  -> 401)
  2 test role       (user gọi admin API -> 403)
  2 test ownership  (user xem kết quả của người khác -> 403)
  1 test CORS preflight (OPTIONS không cần JWT)
  1 test endpoint công khai (/health)
  + 2 test bổ sung  (admin tạo ca thi, admin xem toàn bộ kết quả)
"""
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from src.main import app
from src.security import ALGORITHM, SECRET_KEY

ADMIN_CREDS = {"username": "admin", "password": "admin123"}
USER_CREDS = {"username": "student01", "password": "student123"}
OTHER_USER_ID = 3  # student02 được seed sau student01 (id theo thứ tự)


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_token(client: TestClient) -> str:
    return client.post("/auth/login", data=ADMIN_CREDS).json()["access_token"]


@pytest.fixture()
def user_token(client: TestClient) -> str:
    return client.post("/auth/login", data=USER_CREDS).json()["access_token"]


# ---------- 1. Test token ----------

def test_invalid_token_returns_401(client: TestClient):
    """Token rác / sai chữ ký -> 401."""
    resp = client.get("/exams", headers={"Authorization": "Bearer not.a.valid.token"})
    assert resp.status_code == 401


def test_expired_token_returns_401(client: TestClient):
    """Token hết hạn (exp trong quá khứ) -> 401."""
    expired = jwt.encode(
        {
            "sub": "1",
            "role": "admin",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    resp = client.get("/exams", headers=_auth_headers(expired))
    assert resp.status_code == 401


# ---------- 2. Test role ----------

def test_user_cannot_create_exam(client: TestClient, user_token: str):
    """User gọi POST /admin/exams -> 403."""
    resp = client.post(
        "/admin/exams",
        headers=_auth_headers(user_token),
        json={
            "title": "Ca thi lậu",
            "subject": "IT215",
            "scheduled_at": "2026-12-01T08:00:00",
        },
    )
    assert resp.status_code == 403


def test_user_cannot_lock_exam(client: TestClient, user_token: str):
    """User gọi PATCH /admin/exams/{id}/lock -> 403."""
    resp = client.patch("/admin/exams/1/lock", headers=_auth_headers(user_token))
    assert resp.status_code == 403


# ---------- 3. Test quyền sở hữu dữ liệu ----------

def test_user_sees_only_own_results(client: TestClient, user_token: str):
    """User xem /users/me/results -> chỉ nhận kết quả của chính mình."""
    resp = client.get("/users/me/results", headers=_auth_headers(user_token))
    assert resp.status_code == 200
    assert len(resp.json()) >= 1
    assert all(row["username"] == USER_CREDS["username"] for row in resp.json())


def test_user_cannot_view_other_users_results(client: TestClient, user_token: str):
    """Bẫy 4: student01 đổi ID gọi /users/{id}/results -> 403."""
    resp = client.get(f"/users/{OTHER_USER_ID}/results", headers=_auth_headers(user_token))
    assert resp.status_code == 403


# ---------- 4. Test CORS preflight ----------

def test_cors_preflight_options_no_jwt(client: TestClient):
    """OPTIONS /admin/exams -> 200, có header CORS, không cần JWT."""
    resp = client.options(
        "/admin/exams",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") is not None


# ---------- 5. Test endpoint công khai ----------

def test_public_health_no_auth(client: TestClient):
    """GET /health -> 200, không cần token."""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


# ---------- 6. Test bổ sung ----------

def test_admin_can_create_exam(client: TestClient, admin_token: str):
    """Admin tạo ca thi -> 201."""
    resp = client.post(
        "/admin/exams",
        headers=_auth_headers(admin_token),
        json={
            "title": "Ca thi bổ sung",
            "subject": "IT215",
            "scheduled_at": "2026-11-11T08:00:00",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["locked"] is False


def test_admin_can_view_all_results(client: TestClient, admin_token: str):
    """Admin xem toàn bộ kết quả -> 200, nhiều user."""
    resp = client.get("/admin/results", headers=_auth_headers(admin_token))
    assert resp.status_code == 200
    users = {row["username"] for row in resp.json()}
    assert {"student01", "student02"} <= users
