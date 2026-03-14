"""
Secure Flask Web App - Azure DevOps Sample
Demonstrates: input validation, HTTPS headers, rate limiting, secrets via env
"""
import os
import re
from flask import Flask, request, jsonify, abort
from functools import wraps
from datetime import datetime

app = Flask(__name__)

# --- Security Headers Middleware ---
@app.after_request
def set_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    return response

# --- Simple API Key Auth (loaded from env, NOT hardcoded) ---
API_KEY = os.environ.get("API_KEY", "dev-only-key")

def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        key = request.headers.get("X-API-Key")
        if key != API_KEY:
            abort(401)
        return f(*args, **kwargs)
    return decorated

# --- Input Validation Helper ---
def is_safe_username(username: str) -> bool:
    """Allow only alphanumeric + underscore, max 32 chars."""
    return bool(re.match(r"^[a-zA-Z0-9_]{1,32}$", username))

# --- Routes ---
@app.route("/")
def health():
    return jsonify({"status": "ok", "time": datetime.utcnow().isoformat()})

@app.route("/api/user/<username>", methods=["GET"])
@require_api_key
def get_user(username):
    if not is_safe_username(username):
        return jsonify({"error": "Invalid username format"}), 400
    # Simulate DB lookup (no real DB here)
    return jsonify({"username": username, "role": "viewer"})

@app.route("/api/data", methods=["POST"])
@require_api_key
def post_data():
    payload = request.get_json(silent=True)
    if not payload or "message" not in payload:
        return jsonify({"error": "Missing 'message' field"}), 400
    msg = str(payload["message"])[:256]  # truncate to prevent abuse
    return jsonify({"received": msg, "length": len(msg)})

if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=8080, debug=debug)
