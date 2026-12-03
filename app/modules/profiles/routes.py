from secrets import compare_digest, token_urlsafe

from flask import (
    Blueprint,
    abort,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from pymysql import MySQLError
from pymysql.cursors import DictCursor

from app.core.database import get_db
from app.core.security import admin_required, login_required

bp = Blueprint("profiles", __name__, template_folder="templates")


def get_address_csrf_token():
    """Return this session's address-form CSRF token, creating one on demand."""
    token = session.get("address_csrf_token")
    if token is None:
        token = token_urlsafe()
        session["address_csrf_token"] = token
    return token


def check_address_csrf():
    # SECURE (#5 CSRF): the update only proceeds when the request carries the
    # unguessable, per-session token that was embedded in the server-rendered
    # settings form. A cross-site page holds the victim's session cookie but
    # cannot read this token, so a forged POST is rejected.
    expected = session.get("address_csrf_token")
    submitted = request.form.get("csrf_token", "")
    if not expected or not compare_digest(expected.encode(), submitted.encode()):
        abort(400, description="Open the settings page and submit the form again.")


# ---------------------------------------------------------------------------
# Settings: view and update the current user's single delivery address
# ---------------------------------------------------------------------------
@bp.get("/settings")
@login_required
def settings():
    with get_db().cursor(DictCursor) as cursor:
        cursor.execute(
            "SELECT line1, city, postal_code, updated_at "
            "FROM addresses WHERE user_id = %s",
            (session["user_id"],),
        )
        address = cursor.fetchone()
    return render_template(
        "profiles/settings.html",
        address=address,
        csrf_token=get_address_csrf_token(),
    )


@bp.post("/settings/address")
@login_required
def update_address():
    check_address_csrf()

    line1 = request.form.get("line1", "").strip()
    city = request.form.get("city", "").strip()
    postal_code = request.form.get("postal_code", "").strip()

    error = None
    if not line1 or len(line1) > 180:
        error = "Address line must contain 1 to 180 characters."
    elif not city or len(city) > 80:
        error = "City must contain 1 to 80 characters."
    elif not postal_code or len(postal_code) > 20:
        error = "Postal code must contain 1 to 20 characters."

    if error is not None:
        address = {"line1": line1, "city": city, "postal_code": postal_code}
        return render_template(
            "profiles/settings.html",
            address=address,
            error=error,
            csrf_token=get_address_csrf_token(),
        ), 400

    # The address always belongs to the authenticated session user, never to a
    # value taken from the form. One current address per user (user_id is PK).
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
                (session["user_id"], line1, city, postal_code),
            )
        connection.commit()
    except MySQLError:
        connection.rollback()
        raise

    return redirect(url_for("profiles.settings"))


# ---------------------------------------------------------------------------
# Admin dashboard
# ---------------------------------------------------------------------------
@bp.get("/admin")
@admin_required
def admin_dashboard():
    with get_db().cursor(DictCursor) as cursor:
        cursor.execute("SELECT COUNT(*) AS n FROM users")
        users = cursor.fetchone()["n"]
        cursor.execute("SELECT COUNT(*) AS n FROM auctions")
        auctions = cursor.fetchone()["n"]
        cursor.execute("SELECT COUNT(*) AS n FROM bids")
        bids = cursor.fetchone()["n"]
    return render_template(
        "profiles/admin.html", users=users, auctions=auctions, bids=bids
    )


@bp.get("/admin/addresses")
@admin_required
def admin_addresses():
    with get_db().cursor(DictCursor) as cursor:
        cursor.execute(
            """
            SELECT users.id AS user_id, users.username,
                   addresses.line1, addresses.city, addresses.postal_code,
                   addresses.updated_at
            FROM addresses JOIN users ON users.id = addresses.user_id
            ORDER BY users.id
            """
        )
        addresses = cursor.fetchall()
    return render_template("profiles/admin_addresses.html", addresses=addresses)
