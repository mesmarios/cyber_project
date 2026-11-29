"""Branch_D tests: address settings, admin role checks and the CSRF behaviour.

Run inside the web container (needs the seeded MariaDB):
    python -m unittest discover -s tests/profiles -v
"""

import unittest

from app import create_app
from app.core.database import get_db

ADMIN_ID = 1
GIORGOS_ID = 15
MARIA_ID = 16
ATTACKER_ORIGIN = "http://localhost:8081"


class ProfilesTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True

    def setUp(self):
        # Remember the seeded addresses and restore them after every test.
        self.original = {uid: self.address(uid) for uid in (ADMIN_ID, GIORGOS_ID, MARIA_ID)}
        self.addCleanup(self.restore_addresses)

    def query(self, sql, params=()):
        with self.app.app_context():
            connection = get_db()
            with connection.cursor() as cursor:
                cursor.execute(sql, params)
                rows = cursor.fetchall()
            connection.commit()
            return rows

    def address(self, user_id):
        rows = self.query(
            "SELECT line1, city, postal_code FROM addresses WHERE user_id = %s", (user_id,)
        )
        return rows[0] if rows else None

    def restore_addresses(self):
        for user_id, row in self.original.items():
            if row is None:
                self.query("DELETE FROM addresses WHERE user_id = %s", (user_id,))
            else:
                self.query(
                    """
                    INSERT INTO addresses (user_id, line1, city, postal_code)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE line1 = VALUES(line1), city = VALUES(city),
                                            postal_code = VALUES(postal_code)
                    """,
                    (user_id, *row),
                )

    def client_for(self, user_id):
        client = self.app.test_client()
        # Auth (Branch_A) stores users.id in this same session key after login.
        with client.session_transaction() as session:
            session["user_id"] = user_id
        return client


class SettingsTests(ProfilesTestCase):
    def test_settings_requires_login(self):
        response = self.app.test_client().get("/settings")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/login"))

    def test_address_update_requires_login(self):
        response = self.app.test_client().post(
            "/settings/address",
            data={"line1": "x", "city": "y", "postal_code": "1"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.address(MARIA_ID), self.original[MARIA_ID])

    def test_settings_shows_only_own_address(self):
        page = self.client_for(GIORGOS_ID).get("/settings").get_data(as_text=True)
        self.assertIn("25 Example Street, Paphos 8010", page)
        self.assertNotIn("20 Example Street", page)

    def test_update_changes_session_users_address(self):
        client = self.client_for(MARIA_ID)
        response = client.post(
            "/settings/address",
            data={"line1": "30 New Road", "city": "Larnaca", "postal_code": "6010"},
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.address(MARIA_ID), ("30 New Road", "Larnaca", "6010"))
        page = client.get(response.location).get_data(as_text=True)
        self.assertIn("Your address was saved.", page)
        self.assertIn("30 New Road, Larnaca 6010", page)

    def test_form_user_id_is_ignored(self):
        self.client_for(GIORGOS_ID).post(
            "/settings/address",
            data={"user_id": MARIA_ID, "line1": "1 Fake St", "city": "Paphos", "postal_code": "8000"},
        )
        self.assertEqual(self.address(MARIA_ID), self.original[MARIA_ID])
        self.assertEqual(self.address(GIORGOS_ID), ("1 Fake St", "Paphos", "8000"))

    def test_upsert_creates_address_when_missing(self):
        self.query("DELETE FROM addresses WHERE user_id = %s", (ADMIN_ID,))
        self.client_for(ADMIN_ID).post(
            "/settings/address",
            data={"line1": "1 Admin Way", "city": "Nicosia", "postal_code": "1000"},
        )
        self.client_for(ADMIN_ID).post(
            "/settings/address",
            data={"line1": "2 Admin Way", "city": "Nicosia", "postal_code": "1000"},
        )
        rows = self.query("SELECT line1 FROM addresses WHERE user_id = %s", (ADMIN_ID,))
        self.assertEqual(rows, (("2 Admin Way",),))

    def test_invalid_input_returns_400_and_keeps_address(self):
        for data in (
            {"line1": "", "city": "Limassol", "postal_code": "3010"},
            {"line1": "x" * 181, "city": "Limassol", "postal_code": "3010"},
            {"line1": "20 Example Street", "city": "   ", "postal_code": "3010"},
            {"line1": "20 Example Street", "city": "Limassol"},
        ):
            with self.subTest(data=data):
                response = self.client_for(MARIA_ID).post("/settings/address", data=data)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(self.address(MARIA_ID), self.original[MARIA_ID])

    def test_address_output_is_escaped(self):
        client = self.client_for(MARIA_ID)
        client.post(
            "/settings/address",
            data={"line1": "<b>bold</b>", "city": "Limassol", "postal_code": "3010"},
        )
        page = client.get("/settings").get_data(as_text=True)
        self.assertIn("&lt;b&gt;bold&lt;/b&gt;", page)
        self.assertNotIn("<b>bold</b>", page)


class AdminTests(ProfilesTestCase):
    def test_admin_pages_redirect_anonymous_users(self):
        for url in ("/admin", "/admin/addresses"):
            with self.subTest(url=url):
                response = self.app.test_client().get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.location.endswith("/login"))

    def test_regular_user_gets_403(self):
        for user_id in (GIORGOS_ID, MARIA_ID):
            for url in ("/admin", "/admin/addresses"):
                with self.subTest(user_id=user_id, url=url):
                    response = self.client_for(user_id).get(url)
                    self.assertEqual(response.status_code, 403)
                    self.assertNotIn("Example Street", response.get_data(as_text=True))

    def test_unknown_session_user_gets_403(self):
        self.assertEqual(self.client_for(999999).get("/admin").status_code, 403)

    def test_admin_sees_dashboard(self):
        response = self.client_for(ADMIN_ID).get("/admin")
        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Admin dashboard", page)
        for username in ("admin", "giorgos", "maria", "andreas"):
            self.assertIn(username, page)
        self.assertNotIn("password", page.lower())

    def test_admin_sees_all_addresses(self):
        response = self.client_for(ADMIN_ID).get("/admin/addresses")
        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("25 Example Street", page)
        self.assertIn("20 Example Street", page)


class CsrfVulnerableTests(ProfilesTestCase):
    """Documents vulnerability #4 in the VULNERABLE version.

    A cross-site form POST (no token, foreign Origin) still changes the
    address. In the secure version this test is replaced by one expecting 403.
    """

    def test_cross_site_post_without_token_changes_address(self):
        response = self.client_for(MARIA_ID).post(
            "/settings/address",
            data={"line1": "CSRF was here", "city": "Limassol", "postal_code": "3010"},
            headers={"Origin": ATTACKER_ORIGIN, "Referer": ATTACKER_ORIGIN + "/csrf_poc.html"},
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.address(MARIA_ID)[0], "CSRF was here")

    def test_settings_form_has_no_csrf_token(self):
        page = self.client_for(MARIA_ID).get("/settings").get_data(as_text=True)
        self.assertNotIn("csrf_token", page)


if __name__ == "__main__":
    unittest.main()
