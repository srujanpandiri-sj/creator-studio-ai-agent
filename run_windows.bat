@echo off
cd /d "%~dp0"
if not exist .venv py -3 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env (
  copy .env.example .env
  echo Created .env. Add your OPENAI_API_KEY, then run this file again.
  pause
  exit /b 0
)
streamlit run app.py
