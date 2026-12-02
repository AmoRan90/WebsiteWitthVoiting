#!/usr/bin/env bash
# Клонирование или обновление с GitHub и запуск Docker
set -euo pipefail

# GitHub: AmoRan90/WebsiteWitthVoiting → dropbox-lab/
VOTING_REPO="${VOTING_REPO:-${HOME}/votingapp}"
ROOT="${DROPBOX_LAB_ROOT:-${VOTING_REPO}/dropbox-lab}"

if [[ ! -d "${VOTING_REPO}/.git" ]]; then
  echo "==> git clone WebsiteWitthVoiting"
  mkdir -p "$(dirname "$VOTING_REPO")"
  git clone https://github.com/AmoRan90/WebsiteWitthVoiting.git "$VOTING_REPO"
else
  echo "==> git pull"
  git -C "$VOTING_REPO" pull --ff-only
fi

if [[ ! -d "$ROOT" ]]; then
  echo "Нет dropbox-lab — сделайте git pull в ${VOTING_REPO}"
  exit 1
fi

cd "$ROOT"
if [[ ! -f .env ]]; then
  cp .env.example .env
  SECRET=$(openssl rand -hex 24 2>/dev/null || head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n')
  sed -i "s/^SECRET_KEY=.*/SECRET_KEY=${SECRET}/" .env
  echo "Создан .env — добавьте DROPBOX_APP_KEY и DROPBOX_APP_SECRET: nano .env"
  grep DROPBOX_APP .env || true
fi

sed -i 's/\r$//' server/*.sh 2>/dev/null || true
chmod +x server/*.sh
bash server/deploy.sh