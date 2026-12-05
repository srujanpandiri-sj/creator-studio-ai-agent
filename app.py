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
from core.motion import (
    load_static_data_uri,
    render_apple_keynote_stage,
    render_overview_motion_banner,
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
    "Planned": ("#0071E3", "rgba(0, 113, 227, 0.10)"),
    "In progress": ("#B25000", "rgba(245, 158, 11, 0.14)"),
    "Ready": ("#007D4B", "rgba(16, 185, 129, 0.13)"),
    "Published": ("#1D1D1F", "rgba(29, 29, 31, 0.08)"),
    "Skipped": ("#6E6E73", "rgba(110, 110, 115, 0.12)"),
    "Draft": ("#0071E3", "rgba(0, 113, 227, 0.10)"),
}

st.set_page_config(
    page_title="Creator Studio",
    page_icon="",
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown(
    """<link rel="manifest" href="/app/static/manifest.webmanifest">
<link rel="apple-touch-icon" href="/app/static/icon-192.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="theme-color" content="#F5F5F7">
<style>
  html, body, [class*="css"] {
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display", "Helvetica Neue", Arial, sans-serif;
    color: #1D1D1F;
    -webkit-font-smoothing: antialiased;
    scroll-behavior: smooth;
  }
  .stApp {
    background-color: #FFFFFF;
  }
  header[data-testid="stHeader"] {
    background: rgba(255, 255, 255, 0.80);
    backdrop-filter: saturate(180%) blur(20px);
    border-bottom: 1px solid rgba(0, 0, 0, 0.06);
  }
  #MainMenu, footer { visibility: hidden; }
  [data-testid="stHeaderActionElements"] { display: none; }
  .block-container {
    padding-top: 3.6rem;
    padding-bottom: 4.5rem;
    max-width: 1080px;
  }
  h1, h2, h3, h4, h5 {
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Helvetica Neue", Arial, sans-serif !important;
    color: #1D1D1F !important;
    letter-spacing: -0.025em;
    font-weight: 600 !important;
  }
  @keyframes appleReveal {
    from { opacity: 0; transform: translateY(18px) scale(0.985); }
    to { opacity: 1; transform: translateY(0) scale(1); }
  }
  @keyframes appleScrollReveal {
    from { opacity: 0.15; transform: translateY(38px) scale(0.95); }
    to { opacity: 1; transform: translateY(0) scale(1); }
  }
  @keyframes appleFloatSlow {
    0%, 100% { transform: translate3d(0, 0px, 0); }
    50% { transform: translate3d(0, -12px, 0); }
  }
  @keyframes appleSpecular {
    0% { transform: translateX(-120%) skewX(-18deg); }
    100% { transform: translateX(240%) skewX(-18deg); }
  }
  @keyframes appleOrbSpin {
    0% { transform: rotate(0deg) scale(1); }
    50% { transform: rotate(180deg) scale(1.06); }
    100% { transform: rotate(360deg) scale(1); }
  }
  @keyframes appleEqBar {
    0%, 100% { transform: scaleY(0.35); opacity: 0.6; }
    50% { transform: scaleY(1); opacity: 1; }
  }
  /* Apple Pro dark showcase banner */
  .apple-hero {
    position: relative;
    overflow: hidden;
    padding: 2.1rem 2.2rem;
    border-radius: 26px;
    background: linear-gradient(135deg, #000000 0%, #141416 65%, #1C2333 100%);
    color: #F5F5F7;
    margin-bottom: 1.5rem;
    border: 1px solid rgba(0, 0, 0, 0.12);
    animation: appleReveal 0.65s cubic-bezier(0.22, 1, 0.36, 1) both;
  }
  .apple-hero::after {
    content: "";
    position: absolute;
    inset: 0;
    width: 45%;
    background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.07), transparent);
    pointer-events: none;
    animation: appleSpecular 7s ease-in-out infinite;
  }
  .apple-hero-orb {
    position: absolute;
    right: -40px;
    top: -55px;
    width: 240px;
    height: 240px;
    border-radius: 50%;
    background: radial-gradient(circle at 35% 35%, rgba(41, 151, 255, 0.35), rgba(94, 92, 230, 0.12) 55%, transparent 72%);
    filter: blur(8px);
    pointer-events: none;
    animation: appleOrbSpin 14s linear infinite;
  }
  .apple-kicker {
    color: #2997FF;
    font-size: .78rem;
    font-weight: 600;
    letter-spacing: .04em;
    text-transform: uppercase;
  }
  .apple-hero h1 {
    color: #F5F5F7 !important;
    font-size: 2.35rem;
    line-height: 1.08;
    font-weight: 600 !important;
    letter-spacing: -0.035em;
    margin: .45rem 0 .55rem 0;
  }
  .apple-hero p {
    color: #A1A1A6;
    font-size: 1.02rem;
    line-height: 1.48;
    margin: 0;
    max-width: 660px;
  }
  /* Apple Auth Bento */
  .apple-auth-hero {
    position: relative;
    overflow: hidden;
    padding: 2.3rem 2.1rem;
    border-radius: 28px;
    background: linear-gradient(180deg, #000000 0%, #1D1D1F 100%);
    color: #F5F5F7;
    animation: appleReveal 0.65s cubic-bezier(0.22, 1, 0.36, 1) both;
  }
  .apple-auth-hero h1 {
    color: #F5F5F7 !important;
    font-size: 2.5rem;
    line-height: 1.07;
    letter-spacing: -0.038em;
    margin: .5rem 0 .65rem 0;
  }
  .apple-auth-hero p {
    color: #A1A1A6;
    font-size: 1.02rem;
    line-height: 1.5;
    margin-bottom: 1.5rem;
  }
  .apple-spec-row {
    padding: .95rem 1.05rem;
    border-radius: 16px;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.08);
    margin-bottom: .65rem;
    transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1), background 0.25s ease;
  }
  .apple-spec-row:hover {
    transform: translateY(-2px);
    background: rgba(255, 255, 255, 0.10);
  }
  .apple-spec-title {
    color: #F5F5F7;
    font-weight: 600;
    font-size: .94rem;
  }
  .apple-spec-desc {
    color: #A1A1A6;
    font-size: .84rem;
    margin-top: .18rem;
    line-height: 1.4;
  }
  /* Apple Scroll-Triggered Editorial Sections */
  .apple-scroll-section {
    display: grid;
    grid-template-columns: 1fr 1fr;
    align-items: center;
    gap: 2rem;
    padding: 2.4rem 2.2rem;
    border-radius: 28px;
    margin-top: 1.25rem;
    overflow: hidden;
    animation: appleReveal 0.7s cubic-bezier(0.22, 1, 0.36, 1) both;
  }
  @supports (animation-timeline: view()) {
    .apple-scroll-section {
      animation: appleScrollReveal linear both;
      animation-timeline: view();
      animation-range: entry 5% cover 30%;
    }
  }
  .apple-section-light {
    background: #F5F5F7;
    color: #1D1D1F;
    border: 1px solid rgba(0, 0, 0, 0.05);
  }
  .apple-section-light .apple-kicker { color: #0071E3; }
  .apple-section-dark {
    background: linear-gradient(160deg, #000000 0%, #161618 100%);
    color: #F5F5F7;
    border: 1px solid rgba(0, 0, 0, 0.12);
  }
  .apple-section-dark h2 {
    color: #F5F5F7 !important;
  }
  .apple-section-title {
    font-size: 1.95rem;
    line-height: 1.1;
    letter-spacing: -0.03em;
    font-weight: 600;
    margin: .45rem 0 .65rem 0;
  }
  .apple-section-sub {
    font-size: .98rem;
    line-height: 1.55;
    color: #6E6E73;
    margin: 0;
  }
  .apple-section-dark .apple-section-sub {
    color: #A1A1A6;
  }
  .apple-float-img {
    width: 100%;
    max-height: 290px;
    object-fit: contain;
    border-radius: 18px;
    animation: appleFloatSlow 5.8s ease-in-out infinite;
    will-change: transform;
  }
  .apple-eq {
    display: inline-flex;
    align-items: flex-end;
    gap: 4px;
    height: 20px;
    margin-top: 1rem;
  }
  .apple-eq span {
    width: 4px;
    height: 18px;
    border-radius: 99px;
    background: #2997FF;
    transform-origin: bottom;
    animation: appleEqBar 1.1s ease-in-out infinite;
  }
  .apple-eq span:nth-child(2) { animation-delay: .15s; }
  .apple-eq span:nth-child(3) { animation-delay: .3s; }
  .apple-eq span:nth-child(4) { animation-delay: .45s; }
  .apple-eq span:nth-child(5) { animation-delay: .6s; }
  /* Apple Light Bento Metric Cards */
  div[data-testid="stMetric"] {
    background: #F5F5F7;
    border: 1px solid rgba(0, 0, 0, 0.04);
    padding: 1.15rem 1.2rem;
    border-radius: 20px;
    font-variant-numeric: tabular-nums;
    transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.28s ease;
    animation: appleReveal 0.55s cubic-bezier(0.22, 1, 0.36, 1) both;
  }
  div[data-testid="stMetric"]:hover {
    transform: translateY(-4px) scale(1.012);
    box-shadow: 0 18px 36px -18px rgba(0, 0, 0, 0.14);
  }
  div[data-testid="stMetricLabel"] {
    color: #6E6E73 !important;
    font-size: .82rem !important;
    font-weight: 500 !important;
  }
  div[data-testid="stMetricValue"] {
    color: #1D1D1F !important;
    font-weight: 600 !important;
    letter-spacing: -0.03em !important;
  }
  /* Forms & bordered containers */
  div[data-testid="stForm"] {
    background: #F5F5F7;
    border: 1px solid rgba(0, 0, 0, 0.06);
    border-radius: 22px;
    padding: 1.35rem;
    animation: appleReveal 0.55s cubic-bezier(0.22, 1, 0.36, 1) both;
  }
  div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 20px !important;
    border-color: rgba(0, 0, 0, 0.08) !important;
    background: #F5F5F7;
    transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.25s ease;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 12px 28px -18px rgba(0, 0, 0, 0.12);
  }
  section[data-testid="stSidebar"] {
    background: #F5F5F7;
    border-right: 1px solid rgba(0, 0, 0, 0.08);
  }
  /* Apple Pill Buttons */
  .stButton button, .stDownloadButton button {
    border-radius: 980px !important;
    min-height: 42px;
    font-weight: 500 !important;
    font-size: .9rem !important;
    padding: .45rem 1.15rem !important;
    transition: background-color .18s ease, transform .18s cubic-bezier(0.22, 1, 0.36, 1), box-shadow .18s ease;
  }
  .stButton button:active, .stDownloadButton button:active {
    transform: scale(0.97) !important;
  }
  .stButton button[kind="primary"] {
    background-color: #0071E3 !important;
    color: #FFFFFF !important;
    border: none !important;
    box-shadow: 0 6px 18px -6px rgba(0, 113, 227, 0.55);
  }
  .stButton button[kind="primary"]:hover {
    background-color: #0077ED !important;
    transform: translateY(-1px);
    box-shadow: 0 10px 24px -6px rgba(0, 113, 227, 0.65);
  }
  .stButton button[kind="secondary"], .stDownloadButton button {
    background-color: #F5F5F7 !important;
    color: #1D1D1F !important;
    border: 1px solid rgba(0, 0, 0, 0.09) !important;
  }
  .stButton button[kind="secondary"]:hover, .stDownloadButton button:hover {
    background-color: #E8E8ED !important;
    transform: translateY(-1px);
  }
  /* Inputs */
  .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border-color: #D2D2D7 !important;
    border-radius: 12px !important;
    color: #1D1D1F !important;
    transition: border-color .16s ease, box-shadow .16s ease;
  }
  .stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #0071E3 !important;
    box-shadow: 0 0 0 3px rgba(0, 113, 227, 0.18) !important;
  }
  /* Pills & Badges */
  .apple-user-pill {
    display: inline-flex;
    align-items: center;
    gap: .4rem;
    padding: .34rem .8rem;
    border-radius: 980px;
    background: #FFFFFF;
    border: 1px solid rgba(0, 0, 0, 0.09);
    color: #1D1D1F;
    font-size: .82rem;
    font-weight: 600;
    margin-bottom: .5rem;
  }
  .status-badge {
    display: inline-block;
    padding: .2rem .62rem;
    border-radius: 980px;
    font-size: .74rem;
    font-weight: 600;
  }
  .apple-chip {
    display: inline-block;
    padding: .2rem .6rem;
    border-radius: 980px;
    background: #E8E8ED;
    color: #1D1D1F;
    font-size: .75rem;
    font-weight: 500;
    margin-right: .35rem;
  }
  .apple-note {
    font-size: .82rem;
    color: #6E6E73;
    margin-top: .9rem;
  }
  @media (max-width: 768px) {
    .block-container {
      padding-top: 3.35rem;
      padding-left: .9rem;
      padding-right: .9rem;
      padding-bottom: 4.5rem;
    }
    .apple-hero { padding: 1.45rem 1.3rem; border-radius: 20px; }
    .apple-hero h1 { font-size: 1.7rem; }
    .apple-auth-hero { padding: 1.5rem 1.35rem; border-radius: 22px; margin-bottom: 1rem; }
    .apple-auth-hero h1 { font-size: 1.78rem; }
    .apple-scroll-section { grid-template-columns: 1fr; padding: 1.5rem 1.25rem; gap: 1rem; text-align: center; }
    .apple-section-title { font-size: 1.5rem; }
    div[data-testid="stMetric"] { padding: .85rem .9rem; border-radius: 16px; }
  }
</style>""",
    unsafe_allow_html=True,
)


def _status_badge_html(status: str) -> str:
    fg, bg = STATUS_STYLES.get(status, ("#1D1D1F", "rgba(29, 29, 31, 0.08)"))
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
            """<div class="apple-auth-hero">
  <div class="apple-kicker">Creator Studio</div>
  <h1>Think. Script. Publish.</h1>
  <p>A personal AI workspace designed with clarity. Keep your brand voice, drafts, schedule, and performance insights synchronized across Web, Desktop, and Mobile.</p>
  <div class="apple-spec-row">
    <div class="apple-spec-title">Precision Content Studio</div>
    <div class="apple-spec-desc">Generate structured Reels, YouTube outlines, SEO captions, and weekly plans tailored to your voice.</div>
  </div>
  <div class="apple-spec-row">
    <div class="apple-spec-title">Unified Library &amp; Calendar</div>
    <div class="apple-spec-desc">Move seamlessly from raw ideas to scheduled drops and real engagement tracking.</div>
  </div>
  <div class="apple-spec-row">
    <div class="apple-spec-title">Private Creator Account</div>
    <div class="apple-spec-desc">Sign in with your username, phone number, or email and a unique password.</div>
  </div>
</div>""",
            unsafe_allow_html=True,
        )

    with right:
        login_tab, signup_tab = st.tabs(["Sign in", "Create account"])

        with login_tab:
            with st.form("login_form"):
                st.subheader("Sign in to Creator Studio")
                identifier = st.text_input(
                    "Username, phone number, or email",
                    placeholder="srujan.creates, +447700900123, or name@example.com",
                )
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Continue", type="primary", use_container_width=True)
            if submitted:
                try:
                    user = authenticate_user(identifier, password)
                    _complete_login(user)
                except ValueError as exc:
                    st.error(str(exc))

        with signup_tab:
            with st.form("signup_form"):
                st.subheader("Create your Creator ID")
                full_name = st.text_input("Full name (optional)", placeholder="Srujan Pandiri")
                username = st.text_input("Username", placeholder="srujan.creates")
                c1, c2 = st.columns(2)
                email = c1.text_input("Email", placeholder="name@example.com")
                phone = c2.text_input("Phone number", placeholder="+447700900123")
                st.caption("Provide an email address, a phone number, or both.")
                password = st.text_input(
                    "Password",
                    type="password",
                    help="At least 8 characters including a letter and a number.",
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

        st.markdown(
            "<div class='apple-note'>Install on iPhone or Android via Share → Add to Home Screen, or launch the Desktop app with <code>python desktop_app.py</code>.</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:1.1rem'></div>", unsafe_allow_html=True)
    render_apple_keynote_stage()

    mobile_uri = load_static_data_uri("studio-mobile.webp")
    mic_uri = load_static_data_uri("studio-mic.webp")
    st.markdown(
        f"""<div class="apple-scroll-section apple-section-light">
  <div>
    <div class="apple-kicker">Cross-Device Continuity</div>
    <h2 class="apple-section-title">Designed for your phone. Built for your desk.</h2>
    <p class="apple-section-sub">Install Creator Studio directly onto your iPhone or Android home screen as a progressive web app, or open the native desktop window on macOS and Windows — every script, draft, and scheduled slot stays synced to your account.</p>
  </div>
  <div>
    <img class="apple-float-img" style="mix-blend-mode:multiply;" src="{mobile_uri}" alt="Mobile Creator Studio" />
  </div>
</div>
<div class="apple-scroll-section apple-section-dark">
  <div>
    <img class="apple-float-img" style="mix-blend-mode:screen;" src="{mic_uri}" alt="Studio Voice Engine" />
  </div>
  <div>
    <div class="apple-kicker">Brand Voice Engine</div>
    <h2 class="apple-section-title">Every hook sounds like you wrote it.</h2>
    <p class="apple-section-sub">Teach the agent your tone, bilingual phrasing, content pillars, and performance wins once. Every future Reel beat, YouTube outline, and caption builds on your real creative memory.</p>
    <div class="apple-eq"><span></span><span></span><span></span><span></span><span></span></div>
  </div>
</div>""",
        unsafe_allow_html=True,
    )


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
        f'<div class="apple-hero"><div class="apple-hero-orb"></div><div class="apple-kicker">{kicker}</div><h1>{title}</h1><p>{description}</p></div>',
        unsafe_allow_html=True,
    )


