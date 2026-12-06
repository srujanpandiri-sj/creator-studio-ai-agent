import os
import tempfile
import unittest
from pathlib import Path

from core.database import (
    _postgres_url,
    add_calendar_item,
    add_memory_note,
    add_performance,
    database_backend,
    get_profile,
    init_db,
    list_calendar,
    list_drafts,
    list_memory_notes,
    performance_summary,
    save_draft,
    update_profile,
)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        os.environ["CREATOR_AGENT_DB"] = str(Path(self.temp_dir.name) / "test.db")
        init_db()

    def tearDown(self):
        self.temp_dir.cleanup()
        os.environ.pop("CREATOR_AGENT_DB", None)

    def test_profile_round_trip(self):
        profile = get_profile()
        profile["creator_name"] = "Test Creator"
        update_profile(profile)
        self.assertEqual(get_profile()["creator_name"], "Test Creator")

    def test_draft_search(self):
        draft_id = save_draft("First Reel", "Instagram", "Reel", "A useful hook")
        results = list_drafts("useful")
        self.assertEqual(results[0]["id"], draft_id)

    def test_calendar_date_filter(self):
        add_calendar_item("Launch video", "YouTube", "Long-form video", "2026-11-28")
        rows = list_calendar("2026-11-28", "2026-11-28")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Launch video")

    def test_memory_and_performance(self):
        add_memory_note("Prefer candid storytelling", "Brand rule")
        self.assertEqual(list_memory_notes()[0]["note"], "Prefer candid storytelling")
        add_performance("Intro Reel", "Instagram", "2026-11-20", views=1000, likes=100, saves=20)
        summary = performance_summary()
        self.assertEqual(summary["views"], 1000)
        self.assertEqual(summary["engagement_rate_by_views"], 12.0)

    def test_supabase_postgres_url_detection(self):
        self.assertEqual(database_backend(), "sqlite")
        saved_db = os.environ.pop("CREATOR_AGENT_DB", None)
        saved_pg = os.environ.get("SUPABASE_DB_URL")
        try:
            os.environ["SUPABASE_DB_URL"] = "postgres://postgres:pw@db.example.supabase.co:5432/postgres"
            self.assertEqual(database_backend(), "supabase_postgres")
            self.assertEqual(
                _postgres_url(),
                "postgresql://postgres:pw@db.example.supabase.co:5432/postgres?sslmode=require",
            )
        finally:
            if saved_pg is None:
                os.environ.pop("SUPABASE_DB_URL", None)
            else:
                os.environ["SUPABASE_DB_URL"] = saved_pg
            if saved_db is not None:
                os.environ["CREATOR_AGENT_DB"] = saved_db


if __name__ == "__main__":
    unittest.main()
