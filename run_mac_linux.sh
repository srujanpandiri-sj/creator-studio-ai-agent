#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Created .env. Add your GEMINI_API_KEY or OPENAI_API_KEY, then run this script again."
  exit 0
fi
uvicorn server:app --host 127.0.0.1 --port 8000
