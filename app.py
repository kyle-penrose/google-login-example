import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

from authlib.integrations.flask_client import OAuth
from dotenv import load_dotenv
from flask import Flask, redirect, render_template_string, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "app.sqlite3"
PAGE_CSS = """
:root {
  color-scheme: light;
  --page: #f6f8fb;
  --panel: #ffffff;
  --text: #1d2433;
  --muted: #667085;
  --line: #d8dee8;
  --line-strong: #c7ceda;
  --accent: #2563eb;
  --accent-dark: #1749b6;
  --shadow: 0 24px 70px rgba(31, 45, 61, 0.13);
}

* {
  box-sizing: border-box;
}

body {
  min-height: 100vh;
  margin: 0;
  color: var(--text);
  background:
    linear-gradient(180deg, #ffffff 0%, var(--page) 48%, #eef3f9 100%);
  font-family:
    Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
    "Segoe UI", sans-serif;
  line-height: 1.5;
}

a {
  color: inherit;
}

.shell {
  display: grid;
  min-height: 100vh;
  padding: 28px;
  place-items: center;
}

.auth-panel {
  width: min(100%, 440px);
  padding: 38px;
  border: 1px solid rgba(216, 222, 232, 0.92);
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.93);
  box-shadow: var(--shadow);
}

.brand-mark {
  display: grid;
  width: 48px;
  height: 48px;
  margin-bottom: 24px;
  border-radius: 14px;
  color: #ffffff;
  background: #1d2433;
  font-size: 20px;
  font-weight: 750;
  place-items: center;
}

.eyebrow {
  margin: 0 0 8px;
  color: var(--accent);
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0;
  text-transform: uppercase;
}

h1 {
  margin: 0;
  font-size: clamp(2rem, 5vw, 2.6rem);
  font-weight: 760;
  letter-spacing: 0;
  line-height: 1.05;
}

.lede {
  margin: 14px 0 28px;
  color: var(--muted);
  font-size: 1rem;
}

.google-button {
  display: inline-flex;
  width: 100%;
  min-height: 44px;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 0 18px;
  border: 1px solid #dadce0;
  border-radius: 6px;
  color: #3c4043;
  background: #ffffff;
  box-shadow: 0 1px 2px rgba(60, 64, 67, 0.16);
  font-family: Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 14px;
  font-weight: 500;
  text-decoration: none;
  transition:
    background-color 0.15s ease,
    border-color 0.15s ease,
    box-shadow 0.15s ease,
    transform 0.15s ease;
}

.google-button:hover {
  border-color: #d2e3fc;
  background: #f8fbff;
  box-shadow:
    0 1px 2px rgba(60, 64, 67, 0.24),
    0 0 0 3px rgba(66, 133, 244, 0.12);
}

.google-button:active {
  transform: translateY(1px);
}

.google-button:focus-visible,
.logout-button:focus-visible {
  outline: 3px solid rgba(37, 99, 235, 0.28);
  outline-offset: 3px;
}

.google-icon {
  width: 18px;
  height: 18px;
  flex: 0 0 auto;
}

.profile {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 26px;
}

.avatar,
.avatar-fallback {
  width: 72px;
  height: 72px;
  flex: 0 0 auto;
  border: 1px solid var(--line);
  border-radius: 50%;
}

.avatar {
  object-fit: cover;
}

.avatar-fallback {
  display: grid;
  color: #ffffff;
  background: var(--accent);
  font-size: 1.45rem;
  font-weight: 760;
  place-items: center;
}

.profile h1 {
  font-size: clamp(1.7rem, 4vw, 2.2rem);
}

.status {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  margin: 0 0 8px;
  color: #0f766e;
  font-size: 0.83rem;
  font-weight: 700;
}

.status::before {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #14b8a6;
  content: "";
}

.details {
  display: grid;
  gap: 14px;
  padding: 18px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: #f9fbfd;
}

.detail {
  min-width: 0;
}

.detail-label {
  display: block;
  margin-bottom: 3px;
  color: var(--muted);
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0;
  text-transform: uppercase;
}

.detail-value {
  margin: 0;
  overflow-wrap: anywhere;
  font-size: 0.96rem;
}

.actions {
  margin-top: 22px;
}

.logout-button {
  width: 100%;
  min-height: 44px;
  border: 0;
  border-radius: 8px;
  color: #ffffff;
  background: var(--text);
  font: inherit;
  font-weight: 700;
  cursor: pointer;
  transition:
    background-color 0.15s ease,
    transform 0.15s ease;
}

.logout-button:hover {
  background: var(--accent-dark);
}

.logout-button:active {
  transform: translateY(1px);
}

@media (max-width: 520px) {
  .shell {
    padding: 18px;
  }

  .auth-panel {
    padding: 28px;
    border-radius: 14px;
  }

  .profile {
    align-items: flex-start;
    flex-direction: column;
  }
}
"""

# Locally, use .env.local.
# On the Droplet, use .env.
if (BASE_DIR / ".env.local").exists():
    load_dotenv(BASE_DIR / ".env.local")
