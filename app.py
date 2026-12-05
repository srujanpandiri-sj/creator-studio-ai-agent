from __future__ import annotations

import os
from datetime import date, timedelta
from pathlib import Path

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

st.set_page_config(
    page_title="Creator Studio Agent",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown(
    """
    <link rel="manifest" href="/app/static/manifest.webmanifest">
    <link rel="apple-touch-icon" href="/app/static/icon-192.png">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <meta name="theme-color" content="#141827">
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
      html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
      .block-container { padding-top: 3.5rem; padding-bottom: 3rem; max-width: 1260px; }
      h1, h2, h3 { font-family: 'Manrope', sans-serif !important; letter-spacing: -0.035em; }
      .hero { padding: 1.45rem 1.55rem; border-radius: 20px; background: linear-gradient(115deg, #141827 0%, #263b59 60%, #526a85 100%); color: white; margin-bottom: 1.2rem; }
      .hero-kicker { color: #c8d7e8; font-size: .78rem; letter-spacing: .12em; text-transform: uppercase; font-weight: 700; }
      .hero h1 { color: white; font-size: 2.05rem; line-height: 1.15; margin: .35rem 0 .55rem 0; }
      .hero p { color: #e1eaf4; margin: 0; max-width: 750px; }
      .auth-card { padding: 1.4rem 1.5rem; border-radius: 20px; background: linear-gradient(135deg, #141827 0%, #243754 100%); color: white; margin-bottom: 1rem; }
      .auth-card h1 { color: white; font-size: 1.85rem; margin: .25rem 0 .35rem 0; }
      .auth-card p { color: #d8e3ef; margin: 0; font-size: .95rem; }
      .user-pill { display: inline-flex; align-items: center; gap: .4rem; padding: .35rem .75rem; border-radius: 999px; background: rgba(127, 127, 127, .12); border: 1px solid rgba(127, 127, 127, .25); font-size: .85rem; font-weight: 600; }
      div[data-testid="stMetric"] { background: rgba(127, 127, 127, .06); border: 1px solid rgba(127, 127, 127, .14); padding: 1rem 1rem; border-radius: 15px; }
      div[data-testid="stForm"] { border: 1px solid rgba(127, 127, 127, .18); border-radius: 16px; padding: 1rem; }
      [data-testid="stSidebar"] { border-right: 1px solid rgba(127,127,127,.12); }
      .stButton button, .stDownloadButton button { border-radius: 10px; min-height: 42px; }
      .small-note { font-size: .83rem; color: #808894; }

      /* Mobile-friendly responsive tweaks */
      @media (max-width: 768px) {
        .block-container { padding-top: 3.4rem; padding-left: .85rem; padding-right: .85rem; padding-bottom: 4rem; }
        .hero { padding: 1.1rem 1.1rem; border-radius: 16px; }
        .hero h1 { font-size: 1.55rem; }
        .auth-card h1 { font-size: 1.45rem; }
        div[data-testid="stMetric"] { padding: .75rem .8rem; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def _reset_workspace_state() -> None:
    st.session_state.studio_output = ""
    st.session_state.chat_history = []
    st.session_state.studio_title = "Untitled content"
    st.session_state.studio_platform = "Instagram"
    st.session_state.studio_type = "Reel"
    st.session_state.active_page = "Overview"


if "studio_output" not in st.session_state:
    st.session_state.studio_output = ""
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "studio_title" not in st.session_state:
    st.session_state.studio_title = "Untitled content"
if "studio_platform" not in st.session_state:
    st.session_state.studio_platform = "Instagram"
if "studio_type" not in st.session_state:
    st.session_state.studio_type = "Reel"
if "active_page" not in st.session_state:
    st.session_state.active_page = "Overview"
if "auth_token" not in st.session_state:
    st.session_state.auth_token = ""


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
    _, center, _ = st.columns([1, 1.5, 1])
    with center:
        st.markdown(
            """
            <div class="auth-card">
              <div class="hero-kicker">🎬 Creator Studio Agent</div>
              <h1>Sign in to your personal workspace.</h1>
              <p>Each creator gets a private profile, drafts library, publishing calendar, memory, and performance tracker across Web, Desktop, and Mobile.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        login_tab, signup_tab = st.tabs(["Log in", "Create account"])

        with login_tab:
            with st.form("login_form"):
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

        st.caption("Install on mobile (Share → Add to Home Screen) or run `python desktop_app.py` for the desktop window.")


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


def render_overview() -> None:
    show_header(
        "Your creator command centre",
        "Make better content. Stay consistent.",
        "One workspace for ideas, scripts, publishing plans and learning from what actually performs.",
    )
    drafts = list_drafts(limit=500, user_id=USER_ID)
    upcoming = [
        item
        for item in list_calendar(start_date=date.today().isoformat(), limit=100, user_id=USER_ID)
        if item["status"] != "Published"
    ]
    metrics = performance_summary(user_id=USER_ID)
    a, b, c, d = st.columns(4)
    a.metric("Saved drafts", len(drafts))
    b.metric("Upcoming content", len(upcoming))
    c.metric("Tracked views", f'{metrics["views"]:,}')
    d.metric("Followers gained", f'{metrics["followers_gained"]:,}')

    left, right = st.columns([1.15, .85], gap="large")
    with left:
        st.subheader("Your next moves")
        suggestions = [
            ("01", "Create with intention", "Turn one real-life experience into a useful Reel or YouTube story."),
            ("02", "Build the habit", "Use the publishing calendar to give every idea a realistic date."),
            ("03", "Learn from the numbers", "Log views, saves, shares and comments. Repeat what earns meaningful attention."),
        ]
        for num, title, desc in suggestions:
            with st.container(border=True):
                st.markdown(f"**{num} · {title}**")
                st.caption(desc)
    with right:
        st.subheader("Coming up")
        if upcoming:
            for item in upcoming[:5]:
                with st.container(border=True):
                    st.markdown(f'**{item["title"]}**')
                    st.caption(f'{item["scheduled_date"]} · {item["platform"]} · {item["content_type"]}')
        else:
            st.info("Your calendar is clear. Add your next post in Publishing Calendar.")
    st.markdown(
        f"<div class='small-note'>Signed in as @{current_user['username']} · Workspace isolated in local SQLite.</div>",
        unsafe_allow_html=True,
    )


def render_studio() -> None:
    show_header(
        "Content studio",
        "From blank page to publish-ready.",
        "Choose the job, give the agent a brief, and get a structured first draft in your brand voice.",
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
    with st.form("studio_form"):
        c1, c2, c3 = st.columns(3)
        task = c1.selectbox("What are we creating?", task_options)
        platform = c2.selectbox("Primary platform", ["Instagram", "YouTube", "TikTok", "Other"])
        content_type = c3.selectbox(
            "Content format",
            ["Reel", "Short", "Long-form video", "Carousel", "Story", "Caption", "Script", "Other"],
        )
        topic = st.text_area(
            "Your topic, story or rough idea",
            placeholder="Example: I moved to London for my master's and realised discipline matters more than motivation…",
            height=110,
        )
        c4, c5, c6 = st.columns(3)
        language = c4.selectbox(
            "Language",
            ["Use my saved brand language", "Telugu-English mix", "Telugu", "English", "Other / specify in brief"],
        )
        duration = c5.selectbox(
            "Target length",
            ["15–30 seconds", "30–45 seconds", "45–60 seconds", "60–90 seconds", "5–8 minutes", "8–12 minutes", "Flexible"],
        )
        tone = c6.selectbox(
            "Delivery style",
            ["Use my saved voice", "Storytelling", "Funny and relatable", "Cinematic and emotional", "Educational", "Direct and punchy"],
        )
        extra = st.text_area(
            "Must-include points, CTA or constraints (optional)",
            placeholder="Mention the lesson, include a question at the end, avoid sounding preachy…",
            height=75,
        )
        use_web = st.checkbox(
            "Research current trends / references on the web",
            value=False,
            help="Uses web search during generation. Helpful for current trends; not needed for evergreen ideas.",
        )
        submitted = st.form_submit_button("Create with AI", type="primary", use_container_width=True)

    if submitted:
        if not topic.strip():
            st.warning("Add a topic or rough idea first. Even a messy sentence is enough.")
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
                with st.spinner("Building your content…"):
                    result = call_agent(prompt, use_web=use_web)
                st.session_state.studio_output = result
                st.session_state.studio_title = topic.strip()[:75]
                st.session_state.studio_platform = platform
                st.session_state.studio_type = content_type
            except Exception as exc:
                st.error(f"The agent couldn't complete this request: {exc}")
                st.caption("Check your API key, model access and internet connection, then try again.")

    if st.session_state.studio_output:
        st.divider()
        st.subheader("Your draft")
        st.markdown(st.session_state.studio_output)
        with st.expander("Save this to your content library", expanded=True):
            title = st.text_input("Draft title", value=st.session_state.studio_title, key="save_studio_title")
            c1, c2 = st.columns(2)
            platforms = ["Instagram", "YouTube", "TikTok", "Other"]
            save_platform = c1.selectbox(
                "Platform",
                platforms,
                index=platforms.index(st.session_state.studio_platform) if st.session_state.studio_platform in platforms else 0,
                key="save_studio_platform",
            )
            type_values = ["Reel", "Short", "Long-form video", "Carousel", "Story", "Caption", "Script", "Other"]
            save_type = c2.selectbox(
                "Format",
                type_values,
                index=type_values.index(st.session_state.studio_type) if st.session_state.studio_type in type_values else 0,
                key="save_studio_type",
            )
            c3, c4 = st.columns([1, 1])
            with c3:
                if st.button("Save draft", type="primary", use_container_width=True):
                    draft_id = save_draft(title, save_platform, save_type, st.session_state.studio_output, user_id=USER_ID)
                    st.success(f"Saved to your library as draft #{draft_id}.")
            with c4:
                st.download_button(
                    "Download as Markdown",
                    data=st.session_state.studio_output,
                    file_name="creator_draft.md",
                    mime="text/markdown",
                    use_container_width=True,
                )


def render_chat() -> None:
    show_header(
        "Agent workspace",
        "Think it through together.",
        "Ask for strategy, rewrites, feedback or help managing your saved creator workspace.",
    )
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    prompt = st.chat_input("Ask your creator agent…")
    if prompt:
        previous = list(st.session_state.chat_history)
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Thinking and using your creator workspace where useful…"):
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


def render_library() -> None:
    show_header(
        "Content library",
        "Keep your best work in one place.",
        "Search, revisit and export drafts instead of losing good ideas in chat history.",
    )
    query = st.text_input("Search drafts", placeholder="Search by title, topic or platform…")
    drafts = list_drafts(query=query, limit=150, user_id=USER_ID)
    st.caption(f"{len(drafts)} draft(s) found")
    if not drafts:
        st.info("No drafts found. Create something in Content Studio and save it here.")
    for draft in drafts:
        with st.expander(f'{draft["title"]} · {draft["platform"]} · {draft["content_type"]} · #{draft["id"]}'):
            st.caption(f'Created {draft["created_at"]} · Status: {draft["status"]}')
            st.markdown(draft["body"])
            col1, col2 = st.columns([1, 1])
            col1.download_button(
                "Download Markdown",
                data=draft["body"],
                file_name=f'draft_{draft["id"]}.md',
                mime="text/markdown",
                key=f'download_draft_{draft["id"]}',
            )
            if col2.button("Delete draft", key=f"delete_draft_{draft['id']}"):
                delete_draft(int(draft["id"]), user_id=USER_ID)
                st.rerun()


def render_calendar() -> None:
    show_header(
        "Publishing calendar",
        "Consistency needs a calendar.",
        "Plan what goes live and when. This is a planning calendar, not an automatic publishing connection.",
    )
    with st.form("calendar_add_form"):
        st.subheader("Add a content slot")
        title = st.text_input("Post / video title", placeholder="The habit that changed my mornings")
        c1, c2, c3 = st.columns(3)
        platform = c1.selectbox("Platform", ["Instagram", "YouTube", "TikTok", "Other"], key="calendar_platform")
        content_type = c2.selectbox(
            "Format", ["Reel", "Short", "Long-form video", "Carousel", "Story", "Other"], key="calendar_type"
        )
        scheduled_date = c3.date_input("Publish date", value=date.today() + timedelta(days=1))
        notes = st.text_input("Notes (optional)", placeholder="Film after class; use the library draft")
        add = st.form_submit_button("Add to calendar", type="primary")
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
    if not items:
        st.info("Nothing planned in this date range yet.")
    for item in items:
        with st.container(border=True):
            c1, c2, c3 = st.columns([2.1, 1, 1])
            with c1:
                st.markdown(f'**{item["scheduled_date"]} · {item["title"]}**')
                st.caption(f'{item["platform"]} · {item["content_type"]}')
                if item["notes"]:
                    st.caption(item["notes"])
            with c2:
                status_options = ["Planned", "In progress", "Ready", "Published", "Skipped"]
                selected = st.selectbox(
                    "Status",
                    status_options,
                    index=status_options.index(item["status"]) if item["status"] in status_options else 0,
                    key=f'calendar_status_{item["id"]}',
                )
            with c3:
                if st.button("Update status", key=f'calendar_update_{item["id"]}'):
                    update_calendar_status(int(item["id"]), selected, user_id=USER_ID)
                    st.success("Updated")
                    st.rerun()


def render_performance() -> None:
    show_header(
        "Performance tracker",
        "Measure what matters.",
        "Track real post results. Your agent can use this data to spot patterns and suggest what to test next.",
    )
    summary = performance_summary(user_id=USER_ID)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Posts tracked", summary["posts"])
    c2.metric("Total views", f'{summary["views"]:,}')
    c3.metric("Engagement / views", f'{summary["engagement_rate_by_views"]}%')
    c4.metric("Followers gained", f'{summary["followers_gained"]:,}')
    if summary["best_post"]:
        st.info(f'Highest-view post: **{summary["best_post"]["title"]}** · {summary["best_post"]["views"]:,} views')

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
        submit = st.form_submit_button("Save performance", type="primary")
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
    rows = list_performance(limit=100, user_id=USER_ID)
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
        st.caption("Your performance log is empty. Add your first post above.")


def render_profile() -> None:
    show_header(
        "Creator DNA",
        "Teach the agent your brand.",
        "Your profile and saved notes shape every idea, script and recommendation it creates.",
    )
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
        save = st.form_submit_button("Save creator profile", type="primary")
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

    st.divider()
    st.subheader("Long-term creator memory")
    st.caption("Save preferences and lessons that should carry into future sessions. Avoid storing passwords or sensitive personal data.")
    with st.form("memory_form"):
        category = st.selectbox("Memory type", ["Creator preference", "Audience insight", "Brand rule", "Workflow", "Content lesson"])
        note = st.text_area(
            "What should the agent remember?",
            placeholder="My audience responds best to honest stories with one practical takeaway.",
        )
        add = st.form_submit_button("Save memory")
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
                col1.markdown(f'**{memory["category"]}** · {memory["note"]}')
                col1.caption(memory["created_at"])
                if col2.button("Remove", key=f'memory_remove_{memory["id"]}'):
                    delete_memory_note(int(memory["id"]), user_id=USER_ID)
                    st.rerun()
    else:
        st.caption("No saved memory notes yet.")

    st.divider()
    st.subheader("Account & security")
    st.caption(f"Signed in as **@{current_user['username']}**")
    with st.form("account_security_form"):
        c1, c2 = st.columns(2)
        new_email = c1.text_input("Email", value=current_user["email"])
        new_phone = c2.text_input("Phone number", value=current_user["phone"])
        current_password = st.text_input("Current password (required to save changes)", type="password")
        new_password = st.text_input("New password (leave blank to keep current)", type="password")
        save_acct = st.form_submit_button("Update account")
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
    st.session_state.active_page = st.session_state.top_nav


st.session_state.sidebar_nav = st.session_state.active_page
st.session_state.top_nav = st.session_state.active_page

with st.sidebar:
    st.markdown("# 🎬 Creator Studio")
    st.caption("Your AI content partner")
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
    st.caption("Per-user workspace · Human approval before saving · No auto-publishing")

# Mobile-friendly quick navigation bar (works cleanly without opening sidebar)
st.segmented_control(
    "Navigate",
    PAGES,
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
