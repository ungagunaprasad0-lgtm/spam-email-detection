#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -c constraints.txt
if [ ! -f data/processed/emails.csv ]; then .venv/bin/python -m src.data_collection; fi
.venv/bin/python -m src.train_model
cd frontend
npm ci
npm run build
printf '\nReady. From the project root run: .venv/bin/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000\n'
