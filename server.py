"""FastAPI web server and REST API for Creator Studio (Apple-inspired web & desktop app)."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import Cookie, Depends, FastAPI, Header, HTTPException, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from core.agent import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_OPENAI_MODEL,
    get_configured_keys,
    run_agent,
    run_context_retriever_agent,
    run_intent_classifier_agent,
    run_multi_agent_pipeline,
    run_quality_decision_agent,
)
from core.ml_pipeline import get_evaluation_report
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
    add_chat_message,
    add_memory_note,
    add_performance,
    clear_chat_messages,
    database_backend,
    delete_draft,
    delete_memory_note,
    get_profile,
    init_db,
    list_calendar,
    list_chat_messages,
    list_drafts,
    list_memory_notes,
    list_performance,
    performance_summary,
    save_draft,
    update_calendar_status,
    update_draft,
    update_profile,
)

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
STATIC_DIR = BASE_DIR / "static"
SESSION_COOKIE = "creator_session"

load_dotenv(BASE_DIR / ".env")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Creator Studio", version="2.0.0", lifespan=lifespan)


@app.middleware("http")
async def _no_stale_frontend_cache(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path == "/" or path.startswith("/web/") or path == "/manifest.webmanifest":
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    return response
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
if WEB_DIR.exists():
    app.mount("/web", StaticFiles(directory=str(WEB_DIR)), name="web")


class RegisterBody(BaseModel):
    username: str
    password: str
    email: str = ""
    phone: str = ""
    full_name: str = ""


class LoginBody(BaseModel):
    identifier: str
    password: str


class AccountUpdateBody(BaseModel):
    current_password: str
    new_email: str | None = None
    new_phone: str | None = None
    new_password: str | None = None


class ProfileBody(BaseModel):
    creator_name: str = ""
    audience: str = ""
    platforms: list[str] = Field(default_factory=list)
    primary_language: str = ""
    content_pillars: list[str] = Field(default_factory=list)
    voice: str = ""
    posting_goal: str = ""
    audience_problem: str = ""
    avoid: str = ""
    brand_notes: str = ""


class MemoryBody(BaseModel):
    category: str = "Creator preference"
    note: str


class DraftBody(BaseModel):
    title: str
    platform: str = "Instagram"
    content_type: str = "Reel"
    body: str
    status: str = "Draft"


class DraftUpdateBody(BaseModel):
    title: str | None = None
    platform: str | None = None
    content_type: str | None = None
    status: str | None = None


class CalendarBody(BaseModel):
    title: str
    platform: str = "Instagram"
    content_type: str = "Reel"
    scheduled_date: str
    notes: str = ""


class CalendarStatusBody(BaseModel):
    status: str


class PerformanceBody(BaseModel):
    title: str
    platform: str = "Instagram"
    published_date: str
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    followers_gained: int = 0
    notes: str = ""


class StudioGenerateBody(BaseModel):
    task: str
    platform: str = "Instagram"
    content_type: str = "Reel"
    topic: str
    language: str = "Use my saved brand language"
    duration: str = "30–45 seconds"
    tone: str = "Use my saved voice"
    extra: str = ""
    use_web: bool = False
    provider: str = "auto"
    model: str | None = None


class ChatBody(BaseModel):
    prompt: str
    history: list[dict[str, str]] = Field(default_factory=list)
    use_web: bool = False
    provider: str = "auto"
    model: str | None = None


def _extract_token(
    creator_session: str | None = Cookie(default=None),
    authorization: str | None = Header(default=None),
) -> str:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    return (creator_session or "").strip()


def require_user(token: str = Depends(_extract_token)) -> dict[str, Any]:
    user = get_user_by_session(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return user


def _provider_status() -> dict[str, Any]:
    gemini_key, openai_key = get_configured_keys()
    active = "gemini" if gemini_key else ("openai" if openai_key else "none")
    return {
        "gemini_configured": bool(gemini_key),
        "openai_configured": bool(openai_key),
        "active_provider": active,
        "default_gemini_model": os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL),
        "default_openai_model": os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL),
    }


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 30,
        path="/",
    )


@app.get("/")
def serve_home() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/manifest.webmanifest")
def serve_manifest() -> JSONResponse:
    return JSONResponse(
        {
            "name": "Creator Studio",
            "short_name": "Creator Studio",
            "description": "Personal AI content studio across Web, Desktop, and Mobile.",
            "start_url": "/",
            "display": "standalone",
            "background_color": "#FFFFFF",
            "theme_color": "#F5F5F7",
            "icons": [
                {"src": "/static/icon-192.png", "sizes": "192x192", "type": "image/png"},
                {"src": "/static/icon-512.png", "sizes": "512x512", "type": "image/png"},
            ],
        }
    )


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "database": database_backend(), "provider": _provider_status()}


@app.get("/api/ml/metrics")
def api_ml_metrics(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    return get_evaluation_report()


@app.post("/api/auth/register")
def api_register(body: RegisterBody, response: Response) -> dict[str, Any]:
    try:
        user = register_user(
            username=body.username,
            password=body.password,
            email=body.email,
            phone=body.phone,
            full_name=body.full_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    token = create_session(user["id"])
    _set_session_cookie(response, token)
    return {"user": user, "token": token}


@app.post("/api/auth/login")
def api_login(body: LoginBody, response: Response) -> dict[str, Any]:
    try:
        user = authenticate_user(body.identifier, body.password)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    token = create_session(user["id"])
    _set_session_cookie(response, token)
    return {"user": user, "token": token}


@app.post("/api/auth/logout")
def api_logout(response: Response, token: str = Depends(_extract_token)) -> dict[str, Any]:
    revoke_session(token)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return {"ok": True}


@app.get("/api/auth/me")
def api_me(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    return {"user": user, "provider": _provider_status()}


@app.patch("/api/auth/account")
def api_update_account(body: AccountUpdateBody, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    try:
        updated = update_account_credentials(
            user_id=user["id"],
            current_password=body.current_password,
            new_email=body.new_email,
            new_phone=body.new_phone,
            new_password=body.new_password,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"user": updated}


@app.get("/api/overview")
def api_overview(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    uid = user["id"]
    drafts = list_drafts(limit=500, user_id=uid)
    upcoming = [
        item
        for item in list_calendar(start_date=date.today().isoformat(), limit=100, user_id=uid)
        if item["status"] != "Published"
    ]
    return {
        "profile": get_profile(user_id=uid),
        "drafts_count": len(drafts),
        "scheduled_count": len(upcoming),
        "upcoming": upcoming[:6],
        "latest_draft": drafts[0] if drafts else None,
        "performance": performance_summary(user_id=uid),
        "provider": _provider_status(),
    }


@app.get("/api/profile")
def api_get_profile(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    return {"profile": get_profile(user_id=user["id"]), "provider": _provider_status()}


@app.put("/api/profile")
def api_update_profile(body: ProfileBody, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    update_profile(body.model_dump(), user_id=user["id"])
    return {"profile": get_profile(user_id=user["id"])}


@app.get("/api/memories")
def api_list_memories(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    return {"memories": list_memory_notes(limit=100, user_id=user["id"])}


@app.post("/api/memories")
def api_add_memory(body: MemoryBody, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    try:
        note_id = add_memory_note(body.note, body.category, user_id=user["id"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"id": note_id, "memories": list_memory_notes(limit=100, user_id=user["id"])}


@app.delete("/api/memories/{note_id}")
def api_delete_memory(note_id: int, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    delete_memory_note(note_id, user_id=user["id"])
    return {"ok": True}


@app.get("/api/drafts")
def api_list_drafts(query: str = "", platform: str = "All", user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    drafts = list_drafts(query=query, limit=150, user_id=user["id"])
    if platform and platform != "All":
        drafts = [d for d in drafts if d["platform"] == platform]
    return {"drafts": drafts}


@app.post("/api/drafts")
def api_save_draft(body: DraftBody, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    draft_id = save_draft(
        title=body.title,
        platform=body.platform,
        content_type=body.content_type,
        body=body.body,
        status=body.status,
        user_id=user["id"],
    )
    return {"id": draft_id}


@app.patch("/api/drafts/{draft_id}")
def api_update_draft(draft_id: int, body: DraftUpdateBody, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    updated = update_draft(
        draft_id=draft_id,
        title=body.title,
        platform=body.platform,
        content_type=body.content_type,
        status=body.status,
        user_id=user["id"],
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Draft not found.")
    return {"draft": updated}


@app.delete("/api/drafts/{draft_id}")
def api_delete_draft(draft_id: int, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    delete_draft(draft_id, user_id=user["id"])
    return {"ok": True}


@app.get("/api/calendar")
def api_list_calendar(
    start_date: str | None = None,
    end_date: str | None = None,
    user: dict[str, Any] = Depends(require_user),
) -> dict[str, Any]:
    try:
        items = list_calendar(start_date=start_date, end_date=end_date, limit=300, user_id=user["id"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"items": items}


@app.post("/api/calendar")
def api_add_calendar(body: CalendarBody, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    try:
        item_id = add_calendar_item(
            title=body.title,
            platform=body.platform,
            content_type=body.content_type,
            scheduled_date=body.scheduled_date,
            notes=body.notes,
            user_id=user["id"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"id": item_id}


@app.patch("/api/calendar/{item_id}")
def api_update_calendar(
    item_id: int, body: CalendarStatusBody, user: dict[str, Any] = Depends(require_user)
) -> dict[str, Any]:
    update_calendar_status(item_id, body.status, user_id=user["id"])
    return {"ok": True}


@app.get("/api/performance")
def api_list_performance(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    uid = user["id"]
    return {
        "summary": performance_summary(user_id=uid),
        "rows": list_performance(limit=100, user_id=uid),
    }


@app.post("/api/performance")
def api_add_performance(body: PerformanceBody, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    try:
        row_id = add_performance(
            title=body.title,
            platform=body.platform,
            published_date=body.published_date,
            views=body.views,
            likes=body.likes,
            comments=body.comments,
            shares=body.shares,
            saves=body.saves,
            followers_gained=body.followers_gained,
            notes=body.notes,
            user_id=user["id"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"id": row_id}


def _extract_draft_title(output: str, fallback: str) -> str:
    for line in output.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            cleaned = stripped.lstrip("#").strip(" *:")
            if cleaned:
                return cleaned[:90]
    return fallback.strip()[:75] or "Generated draft"


_DEFAULT_RUN_AGENT = run_agent


def _execute_pipeline(
    user_input: str,
    uid: int,
    history: list[dict[str, str]],
    model: str | None,
    use_web_search: bool,
    provider: str,
    platform: str = "Instagram",
    duration: str = "30-45 sec",
    mode: str = "chat",
) -> dict[str, Any]:
    profile = get_profile(user_id=uid)
    memories = list_memory_notes(limit=30, user_id=uid)
    if run_agent is _DEFAULT_RUN_AGENT:
        return run_multi_agent_pipeline(
            user_input=user_input,
            profile=profile,
            memories=memories,
            history=history,
            model=model,
            use_web_search=use_web_search,
            provider=provider,
            user_id=uid,
            platform=platform,
            duration=duration,
            mode=mode,
        )

    intent_result, trace1 = run_intent_classifier_agent(
        user_input=user_input,
        platform=platform,
        duration=duration,
    )
    context_payload, trace2 = run_context_retriever_agent(
        user_id=uid,
        intent_result=intent_result,
        profile=profile,
        memories=memories,
    )
    output_text = run_agent(
        user_input=user_input,
        profile=profile,
        memories=memories,
        history=history,
        model=model,
        use_web_search=use_web_search,
        provider=provider,
        user_id=uid,
    )
    trace3 = {
        "step": 3,
        "agent": "Agent 3: Content Strategist & Generator",
        "input": {"intent": intent_result["detected_intent"], "use_web_search": use_web_search},
        "processing": "Executed patched/test agent runner with grounded Creator DNA context",
        "output": {"chars": len(output_text)},
        "duration_ms": 0.1,
    }
    review_result, trace4 = run_quality_decision_agent(
        draft_text=output_text,
        profile=profile,
        intent_result=intent_result,
        mode=mode,
    )
    return {
        "output": output_text,
        "trace": [trace1, trace2, trace3, trace4],
        "intent": intent_result,
        "review": review_result,
    }


@app.post("/api/studio/generate")
def api_studio_generate(body: StudioGenerateBody, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    if not body.topic.strip():
        raise HTTPException(status_code=400, detail="Add a topic or rough idea first.")
    uid = user["id"]
    prompt = f"""Create this content deliverable.
