"""Branch_D - Profiles: delivery address settings and the admin dashboard.

Routes (contracts/api.md):
    GET  /settings          current user's address form
    POST /settings/address  update line1, city, postal_code   (CSRF target)
    GET  /admin             admin-only summary
    GET  /admin/addresses   admin-only list of addresses

Only this module writes the `addresses` table. Every other table is read only.
"""

import hmac
import secrets
from functools import wraps

from flask import Blueprint, abort, redirect, render_template, request, session, url_for
from pymysql import MySQLError
from pymysql.cursors import DictCursor

from app.core.database import get_db
from app.core.security import login_required

bp = Blueprint("profiles", __name__, template_folder="templates")

FIELD_LIMITS = {"line1": 180, "city": 80, "postal_code": 20}
CSRF_SESSION_KEY = "profiles_csrf_token"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def current_user():
    """The logged-in user, looked up from session["user_id"] (never from a form)."""
    with get_db().cursor(DictCursor) as cursor:
        cursor.execute(
            "SELECT id, username, role, is_active FROM users WHERE id = %s",
            (session["user_id"],),
        )
        return cursor.fetchone()


def admin_required(view):
    """Server-side role check: login -> 302 /login, non-admin -> 403."""

    @wraps(view)
    @login_required
    def wrapped_view(*args, **kwargs):
        user = current_user()
        if user is None or not user["is_active"] or user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped_view


def csrf_token():
    """Per-session anti-CSRF token (synchronizer token pattern).

    It is created once, kept in the signed Flask session and rendered as a
    hidden field. Another origin cannot read it, so it cannot forge the form.
    """
    token = session.get(CSRF_SESSION_KEY)
    if token is None:
        token = secrets.token_urlsafe(32)
        session[CSRF_SESSION_KEY] = token
    return token


def csrf_token_is_valid():
    expected = session.get(CSRF_SESSION_KEY)
    submitted = request.form.get("csrf_token", "")
    return bool(expected) and hmac.compare_digest(expected, submitted)


def render_settings(current, form, status=200, **context):
    page = render_template(
        "profiles/settings.html",
        current=current,
        form=form,
        csrf_token=csrf_token(),
        **context,
    )
    return page, status


def load_address(user_id):
    with get_db().cursor(DictCursor) as cursor:
        cursor.execute(
            "SELECT line1, city, postal_code, updated_at FROM addresses WHERE user_id = %s",
            (user_id,),
        )
        return cursor.fetchone()


def validate_address(form):
    values = {field: form.get(field, "").strip() for field in FIELD_LIMITS}
    for field, limit in FIELD_LIMITS.items():
        if not values[field] or len(values[field]) > limit:
            return values, f"{field} must contain 1 to {limit} characters."
    return values, None


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
@bp.get("/settings")
@login_required
def settings():
    address = load_address(session["user_id"])
    saved = request.args.get("saved") == "1"
    return render_settings(address, address, saved=saved)


@bp.post("/settings/address")
@login_required
def update_address():
    # SECURE (#4 CSRF fix): reject the request before any change unless it
    # carries the token bound to this session. A forged form from another
    # origin (e.g. http://localhost:8081) has the cookie but not the token.
    if not csrf_token_is_valid():
        abort(403)

    values, error = validate_address(request.form)
    if error:
        current = load_address(session["user_id"])
        return render_settings(current, values, status=400, error=error)

    # The address always belongs to the session user. Any user_id field sent
    # in the form is ignored.
    connection = get_db()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO addresses (user_id, line1, city, postal_code)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    line1 = VALUES(line1),
                    city = VALUES(city),
                    postal_code = VALUES(postal_code)
                """,
                (session["user_id"], values["line1"], values["city"], values["postal_code"]),
            )
        connection.commit()
    except MySQLError:
        connection.rollback()
        raise

    return redirect(url_for("profiles.settings", saved=1), code=303)


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------
@bp.get("/admin")
@admin_required
def admin_dashboard():
    with get_db().cursor(DictCursor) as cursor:
        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM users)                         AS users,
                (SELECT COUNT(*) FROM users WHERE role = 'admin')    AS admins,
                (SELECT COUNT(*) FROM addresses)                     AS addresses,
                (SELECT COUNT(*) FROM auctions)                      AS auctions,
                (SELECT COUNT(*) FROM auctions WHERE status = 'open') AS open_auctions,
                (SELECT COUNT(*) FROM bids)                          AS bids
            """
        )
        counts = cursor.fetchone()
        cursor.execute(
            "SELECT id, username, email, role, is_active, created_at FROM users ORDER BY id"
        )
        users = cursor.fetchall()
    return render_template("profiles/admin.html", counts=counts, users=users)


@bp.get("/admin/addresses")
@admin_required
def admin_addresses():
    with get_db().cursor(DictCursor) as cursor:
        cursor.execute(
            """
            SELECT users.id AS user_id, users.username,
                   addresses.line1, addresses.city, addresses.postal_code,
                   addresses.updated_at
            FROM addresses
            JOIN users ON users.id = addresses.user_id
            ORDER BY users.id
            """
        )
        addresses = cursor.fetchall()
    return render_template("profiles/admin_addresses.html", addresses=addresses)
