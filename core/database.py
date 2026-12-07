"""Supabase PostgreSQL & SQLite persistence and local tools for Creator Studio."""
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
    "content_pillars": [
        "Personal growth",
        "Discipline and productivity",
        "Fitness",
        "Student/life-in-London journey",
        "Creator journey and vlogs",
    ],
    "voice": "Authentic, conversational, story-led, lightly funny, practical and relatable. No fake guru energy.",
    "posting_goal": "3 short-form videos and 2 long-form videos per week",
    "audience_problem": "Feeling stuck, inconsistent, overwhelmed or unsure how to improve their everyday life",
    "avoid": "Generic motivational clichés, fake claims, forced slang, engagement bait and exaggerated promises",
    "brand_notes": "Prefer specific stories, honest lessons, useful takeaways and strong opening hooks. Keep Telugu-English phrasing natural.",
}


def db_path() -> Path:
    raw = os.getenv("CREATOR_AGENT_DB", "").strip()
    return Path(raw).expanduser() if raw else DEFAULT_DB_PATH


def _postgres_url() -> str:
    # Explicit local SQLite path (e.g. unit tests) takes precedence over Postgres env vars.
    if os.getenv("CREATOR_AGENT_DB", "").strip():
        return ""
    raw = (os.getenv("SUPABASE_DB_URL", "").strip() or os.getenv("DATABASE_URL", "").strip())
    if not raw:
        return ""
    if raw.startswith("postgres://"):
        raw = "postgresql://" + raw[len("postgres://"):]
    if "sslmode=" not in raw and "localhost" not in raw and "127.0.0.1" not in raw:
        sep = "&" if "?" in raw else "?"
        raw = f"{raw}{sep}sslmode=require"
    return raw


def database_backend() -> str:
    """Return the active database backend name ('supabase_postgres' or 'sqlite')."""
    return "supabase_postgres" if _postgres_url() else "sqlite"


