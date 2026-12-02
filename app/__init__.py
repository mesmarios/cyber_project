import os
import secrets

from flask import Flask, redirect
from pymysql import MySQLError

from .core.database import close_db, get_db
from .core.security import current_user
from .modules.auctions.routes import bp as auctions
from .modules.auth.routes import bp as auth
from .modules.bids.routes import bp as bids
from .modules.profiles.routes import bp as profiles


def create_app():
    app = Flask(__name__)
    # Use the operator-provided secret when one is set, otherwise generate a
    # fresh random key at startup. This lets `docker compose up` work on a clean
    # checkout with no manual steps, while still letting us pin our own secret
    # via FLASK_SECRET_KEY. No shared secret is ever hard-coded; an unset or
    # empty value just means per-container random sessions.
    secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
    app.config.from_mapping(
        SECRET_KEY=secret_key,
        SESSION_COOKIE_NAME=os.environ.get(
            "FLASK_SESSION_COOKIE_NAME", "student_auctions_session"
        ),
        DB_HOST=os.environ["DB_HOST"],
        DB_PORT=int(os.environ["DB_PORT"]),
        DB_NAME=os.environ["DB_NAME"],
        DB_USER=os.environ["DB_USER"],
        DB_PASSWORD=os.environ["DB_PASSWORD"],
    )

    app.teardown_appcontext(close_db)
    for blueprint in (auth, auctions, bids, profiles):
        app.register_blueprint(blueprint)

    @app.context_processor
    def inject_nav_user():
        # Used by the shared navigation bar in base.html.
        return {"nav_user": current_user()}

    @app.get("/")
    def home():
        return redirect("/auctions")

    @app.get("/health")
    def health():
        try:
            with get_db().cursor() as cursor:
                cursor.execute("SELECT 1")
        except MySQLError:
            return {"status": "unavailable"}, 503
        return {"status": "ok"}, 200

    return app