else:
    load_dotenv(BASE_DIR / ".env")


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = os.environ["SESSION_SECRET"]

    # Needed because Caddy handles public HTTPS and forwards to Flask over localhost.
    app.wsgi_app = ProxyFix(
        app.wsgi_app,
        x_for=1,
        x_proto=1,
        x_host=1,
    )

    app.config["PREFERRED_URL_SCHEME"] = "https"

    oauth = OAuth(app)

    oauth.register(
        name="google",
        client_id=os.environ["GOOGLE_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={
            "scope": "openid email profile",
        },
    )

    initialize_database()

    @app.get("/")
    def home():
        user_id = session.get("user_id")
        user = get_user(user_id) if user_id else None

        if not user:
            return render_template_string(
                """
                <!doctype html>
                <html>
                  <head>
                    <meta charset="utf-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <title>Google Login Demo</title>
                    <style>{{ css|safe }}</style>
                  </head>
                  <body>
                    <main class="shell">
                      <section class="auth-panel" aria-labelledby="page-title">
                        <div class="brand-mark" aria-hidden="true">G</div>
                        <p class="eyebrow">Secure access</p>
                        <h1 id="page-title">Google Login Demo</h1>
                        <p class="lede">Sign in to continue with your Google account.</p>
                        <a class="google-button" href="{{ url_for('login') }}">
                          <svg
                            class="google-icon"
                            viewBox="0 0 18 18"
                            aria-hidden="true"
                          >
                            <path fill="#4285f4" d="M17.64 9.2c0-.64-.06-1.25-.16-1.84H9v3.48h4.84a4.14 4.14 0 0 1-1.8 2.72v2.26h2.92c1.7-1.57 2.68-3.88 2.68-6.62z"/>
                            <path fill="#34a853" d="M9 18c2.43 0 4.47-.8 5.96-2.18l-2.92-2.26c-.8.54-1.84.86-3.04.86-2.34 0-4.33-1.58-5.04-3.7H.96v2.33A9 9 0 0 0 9 18z"/>
                            <path fill="#fbbc05" d="M3.96 10.72A5.4 5.4 0 0 1 3.68 9c0-.6.1-1.18.28-1.72V4.95H.96A9 9 0 0 0 0 9c0 1.45.35 2.82.96 4.05l3-2.33z"/>
                            <path fill="#ea4335" d="M9 3.58c1.32 0 2.5.45 3.44 1.35l2.58-2.58C13.46.9 11.43 0 9 0A9 9 0 0 0 .96 4.95l3 2.33C4.67 5.16 6.66 3.58 9 3.58z"/>
                          </svg>
                          <span>Sign in with Google</span>
                        </a>
                      </section>
                    </main>
                  </body>
                </html>
                """,
                css=PAGE_CSS,
            )

        return render_template_string(
            """
            <!doctype html>
            <html>
              <head>
                <meta charset="utf-8">
                <meta name="viewport" content="width=device-width, initial-scale=1">
                <title>Google Login Demo</title>
                <style>{{ css|safe }}</style>
              </head>
              <body>
                <main class="shell">
                  <section class="auth-panel" aria-labelledby="page-title">
                    <div class="profile">
                      {% if user.photo_url %}
                        <img
                          class="avatar"
                          src="{{ user.photo_url }}"
                          width="72"
                          height="72"
                          alt="Google profile photo"
                          referrerpolicy="no-referrer"
                        >
                      {% else %}
                        <div class="avatar-fallback" aria-hidden="true">
                          {{ (user.display_name or user.email or "U")[0]|upper }}
                        </div>
                      {% endif %}
                      <div>
                        <p class="status">Signed in</p>
                        <h1 id="page-title">Hello, {{ user.display_name or user.email }}</h1>
                      </div>
                    </div>

                    <div class="details" aria-label="Account details">
                      <div class="detail">
                        <span class="detail-label">Email</span>
                        <p class="detail-value">{{ user.email }}</p>
                      </div>
                      <div class="detail">
                        <span class="detail-label">Local user ID</span>
                        <p class="detail-value">{{ user.id }}</p>
                      </div>
                    </div>

                    <form
                      class="actions"
                      method="post"
                      action="{{ url_for('logout') }}"
                    >
                      <button class="logout-button" type="submit">Log out</button>
                    </form>
                  </section>
                </main>
              </body>
            </html>
            """,
            css=PAGE_CSS,
            user=user,
        )

    @app.get("/login")
    def login():
        redirect_uri = url_for("auth_callback", _external=True)
        return oauth.google.authorize_redirect(redirect_uri)

    @app.get("/auth/google/callback")
    def auth_callback():
        token = oauth.google.authorize_access_token()
        userinfo = token.get("userinfo")

        if userinfo is None:
            userinfo = oauth.google.userinfo()

        user = upsert_google_user(userinfo)

        session.clear()
        session["user_id"] = user["id"]

        return redirect(url_for("home"))

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("home"))

    return app


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    with get_connection() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                google_sub TEXT UNIQUE NOT NULL,
                email TEXT,
                display_name TEXT,
                photo_url TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )


def get_user(user_id: int | None):
    if not user_id:
        return None

    with get_connection() as db:
        return db.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()


def normalize_google_photo_url(photo_url: str | None) -> str | None:
    if not photo_url:
        return None

    # Google profile image URLs often end with a size parameter like =s96-c.
    # This keeps the base URL and asks for a 96px cropped image.
    if "=" in photo_url:
        return photo_url.split("=")[0] + "=s96-c"

    return photo_url


def upsert_google_user(userinfo: dict):
    google_sub = userinfo["sub"]
    email = userinfo.get("email")
    display_name = userinfo.get("name")
    photo_url = normalize_google_photo_url(userinfo.get("picture"))
    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as db:
        existing = db.execute(
            "SELECT * FROM users WHERE google_sub = ?",
            (google_sub,),
        ).fetchone()

        if existing:
            db.execute(
                """
                UPDATE users
                SET email = ?,
                    display_name = ?,
                    photo_url = ?,
                    updated_at = ?
                WHERE google_sub = ?
                """,
                (email, display_name, photo_url, now, google_sub),
            )
        else:
            db.execute(
                """
                INSERT INTO users (
                    google_sub,
                    email,
                    display_name,
                    photo_url,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (google_sub, email, display_name, photo_url, now, now),
            )

        return db.execute(
            "SELECT * FROM users WHERE google_sub = ?",
            (google_sub,),
        ).fetchone()


app = create_app()
