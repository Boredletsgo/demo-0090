import os
import sqlite3
from datetime import datetime, timezone

from flask import Flask, jsonify, redirect, render_template_string, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "local-dev-secret-change-me")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "app.db")

LOGIN_HTML = """
<!doctype html>
<html>
  <head>
    <title>Workshop Login</title>
    <meta name="viewport" content="width=device-width, initial-scale=1" />
  </head>
  <body style="font-family:Segoe UI,Arial,sans-serif;max-width:460px;margin:42px auto;padding:0 16px;">
    <h1>Workshop Login</h1>
    <p>Login to continue.</p>
    {% if error %}
      <p style="color:#b00020;"><strong>{{ error }}</strong></p>
    {% endif %}
    <form method="post" action="{{ url_for('login') }}">
      <label>Email</label><br />
      <input name="email" type="email" required style="width:100%;padding:8px;margin:6px 0 12px;" />
      <label>Password</label><br />
      <input name="password" type="password" required style="width:100%;padding:8px;margin:6px 0 12px;" />
      <button type="submit" style="padding:10px 14px;">Login</button>
    </form>
    <p style="margin-top:16px;">No account? <a href="{{ url_for('register') }}">Register</a></p>
  </body>
</html>
"""

REGISTER_HTML = """
<!doctype html>
<html>
  <head>
    <title>Workshop Register</title>
    <meta name="viewport" content="width=device-width, initial-scale=1" />
  </head>
  <body style="font-family:Segoe UI,Arial,sans-serif;max-width:460px;margin:42px auto;padding:0 16px;">
    <h1>Create Account</h1>
    {% if error %}
      <p style="color:#b00020;"><strong>{{ error }}</strong></p>
    {% endif %}
    <form method="post" action="{{ url_for('register') }}">
      <label>Name</label><br />
      <input name="name" required style="width:100%;padding:8px;margin:6px 0 12px;" />
      <label>Email</label><br />
      <input name="email" type="email" required style="width:100%;padding:8px;margin:6px 0 12px;" />
      <label>Password (min 6 chars)</label><br />
      <input name="password" type="password" minlength="6" required style="width:100%;padding:8px;margin:6px 0 12px;" />
      <button type="submit" style="padding:10px 14px;">Create Account</button>
    </form>
    <p style="margin-top:16px;"><a href="{{ url_for('login') }}">Back to login</a></p>
  </body>
</html>
"""

DASHBOARD_HTML = """
<!doctype html>
<html>
  <head>
    <title>Workshop Dashboard</title>
    <meta name="viewport" content="width=device-width, initial-scale=1" />
  </head>
  <body style="font-family:Segoe UI,Arial,sans-serif;max-width:760px;margin:42px auto;padding:0 16px;">
    <h1>Welcome, {{ user_name }}</h1>
    <p>You are logged in to the Azure workshop demo app.</p>
    <ul>
      <li><a href="{{ url_for('health') }}">/health</a> - Health check</li>
      <li><a href="{{ url_for('me') }}">/api/me</a> - Current user info</li>
    </ul>
    <p><a href="{{ url_for('logout') }}">Logout</a></p>
  </body>
</html>
"""


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_db_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()

    # Seed one demo account for quick walkthroughs.
    create_user_if_missing("Demo User", "demo@workshop.com", "Pass@123")


def create_user_if_missing(name: str, email: str, password: str) -> None:
    password_hash = generate_password_hash(password)
    with get_db_connection() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            return
        conn.execute(
            "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (name, email, password_hash, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()


@app.get("/")
def root():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template_string(LOGIN_HTML, error=None)

    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    if not email or not password:
        return render_template_string(LOGIN_HTML, error="Email and password are required."), 400

    with get_db_connection() as conn:
        user = conn.execute(
            "SELECT id, name, email, password_hash FROM users WHERE email = ?",
            (email,),
        ).fetchone()

    if not user or not check_password_hash(user["password_hash"], password):
        return render_template_string(LOGIN_HTML, error="Invalid credentials."), 401

    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    session["user_email"] = user["email"]
    return redirect(url_for("dashboard"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template_string(REGISTER_HTML, error=None)

    name = (request.form.get("name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""

    if not name or not email or len(password) < 6:
        return (
            render_template_string(
                REGISTER_HTML,
                error="Name, valid email, and password (min 6 chars) are required.",
            ),
            400,
        )

    try:
        create_user_if_missing(name, email, password)
    except sqlite3.IntegrityError:
        return render_template_string(REGISTER_HTML, error="Email already exists."), 409

    return redirect(url_for("login"))


@app.get("/dashboard")
def dashboard():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    return render_template_string(DASHBOARD_HTML, user_name=session.get("user_name", "User"))


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.get("/api/me")
def me():
    if not session.get("user_id"):
        return jsonify({"error": "Unauthorized"}), 401

    return jsonify(
        {
            "id": session.get("user_id"),
            "name": session.get("user_name"),
            "email": session.get("user_email"),
        }
    )


@app.get("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "timestampUtc": datetime.now(timezone.utc).isoformat(),
            "service": "azure-workshop-login-app",
        }
    )


@app.errorhandler(Exception)
def handle_exception(error):
    app.logger.exception("Unhandled exception: %s", error)
    return jsonify({"error": "Internal server error"}), 500


init_db()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
