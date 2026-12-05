import os
import tempfile
import unittest
from pathlib import Path

from core.auth import (
    authenticate_user,
    create_session,
    get_user_by_session,
    register_user,
    revoke_session,
    update_account_credentials,
)
from core.database import (
    add_calendar_item,
    add_memory_note,
    add_performance,
    delete_draft,
    get_profile,
    init_db,
    list_calendar,
    list_drafts,
    list_memory_notes,
    performance_summary,
    save_draft,
    update_profile,
)


class AuthAndIsolationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        os.environ["CREATOR_AGENT_DB"] = str(Path(self.temp_dir.name) / "test_auth.db")
        init_db()

    def tearDown(self):
        self.temp_dir.cleanup()
        os.environ.pop("CREATOR_AGENT_DB", None)

    def test_register_and_login_by_username_email_phone(self):
        user = register_user(
            username="Srujan.Creates",
            password="Password123",
            email="Srujan@Example.com",
            phone="+44 7700-900123",
            full_name="Srujan Pandiri",
        )
        self.assertEqual(user["username"], "srujan.creates")
        self.assertEqual(user["email"], "srujan@example.com")
        self.assertEqual(user["phone"], "+447700900123")

        by_user = authenticate_user("srujan.creates", "Password123")
        by_at_user = authenticate_user("@srujan.creates", "Password123")
        by_email = authenticate_user("SRUJAN@example.com", "Password123")
        by_phone = authenticate_user("+447700900123", "Password123")
        self.assertEqual(by_user["id"], user["id"])
        self.assertEqual(by_at_user["id"], user["id"])
        self.assertEqual(by_email["id"], user["id"])
        self.assertEqual(by_phone["id"], user["id"])

        with self.assertRaises(ValueError):
            authenticate_user("srujan.creates", "WrongPass123")

    def test_uniqueness_and_validation(self):
        register_user(username="alice_1", password="Password123", email="alice@example.com")
        with self.assertRaises(ValueError):
            register_user(username="alice_1", password="Password123", phone="+15551234567")
        with self.assertRaises(ValueError):
            register_user(username="alice_2", password="Password123", email="alice@example.com")
        with self.assertRaises(ValueError):
            register_user(username="bob_1", password="Password123")  # missing email and phone
        with self.assertRaises(ValueError):
            register_user(username="bob_1", password="short", email="bob@example.com")

    def test_sessions_and_credential_update(self):
        user = register_user(username="creator_one", password="Password123", phone="9876543210")
        token = create_session(user["id"])
        loaded = get_user_by_session(token)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["username"], "creator_one")

        updated = update_account_credentials(
            user_id=user["id"],
            current_password="Password123",
            new_email="creator@example.com",
            new_password="NewPassword456",
        )
        self.assertEqual(updated["email"], "creator@example.com")
        self.assertEqual(authenticate_user("creator@example.com", "NewPassword456")["id"], user["id"])

        revoke_session(token)
        self.assertIsNone(get_user_by_session(token))

    def test_per_user_workspace_isolation(self):
        u1 = register_user(username="creator_a", password="Password123", email="a@example.com")
        u2 = register_user(username="creator_b", password="Password123", email="b@example.com")

        update_profile({"creator_name": "Brand A"}, user_id=u1["id"])
        update_profile({"creator_name": "Brand B"}, user_id=u2["id"])
        self.assertEqual(get_profile(user_id=u1["id"])["creator_name"], "Brand A")
        self.assertEqual(get_profile(user_id=u2["id"])["creator_name"], "Brand B")

        d1 = save_draft("Secret A", "Instagram", "Reel", "Body A", user_id=u1["id"])
        add_calendar_item("Post A", "Instagram", "Reel", "2026-12-10", user_id=u1["id"])
        add_memory_note("Memory A", user_id=u1["id"])
        add_performance("Video A", "YouTube", "2026-12-01", views=500, user_id=u1["id"])

        self.assertEqual(len(list_drafts(user_id=u1["id"])), 1)
        self.assertEqual(len(list_drafts(user_id=u2["id"])), 0)
        self.assertEqual(len(list_calendar(user_id=u2["id"])), 0)
        self.assertEqual(len(list_memory_notes(user_id=u2["id"])), 0)
        self.assertEqual(performance_summary(user_id=u2["id"])["views"], 0)

        # User 2 cannot delete User 1's draft
        delete_draft(d1, user_id=u2["id"])
        self.assertEqual(len(list_drafts(user_id=u1["id"])), 1)


if __name__ == "__main__":
    unittest.main()
