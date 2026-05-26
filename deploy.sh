#!/usr/bin/env bash
set -euo pipefail

SERVER_USER="root"
SERVER_HOST="droplet"
SERVER_PATH="/opt/apps/google-login-demo"

rsync -avz --delete \
  --exclude ".venv" \
  --exclude "__pycache__" \
  --exclude "*.pyc" \
  --exclude ".env" \
  --exclude ".env.local" \
  --exclude "app.sqlite3" \
  ./ "$SERVER_HOST:$SERVER_PATH/"

ssh "$SERVER_USER@$SERVER_HOST" "
  cd $SERVER_PATH &&
  .venv/bin/pip install -r requirements.txt &&
  sudo systemctl restart google-login-demo &&
  sudo systemctl status google-login-demo --no-pager
"