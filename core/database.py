"""SQLite persistence and local tools for Creator Studio Agent."""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "creator_agent.db"

DEFAULT_PROFILE: dict[str, Any] = {
    "creator_name": "My Creator Brand",
    "audience": "18–30-year-old Telugu and English-speaking young adults",
    "platforms": ["Instagram", "YouTube"],
    "primary_language": "Telugu-English mix (natural code-switching)",
    "content_pillars": ["Personal growth", "Discipline and productivity", "Fitness", "Student/life-in-London journey", "Creator journey and vlogs"],
    "voice": "Authentic, conversational, story-led, lightly funny, practical and relatable. No fake guru energy.",
    "posting_goal": "3 short-form videos and 2 long-form videos per week",
    "audience_problem": "Feeling stuck, inconsistent, overwhelmed or unsure how to improve their everyday life",
    "avoid": "Generic motivational clichés, fake claims, forced slang, engagement bait and exaggerated promises",
    "brand_notes": "Prefer specific stories, honest lessons, useful takeaways and strong opening hooks. Keep Telugu-English phrasing natural.",
}


def db_path() -> Path:
    raw = os.getenv("CREATOR_AGENT_DB", "").strip()
    return Path(raw).expanduser() if raw else DEFAULT_DB_PATH


@contextmanager
def connect():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=20)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                profile_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                platform TEXT NOT NULL,
                content_type TEXT NOT NULL,
                body TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Draft',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS calendar_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                platform TEXT NOT NULL,
                content_type TEXT NOT NULL,
                scheduled_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Planned',
                notes TEXT NOT NULL DEFAULT '',
                draft_id INTEGER,
                created_at TEXT NOT NULL,
                FOREIGN KEY(draft_id) REFERENCES drafts(id) ON DELETE SET NULL
            );
            CREATE TABLE IF NOT EXISTS memory_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL DEFAULT 'Creator preference',
                note TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                platform TEXT NOT NULL,
                published_date TEXT NOT NULL,
                views INTEGER NOT NULL DEFAULT 0,
                likes INTEGER NOT NULL DEFAULT 0,
                comments INTEGER NOT NULL DEFAULT 0,
                shares INTEGER NOT NULL DEFAULT 0,
                saves INTEGER NOT NULL DEFAULT 0,
                followers_gained INTEGER NOT NULL DEFAULT 0,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            """
        )
        row = conn.execute("SELECT id FROM profile WHERE id = 1").fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO profile (id, profile_json, updated_at) VALUES (1, ?, ?)",
                (json.dumps(DEFAULT_PROFILE, ensure_ascii=False), _now()),
            )


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def get_profile() -> dict[str, Any]:
    with connect() as conn:
        row = conn.execute("SELECT profile_json FROM profile WHERE id = 1").fetchone()
    if not row:
        return DEFAULT_PROFILE.copy()
    try:
        data = json.loads(row["profile_json"])
        return {**DEFAULT_PROFILE, **data}
    except (TypeError, json.JSONDecodeError):
        return DEFAULT_PROFILE.copy()


def update_profile(profile: dict[str, Any]) -> None:
    merged = {**DEFAULT_PROFILE, **profile}
    with connect() as conn:
        conn.execute(
            "INSERT INTO profile (id, profile_json, updated_at) VALUES (1, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET profile_json=excluded.profile_json, updated_at=excluded.updated_at",
            (json.dumps(merged, ensure_ascii=False), _now()),
        )


def save_draft(title: str, platform: str, content_type: str, body: str, status: str = "Draft") -> int:
    title = title.strip() or "Untitled content"
    now = _now()
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO drafts (title, platform, content_type, body, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (title, platform, content_type, body, status, now, now),
        )
        return int(cur.lastrowid)


def list_drafts(query: str = "", limit: int = 100) -> list[dict[str, Any]]:
    with connect() as conn:
        if query.strip():
            needle = f"%{query.strip()}%"
            rows = conn.execute(
                "SELECT * FROM drafts WHERE title LIKE ? OR body LIKE ? OR platform LIKE ? ORDER BY created_at DESC LIMIT ?",
                (needle, needle, needle, limit),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM drafts ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


def get_draft(draft_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM drafts WHERE id = ?", (draft_id,)).fetchone()
    return dict(row) if row else None


def delete_draft(draft_id: int) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM drafts WHERE id = ?", (draft_id,))


def add_calendar_item(
    title: str, platform: str, content_type: str, scheduled_date: str,
    status: str = "Planned", notes: str = "", draft_id: int | None = None,
) -> int:
    # Validate the date before writing it to the database.
    parsed = date.fromisoformat(scheduled_date)
    now = _now()
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO calendar_items (title, platform, content_type, scheduled_date, status, notes, draft_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (title.strip() or "Untitled post", platform, content_type, parsed.isoformat(), status, notes, draft_id, now),
        )
        return int(cur.lastrowid)


def list_calendar(start_date: str | None = None, end_date: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if start_date:
        clauses.append("scheduled_date >= ?")
        params.append(date.fromisoformat(start_date).isoformat())
    if end_date:
        clauses.append("scheduled_date <= ?")
        params.append(date.fromisoformat(end_date).isoformat())
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(limit)
    with connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM calendar_items {where} ORDER BY scheduled_date ASC, id ASC LIMIT ?", params
        ).fetchall()
    return [dict(row) for row in rows]


def update_calendar_status(item_id: int, status: str) -> None:
    with connect() as conn:
        conn.execute("UPDATE calendar_items SET status = ? WHERE id = ?", (status, item_id))


def add_memory_note(note: str, category: str = "Creator preference") -> int:
    if not note.strip():
        raise ValueError("Memory note cannot be empty")
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO memory_notes (category, note, created_at) VALUES (?, ?, ?)",
            (category.strip() or "Creator preference", note.strip(), _now()),
        )
        return int(cur.lastrowid)


def list_memory_notes(limit: int = 100) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM memory_notes ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


def delete_memory_note(note_id: int) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM memory_notes WHERE id = ?", (note_id,))


def add_performance(
    title: str, platform: str, published_date: str, views: int = 0, likes: int = 0,
    comments: int = 0, shares: int = 0, saves: int = 0, followers_gained: int = 0, notes: str = "",
) -> int:
    parsed = date.fromisoformat(published_date)
    values = [views, likes, comments, shares, saves, followers_gained]
    if any(int(v) < 0 for v in values):
        raise ValueError("Metrics cannot be negative")
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO performance (title, platform, published_date, views, likes, comments, shares, saves, followers_gained, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (title.strip() or "Untitled post", platform, parsed.isoformat(), *[int(v) for v in values], notes, _now()),
        )
        return int(cur.lastrowid)


def list_performance(limit: int = 100) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM performance ORDER BY published_date DESC, id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


def performance_summary() -> dict[str, Any]:
    with connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS posts, COALESCE(SUM(views),0) AS views, COALESCE(SUM(likes),0) AS likes, "
            "COALESCE(SUM(comments),0) AS comments, COALESCE(SUM(shares),0) AS shares, "
            "COALESCE(SUM(saves),0) AS saves, COALESCE(SUM(followers_gained),0) AS followers_gained "
            "FROM performance"
        ).fetchone()
        best = conn.execute(
            "SELECT title, platform, views, likes, comments, shares, saves FROM performance ORDER BY views DESC LIMIT 1"
        ).fetchone()
    result = dict(row)
    interactions = result["likes"] + result["comments"] + result["shares"] + result["saves"]
    result["engagement_rate_by_views"] = round((interactions / result["views"] * 100), 2) if result["views"] else 0.0
    result["best_post"] = dict(best) if best else None
    return result


def dispatch_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Execute one allow-listed model tool. All writes are local and transparent."""
    if name == "get_creator_profile":
        return {"profile": get_profile()}
    if name == "save_content_draft":
        draft_id = save_draft(
            title=str(args.get("title", "Untitled content")),
            platform=str(args.get("platform", "Instagram")),
            content_type=str(args.get("content_type", "Reel")),
            body=str(args.get("body", "")),
        )
        return {"saved": True, "draft_id": draft_id}
    if name == "search_content_library":
        return {"drafts": list_drafts(str(args.get("query", "")), limit=10)}
    if name == "add_calendar_entry":
        item_id = add_calendar_item(
            title=str(args.get("title", "Untitled post")),
            platform=str(args.get("platform", "Instagram")),
            content_type=str(args.get("content_type", "Reel")),
            scheduled_date=str(args["scheduled_date"]),
            notes=str(args.get("notes", "")),
        )
        return {"created": True, "calendar_item_id": item_id}
    if name == "get_content_calendar":
        return {"items": list_calendar(args.get("start_date"), args.get("end_date"), limit=50)}
    if name == "save_creator_memory":
        note_id = add_memory_note(str(args.get("note", "")), str(args.get("category", "Creator preference")))
        return {"saved": True, "memory_id": note_id}
    if name == "get_performance_summary":
        return {"summary": performance_summary(), "recent_posts": list_performance(limit=10)}
    raise ValueError(f"Tool not allowed: {name}")