def _go_to(page_name: str) -> None:
    st.session_state.active_page = page_name


def render_overview() -> None:
    profile = get_profile(user_id=USER_ID)
    display_name = profile.get("creator_name") or f"@{current_user['username']}"
    drafts = list_drafts(limit=500, user_id=USER_ID)
    upcoming = [
        item
        for item in list_calendar(start_date=date.today().isoformat(), limit=100, user_id=USER_ID)
        if item["status"] != "Published"
    ]
    metrics = performance_summary(user_id=USER_ID)
    render_overview_motion_banner(
        display_name=display_name,
        username=current_user["username"],
        drafts_count=len(drafts),
        scheduled_count=len(upcoming),
        model_name=st.session_state.get("model_name", DEFAULT_GEMINI_MODEL),
    )

    a, b, c, d = st.columns(4)
    a.metric("Drafts", len(drafts))
    b.metric("Scheduled", len(upcoming))
    c.metric("Total views", f'{metrics["views"]:,}')
    d.metric("Followers +", f'{metrics["followers_gained"]:,}')

    st.markdown("##### Quick actions")
    q1, q2, q3, q4 = st.columns(4)
    q1.button("New Script", on_click=_go_to, args=("Content Studio",), use_container_width=True, type="primary")
    q2.button("Chat Agent", on_click=_go_to, args=("Chat Agent",), use_container_width=True)
    q3.button("Schedule", on_click=_go_to, args=("Publishing Calendar",), use_container_width=True)
    q4.button("Log Stats", on_click=_go_to, args=("Performance",), use_container_width=True)

    left, right = st.columns([1.15, .85], gap="large")
    with left:
        st.subheader("Workflow")
        suggestions = [
            ("01", "Capture the idea", "Start in Studio with a single honest line and let the agent shape the structure."),
            ("02", "Commit to a date", "Place finished scripts on your Publishing Calendar so momentum stays effortless."),
            ("03", "Review the signal", "Log views, saves, and shares so your agent sharpens future hooks around real data."),
        ]
        for num, title, desc in suggestions:
            with st.container(border=True):
                st.markdown(f"**{num} · {title}**")
                st.caption(desc)
    with right:
        st.subheader("Up next")
        if upcoming:
            for item in upcoming[:5]:
                with st.container(border=True):
                    st.markdown(
                        f"**{item['title']}** &nbsp; {_status_badge_html(item['status'])}",
                        unsafe_allow_html=True,
                    )
                    st.caption(f"{item['scheduled_date']} · {item['platform']} · {item['content_type']}")
        else:
            st.info("Your calendar is clear. Select **Schedule** above to add your next post.")
    st.markdown(
        f"<div class='apple-note'>Signed in as @{current_user['username']} · Model: {st.session_state.get('model_name', DEFAULT_GEMINI_MODEL)}</div>",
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
        "Content Studio",
        "From first thought to final script.",
        "Choose a preset or tailor the brief below to generate publish-ready copy in your brand voice.",
    )
    st.caption("Presets")
    p1, p2, p3, p4 = st.columns(4)
    p1.button(
        "Reel Script",
        on_click=_apply_studio_preset,
        args=("Write an Instagram Reel script", "Instagram", "Reel", "30–45 seconds", "Storytelling"),
        use_container_width=True,
    )
    p2.button(
        "YouTube",
        on_click=_apply_studio_preset,
        args=("Write a YouTube video plan/script", "YouTube", "Long-form video", "8–12 minutes", "Storytelling"),
        use_container_width=True,
    )
    p3.button(
        "Captions",
        on_click=_apply_studio_preset,
        args=("Write a caption + SEO keywords", "Instagram", "Caption", "Flexible", "Direct and punchy"),
        use_container_width=True,
    )
    p4.button(
        "Weekly Plan",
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
        task = c1.selectbox("Deliverable", task_options, key="studio_form_task")
        platform = c2.selectbox("Platform", platform_options, key="studio_form_platform")
        content_type = c3.selectbox("Format", type_options, key="studio_form_type")
        topic = st.text_area(
            "Topic or rough idea",
            placeholder="Example: Moving to London for my master's taught me discipline matters more than motivation.",
            height=115,
        )
        c4, c5, c6 = st.columns(3)
        language = c4.selectbox(
            "Language",
            ["Use my saved brand language", "Telugu-English mix", "Telugu", "English", "Other / specify in brief"],
        )
        duration = c5.selectbox("Length", duration_options, key="studio_form_duration")
        tone = c6.selectbox("Style", tone_options, key="studio_form_tone")
        extra = st.text_area(
            "Notes or constraints (optional)",
            placeholder="Include a reflection at the end, keep pacing tight, avoid clichés.",
            height=75,
        )
        use_web = st.checkbox(
            "Include web research",
            value=False,
            help="Uses web search during generation when supported by your provider tier.",
        )
        submitted = st.form_submit_button("Generate draft", type="primary", use_container_width=True)

    if submitted:
        if not topic.strip():
            st.warning("Add a topic or rough idea first.")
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
                with st.spinner("Generating draft…"):
                    result = call_agent(prompt, use_web=use_web)
                st.session_state.studio_output = result
                st.session_state.studio_title = topic.strip()[:75]
                st.session_state.studio_platform = platform
                st.session_state.studio_type = content_type
            except Exception as exc:
                st.error(f"Unable to complete request: {exc}")
                st.caption("Verify your API key, model selection, and connection, then try again.")

    if st.session_state.studio_output:
        words = len(st.session_state.studio_output.split())
        est_sec = max(10, round(words / 2.3))
        st.divider()
        head_l, head_r = st.columns([3, 1])
        head_l.subheader("Generated draft")
        head_r.caption(f"{words} words · ~{est_sec}s spoken")
        with st.container(border=True):
            st.markdown(st.session_state.studio_output)

        with st.expander("Save or schedule", expanded=True):
            title = st.text_input("Title", value=st.session_state.studio_title, key="save_studio_title")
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
                if st.button("Save Draft", type="primary", use_container_width=True):
                    draft_id = save_draft(title, save_platform, save_type, st.session_state.studio_output, user_id=USER_ID)
                    st.success(f"Saved as draft #{draft_id}.")
            with c4:
                if st.button("Schedule Tomorrow", use_container_width=True):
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
                    "Export Markdown",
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
            with st.spinner("Thinking…"):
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
        "Chat Agent",
        "Strategy in real time.",
        "Refine hooks, search your library, plan your week, or review performance with your AI partner.",
    )
    if st.session_state.chat_history:
        _, clear_col = st.columns([5, 1])
        if clear_col.button("Clear chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()
    else:
        st.caption("Suggested prompts")
        s1, s2, s3 = st.columns(3)
        starter = None
        if s1.button("3 Reel Hooks", use_container_width=True):
            starter = "Give me 3 strong Instagram Reel hook ideas tailored to my creator profile."
        if s2.button("Weekly Plan", use_container_width=True):
            starter = "Check my content calendar and suggest a realistic 5-post plan for this week."
        if s3.button("Audit Metrics", use_container_width=True):
            starter = "Check my performance summary and tell me what content angles to double down on."
        if starter:
            _send_chat_prompt(starter)
            st.rerun()

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask Creator Studio…")
    if prompt:
        _send_chat_prompt(prompt)


def render_library() -> None:
    show_header(
        "Content Library",
        "Every draft, organized.",
        "Search, filter by platform, revisit, and export your saved scripts and captions.",
    )
    f1, f2 = st.columns([2, 1.4])
    query = f1.text_input("Search", placeholder="Search by title, keyword, or topic…")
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

    st.caption(f"{len(drafts)} draft(s)")
    if not drafts:
        st.info("No matching drafts yet. Generate content in **Studio** and select **Save Draft**.")
    for draft in drafts:
        words = len(draft["body"].split())
        with st.expander(f"{draft['title']} · {draft['platform']} · {draft['content_type']} (#{draft['id']})"):
            st.markdown(
                f"{_status_badge_html(draft['status'])} &nbsp; <span class='apple-chip'>{draft['platform']}</span>"
                f"<span class='apple-chip'>{draft['content_type']}</span>"
                f"<span class='apple-chip'>{words} words</span>",
                unsafe_allow_html=True,
            )
            st.caption(f"Created {draft['created_at']}")
            st.markdown(draft["body"])
            col1, col2 = st.columns(2)
            col1.download_button(
                "Download Markdown",
                data=draft["body"],
                file_name=f"draft_{draft['id']}.md",
                mime="text/markdown",
                key=f"download_draft_{draft['id']}",
                use_container_width=True,
            )
            if col2.button("Delete", key=f"delete_draft_{draft['id']}", use_container_width=True):
                delete_draft(int(draft["id"]), user_id=USER_ID)
                st.rerun()


def render_calendar() -> None:
    show_header(
        "Publishing Calendar",
        "Consistency, scheduled.",
        "Plan upcoming release dates and track production status from Planned to Published.",
    )
    with st.form("calendar_add_form"):
        st.subheader("Schedule a post")
        title = st.text_input("Title", placeholder="The habit that changed my mornings")
        c1, c2, c3 = st.columns(3)
        platform = c1.selectbox("Platform", ["Instagram", "YouTube", "TikTok", "Other"], key="calendar_platform")
        content_type = c2.selectbox(
            "Format", ["Reel", "Short", "Long-form video", "Carousel", "Story", "Other"], key="calendar_type"
        )
        scheduled_date = c3.date_input("Publish date", value=date.today() + timedelta(days=1))
        notes = st.text_input("Notes (optional)", placeholder="Film after class; pair with library draft")
        add = st.form_submit_button("Add to calendar", type="primary", use_container_width=True)
    if add:
        add_calendar_item(title, platform, content_type, scheduled_date.isoformat(), notes=notes, user_id=USER_ID)
        st.success("Added to your publishing calendar.")

    st.divider()
    left, right = st.columns(2)
    start = left.date_input("From", value=date.today() - timedelta(days=7), key="cal_start")
    end = right.date_input("To", value=date.today() + timedelta(days=30), key="cal_end")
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
        "Performance",
        "Signal over noise.",
        "Track post outcomes so your AI partner can identify what consistently earns attention.",
    )
    summary = performance_summary(user_id=USER_ID)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Posts", summary["posts"])
    c2.metric("Total views", f'{summary["views"]:,}')
    c3.metric("Engagement", f'{summary["engagement_rate_by_views"]}%')
    c4.metric("Followers +", f'{summary["followers_gained"]:,}')
    if summary["best_post"]:
        st.info(f"Top post: **{summary['best_post']['title']}** · {summary['best_post']['views']:,} views")

    rows = list_performance(limit=100, user_id=USER_ID)
    if rows:
        df = pd.DataFrame(rows)
        platform_views = df.groupby("platform", as_index=True)["views"].sum()
        st.subheader("Views by platform")
        st.bar_chart(platform_views, color="#0071E3")

    with st.form("performance_form"):
        st.subheader("Log post results")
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
        notes = st.text_input("Observations (optional)", placeholder="Strong opening hook; high saves")
        submit = st.form_submit_button("Save metrics", type="primary", use_container_width=True)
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
        st.caption("No posts logged yet. Add your first post above to unlock analytics.")


