import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from core.database import init_db
from server import app


class ApiIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        os.environ["CREATOR_AGENT_DB"] = str(Path(self.temp_dir.name) / "api_test.db")
        init_db()
        self.client = TestClient(app)

    def tearDown(self):
        self.temp_dir.cleanup()
        os.environ.pop("CREATOR_AGENT_DB", None)

    def test_serves_html_and_manifest(self):
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("Think. Script.", home.text)

        manifest = self.client.get("/manifest.webmanifest")
        self.assertEqual(manifest.status_code, 200)
        self.assertEqual(manifest.json()["name"], "Creator Studio")

    def test_auth_and_workspace_isolation(self):
        # Unauthenticated access rejected
        self.assertEqual(self.client.get("/api/overview").status_code, 401)

        # Register user A
        reg = self.client.post(
            "/api/auth/register",
            json={
                "username": "apple_creator",
                "password": "Password123",
                "email": "apple@example.com",
                "phone": "+447700900555",
                "full_name": "Apple Creator",
            },
        )
        self.assertEqual(reg.status_code, 200)

        # Create draft & calendar item
        d = self.client.post(
            "/api/drafts",
            json={"title": "Keynote Script", "platform": "Instagram", "content_type": "Reel", "body": "Hook line"},
        )
        self.assertEqual(d.status_code, 200)
        self.assertEqual(len(self.client.get("/api/drafts").json()["drafts"]), 1)

        # Logout and login with phone number
        self.assertEqual(self.client.post("/api/auth/logout").status_code, 200)
        self.assertEqual(self.client.get("/api/overview").status_code, 401)
        login = self.client.post(
            "/api/auth/login",
            json={"identifier": "+447700900555", "password": "Password123"},
        )
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.json()["user"]["username"], "apple_creator")

        # Register user B on a separate client -> isolated empty library
        client_b = TestClient(app)
        reg_b = client_b.post(
            "/api/auth/register",
            json={"username": "second_user", "password": "Password123", "email": "two@example.com"},
        )
        self.assertEqual(reg_b.status_code, 200)
        self.assertEqual(len(client_b.get("/api/drafts").json()["drafts"]), 0)


if __name__ == "__main__":
    unittest.main()
