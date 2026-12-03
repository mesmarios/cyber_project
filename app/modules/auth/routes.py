from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, VerifyMismatchError
from flask import (
    Blueprint,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from pymysql import MySQLError
from pymysql.cursors import DictCursor

from app.core.database import get_db
from app.core.security import login_required

bp = Blueprint("auth", __name__, template_folder="templates")

# SECURE (#1 Insecure Password Storage): one shared Argon2id hasher with the
# library defaults (Argon2id, memory=64 MiB, time=3, parallelism=4). Argon2id
# is a slow, memory-hard algorithm and every hash embeds its own random salt,
# so identical passwords produce different digests and offline cracking is far
# more expensive than the old unsalted SHA-1.
_hasher = PasswordHasher()

# A throwaway digest used to keep the "unknown username" path spending roughly
# the same time as a real verification, so response timing does not reveal
# whether a username exists.
_DUMMY_HASH = _hasher.hash("dummy-password-for-constant-time")


def hash_password(password):
    """Return a salted Argon2id digest suitable for storage."""
    return _hasher.hash(password)


def verify_password(stored_hash, password):
    """Return True only if ``password`` matches the stored Argon2id digest.

    The algorithm parameters are read from the stored hash itself, so changing
    the hasher's settings later never breaks verification of existing accounts.
    """
    try:
        return _hasher.verify(stored_hash, password)
    except (VerifyMismatchError, Argon2Error):
        return False


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------
@bp.get("/register")
def register_form():
    if session.get("user_id") is not None:
        return redirect(url_for("auctions.list_auctions"))
    return render_template("auth/register.html", form={})


@bp.post("/register")
def register():
    student_id = request.form.get("student_id", "").strip()
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    form = {"student_id": student_id, "username": username, "email": email}

    def fail(message):
        return render_template("auth/register.html", form=form, error=message), 400

    if not student_id or not username or not email or not password:
        return fail("All fields are required.")
    if len(username) > 50 or len(email) > 160 or len(student_id) > 12:
        return fail("One or more fields are too long.")
    if len(password) < 8:
        return fail("Password must be at least 8 characters.")

    connection = get_db()
    with connection.cursor(DictCursor) as cursor:
        # The student must appear in the approved (fictional) directory.
        cursor.execute(
            "SELECT student_id, university_email, is_active "
            "FROM students WHERE student_id = %s",
            (student_id,),
        )
        student = cursor.fetchone()
        if student is None:
            return fail("This Student ID is not in the approved directory.")
        if not student["is_active"]:
            return fail("This Student ID is not active.")
        if student["university_email"].lower() != email.lower():
            return fail("The email does not match the university directory.")

        # Each approved student may register at most once.
        cursor.execute(
            "SELECT id FROM users WHERE student_id = %s", (student_id,)
        )
        if cursor.fetchone() is not None:
            return fail("This Student ID has already been registered.")

        cursor.execute(
            "SELECT id FROM users WHERE username = %s", (username,)
        )
        if cursor.fetchone() is not None:
            return fail("This username is already taken.")

        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone() is not None:
            return fail("This email is already registered.")

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users
                    (student_id, username, email, password_hash, role, is_active)
                VALUES (%s, %s, %s, %s, 'user', TRUE)
                """,
                (student_id, username, email, hash_password(password)),
            )
        connection.commit()
    except MySQLError:
        connection.rollback()
        return fail("Registration could not be completed. Please try again.")

    return redirect(url_for("auth.login_form"))


# ---------------------------------------------------------------------------
# Login / Logout
# ---------------------------------------------------------------------------
@bp.get("/login")
def login_form():
    if session.get("user_id") is not None:
        return redirect(url_for("auctions.list_auctions"))
    return render_template("auth/login.html")


@bp.post("/login")
def login():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    error = "Invalid username or password."
    with get_db().cursor(DictCursor) as cursor:
        cursor.execute(
            "SELECT id, password_hash, is_active FROM users WHERE username = %s",
            (username,),
        )
        user = cursor.fetchone()

    if user is None or not user["is_active"]:
        # Verify against a dummy hash so this branch costs about as much as a
        # real check and does not become a username-enumeration timing oracle.
        verify_password(_DUMMY_HASH, password)
        return render_template("auth/login.html", error=error), 401
    # Verify against the stored salted Argon2id digest.
    if not verify_password(user["password_hash"], password):
        return render_template("auth/login.html", error=error), 401

    session.clear()
    session["user_id"] = int(user["id"])
    return redirect(url_for("auth.me"))


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login_form"))


# ---------------------------------------------------------------------------
# Account details
# ---------------------------------------------------------------------------
@bp.get("/me")
@login_required
def me():
    with get_db().cursor(DictCursor) as cursor:
        # The password hash is deliberately never selected for display.
        cursor.execute(
            "SELECT id, student_id, username, email, role, is_active, created_at "
            "FROM users WHERE id = %s",
            (session["user_id"],),
        )
        user = cursor.fetchone()
    if user is None:
        session.clear()
        return redirect(url_for("auth.login_form"))
    return render_template("auth/me.html", user=user)
