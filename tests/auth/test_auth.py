"""Integration tests for authentication against the local MariaDB demo seed."""

import unittest

from app import create_app
from app.core.database import get_db

APPROVED_STUDENT_ID = "20260018"            # Eleni Demo, not yet registered.
APPROVED_EMAIL = "eleni@students.example.edu"
EXISTING_STUDENT_ID = "20260015"            # giorgos, already registered.
DEMO_PASSWORD = "Student123!"


class AuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True

    def client(self):
        return self.app.test_client()

    def delete_user(self, username):
        with self.app.app_context():
            connection = get_db()
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM users WHERE username = %s", (username,)
                )
            connection.commit()

    def test_registration_with_approved_student_id(self):
        self.addCleanup(self.delete_user, "eleni_new")
        response = self.client().post(
            "/register",
            data={
                "student_id": APPROVED_STUDENT_ID,
                "username": "eleni_new",
                "email": APPROVED_EMAIL,
                "password": DEMO_PASSWORD,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/login")

        # The stored hash is a salted Argon2id digest (PHC string), never the
        # plaintext or a fast unsalted hash. It must verify the real password
        # and reject a wrong one.
        with self.app.app_context():
            with get_db().cursor() as cursor:
                cursor.execute(
                    "SELECT password_hash, role FROM users WHERE username = %s",
                    ("eleni_new",),
                )
                row = cursor.fetchone()
        self.assertIsNotNone(row)
        stored_hash = row[0]
        self.assertTrue(stored_hash.startswith("$argon2id$"))
        self.assertNotIn(DEMO_PASSWORD, stored_hash)

        from app.modules.auth.routes import verify_password

        self.assertTrue(verify_password(stored_hash, DEMO_PASSWORD))
        self.assertFalse(verify_password(stored_hash, "wrong-password"))
        self.assertEqual(row[1], "user")

    def test_duplicate_student_id_is_rejected(self):
        response = self.client().post(
            "/register",
            data={
                "student_id": EXISTING_STUDENT_ID,
                "username": "giorgos_again",
                "email": "giorgos@students.example.edu",
                "password": DEMO_PASSWORD,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("already been registered", response.get_data(as_text=True))

    def test_registration_rejects_email_mismatch(self):
        response = self.client().post(
            "/register",
            data={
                "student_id": APPROVED_STUDENT_ID,
                "username": "eleni_bad",
                "email": "wrong@students.example.edu",
                "password": DEMO_PASSWORD,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("does not match", response.get_data(as_text=True))

    def test_login_sets_session_and_logout_clears_it(self):
        client = self.client()
        response = client.post(
            "/login", data={"username": "giorgos", "password": DEMO_PASSWORD}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/me")
        with client.session_transaction() as session:
            self.assertEqual(session["user_id"], 15)

        # Session persists across requests on the same client.
        me = client.get("/me")
        self.assertEqual(me.status_code, 200)
        self.assertIn("giorgos", me.get_data(as_text=True))

        logout = client.post("/logout")
        self.assertEqual(logout.status_code, 302)
        self.assertEqual(logout.location, "/login")
        with client.session_transaction() as session:
            self.assertNotIn("user_id", session)

    def test_login_with_wrong_password_is_rejected(self):
        response = self.client().post(
            "/login", data={"username": "giorgos", "password": "wrong-password"}
        )
        self.assertEqual(response.status_code, 401)
        self.assertIn("Invalid username or password", response.get_data(as_text=True))

    def test_me_requires_login(self):
        response = self.client().get("/me")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/login")


if __name__ == "__main__":
    unittest.main()
