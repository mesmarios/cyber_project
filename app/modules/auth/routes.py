from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error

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


_password_hasher = PasswordHasher()


def hash_password(password):
    """Hash a password for storage using Argon2id with a unique random salt.

    Argon2id is slow and memory-hard, and each hash embeds its own random salt,
    so identical passwords produce different digests and offline cracking is
    far more expensive than with a fast, unsalted hash.
    """
    return _password_hasher.hash(password)


def verify_password(stored_hash, password):
    """Return True when the password matches the stored Argon2id hash."""
    try:
        return _password_hasher.verify(stored_hash, password)
    except Argon2Error:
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
        return render_template("auth/login.html", error=error), 401
    # Verify the password against the stored Argon2id hash.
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
