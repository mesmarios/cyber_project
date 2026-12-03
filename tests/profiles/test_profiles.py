"""Integration tests for settings/address and the admin dashboard."""

import unittest

from app import create_app
from app.core.database import get_db

GIORGOS_ID = 15
ADMIN_ID = 1
SEED_ADDRESS = ("25 Example Street", "Paphos", "8010")
TEST_CSRF_TOKEN = "address-test-token"


class ProfilesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True

    def signed_in_client(self, user_id, csrf_token=TEST_CSRF_TOKEN):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["user_id"] = user_id
            if csrf_token is not None:
                session["address_csrf_token"] = csrf_token
        return client

    def restore_seed_address(self):
        with self.app.app_context():
            connection = get_db()
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO addresses (user_id, line1, city, postal_code)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        line1 = VALUES(line1), city = VALUES(city),
                        postal_code = VALUES(postal_code)
                    """,
                    (GIORGOS_ID, *SEED_ADDRESS),
                )
            connection.commit()

    def test_user_can_view_own_settings(self):
        response = self.signed_in_client(GIORGOS_ID).get("/settings")
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn("25 Example Street", page)
        self.assertIn("Paphos", page)
        # The form carries a per-session anti-CSRF token.
        self.assertIn('name="csrf_token"', page)

    def test_settings_requires_login(self):
        response = self.app.test_client().get("/settings")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/login")

    def test_address_update_uses_session_identity(self):
        self.addCleanup(self.restore_seed_address)
        client = self.signed_in_client(GIORGOS_ID)
        # A valid per-session CSRF token is required and supplied here.
        response = client.post(
            "/settings/address",
            data={
                "csrf_token": TEST_CSRF_TOKEN,
                "line1": "7 Updated Lane",
                "city": "Larnaca",
                "postal_code": "6000",
                "user_id": ADMIN_ID,  # Spoofed id must be ignored by the server.
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/settings")

        with self.app.app_context():
            with get_db().cursor() as cursor:
                cursor.execute(
                    "SELECT line1, city, postal_code FROM addresses WHERE user_id = %s",
                    (GIORGOS_ID,),
                )
                self.assertEqual(
                    cursor.fetchone(), ("7 Updated Lane", "Larnaca", "6000")
                )
                # The spoofed admin id was ignored: admin keeps no address.
                cursor.execute(
                    "SELECT line1 FROM addresses WHERE user_id = %s", (ADMIN_ID,)
                )
                self.assertIsNone(cursor.fetchone())

    def test_address_update_rejects_invalid_input(self):
        response = self.signed_in_client(GIORGOS_ID).post(
            "/settings/address",
            data={
                "csrf_token": TEST_CSRF_TOKEN,
                "line1": "",
                "city": "Paphos",
                "postal_code": "8010",
            },
        )
        self.assertEqual(response.status_code, 400)

    def test_address_update_without_csrf_token_is_rejected(self):
        # A forged cross-site POST carries the session cookie but not the token.
        self.addCleanup(self.restore_seed_address)
        response = self.signed_in_client(GIORGOS_ID, csrf_token=None).post(
            "/settings/address",
            data={"line1": "Forged", "city": "Attacker", "postal_code": "9999"},
        )
        self.assertEqual(response.status_code, 400)
        with self.app.app_context():
            with get_db().cursor() as cursor:
                cursor.execute(
                    "SELECT line1 FROM addresses WHERE user_id = %s", (GIORGOS_ID,)
                )
                self.assertEqual(cursor.fetchone()[0], "25 Example Street")

    def test_admin_can_access_admin_routes(self):
        admin = self.signed_in_client(ADMIN_ID)
        dashboard = admin.get("/admin")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn("users", dashboard.get_data(as_text=True))
        self.assertEqual(admin.get("/admin/addresses").status_code, 200)

    def test_ordinary_user_gets_403_on_admin_routes(self):
        user = self.signed_in_client(GIORGOS_ID)
        self.assertEqual(user.get("/admin").status_code, 403)
        self.assertEqual(user.get("/admin/addresses").status_code, 403)

    def test_admin_routes_require_login(self):
        response = self.app.test_client().get("/admin")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/login")


if __name__ == "__main__":
    unittest.main()
