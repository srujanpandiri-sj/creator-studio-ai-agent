from __future__ import annotations

import os
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from core.agent import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_OPENAI_MODEL,
    get_configured_keys,
    run_agent,
)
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
    delete_memory_note,
    get_profile,
    init_db,
    list_calendar,
    list_drafts,
    list_memory_notes,
    list_performance,
    performance_summary,
    save_draft,
    update_calendar_status,
    update_profile,
)

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
init_db()

PAGES = [
    "Overview",
    "Content Studio",
    "Chat Agent",
    "Content Library",
    "Publishing Calendar",
    "Performance",
    "Creator Profile",
]

SHORT_LABELS = {
    "Overview": "Overview",
    "Content Studio": "Studio",
    "Chat Agent": "Chat",
    "Content Library": "Library",
    "Publishing Calendar": "Calendar",
    "Performance": "Stats",
    "Creator Profile": "Profile",
}
SHORT_TO_FULL = {short: full for full, short in SHORT_LABELS.items()}

STATUS_STYLES = {
    "Planned": ("#93C5FD", "rgba(59, 130, 246, 0.16)"),
    "In progress": ("#FCD34D", "rgba(245, 158, 11, 0.16)"),
    "Ready": ("#6EE7B7", "rgba(16, 185, 129, 0.16)"),
    "Published": ("#C4B5FD", "rgba(139, 92, 246, 0.18)"),
    "Skipped": ("#94A3B8", "rgba(148, 163, 184, 0.16)"),
    "Draft": ("#93C5FD", "rgba(59, 130, 246, 0.16)"),
}

