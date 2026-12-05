@echo off
cd /d "%~dp0"
if not exist .venv (
  py -3 -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env (
  copy .env.example .env
  echo Created .env. Add your GEMINI_API_KEY or OPENAI_API_KEY, then run this script again.
  exit /b 0
)
uvicorn server:app --host 127.0.0.1 --port 8000
