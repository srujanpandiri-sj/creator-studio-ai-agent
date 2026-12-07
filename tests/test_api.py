import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_studio_autosave_and_chat_persistence_with_bearer(self):
        reg = self.client.post(
            "/api/auth/register",
            json={"username": "persist_user", "password": "Password123", "email": "persist@example.com"},
        )
        self.assertEqual(reg.status_code, 200)
        token = reg.json()["token"]
        bearer_client = TestClient(app, headers={"Authorization": f"Bearer {token}"})

        with patch("server.run_agent", return_value="# Morning Discipline Hook\n\nStop snoozing."):
            gen = bearer_client.post(
                "/api/studio/generate",
                json={"task": "Write an Instagram Reel script", "platform": "Instagram", "content_type": "Reel", "topic": "Discipline"},
            )
        self.assertEqual(gen.status_code, 200)
        draft_info = gen.json()["draft"]
        self.assertEqual(draft_info["title"], "Morning Discipline Hook")
        self.assertEqual(len(gen.json()["agent_trace"]), 4)
        self.assertEqual(gen.json()["review"]["decision"], "AUTO_SAVE_LIBRARY")

        ml_res = bearer_client.get("/api/ml/metrics")
        self.assertEqual(ml_res.status_code, 200)
        self.assertEqual(ml_res.json()["dataset"]["split_counts"]["train"], 175)

        drafts = bearer_client.get("/api/drafts").json()["drafts"]
        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0]["id"], draft_info["id"])

        upd = bearer_client.patch(f"/api/drafts/{draft_info['id']}", json={"title": "Renamed Hook"})
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["draft"]["title"], "Renamed Hook")

        with patch("server.run_agent", return_value="Here are 3 Reel hooks."):
            chat_res = bearer_client.post("/api/chat", json={"prompt": "Give me 3 hooks"})
        self.assertEqual(chat_res.status_code, 200)

        history = bearer_client.get("/api/chat").json()["messages"]
        self.assertEqual([m["role"] for m in history], ["user", "assistant"])
        self.assertEqual(history[1]["content"], "Here are 3 Reel hooks.")

        self.assertEqual(bearer_client.delete("/api/chat").status_code, 200)
        self.assertEqual(bearer_client.get("/api/chat").json()["messages"], [])


if __name__ == "__main__":
    unittest.main()
