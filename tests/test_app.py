"""
Unit + security tests for the Flask app.
Run: pytest tests/ -v --cov=app
"""
import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from app import app as flask_app

VALID_KEY = "dev-only-key"
HEADERS = {"X-API-Key": VALID_KEY}

@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c

# --- Health ---
def test_health(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json["status"] == "ok"

# --- Security Headers ---
def test_security_headers(client):
    r = client.get("/")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["X-XSS-Protection"] == "1; mode=block"

# --- Auth ---
def test_no_api_key_returns_401(client):
    r = client.get("/api/user/alice")
    assert r.status_code == 401

def test_wrong_api_key_returns_401(client):
    r = client.get("/api/user/alice", headers={"X-API-Key": "wrong"})
    assert r.status_code == 401

def test_valid_api_key_returns_200(client):
    r = client.get("/api/user/alice", headers=HEADERS)
    assert r.status_code == 200
    assert r.json["username"] == "alice"

# --- Input Validation ---
def test_invalid_username_rejected(client):
    # Flask may return 404 (route not matched) or 400 (validation) — both mean rejected
    r = client.get("/api/user/<script>alert(1)</script>", headers=HEADERS)
    assert r.status_code in (400, 404)

def test_sql_injection_attempt_rejected(client):
    r = client.get("/api/user/admin'--", headers=HEADERS)
    assert r.status_code == 400

def test_post_data_valid(client):
    r = client.post("/api/data", json={"message": "hello"}, headers=HEADERS)
    assert r.status_code == 200
    assert r.json["received"] == "hello"

def test_post_data_missing_field(client):
    r = client.post("/api/data", json={}, headers=HEADERS)
    assert r.status_code == 400

def test_post_data_truncates_long_input(client):
    long_msg = "A" * 500
    r = client.post("/api/data", json={"message": long_msg}, headers=HEADERS)
    assert r.status_code == 200
    assert r.json["length"] == 256