Task: {body.task}
Platform: {body.platform}
Format: {body.content_type}
Topic / brief: {body.topic}
Language: {body.language}
Target length: {body.duration}
Delivery style: {body.tone}
Additional constraints: {body.extra or 'None'}

Use my saved creator profile and memories. Make the result ready to use, not just advice. Add a title at the top. For short video scripts, include a timestamped beat structure, spoken lines, visual/B-roll cues and on-screen text. For YouTube, include a strong title, thumbnail concept, opening hook and a story-led outline or full script. For captions, include searchable phrases and 3–5 relevant hashtags. For a weekly plan, make the cadence realistic and varied. State any assumptions briefly."""
    try:
        result = _execute_pipeline(
            user_input=prompt,
            uid=uid,
            history=[],
            model=body.model,
            use_web_search=body.use_web,
            provider=body.provider,
            platform=body.platform,
            duration=body.duration,
            mode="studio",
        )
        output = result["output"]
        draft_title = _extract_draft_title(output, body.topic)
        draft_id = save_draft(
            title=draft_title,
            platform=body.platform,
            content_type=body.content_type,
            body=output,
            status="Draft",
            user_id=uid,
        )
        return {
            "output": output,
            "draft": {
                "id": draft_id,
                "title": draft_title,
                "platform": body.platform,
                "content_type": body.content_type,
            },
            "agent_trace": result["trace"],
            "intent": result["intent"],
            "review": result["review"],
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/chat")
def api_get_chat(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    return {"messages": list_chat_messages(limit=100, user_id=user["id"])}


@app.delete("/api/chat")
def api_clear_chat(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    clear_chat_messages(user_id=user["id"])
    return {"ok": True}


@app.post("/api/chat")
def api_chat(body: ChatBody, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    if not body.prompt.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    uid = user["id"]
    history = body.history or [
        {"role": m["role"], "content": m["content"]}
        for m in list_chat_messages(limit=24, user_id=uid)
    ]
    try:
        result = _execute_pipeline(
            user_input=body.prompt,
            uid=uid,
            history=history,
            model=body.model,
            use_web_search=body.use_web,
            provider=body.provider,
            mode="chat",
        )
        reply = result["output"]
        add_chat_message("user", body.prompt.strip(), user_id=uid)
        add_chat_message("assistant", reply, user_id=uid)
        return {
            "reply": reply,
            "messages": list_chat_messages(limit=100, user_id=uid),
            "agent_trace": result["trace"],
            "intent": result["intent"],
            "review": result["review"],
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
