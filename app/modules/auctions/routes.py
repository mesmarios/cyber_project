
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint,
    abort,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from pymysql import MySQLError, ProgrammingError
from pymysql.cursors import DictCursor

from app.core.database import get_db
from app.core.security import login_required


bp = Blueprint("auctions", __name__, template_folder="templates")


# Columns owned/read by Branch_B. Status and winner belong to Branch_C.
AUCTION_COLUMNS = (
    "id, seller_id, winner_user_id, title, description, "
    "starting_price, is_public, status, ends_at, created_at"
)


# ---------------------------------------------------------------------------
# Small shared helpers
# ---------------------------------------------------------------------------
def fetch_auction(auction_id):
    """Return one auction row as a dict, or None if it does not exist."""
    with get_db().cursor(DictCursor) as cursor:
        cursor.execute(
            "SELECT " + AUCTION_COLUMNS + " FROM auctions WHERE id = %s",
            (auction_id,),
        )
        return cursor.fetchone()


def is_admin(user_id):
    """Return True only if this user exists and has the admin role."""
    with get_db().cursor(DictCursor) as cursor:
        cursor.execute("SELECT role FROM users WHERE id = %s", (user_id,))
        row = cursor.fetchone()
    return row is not None and row["role"] == "admin"


def read_auction_form():
    """Validate the New/Edit form fields.

    Returns (values, None) when valid, or (None, error_message) when not.
    """
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    price_text = request.form.get("starting_price", "").strip()
    ends_text = request.form.get("ends_at", "").strip()
    is_public_value = request.form.get("is_public")

    if not title or len(title) > 120:
        return None, "Title must contain 1 to 120 characters."

    if not description or len(description) > 10000:
        return None, "Description must contain 1 to 10000 characters."

    # Use Decimal for money, never float.
    try:
        starting_price = Decimal(price_text)
    except (InvalidOperation, ValueError):
        return None, "Enter a valid starting price."

    if (
        not starting_price.is_finite()
        or starting_price < Decimal("0")
        or starting_price > Decimal("99999999.99")
        or starting_price.as_tuple().exponent < -2
    ):
        return None, (
            "Price must be between 0 and 99999999.99 EUR, "
            "with up to two decimal places."
        )

    # The datetime-local input sends a UTC date/time without a timezone.
    try:
        ends_at = datetime.strptime(ends_text, "%Y-%m-%dT%H:%M")
    except ValueError:
        return None, "Enter a valid end date and time."

    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    if ends_at <= now_utc:
        return None, "End date must be in the future (UTC)."

    # A missing checkbox means a private auction.
    if is_public_value not in (None, "1"):
        return None, "Invalid visibility selection."

    is_public = 1 if is_public_value == "1" else 0

    return {
        "title": title,
        "description": description,
        "starting_price": starting_price,
        "is_public": is_public,
        "ends_at": ends_at,
    }, None


# ---------------------------------------------------------------------------
# List and search
# ---------------------------------------------------------------------------
@bp.get("/auctions")
def list_auctions():
    q = request.args.get("q", "").strip()
    sql = (
        "SELECT id, title, starting_price, status, ends_at "
        "FROM auctions WHERE is_public = TRUE"
    )
    if q:
        # INTENTIONALLY VULNERABLE (#1 SQL Injection): the search term is
        # concatenated as text, so a crafted query can bypass is_public and
        # expose PRIVATE_DEMO_01. The secure version uses a parameter instead.
        sql += " AND title LIKE '%" + q + "%'"
    sql += " ORDER BY created_at DESC, id DESC"

    try:
        with get_db().cursor(DictCursor) as cursor:
            cursor.execute(sql)
            auctions = cursor.fetchall()
    except ProgrammingError as error:
        # Malformed demo input must not expose SQL or a database traceback.
        if error.args[0] != 1064:
            raise
        return render_template(
            "auctions/list.html",
            auctions=[],
            q=q,
            error="The search could not be processed. Please change your search.",
        ), 400

    return render_template("auctions/list.html", auctions=auctions, q=q)


# ---------------------------------------------------------------------------
# Details
# ---------------------------------------------------------------------------
@bp.get("/auctions/<int:auction_id>")
def auction_details(auction_id):
    auction = fetch_auction(auction_id)
    if auction is None:
        abort(404)

    viewer_id = session.get("user_id")
    owner_or_admin = viewer_id is not None and (
        viewer_id == auction["seller_id"] or is_admin(viewer_id)
    )

    # A private auction is only visible to its seller or an admin. Everyone
    # else gets 404 so its existence is not leaked. (The SQL Injection demo is
    # the only intended way the hidden listing shows up in search.)
    if not auction["is_public"] and not owner_or_admin:
        abort(404)

    return render_template(
        "auctions/detail.html",
        auction=auction,
        can_edit=owner_or_admin,
    )


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------
@bp.get("/auctions/new")
@login_required
def new_auction():
    return render_template("auctions/new.html", form={})


@bp.post("/auctions")
@login_required
def create_auction():
    connection = get_db()
    user_id = session["user_id"]

    # Confirm that the session belongs to an active user.
    with connection.cursor(DictCursor) as cursor:
        cursor.execute(
            "SELECT id FROM users WHERE id = %s AND is_active = TRUE",
            (user_id,),
        )
        user = cursor.fetchone()

    if user is None:
        abort(403)

    values, error = read_auction_form()
    if error is not None:
        return render_template(
            "auctions/new.html", error=error, form=request.form
        ), 400

    # Only Branch_B fields are written. status/winner stay at their defaults.
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO auctions
                    (seller_id, title, description,
                     starting_price, is_public, ends_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    user_id,
                    values["title"],
                    values["description"],
                    values["starting_price"],
                    values["is_public"],
                    values["ends_at"],
                ),
            )
            new_id = cursor.lastrowid
        connection.commit()
    except MySQLError:
        connection.rollback()
        raise

    return redirect(url_for("auctions.auction_details", auction_id=new_id))


# ---------------------------------------------------------------------------
# Edit (seller or admin only)
# ---------------------------------------------------------------------------
@bp.route("/auctions/<int:auction_id>/edit", methods=["GET", "POST"])
@login_required
def edit_auction(auction_id):
    connection = get_db()
    auction = fetch_auction(auction_id)
    if auction is None:
        abort(404)

    # Access control is checked on the server, never from a hidden field.
    user_id = session["user_id"]
    if user_id != auction["seller_id"] and not is_admin(user_id):
        abort(403)

    if request.method == "GET":
        prefill = {
            "title": auction["title"],
            "description": auction["description"],
            "starting_price": "%.2f" % auction["starting_price"],
            "ends_at": auction["ends_at"].strftime("%Y-%m-%dT%H:%M"),
            "is_public": "1" if auction["is_public"] else "",
        }
        return render_template(
            "auctions/edit.html", auction=auction, form=prefill
        )

    values, error = read_auction_form()
    if error is not None:
        return render_template(
            "auctions/edit.html",
            auction=auction,
            form=request.form,
            error=error,
        ), 400

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE auctions
                   SET title = %s, description = %s, starting_price = %s,
                       is_public = %s, ends_at = %s
                 WHERE id = %s
                """,
                (
                    values["title"],
                    values["description"],
                    values["starting_price"],
                    values["is_public"],
                    values["ends_at"],
                    auction_id,
                ),
            )
        connection.commit()
    except MySQLError:
        connection.rollback()
        raise

    return redirect(url_for("auctions.auction_details", auction_id=auction_id))
