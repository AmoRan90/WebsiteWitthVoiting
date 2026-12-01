# Voting App

Приложение для голосования на FastAPI + PostgreSQL + Docker Swarm.

## Стек
- Python 3.12, FastAPI, SQLAlchemy (async), asyncpg
- PostgreSQL 16
- Docker, Docker Swarm
- Jinja2 (SSR)

## Лаба PaaS (деплой в облако)

Пошагово: [docs/LAB_PAAS.md](docs/LAB_PAAS.md) — Railway, Render или Heroku.

Локальная проверка как на PaaS:

```bash
pip install -r requirements.txt
set SECRET_KEY=dev-secret
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Docker (лаба 3)

```bash
docker compose up --build
# или Swarm: docker stack deploy -c docker-stack.yml voting
```


