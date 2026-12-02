#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Создан .env — заполните DROPBOX_APP_KEY, DROPBOX_APP_SECRET, SECRET_KEY"
  echo "DROPBOX_REDIRECT_URI=http://195.133.1.33:18092/oauth/callback"
  exit 1
fi

if ! grep -q '^DROPBOX_APP_KEY=.\+' .env 2>/dev/null || grep -q 'your_app_key' .env; then
  echo "ВНИМАНИЕ: заполните DROPBOX_APP_KEY и DROPBOX_APP_SECRET в .env (nano .env), затем:"
  echo "  docker compose -f docker-compose.server.yml up -d --build"
fi

docker compose -f docker-compose.server.yml up -d --build
docker compose -f docker-compose.server.yml ps
echo ""
echo "Проверка:"
curl -sI "http://127.0.0.1:18092/" | head -3
echo ""
echo "Сайт: http://195.133.1.33:18092"
echo "В Dropbox App Console добавьте Redirect URI:"
echo "  http://195.133.1.33:18092/oauth/callback"