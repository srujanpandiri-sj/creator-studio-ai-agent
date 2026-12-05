# Creator Studio Agent

A local-first AI content workspace built from scratch with Python, Streamlit, SQLite, Google Gemini (`google-genai`), and the OpenAI Responses API — with per-user login and Web, Desktop, and Mobile support.

## What it does

- **Individual accounts & login:** Sign up with a unique username, email and/or phone number, and password; log in with username, phone number, or email (like Instagram/Snapchat/Facebook). Each user gets a private workspace.
- **Content Studio:** generate ideas, Instagram Reel scripts, YouTube plans/scripts, captions with SEO keywords, repurposed content, weekly plans and creative critiques.
- **Chat Agent:** discuss your strategy and ask the agent to work with your saved creator workspace.
- **Creator profile:** store your audience, language, pillars, voice, posting goal and brand rules.
- **Long-term memory:** save durable creator preferences, audience insights and content lessons.
- **Content library:** save, search, revisit and download drafts as Markdown.
- **Publishing calendar:** plan dates and update statuses. This records a local plan; it does not publish to Instagram or YouTube.
- **Performance tracker:** log views, likes, comments, shares, saves and follower gains; the agent can read the summary.
- **Optional web research:** enable web search for trend-aware research. Verify trend claims before publishing.

## Requirements

- Python 3.10 or newer
- An OpenAI API key with access to the model you select
- Internet connection for installing packages and using the API

## Run locally (macOS / Linux)

1. Unzip the project and open a terminal in the `creator_agent` folder.
2. Create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. Create your environment file:

   ```bash
   cp .env.example .env
   ```

5. Open `.env` in a text editor and replace `your_openai_api_key_here` with your own API key. Keep this file private. Never upload it to GitHub or share it in screenshots.
6. Start the app:

   ```bash
   streamlit run app.py
   ```

Streamlit will print a local URL, usually `http://localhost:8501`. Open it in your browser.

## Run on Windows PowerShell

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

Edit `.env` with your API key before starting the app.

## Configure the AI provider & model

The app supports both **Google Gemini** (`GEMINI_API_KEY`) and **OpenAI** (`OPENAI_API_KEY`). Select the provider and model in the app sidebar or configure `GEMINI_MODEL` (`gemini-3.5-flash`) / `OPENAI_MODEL` (`gpt-5.4`) in `.env` or Streamlit Secrets.

## Desktop & Mobile versions

### 1. Native Desktop App (macOS / Windows / Linux)

Install desktop window dependencies and launch the desktop window:

```bash
pip install -r requirements-desktop.txt
python desktop_app.py
```

Or use `./run_desktop_mac_linux.sh` (macOS/Linux) or `run_desktop_windows.bat` (Windows). Pass `--mobile-preview` to preview the phone layout inside the desktop window.

### 2. Mobile App (PWA — Install directly on iOS / Android)

The web app includes a PWA manifest (`static/manifest.webmanifest`), app icons, and a mobile-responsive top navigation bar:
- **iPhone / iPad (Safari):** Open the app URL → tap **Share** → **Add to Home Screen**.
- **Android (Chrome):** Open the app URL → tap **⋮** → **Install app** / **Add to Home screen**.

### 3. Native Mobile Wrapper (Android APK / iOS IPA via Capacitor)

The `mobile/` folder contains a preconfigured Capacitor wrapper pointing to the live deployment:

```bash
cd mobile
npm install
npx cap add android   # or: npx cap add ios
npx cap sync
npx cap open android  # or: npx cap open ios
```

## Storage and privacy

- Your creator profile, memory notes, drafts, calendar and performance log are stored in `data/creator_agent.db` on the machine running the app.
- Your API key is read from `.env` and is not written into the SQLite database.
- When you send a prompt, the app sends that prompt plus relevant creator profile/memory context to the OpenAI API. When you enable web research, it adds the Responses API web-search tool.
- Do not save passwords, payment details or other sensitive information as creator memory.
- Back up `data/creator_agent.db` if you want to preserve your local workspace when moving computers.

## Agent tools

The model can call these application functions when appropriate:

- `get_creator_profile`
- `save_content_draft` (only on user request/approval)
- `search_content_library`
- `add_calendar_entry` (only on user request/approval; local plan only)
- `get_content_calendar`
- `save_creator_memory` (only when asked to remember something)
- `get_performance_summary`

The tool loop is capped to prevent runaway calls. The app does not automatically publish, message other people, or modify social accounts.

## Current limitations / sensible next upgrades

This is a usable first release, not a social-media autopilot. It does not connect to Instagram/YouTube analytics or publishing APIs, does not transcribe raw video/audio, and does not generate video files. Good next upgrades would be OAuth integrations, upload/transcription, thumbnail generation, approval workflows, and analytics imports.

## Troubleshooting

- **API key missing:** check `.env` exists beside `app.py`, has `OPENAI_API_KEY=...`, and restart Streamlit.
- **Model not found / no access:** change the model in the sidebar to one enabled for your API account.
- **Package/import error:** activate the virtual environment and run `pip install -r requirements.txt` again.
- **Data reset:** stop Streamlit and back up or remove `data/creator_agent.db`. Removing it deletes local drafts, memories, calendar entries and metrics; the default profile will be recreated.

## Project structure

```text
creator_agent/
├── app.py                 # Streamlit interface
├── core/
│   ├── agent.py           # Responses API orchestration + tool loop
│   └── database.py        # SQLite memory, drafts, calendar and metrics
├── tests/
│   └── test_database.py   # Local persistence tests
├── data/                  # Created automatically for the SQLite database
├── .env.example           # Environment variable template
├── requirements.txt
├── run_mac_linux.sh
└── run_windows.bat
```

Run the local tests with:

```bash
python -m unittest discover -s tests
```
