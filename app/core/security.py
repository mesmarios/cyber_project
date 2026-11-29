from functools import wraps

from flask import abort, redirect, session

from app.core.database import get_db


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        return view(*args, **kwargs)

    return wrapped_view


def current_user():
    """Return the authenticated user row as a dict, or None.

    The password hash is never selected here.
    """
    user_id = session.get("user_id")
    if user_id is None:
        return None
    from pymysql.cursors import DictCursor

    with get_db().cursor(DictCursor) as cursor:
        cursor.execute(
            "SELECT id, student_id, username, email, role, is_active, created_at "
            "FROM users WHERE id = %s",
            (user_id,),
        )
        return cursor.fetchone()


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        user = current_user()
        if user is None or not user["is_active"] or user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped_view