def render_profile() -> None:
    show_header(
        "Creator Profile",
        "Your brand, defined.",
        "Configure your creative voice, long-term memory, and account security.",
    )
    dna_tab, memory_tab, security_tab = st.tabs(["Creator DNA", "Long-term Memory", "Account & Security"])

    with dna_tab:
        p = get_profile(user_id=USER_ID)
        with st.form("profile_form"):
            creator_name = st.text_input("Creator or brand name", value=p["creator_name"])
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
            audience_problem = st.text_input("Core audience challenge", value=p["audience_problem"])
            avoid = st.text_area("Avoid", value=p["avoid"], height=70)
            brand_notes = st.text_area("Additional brand notes", value=p["brand_notes"], height=90)
            save = st.form_submit_button("Save profile", type="primary", use_container_width=True)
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
            st.success("Creator profile updated.")
            st.rerun()

    with memory_tab:
        st.caption("Durable preferences and lessons carried across future sessions.")
        with st.form("memory_form"):
            category = st.selectbox(
                "Category", ["Creator preference", "Audience insight", "Brand rule", "Workflow", "Content lesson"]
            )
            note = st.text_area(
                "Memory note",
                placeholder="My audience responds best to candid stories with one clear takeaway.",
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
        st.markdown(f"<div class='apple-user-pill'>@{current_user['username']}</div>", unsafe_allow_html=True)
        with st.form("account_security_form"):
            c1, c2 = st.columns(2)
            new_email = c1.text_input("Email", value=current_user["email"])
            new_phone = c2.text_input("Phone number", value=current_user["phone"])
            current_password = st.text_input("Current password (required to save)", type="password")
            new_password = st.text_input("New password (optional)", type="password")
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
                st.success("Account updated.")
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
    st.markdown("### Creator Studio")
    st.caption("Personal AI workspace")
    st.markdown(f"<div class='apple-user-pill'>@{current_user['username']}</div>", unsafe_allow_html=True)
    if st.button("Sign out", use_container_width=True):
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
    st.markdown("**Model & Provider**")
    provider_label = st.selectbox("Provider", ["Auto", "Gemini", "OpenAI"])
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
    web_default = st.checkbox("Web research in Chat", value=False)
    st.session_state.web_research_default = web_default
    if provider_choice == "gemini" and gemini_key:
        st.success("Gemini API key active")
    elif provider_choice == "openai" and openai_key:
        st.success("OpenAI API key active")
    elif provider_choice == "auto" and (gemini_key or openai_key):
        if gemini_key and openai_key:
            st.success("Gemini & OpenAI keys active")
        elif gemini_key:
            st.success("Gemini API key active")
        else:
            st.success("OpenAI API key active")
    else:
        st.warning("API key not set")
        st.caption("Add GEMINI_API_KEY or OPENAI_API_KEY to .env or Secrets.")
    st.divider()
    st.caption("Private per-user workspace · Web, Desktop & Mobile")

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