st.set_page_config(
    page_title="Creator Studio Agent",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown(
    """<link rel="manifest" href="/app/static/manifest.webmanifest">
<link rel="apple-touch-icon" href="/app/static/icon-192.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#0B0F19">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');
  html, body, [class*="css"] { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
  .stApp {
    background:
      radial-gradient(900px 420px at 85% -10%, rgba(124, 107, 255, 0.16), transparent 60%),
      radial-gradient(700px 360px at 10% 0%, rgba(56, 189, 248, 0.10), transparent 55%),
      #0B0F19;
  }
  header[data-testid="stHeader"] {
    background: rgba(11, 15, 25, 0.72);
    backdrop-filter: blur(10px);
  }
  #MainMenu, footer { visibility: hidden; }
  [data-testid="stHeaderActionElements"] { display: none; }
  .block-container {
    padding-top: 3.35rem;
    padding-bottom: 3.5rem;
    max-width: 1220px;
  }
  h1, h2, h3 {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    letter-spacing: -0.03em;
  }
  .hero {
    position: relative;
    padding: 1.5rem 1.7rem;
    border-radius: 22px;
    background: linear-gradient(135deg, rgba(24, 33, 58, 0.94) 0%, rgba(33, 45, 79, 0.88) 55%, rgba(65, 56, 130, 0.78) 100%);
    border: 1px solid rgba(148, 163, 184, 0.18);
    box-shadow: 0 20px 44px -24px rgba(0, 0, 0, 0.75);
    color: #F8FAFC;
    margin-bottom: 1.25rem;
  }
  .hero-kicker {
    display: inline-flex;
    align-items: center;
    gap: .4rem;
    padding: .24rem .65rem;
    border-radius: 999px;
    background: rgba(124, 107, 255, 0.18);
    border: 1px solid rgba(167, 139, 250, 0.35);
    color: #DDD6FE;
    font-size: .72rem;
    letter-spacing: .09em;
    text-transform: uppercase;
    font-weight: 700;
  }
  .hero h1 {
    color: #FFFFFF;
    font-size: 2.05rem;
    line-height: 1.14;
    margin: .6rem 0 .45rem 0;
  }
  .hero p {
    color: #CBD5E1;
    margin: 0;
    max-width: 720px;
    font-size: .96rem;
    line-height: 1.5;
  }
  .auth-showcase {
    padding: 1.8rem 1.7rem;
    border-radius: 24px;
    background: linear-gradient(155deg, rgba(20, 28, 48, 0.95) 0%, rgba(32, 42, 76, 0.88) 65%, rgba(82, 65, 168, 0.65) 100%);
    border: 1px solid rgba(148, 163, 184, 0.2);
    box-shadow: 0 24px 48px -24px rgba(0, 0, 0, 0.8);
  }
  .auth-showcase h1 {
    color: #FFFFFF;
    font-size: 2.15rem;
    line-height: 1.12;
    margin: .75rem 0 .65rem 0;
  }
  .auth-showcase p {
    color: #CBD5E1;
    font-size: .97rem;
    line-height: 1.55;
    margin-bottom: 1.2rem;
  }
  .feature-item {
    display: flex;
    align-items: flex-start;
    gap: .75rem;
    padding: .75rem .9rem;
    border-radius: 14px;
    background: rgba(11, 15, 25, 0.45);
    border: 1px solid rgba(148, 163, 184, 0.14);
    margin-bottom: .6rem;
  }
  .feature-icon { font-size: 1.15rem; line-height: 1.2; }
  .feature-title { font-weight: 600; color: #F8FAFC; font-size: .92rem; }
  .feature-desc { color: #94A3B8; font-size: .83rem; margin-top: .12rem; }
  div[data-testid="stMetric"] {
    background: rgba(19, 26, 43, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.15);
    border-top: 2px solid rgba(124, 107, 255, 0.65);
    padding: 1rem 1.05rem;
    border-radius: 16px;
    font-variant-numeric: tabular-nums;
  }
  div[data-testid="stMetricLabel"] {
    color: #94A3B8 !important;
    font-size: .82rem !important;
    font-weight: 500 !important;
  }
  div[data-testid="stMetricValue"] {
    color: #F8FAFC !important;
    font-weight: 700 !important;
  }
  div[data-testid="stForm"] {
    background: rgba(19, 26, 43, 0.62);
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-radius: 18px;
    padding: 1.15rem;
  }
  section[data-testid="stSidebar"] {
    background: #0F1524;
    border-right: 1px solid rgba(148, 163, 184, 0.12);
  }
  .user-pill {
    display: inline-flex;
    align-items: center;
    gap: .45rem;
    padding: .38rem .8rem;
    border-radius: 999px;
    background: rgba(124, 107, 255, 0.16);
    border: 1px solid rgba(124, 107, 255, 0.35);
    color: #E2E8F0;
    font-size: .84rem;
    font-weight: 600;
    margin-bottom: .5rem;
  }
  .status-badge {
    display: inline-block;
    padding: .18rem .58rem;
    border-radius: 999px;
    font-size: .74rem;
    font-weight: 600;
    letter-spacing: .01em;
  }
  .platform-chip {
    display: inline-block;
    padding: .2rem .55rem;
    border-radius: 8px;
    background: rgba(148, 163, 184, 0.12);
    color: #CBD5E1;
    font-size: .75rem;
    font-weight: 500;
    margin-right: .35rem;
  }
  .stButton button, .stDownloadButton button {
    border-radius: 12px !important;
    min-height: 44px;
    font-weight: 600 !important;
    transition: transform .12s ease, border-color .12s ease;
  }
  .stButton button:hover, .stDownloadButton button:hover { transform: translateY(-1px); }
  .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div {
    border-radius: 12px !important;
  }
  .small-note { font-size: .82rem; color: #94A3B8; margin-top: .75rem; }
  @media (max-width: 768px) {
    .block-container {
      padding-top: 3.15rem;
      padding-left: .8rem;
      padding-right: .8rem;
      padding-bottom: 4.5rem;
    }
    .hero { padding: 1.15rem 1.15rem; border-radius: 18px; }
    .hero h1 { font-size: 1.5rem; }
    .auth-showcase { padding: 1.25rem; border-radius: 18px; margin-bottom: .9rem; }
    .auth-showcase h1 { font-size: 1.55rem; }
    div[data-testid="stMetric"] { padding: .8rem .85rem; }
  }
</style>""",
    unsafe_allow_html=True,
)


def _status_badge_html(status: str) -> str:
    fg, bg = STATUS_STYLES.get(status, ("#CBD5E1", "rgba(148, 163, 184, 0.16)"))
    return f"<span class='status-badge' style='color:{fg};background:{bg};'>{status}</span>"


def _reset_workspace_state() -> None:
    st.session_state.studio_output = ""
    st.session_state.chat_history = []
    st.session_state.studio_title = "Untitled content"
    st.session_state.studio_platform = "Instagram"
    st.session_state.studio_type = "Reel"
    st.session_state.active_page = "Overview"


defaults = {
    "studio_output": "",
    "chat_history": [],
    "studio_title": "Untitled content",
    "studio_platform": "Instagram",
    "studio_type": "Reel",
    "active_page": "Overview",
    "auth_token": "",
    "library_platform_filter": "All",
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def _resolve_active_user() -> dict | None:
    token = st.session_state.get("auth_token", "")
    if not token:
        return None
    user = get_user_by_session(token)
    if user is None:
        st.session_state.auth_token = ""
        return None
    return user


def _complete_login(user: dict) -> None:
    token = create_session(user["id"])
    _reset_workspace_state()
    st.session_state.auth_token = token
    st.rerun()


def render_auth_gate() -> None:
    left, right = st.columns([1.05, 1.0], gap="large")
    with left:
        st.markdown(
            """
            <div class="auth-showcase">
              <div class="hero-kicker">🎬 Creator Studio Agent</div>
              <h1>Create smarter. Stay consistent everywhere.</h1>
              <p>Your private AI content studio across Web, Desktop, and Mobile — built to keep your brand voice, drafts, calendar, and analytics in one place.</p>
              <div class="feature-item">
                <div class="feature-icon">⚡</div>
                <div>
                  <div class="feature-title">Publish-ready scripts & hooks</div>
                  <div class="feature-desc">Generate Reels, YouTube outlines, SEO captions, and weekly plans in your natural voice.</div>
                </div>
              </div>
              <div class="feature-item">
                <div class="feature-icon">📅</div>
                <div>
                  <div class="feature-title">Library, calendar & performance</div>
                  <div class="feature-desc">Track views, saves, and follower growth so your AI agent learns what resonates.</div>
                </div>
              </div>
              <div class="feature-item">
                <div class="feature-icon">🔒</div>
                <div>
                  <div class="feature-title">Private per-creator accounts</div>
                  <div class="feature-desc">Sign in with your username, phone number, or email — just like Instagram or Snapchat.</div>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        login_tab, signup_tab = st.tabs(["Log in", "Create account"])

        with login_tab:
            with st.form("login_form"):
                st.subheader("Welcome back")
                identifier = st.text_input(
                    "Username, phone number, or email",
                    placeholder="e.g. srujan.creates, +447700900123, or you@example.com",
                )
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)
            if submitted:
                try:
                    user = authenticate_user(identifier, password)
                    _complete_login(user)
                except ValueError as exc:
                    st.error(str(exc))

        with signup_tab:
            with st.form("signup_form"):
                st.subheader("Create your studio account")
                full_name = st.text_input("Full name (optional)", placeholder="Srujan Pandiri")
                username = st.text_input("Username", placeholder="srujan.creates")
                c1, c2 = st.columns(2)
                email = c1.text_input("Email", placeholder="you@example.com")
                phone = c2.text_input("Phone number", placeholder="+447700900123")
                st.caption("Provide an email address, a phone number, or both.")
                password = st.text_input(
                    "Password",
                    type="password",
                    help="At least 8 characters with at least one letter and one number.",
                )
                confirm = st.text_input("Confirm password", type="password")
                created = st.form_submit_button("Create account", type="primary", use_container_width=True)
            if created:
                if password != confirm:
                    st.error("Passwords do not match.")
                else:
                    try:
                        user = register_user(
                            username=username,
                            password=password,
                            email=email,
                            phone=phone,
                            full_name=full_name,
                        )
                        _complete_login(user)
                    except ValueError as exc:
                        st.error(str(exc))

        st.caption("📱 Mobile: Share → Add to Home Screen · 💻 Desktop: run `python desktop_app.py`")


current_user = _resolve_active_user()
if current_user is None:
    render_auth_gate()
    st.stop()

USER_ID = int(current_user["id"])


def call_agent(prompt: str, history: list[dict[str, str]] | None = None, use_web: bool = False) -> str:
    return run_agent(
        user_input=prompt,
        profile=get_profile(user_id=USER_ID),
        memories=list_memory_notes(limit=30, user_id=USER_ID),
        history=history or [],
        model=st.session_state.get("model_name"),
        use_web_search=use_web,
        provider=st.session_state.get("provider_choice", "auto"),
        user_id=USER_ID,
    )


def show_header(kicker: str, title: str, description: str) -> None:
    st.markdown(
        f'<div class="hero"><div class="hero-kicker">{kicker}</div><h1>{title}</h1><p>{description}</p></div>',
        unsafe_allow_html=True,
    )


def _go_to(page_name: str) -> None:
    st.session_state.active_page = page_name


def render_overview() -> None:
    profile = get_profile(user_id=USER_ID)
    display_name = profile.get("creator_name") or f"@{current_user['username']}"
    show_header(
        f"Welcome back · @{current_user['username']}",
        f"{display_name}'s Command Centre",
        "Jump straight into creating scripts, brainstorming with your AI strategist, or planning this week's drops.",
    )
    drafts = list_drafts(limit=500, user_id=USER_ID)
    upcoming = [
        item
        for item in list_calendar(start_date=date.today().isoformat(), limit=100, user_id=USER_ID)
        if item["status"] != "Published"
    ]
    metrics = performance_summary(user_id=USER_ID)

    a, b, c, d = st.columns(4)
    a.metric("Drafts", len(drafts))
    b.metric("Scheduled", len(upcoming))
    c.metric("Total views", f'{metrics["views"]:,}')
    d.metric("Followers +", f'{metrics["followers_gained"]:,}')

    st.markdown("##### Quick launch")
    q1, q2, q3, q4 = st.columns(4)
    q1.button("⚡ New Script", on_click=_go_to, args=("Content Studio",), use_container_width=True, type="primary")
    q2.button("💬 Chat Agent", on_click=_go_to, args=("Chat Agent",), use_container_width=True)
    q3.button("📅 Schedule", on_click=_go_to, args=("Publishing Calendar",), use_container_width=True)
    q4.button("📊 Log Stats", on_click=_go_to, args=("Performance",), use_container_width=True)

    left, right = st.columns([1.15, .85], gap="large")
    with left:
        st.subheader("Creator workflow")
        suggestions = [
            ("01", "Capture the raw idea", "Drop one honest observation into Content Studio — even one messy sentence works."),
            ("02", "Lock in your cadence", "Schedule finished drafts in Publishing Calendar so ideas turn into consistent uploads."),
            ("03", "Feed back real numbers", "Log views, saves, and shares so your AI partner spots what actually grows your audience."),
        ]
        for num, title, desc in suggestions:
            with st.container(border=True):
                st.markdown(f"**{num} · {title}**")
                st.caption(desc)
    with right:
        st.subheader("Coming up next")
        if upcoming:
            for item in upcoming[:5]:
                with st.container(border=True):
                    st.markdown(
                        f"**{item['title']}** &nbsp; {_status_badge_html(item['status'])}",
                        unsafe_allow_html=True,
                    )
                    st.caption(f"{item['scheduled_date']} · {item['platform']} · {item['content_type']}")
        else:
            st.info("Your calendar is clear. Click **Schedule** above to plan your next upload.")
    st.markdown(
        f"<div class='small-note'>Private workspace for @{current_user['username']} · Model: {st.session_state.get('model_name', DEFAULT_GEMINI_MODEL)}</div>",
        unsafe_allow_html=True,
    )


def _apply_studio_preset(task: str, platform: str, content_type: str, duration: str, tone: str) -> None:
    st.session_state.studio_form_task = task
    st.session_state.studio_form_platform = platform
    st.session_state.studio_form_type = content_type
    st.session_state.studio_form_duration = duration
    st.session_state.studio_form_tone = tone


def render_studio() -> None:
    show_header(
        "Content studio",
        "From rough thought to publish-ready.",
        "Pick a preset or customize your brief, then generate structured scripts, hooks, captions, or weekly plans.",
    )
    st.caption("Quick presets")
    p1, p2, p3, p4 = st.columns(4)
    p1.button(
        "🎬 Reel Script",
        on_click=_apply_studio_preset,
        args=("Write an Instagram Reel script", "Instagram", "Reel", "30–45 seconds", "Storytelling"),
        use_container_width=True,
    )
    p2.button(
        "📺 YouTube",
        on_click=_apply_studio_preset,
        args=("Write a YouTube video plan/script", "YouTube", "Long-form video", "8–12 minutes", "Storytelling"),
        use_container_width=True,
    )
    p3.button(
        "✍️ Captions",
        on_click=_apply_studio_preset,
        args=("Write a caption + SEO keywords", "Instagram", "Caption", "Flexible", "Direct and punchy"),
        use_container_width=True,
    )
    p4.button(
        "🗓️ Weekly Plan",
        on_click=_apply_studio_preset,
        args=("Build a weekly content plan", "Instagram", "Other", "Flexible", "Use my saved voice"),
        use_container_width=True,
    )

    task_options = [
        "Generate content ideas",
        "Write an Instagram Reel script",
        "Write a YouTube video plan/script",
        "Write a caption + SEO keywords",
        "Repurpose existing content",
        "Build a weekly content plan",
        "Review and improve my idea",
    ]
    platform_options = ["Instagram", "YouTube", "TikTok", "Other"]
    type_options = ["Reel", "Short", "Long-form video", "Carousel", "Story", "Caption", "Script", "Other"]
    duration_options = ["15–30 seconds", "30–45 seconds", "45–60 seconds", "60–90 seconds", "5–8 minutes", "8–12 minutes", "Flexible"]
    tone_options = ["Use my saved voice", "Storytelling", "Funny and relatable", "Cinematic and emotional", "Educational", "Direct and punchy"]

    with st.form("studio_form"):
        c1, c2, c3 = st.columns(3)
        task = c1.selectbox("What are we creating?", task_options, key="studio_form_task")
        platform = c2.selectbox("Primary platform", platform_options, key="studio_form_platform")
        content_type = c3.selectbox("Content format", type_options, key="studio_form_type")
        topic = st.text_area(
            "Your topic, story or rough idea",
            placeholder="Example: I moved to London for my master's and realised discipline matters more than motivation…",
            height=115,
        )
        c4, c5, c6 = st.columns(3)
        language = c4.selectbox(
            "Language",
            ["Use my saved brand language", "Telugu-English mix", "Telugu", "English", "Other / specify in brief"],
        )
        duration = c5.selectbox("Target length", duration_options, key="studio_form_duration")
        tone = c6.selectbox("Delivery style", tone_options, key="studio_form_tone")
        extra = st.text_area(
            "Must-include points, CTA or constraints (optional)",
            placeholder="Mention the lesson, include a question at the end, avoid sounding preachy…",
            height=75,
        )
        use_web = st.checkbox(
            "Research current trends / references on the web",
            value=False,
            help="Uses web search during generation when supported by your provider tier.",
        )
        submitted = st.form_submit_button("✨ Create with AI", type="primary", use_container_width=True)

    if submitted:
        if not topic.strip():
            st.warning("Add a topic or rough idea first. Even one sentence is enough.")
        else:
            prompt = f"""Create this content deliverable.
Task: {task}
Platform: {platform}
Format: {content_type}
Topic / brief: {topic}
Language: {language}
Target length: {duration}
Delivery style: {tone}
Additional constraints: {extra or 'None'}

Use my saved creator profile and memories. Make the result ready to use, not just advice. Add a title at the top. For short video scripts, include a timestamped beat structure, spoken lines, visual/B-roll cues and on-screen text. For YouTube, include a strong title, thumbnail concept, opening hook and a story-led outline or full script. For captions, include searchable phrases and 3–5 relevant hashtags. For a weekly plan, make the cadence realistic and varied. State any assumptions briefly."""
            try:
                with st.spinner("Crafting your draft…"):
                    result = call_agent(prompt, use_web=use_web)
                st.session_state.studio_output = result
                st.session_state.studio_title = topic.strip()[:75]
                st.session_state.studio_platform = platform
                st.session_state.studio_type = content_type
            except Exception as exc:
                st.error(f"The agent couldn't complete this request: {exc}")
                st.caption("Check your API key, model access, and internet connection, then try again.")

    if st.session_state.studio_output:
        words = len(st.session_state.studio_output.split())
        est_sec = max(10, round(words / 2.3))
        st.divider()
        head_l, head_r = st.columns([3, 1])
        head_l.subheader("Your generated draft")
        head_r.caption(f"📝 {words} words · ~{est_sec}s read")
        with st.container(border=True):
            st.markdown(st.session_state.studio_output)

        with st.expander("Save to library or add to calendar", expanded=True):
            title = st.text_input("Draft title", value=st.session_state.studio_title, key="save_studio_title")
            c1, c2 = st.columns(2)
            save_platform = c1.selectbox(
                "Platform",
                platform_options,
                index=platform_options.index(st.session_state.studio_platform) if st.session_state.studio_platform in platform_options else 0,
                key="save_studio_platform",
            )
            save_type = c2.selectbox(
                "Format",
                type_options,
                index=type_options.index(st.session_state.studio_type) if st.session_state.studio_type in type_options else 0,
                key="save_studio_type",
            )
            c3, c4, c5 = st.columns(3)
            with c3:
                if st.button("💾 Save draft", type="primary", use_container_width=True):
                    draft_id = save_draft(title, save_platform, save_type, st.session_state.studio_output, user_id=USER_ID)
                    st.success(f"Saved as draft #{draft_id}.")
            with c4:
                if st.button("📅 Schedule tomorrow", use_container_width=True):
                    sched_type = save_type if save_type in ["Reel", "Short", "Long-form video", "Carousel", "Story", "Other"] else "Other"
                    add_calendar_item(
                        title,
                        save_platform,
                        sched_type,
                        (date.today() + timedelta(days=1)).isoformat(),
                        notes="Created in Content Studio",
                        user_id=USER_ID,
                    )
                    st.success("Added to tomorrow's calendar.")
            with c5:
                st.download_button(
                    "⬇️ Export .md",
                    data=st.session_state.studio_output,
                    file_name="creator_draft.md",
                    mime="text/markdown",
                    use_container_width=True,
                )


def _send_chat_prompt(prompt: str) -> None:
    previous = list(st.session_state.chat_history)
    st.session_state.chat_history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Thinking with your creator workspace…"):
                answer = call_agent(
                    prompt,
                    history=previous,
                    use_web=st.session_state.get("web_research_default", False),
                )
            st.markdown(answer)
            st.session_state.chat_history.append({"role": "assistant", "content": answer})
        except Exception as exc:
            st.error(str(exc))
            st.caption("Check your API key and model setting, then try again.")


def render_chat() -> None:
    show_header(
        "Agent workspace",
        "Your creative strategist, always on.",
        "Brainstorm hooks, audit past drafts, plan your calendar, or ask about your performance data.",
    )
    if st.session_state.chat_history:
        _, clear_col = st.columns([5, 1])
        if clear_col.button("🗑️ Clear chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()
    else:
        st.caption("Try a quick starter")
        s1, s2, s3 = st.columns(3)
        starter = None
        if s1.button("🎬 3 Reel Hooks", use_container_width=True):
            starter = "Give me 3 strong Instagram Reel hook ideas tailored to my creator profile."
        if s2.button("📅 Weekly Plan", use_container_width=True):
            starter = "Check my content calendar and suggest a realistic 5-post plan for this week."
        if s3.button("📊 Audit Metrics", use_container_width=True):
            starter = "Check my performance summary and tell me what content angles to double down on."
        if starter:
            _send_chat_prompt(starter)
            st.rerun()

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask your creator agent…")
    if prompt:
        _send_chat_prompt(prompt)


def render_library() -> None:
    show_header(
        "Content library",
        "Your creative vault.",
        "Filter, search, revisit, and export your saved scripts and captions.",
    )
    f1, f2 = st.columns([2, 1.4])
    query = f1.text_input("Search drafts", placeholder="Search by title, keyword, or topic…")
    plat_filter = f2.segmented_control(
        "Platform",
        ["All", "Instagram", "YouTube", "TikTok", "Other"],
        default=st.session_state.get("library_platform_filter", "All"),
    )
    if plat_filter:
        st.session_state.library_platform_filter = plat_filter
    active_filter = st.session_state.library_platform_filter

    drafts = list_drafts(query=query, limit=150, user_id=USER_ID)
    if active_filter != "All":
        drafts = [d for d in drafts if d["platform"] == active_filter]

    st.caption(f"{len(drafts)} draft(s) shown")
    if not drafts:
        st.info("No matching drafts yet. Generate a draft in **Content Studio** and click **Save draft**.")
    for draft in drafts:
        words = len(draft["body"].split())
        with st.expander(f"{draft['title']} · {draft['platform']} · {draft['content_type']} (#{draft['id']})"):
            st.markdown(
                f"{_status_badge_html(draft['status'])} &nbsp; <span class='platform-chip'>{draft['platform']}</span>"
                f"<span class='platform-chip'>{draft['content_type']}</span>"
                f"<span class='platform-chip'>{words} words</span>",
                unsafe_allow_html=True,
            )
            st.caption(f"Created {draft['created_at']}")
            st.markdown(draft["body"])
            col1, col2 = st.columns(2)
            col1.download_button(
                "⬇️ Download Markdown",
                data=draft["body"],
                file_name=f"draft_{draft['id']}.md",
                mime="text/markdown",
                key=f"download_draft_{draft['id']}",
                use_container_width=True,
            )
            if col2.button("🗑️ Delete draft", key=f"delete_draft_{draft['id']}", use_container_width=True):
                delete_draft(int(draft["id"]), user_id=USER_ID)
                st.rerun()


def render_calendar() -> None:
    show_header(
        "Publishing calendar",
        "Turn ideas into a reliable schedule.",
        "Plan publish dates and track production status from Planned to Published.",
    )
    with st.form("calendar_add_form"):
        st.subheader("Schedule a content slot")
        title = st.text_input("Post / video title", placeholder="The habit that changed my mornings")
        c1, c2, c3 = st.columns(3)
        platform = c1.selectbox("Platform", ["Instagram", "YouTube", "TikTok", "Other"], key="calendar_platform")
        content_type = c2.selectbox(
            "Format", ["Reel", "Short", "Long-form video", "Carousel", "Story", "Other"], key="calendar_type"
        )
        scheduled_date = c3.date_input("Publish date", value=date.today() + timedelta(days=1))
        notes = st.text_input("Production notes (optional)", placeholder="Film after class; pair with saved library draft")
        add = st.form_submit_button("📅 Add to calendar", type="primary", use_container_width=True)
    if add:
        add_calendar_item(title, platform, content_type, scheduled_date.isoformat(), notes=notes, user_id=USER_ID)
        st.success("Added to your publishing calendar.")

    st.divider()
    left, right = st.columns(2)
    start = left.date_input("Show from", value=date.today() - timedelta(days=7), key="cal_start")
    end = right.date_input("Show until", value=date.today() + timedelta(days=30), key="cal_end")
    if start > end:
        st.warning("The start date must be before the end date.")
        return

    items = list_calendar(start.isoformat(), end.isoformat(), limit=300, user_id=USER_ID)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Planned", sum(1 for i in items if i["status"] == "Planned"))
    m2.metric("In progress", sum(1 for i in items if i["status"] == "In progress"))
    m3.metric("Ready", sum(1 for i in items if i["status"] == "Ready"))
    m4.metric("Published", sum(1 for i in items if i["status"] == "Published"))

    if not items:
        st.info("Nothing scheduled in this date range yet.")
    for item in items:
        with st.container(border=True):
            c1, c2, c3 = st.columns([2.1, 1, 1])
            with c1:
                st.markdown(
                    f"**{item['scheduled_date']} · {item['title']}** &nbsp; {_status_badge_html(item['status'])}",
                    unsafe_allow_html=True,
                )
                st.caption(f"{item['platform']} · {item['content_type']}")
                if item["notes"]:
                    st.caption(item["notes"])
            with c2:
                status_options = ["Planned", "In progress", "Ready", "Published", "Skipped"]
                selected = st.selectbox(
                    "Status",
                    status_options,
                    index=status_options.index(item["status"]) if item["status"] in status_options else 0,
                    key=f"calendar_status_{item['id']}",
                    label_visibility="collapsed",
                )
            with c3:
                if st.button("Update", key=f"calendar_update_{item['id']}", use_container_width=True):
                    update_calendar_status(int(item["id"]), selected, user_id=USER_ID)
                    st.rerun()


def render_performance() -> None:
    show_header(
        "Performance tracker",
        "Measure what actually earns attention.",
        "Log post results so your AI strategist can spot winning formats and double down on what works.",
    )
    summary = performance_summary(user_id=USER_ID)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Posts tracked", summary["posts"])
    c2.metric("Total views", f'{summary["views"]:,}')
    c3.metric("Engagement / views", f'{summary["engagement_rate_by_views"]}%')
    c4.metric("Followers gained", f'{summary["followers_gained"]:,}')
    if summary["best_post"]:
        st.success(f"🏆 Top post: **{summary['best_post']['title']}** · {summary['best_post']['views']:,} views")

    rows = list_performance(limit=100, user_id=USER_ID)
    if rows:
        df = pd.DataFrame(rows)
        platform_views = df.groupby("platform", as_index=True)["views"].sum()
        st.subheader("Views by platform")
        st.bar_chart(platform_views)

    with st.form("performance_form"):
        st.subheader("Log a published post")
        title = st.text_input("Post title")
        c1, c2 = st.columns(2)
        platform = c1.selectbox("Platform", ["Instagram", "YouTube", "TikTok", "Other"], key="perf_platform")
        published_date = c2.date_input("Published date", value=date.today(), key="perf_date")
        cols = st.columns(3)
        views = cols[0].number_input("Views", min_value=0, step=100)
        likes = cols[1].number_input("Likes", min_value=0, step=10)
        comments = cols[2].number_input("Comments", min_value=0, step=1)
        cols2 = st.columns(3)
        shares = cols2[0].number_input("Shares", min_value=0, step=1)
        saves = cols2[1].number_input("Saves", min_value=0, step=1)
        followers = cols2[2].number_input("Followers gained", min_value=0, step=1)
        notes = st.text_input("What did you notice? (optional)", placeholder="Strong hook; posted at 7pm; topic got saves")
        submit = st.form_submit_button("📊 Save performance", type="primary", use_container_width=True)
    if submit:
        add_performance(
            title,
            platform,
            published_date.isoformat(),
            int(views),
            int(likes),
            int(comments),
            int(shares),
            int(saves),
            int(followers),
            notes,
            user_id=USER_ID,
        )
        st.success("Performance saved.")
        st.rerun()

    st.subheader("Recent posts")
    if rows:
        st.dataframe(
            [
                {
                    "Date": r["published_date"],
                    "Title": r["title"],
                    "Platform": r["platform"],
                    "Views": r["views"],
                    "Likes": r["likes"],
                    "Comments": r["comments"],
                    "Shares": r["shares"],
                    "Saves": r["saves"],
                    "Followers +": r["followers_gained"],
                }
                for r in rows
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.caption("Your performance log is empty. Log your first post above to unlock platform analytics.")


def render_profile() -> None:
    show_header(
        "Creator DNA & account",
        "Shape your brand voice and security.",
        "Everything your AI agent needs to sound like you — plus your personal login settings.",
    )
    dna_tab, memory_tab, security_tab = st.tabs(["Creator DNA", "Long-term Memory", "Account & Security"])

    with dna_tab:
        p = get_profile(user_id=USER_ID)
        with st.form("profile_form"):
            creator_name = st.text_input("Creator / brand name", value=p["creator_name"])
            audience = st.text_input("Target audience", value=p["audience"])
            platforms = st.multiselect(
                "Main platforms",
                ["Instagram", "YouTube", "TikTok", "LinkedIn", "Other"],
                default=[x for x in p["platforms"] if x in ["Instagram", "YouTube", "TikTok", "LinkedIn", "Other"]],
            )
            language = st.text_input("Language style", value=p["primary_language"])
            pillars = st.text_area("Content pillars (one per line)", value="\n".join(p["content_pillars"]), height=105)
            voice = st.text_area("Brand voice", value=p["voice"], height=90)
            goal = st.text_input("Posting goal", value=p["posting_goal"])
            audience_problem = st.text_input("What problem do you help your audience with?", value=p["audience_problem"])
            avoid = st.text_area("What should the agent avoid?", value=p["avoid"], height=70)
            brand_notes = st.text_area("Extra brand notes", value=p["brand_notes"], height=90)
            save = st.form_submit_button("Save creator profile", type="primary", use_container_width=True)
        if save:
            update_profile(
                {
                    "creator_name": creator_name,
                    "audience": audience,
                    "platforms": platforms,
                    "primary_language": language,
                    "content_pillars": [x.strip() for x in pillars.splitlines() if x.strip()],
                    "voice": voice,
                    "posting_goal": goal,
                    "audience_problem": audience_problem,
                    "avoid": avoid,
                    "brand_notes": brand_notes,
                },
                user_id=USER_ID,
            )
            st.success("Creator profile updated. New generations will use it.")
            st.rerun()

    with memory_tab:
        st.caption("Save preferences and lessons that carry into future sessions. Avoid storing sensitive personal data.")
        with st.form("memory_form"):
            category = st.selectbox(
                "Memory type", ["Creator preference", "Audience insight", "Brand rule", "Workflow", "Content lesson"]
            )
            note = st.text_area(
                "What should the agent remember?",
                placeholder="My audience responds best to honest stories with one practical takeaway.",
            )
            add = st.form_submit_button("Save memory", type="primary", use_container_width=True)
        if add:
            if note.strip():
                add_memory_note(note, category, user_id=USER_ID)
                st.success("Memory saved.")
                st.rerun()
            else:
                st.warning("Write a note first.")
        memories = list_memory_notes(limit=100, user_id=USER_ID)
        if memories:
            for memory in memories:
                with st.container(border=True):
                    col1, col2 = st.columns([5, 1])
                    col1.markdown(f"**{memory['category']}** · {memory['note']}")
                    col1.caption(memory["created_at"])
                    if col2.button("Remove", key=f"memory_remove_{memory['id']}", use_container_width=True):
                        delete_memory_note(int(memory["id"]), user_id=USER_ID)
                        st.rerun()
        else:
            st.caption("No saved memory notes yet.")

    with security_tab:
        st.markdown(f"<div class='user-pill'>👤 @{current_user['username']}</div>", unsafe_allow_html=True)
        with st.form("account_security_form"):
            c1, c2 = st.columns(2)
            new_email = c1.text_input("Email", value=current_user["email"])
            new_phone = c2.text_input("Phone number", value=current_user["phone"])
            current_password = st.text_input("Current password (required to save changes)", type="password")
            new_password = st.text_input("New password (leave blank to keep current)", type="password")
            save_acct = st.form_submit_button("Update account", type="primary", use_container_width=True)
        if save_acct:
            try:
                update_account_credentials(
                    user_id=USER_ID,
                    current_password=current_password,
                    new_email=new_email,
                    new_phone=new_phone,
                    new_password=new_password,
                )
                st.success("Account settings updated.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))


def _sync_from_sidebar() -> None:
    st.session_state.active_page = st.session_state.sidebar_nav


def _sync_from_top() -> None:
    chosen = st.session_state.get("top_nav")
    if chosen in SHORT_TO_FULL:
        st.session_state.active_page = SHORT_TO_FULL[chosen]


st.session_state.sidebar_nav = st.session_state.active_page
st.session_state.top_nav = SHORT_LABELS[st.session_state.active_page]

with st.sidebar:
    st.markdown("### 🎬 Creator Studio")
    st.caption("Personal AI content workspace")
    st.markdown(f"<div class='user-pill'>👤 @{current_user['username']}</div>", unsafe_allow_html=True)
    if st.button("Log out", use_container_width=True):
        revoke_session(st.session_state.auth_token)
        st.session_state.auth_token = ""
        _reset_workspace_state()
        st.rerun()

    st.divider()
    st.radio(
        "Workspace",
        PAGES,
        key="sidebar_nav",
        on_change=_sync_from_sidebar,
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("**Agent settings**")
    provider_label = st.selectbox("AI provider", ["Auto", "Gemini", "OpenAI"])
    provider_choice = provider_label.lower()
    gemini_key, openai_key = get_configured_keys()
    active_provider = provider_choice
    if active_provider == "auto":
        active_provider = "gemini" if gemini_key else ("openai" if openai_key else "gemini")

    default_model = (
        os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        if active_provider == "gemini"
        else os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL)
    )
    if st.session_state.get("last_active_provider") != active_provider:
        st.session_state.model_input = default_model
        st.session_state.last_active_provider = active_provider

    model_name = st.text_input(
        "Model",
        key="model_input",
        help="Examples: gemini-3.5-flash, gemini-flash-latest, gpt-5.4",
    )
    st.session_state.provider_choice = provider_choice
    st.session_state.model_name = model_name.strip() or default_model
    web_default = st.checkbox("Enable web research in Chat", value=False)
    st.session_state.web_research_default = web_default
    if provider_choice == "gemini" and gemini_key:
        st.success("Gemini API key detected", icon="🔐")
    elif provider_choice == "openai" and openai_key:
        st.success("OpenAI API key detected", icon="🔐")
    elif provider_choice == "auto" and (gemini_key or openai_key):
        if gemini_key and openai_key:
            st.success("Gemini & OpenAI keys detected", icon="🔐")
        elif gemini_key:
            st.success("Gemini API key detected", icon="🔐")
        else:
            st.success("OpenAI API key detected", icon="🔐")
    else:
        st.warning("API key not set", icon="🔑")
        st.caption("Add GEMINI_API_KEY or OPENAI_API_KEY to your .env file, then restart the app.")
    st.divider()
    st.caption("Private per-user workspace · Mobile PWA & Desktop ready")

# Clean single-row top navigation bar for fast desktop & mobile switching
st.segmented_control(
    "Navigate",
    list(SHORT_LABELS.values()),
    key="top_nav",
    on_change=_sync_from_top,
    label_visibility="collapsed",
)

page = st.session_state.active_page
if page == "Overview":
    render_overview()
elif page == "Content Studio":
    render_studio()
elif page == "Chat Agent":
    render_chat()
elif page == "Content Library":
    render_library()
elif page == "Publishing Calendar":
    render_calendar()
elif page == "Performance":
    render_performance()
elif page == "Creator Profile":
    render_profile()
