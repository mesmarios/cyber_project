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
CSRF_SESSION_KEY = "profiles_csrf_token"
TEST_TOKEN = "profiles-test-token"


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

    def client_for(self, user_id, token=TEST_TOKEN):
        client = self.app.test_client()
        # Auth (Branch_A) stores users.id in this same session key after login.
        with client.session_transaction() as session:
            session["user_id"] = user_id
            if token is not None:
                session[CSRF_SESSION_KEY] = token
        return client

    def post_address(self, client, data, token=TEST_TOKEN, **kwargs):
        if token is not None:
            data = {**data, "csrf_token": token}
        return client.post("/settings/address", data=data, **kwargs)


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
        response = self.post_address(
            client, {"line1": "30 New Road", "city": "Larnaca", "postal_code": "6010"}
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.address(MARIA_ID), ("30 New Road", "Larnaca", "6010"))
        page = client.get(response.location).get_data(as_text=True)
        self.assertIn("Your address was saved.", page)
        self.assertIn("30 New Road, Larnaca 6010", page)

    def test_form_user_id_is_ignored(self):
        self.post_address(
            self.client_for(GIORGOS_ID),
            {"user_id": MARIA_ID, "line1": "1 Fake St", "city": "Paphos", "postal_code": "8000"},
        )
        self.assertEqual(self.address(MARIA_ID), self.original[MARIA_ID])
        self.assertEqual(self.address(GIORGOS_ID), ("1 Fake St", "Paphos", "8000"))

    def test_upsert_creates_address_when_missing(self):
        self.query("DELETE FROM addresses WHERE user_id = %s", (ADMIN_ID,))
        client = self.client_for(ADMIN_ID)
        self.post_address(client, {"line1": "1 Admin Way", "city": "Nicosia", "postal_code": "1000"})
        self.post_address(client, {"line1": "2 Admin Way", "city": "Nicosia", "postal_code": "1000"})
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
                response = self.post_address(self.client_for(MARIA_ID), data)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(self.address(MARIA_ID), self.original[MARIA_ID])

    def test_address_output_is_escaped(self):
        client = self.client_for(MARIA_ID)
        self.post_address(client, {"line1": "<b>bold</b>", "city": "Limassol", "postal_code": "3010"})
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


class CsrfProtectionTests(ProfilesTestCase):
    """Vulnerability #4 fixed: the same forged request as the PoC is rejected."""

    FORGED = {"line1": "CSRF PoC - 1 Attacker Road", "city": "Attackerville", "postal_code": "6666"}
    CROSS_SITE = {"Origin": ATTACKER_ORIGIN, "Referer": ATTACKER_ORIGIN + "/csrf_poc.html"}

    def assert_rejected(self, response):
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.address(MARIA_ID), self.original[MARIA_ID])

    def test_poc_request_without_token_is_rejected(self):
        client = self.client_for(MARIA_ID)
        self.assert_rejected(self.post_address(client, self.FORGED, token=None, headers=self.CROSS_SITE))

    def test_wrong_token_is_rejected(self):
        client = self.client_for(MARIA_ID)
        self.assert_rejected(self.post_address(client, self.FORGED, token="guessed-value"))

    def test_empty_token_is_rejected_even_without_session_token(self):
        client = self.client_for(MARIA_ID, token=None)
        self.assert_rejected(self.post_address(client, self.FORGED, token=""))

    def test_token_from_another_session_is_rejected(self):
        attacker = self.client_for(GIORGOS_ID, token=None)
        attacker.get("/settings")
        with attacker.session_transaction() as session:
            attacker_token = session[CSRF_SESSION_KEY]
        victim = self.client_for(MARIA_ID, token=None)
        victim.get("/settings")
        self.assert_rejected(self.post_address(victim, self.FORGED, token=attacker_token))

    def test_settings_form_carries_session_token(self):
        client = self.client_for(MARIA_ID, token=None)
        page = client.get("/settings").get_data(as_text=True)
        with client.session_transaction() as session:
            token = session[CSRF_SESSION_KEY]
        self.assertGreaterEqual(len(token), 32)
        self.assertIn(f'name="csrf_token" value="{token}"', page)

    def test_real_form_submission_still_works(self):
        client = self.client_for(MARIA_ID, token=None)
        client.get("/settings")
        with client.session_transaction() as session:
            token = session[CSRF_SESSION_KEY]
        response = self.post_address(
            client, {"line1": "30 New Road", "city": "Larnaca", "postal_code": "6010"}, token=token
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.address(MARIA_ID), ("30 New Road", "Larnaca", "6010"))

    def test_token_is_checked_before_validation(self):
        client = self.client_for(MARIA_ID)
        response = self.post_address(client, {"line1": ""}, token=None)
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