class _DBConnection:
    """Thin unified wrapper around SQLite and psycopg3 PostgreSQL connections."""

    def __init__(self, raw_conn: Any, is_pg: bool) -> None:
        self.raw = raw_conn
        self.is_pg = is_pg

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> Any:
        adapted = sql.replace("?", "%s") if self.is_pg else sql
        return self.raw.execute(adapted, params)

    def insert(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> int:
        if self.is_pg:
            row = self.execute(f"{sql} RETURNING id", params).fetchone()
            return int(row["id"])
        cur = self.execute(sql, params)
        return int(cur.lastrowid)


@contextmanager
def connect():
    pg_url = _postgres_url()
    if pg_url:
        import psycopg
        from psycopg.rows import dict_row

        raw_conn = psycopg.connect(
            pg_url,
            row_factory=dict_row,
            connect_timeout=10,
            prepare_threshold=None,
        )
        conn = _DBConnection(raw_conn, is_pg=True)
        try:
            yield conn
            raw_conn.commit()
        except Exception:
            raw_conn.rollback()
            raise
        finally:
            raw_conn.close()
    else:
        path = db_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        raw_conn = sqlite3.connect(path, timeout=20)
        raw_conn.row_factory = sqlite3.Row
        conn = _DBConnection(raw_conn, is_pg=False)
        try:
            raw_conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            raw_conn.commit()
        except Exception:
            raw_conn.rollback()
            raise
        finally:
            raw_conn.close()


def _ensure_sqlite_column(conn: _DBConnection, table: str, column: str, definition: str) -> None:
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _init_postgres(conn: _DBConnection) -> None:
    statements = [
        """
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            email TEXT UNIQUE,
            phone TEXT UNIQUE,
            full_name TEXT NOT NULL DEFAULT '',
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS profiles (
            user_id INTEGER PRIMARY KEY,
            profile_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS drafts (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL DEFAULT 1,
            title TEXT NOT NULL,
            platform TEXT NOT NULL,
            content_type TEXT NOT NULL,
            body TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Draft',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS calendar_items (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL DEFAULT 1,
            title TEXT NOT NULL,
            platform TEXT NOT NULL,
            content_type TEXT NOT NULL,
            scheduled_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Planned',
            notes TEXT NOT NULL DEFAULT '',
            draft_id INTEGER REFERENCES drafts(id) ON DELETE SET NULL,
            created_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS memory_notes (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL DEFAULT 1,
            category TEXT NOT NULL DEFAULT 'Creator preference',
            note TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS performance (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL DEFAULT 1,
            title TEXT NOT NULL,
            platform TEXT NOT NULL,
            published_date TEXT NOT NULL,
            views BIGINT NOT NULL DEFAULT 0,
            likes INTEGER NOT NULL DEFAULT 0,
            comments INTEGER NOT NULL DEFAULT 0,
            shares INTEGER NOT NULL DEFAULT 0,
            saves INTEGER NOT NULL DEFAULT 0,
            followers_gained INTEGER NOT NULL DEFAULT 0,
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS chat_messages (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL DEFAULT 1,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_drafts_user ON drafts(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_calendar_user_date ON calendar_items(user_id, scheduled_date)",
        "CREATE INDEX IF NOT EXISTS idx_memory_user ON memory_notes(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_perf_user_date ON performance(user_id, published_date)",
        "CREATE INDEX IF NOT EXISTS idx_chat_user_id ON chat_messages(user_id, id)",
    ]
    for stmt in statements:
        conn.execute(stmt)


def _init_sqlite(conn: _DBConnection) -> None:
    conn.raw.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT UNIQUE,
            phone TEXT UNIQUE,
            full_name TEXT NOT NULL DEFAULT '',
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS profiles (
            user_id INTEGER PRIMARY KEY,
            profile_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS drafts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL DEFAULT 1,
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
            user_id INTEGER NOT NULL DEFAULT 1,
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
            user_id INTEGER NOT NULL DEFAULT 1,
            category TEXT NOT NULL DEFAULT 'Creator preference',
            note TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL DEFAULT 1,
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
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL DEFAULT 1,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )

    for table in ("drafts", "calendar_items", "memory_notes", "performance"):
        _ensure_sqlite_column(conn, table, "user_id", "INTEGER NOT NULL DEFAULT 1")

    legacy_table = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='profile'"
    ).fetchone()
    if legacy_table is not None:
        legacy_row = conn.execute("SELECT profile_json, updated_at FROM profile WHERE id = 1").fetchone()
        existing = conn.execute("SELECT user_id FROM profiles WHERE user_id = 1").fetchone()
        if legacy_row is not None and existing is None:
            conn.execute(
                "INSERT INTO profiles (user_id, profile_json, updated_at) VALUES (1, ?, ?)",
                (legacy_row["profile_json"], legacy_row["updated_at"]),
            )


def init_db() -> None:
    with connect() as conn:
        if conn.is_pg:
            _init_postgres(conn)
        else:
            _init_sqlite(conn)


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def get_profile(user_id: int = 1) -> dict[str, Any]:
    with connect() as conn:
        row = conn.execute("SELECT profile_json FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        return DEFAULT_PROFILE.copy()
    try:
        data = json.loads(row["profile_json"])
        return {**DEFAULT_PROFILE, **data}
    except (TypeError, json.JSONDecodeError):
        return DEFAULT_PROFILE.copy()


def update_profile(profile: dict[str, Any], user_id: int = 1) -> None:
    merged = {**DEFAULT_PROFILE, **profile}
    with connect() as conn:
        conn.execute(
            "INSERT INTO profiles (user_id, profile_json, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET profile_json=excluded.profile_json, updated_at=excluded.updated_at",
            (user_id, json.dumps(merged, ensure_ascii=False), _now()),
        )


def save_draft(
    title: str, platform: str, content_type: str, body: str, status: str = "Draft", user_id: int = 1
) -> int:
    title = title.strip() or "Untitled content"
    now = _now()
    with connect() as conn:
        return conn.insert(
            "INSERT INTO drafts (user_id, title, platform, content_type, body, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, title, platform, content_type, body, status, now, now),
        )


def list_drafts(query: str = "", limit: int = 100, user_id: int = 1) -> list[dict[str, Any]]:
    with connect() as conn:
        if query.strip():
            needle = f"%{query.strip()}%"
            rows = conn.execute(
                "SELECT * FROM drafts WHERE user_id = ? AND (LOWER(title) LIKE LOWER(?) OR LOWER(body) LIKE LOWER(?) OR LOWER(platform) LIKE LOWER(?)) ORDER BY created_at DESC LIMIT ?",
                (user_id, needle, needle, needle, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM drafts WHERE user_id = ? ORDER BY created_at DESC LIMIT ?", (user_id, limit)
            ).fetchall()
    return [dict(row) for row in rows]


def get_draft(draft_id: int, user_id: int = 1) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM drafts WHERE id = ? AND user_id = ?", (draft_id, user_id)).fetchone()
    return dict(row) if row else None


def delete_draft(draft_id: int, user_id: int = 1) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM drafts WHERE id = ? AND user_id = ?", (draft_id, user_id))


def update_draft(
    draft_id: int,
    title: str | None = None,
    platform: str | None = None,
    content_type: str | None = None,
    body: str | None = None,
    status: str | None = None,
    user_id: int = 1,
) -> dict[str, Any] | None:
    existing = get_draft(draft_id, user_id=user_id)
    if existing is None:
        return None
    new_title = title.strip() if (title is not None and title.strip()) else existing["title"]
    new_platform = platform or existing["platform"]
    new_type = content_type or existing["content_type"]
    new_body = body if body is not None else existing["body"]
    new_status = status or existing["status"]
    with connect() as conn:
        conn.execute(
            "UPDATE drafts SET title = ?, platform = ?, content_type = ?, body = ?, status = ?, updated_at = ? WHERE id = ? AND user_id = ?",
            (new_title, new_platform, new_type, new_body, new_status, _now(), draft_id, user_id),
        )
    return get_draft(draft_id, user_id=user_id)


def add_chat_message(role: str, content: str, user_id: int = 1) -> int:
    if role not in {"user", "assistant"}:
        raise ValueError("Invalid chat role")
    with connect() as conn:
        return conn.insert(
            "INSERT INTO chat_messages (user_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (user_id, role, content, _now()),
        )


def list_chat_messages(limit: int = 100, user_id: int = 1) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM (SELECT * FROM chat_messages WHERE user_id = ? ORDER BY id DESC LIMIT ?) sub ORDER BY id ASC",
            (user_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def clear_chat_messages(user_id: int = 1) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM chat_messages WHERE user_id = ?", (user_id,))


def add_calendar_item(
    title: str, platform: str, content_type: str, scheduled_date: str,
    status: str = "Planned", notes: str = "", draft_id: int | None = None, user_id: int = 1,
) -> int:
    parsed = date.fromisoformat(scheduled_date)
    now = _now()
    with connect() as conn:
        return conn.insert(
            "INSERT INTO calendar_items (user_id, title, platform, content_type, scheduled_date, status, notes, draft_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, title.strip() or "Untitled post", platform, content_type, parsed.isoformat(), status, notes, draft_id, now),
        )


def list_calendar(
    start_date: str | None = None, end_date: str | None = None, limit: int = 200, user_id: int = 1
) -> list[dict[str, Any]]:
    clauses: list[str] = ["user_id = ?"]
    params: list[Any] = [user_id]
    if start_date:
        clauses.append("scheduled_date >= ?")
        params.append(date.fromisoformat(start_date).isoformat())
    if end_date:
        clauses.append("scheduled_date <= ?")
        params.append(date.fromisoformat(end_date).isoformat())
    where = f"WHERE {' AND '.join(clauses)}"
    params.append(limit)
    with connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM calendar_items {where} ORDER BY scheduled_date ASC, id ASC LIMIT ?", params
        ).fetchall()
    return [dict(row) for row in rows]


def update_calendar_status(item_id: int, status: str, user_id: int = 1) -> None:
    with connect() as conn:
        conn.execute("UPDATE calendar_items SET status = ? WHERE id = ? AND user_id = ?", (status, item_id, user_id))


def add_memory_note(note: str, category: str = "Creator preference", user_id: int = 1) -> int:
    if not note.strip():
        raise ValueError("Memory note cannot be empty")
    with connect() as conn:
        return conn.insert(
            "INSERT INTO memory_notes (user_id, category, note, created_at) VALUES (?, ?, ?, ?)",
            (user_id, category.strip() or "Creator preference", note.strip(), _now()),
        )


def list_memory_notes(limit: int = 100, user_id: int = 1) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM memory_notes WHERE user_id = ? ORDER BY created_at DESC LIMIT ?", (user_id, limit)
        ).fetchall()
    return [dict(row) for row in rows]


def delete_memory_note(note_id: int, user_id: int = 1) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM memory_notes WHERE id = ? AND user_id = ?", (note_id, user_id))


def add_performance(
    title: str, platform: str, published_date: str, views: int = 0, likes: int = 0,
    comments: int = 0, shares: int = 0, saves: int = 0, followers_gained: int = 0,
    notes: str = "", user_id: int = 1,
) -> int:
    parsed = date.fromisoformat(published_date)
    values = [views, likes, comments, shares, saves, followers_gained]
    if any(int(v) < 0 for v in values):
        raise ValueError("Metrics cannot be negative")
    with connect() as conn:
        return conn.insert(
            "INSERT INTO performance (user_id, title, platform, published_date, views, likes, comments, shares, saves, followers_gained, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, title.strip() or "Untitled post", platform, parsed.isoformat(), *[int(v) for v in values], notes, _now()),
        )


def list_performance(limit: int = 100, user_id: int = 1) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM performance WHERE user_id = ? ORDER BY published_date DESC, id DESC LIMIT ?", (user_id, limit)
        ).fetchall()
    return [dict(row) for row in rows]


def performance_summary(user_id: int = 1) -> dict[str, Any]:
    with connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS posts, COALESCE(SUM(views),0) AS views, COALESCE(SUM(likes),0) AS likes, "
            "COALESCE(SUM(comments),0) AS comments, COALESCE(SUM(shares),0) AS shares, "
            "COALESCE(SUM(saves),0) AS saves, COALESCE(SUM(followers_gained),0) AS followers_gained "
            "FROM performance WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        best = conn.execute(
            "SELECT title, platform, views, likes, comments, shares, saves FROM performance WHERE user_id = ? ORDER BY views DESC LIMIT 1",
            (user_id,),
        ).fetchone()
    result = dict(row)
    for k in ("posts", "views", "likes", "comments", "shares", "saves", "followers_gained"):
        result[k] = int(result[k] or 0)
    interactions = result["likes"] + result["comments"] + result["shares"] + result["saves"]
    result["engagement_rate_by_views"] = round((interactions / result["views"] * 100), 2) if result["views"] else 0.0
    result["best_post"] = dict(best) if best else None
    return result


def dispatch_tool(name: str, args: dict[str, Any], user_id: int = 1) -> dict[str, Any]:
    """Execute one allow-listed model tool scoped to the active user."""
    if name == "get_creator_profile":
        return {"profile": get_profile(user_id=user_id)}
    if name == "save_content_draft":
        draft_id = save_draft(
            title=str(args.get("title", "Untitled content")),
            platform=str(args.get("platform", "Instagram")),
            content_type=str(args.get("content_type", "Reel")),
            body=str(args.get("body", "")),
            user_id=user_id,
        )
        return {"saved": True, "draft_id": draft_id}
    if name == "search_content_library":
        return {"drafts": list_drafts(str(args.get("query", "")), limit=10, user_id=user_id)}
    if name == "add_calendar_entry":
        item_id = add_calendar_item(
            title=str(args.get("title", "Untitled post")),
            platform=str(args.get("platform", "Instagram")),
            content_type=str(args.get("content_type", "Reel")),
            scheduled_date=str(args["scheduled_date"]),
            notes=str(args.get("notes", "")),
            user_id=user_id,
        )
        return {"created": True, "calendar_item_id": item_id}
    if name == "get_content_calendar":
        return {"items": list_calendar(args.get("start_date"), args.get("end_date"), limit=50, user_id=user_id)}
    if name == "save_creator_memory":
        note_id = add_memory_note(
            str(args.get("note", "")),
            str(args.get("category", "Creator preference")),
            user_id=user_id,
        )
        return {"saved": True, "memory_id": note_id}
    if name == "get_performance_summary":
        return {
            "summary": performance_summary(user_id=user_id),
            "recent_posts": list_performance(limit=10, user_id=user_id),
        }
    raise ValueError(f"Tool not allowed: {name}")
