# Лабораторная работа: PaaS (Heroku / аналог)

Цель: развернуть приложение через **Git + PaaS**, повторить деплой после изменения кода.

> Heroku бесплатный тариф закрыт. Для сдачи подойдут **Railway** или **Render** — та же модель PaaS (платформа собирает и запускает процесс, вы пушите код).

## Что уже подготовлено в репозитории

- `Procfile` — команда web-процесса (как dyno в Heroku)
- `runtime.txt` — версия Python
- `render.yaml` — Blueprint для Render (web + PostgreSQL)
- `GET /health` — проверка живости сервиса
- автоприведение `DATABASE_URL` из облака к `postgresql+asyncpg://`

## Вариант A: Railway (рекомендуется)

1. Зайти на [railway.app](https://railway.app), войти через **GitHub**.
2. **New Project** → **Deploy from GitHub repo** → выбрать `WebsiteWitthVoiting`.
3. В проекте: **+ New** → **Database** → **PostgreSQL**.
4. Открыть сервис **web** → **Variables**:
   - `DATABASE_URL` — вставить **переменную из PostgreSQL** (часто называется `DATABASE_URL` или `POSTGRES_URL` у reference).
   - `SECRET_KEY` — произвольная длинная строка (например `openssl rand -hex 32`).
5. **Settings** → **Networking** → **Generate Domain** — получить публичный URL.
6. Дождаться деплоя, открыть сайт: регистрация, создать опрос — это запросы к БД в облаке.

### Второй деплой (п.4 методички)

1. Изменить что-то видимое, например в `templates/base.html` текст в footer.
2. Локально:
   ```bash
   git add .
   git commit -m "PaaS: второй деплой после правки UI"
   git push origin master
   ```
3. Railway пересоберёт сервис автоматически — сделать скриншот URL до/после.

### Скриншоты для отчёта

- панель Railway: сервис web + Postgres;
- лог успешного деплоя;
- сайт в браузере;
- `git log` с коммитами деплоя.

## Вариант B: Render

1. Зарегистрироваться на [render.com](https://render.com), подключить GitHub.
2. **New** → **Blueprint** → репозиторий с `render.yaml` **или** вручную:
   - Web Service: build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - PostgreSQL Free
   - Привязать `DATABASE_URL` и `SECRET_KEY`.
3. Деплой и второй push — как в Railway.

## Вариант C: Heroku (если преподаватель настаивает)

Требуется платный план или студенческие кредиты.

```bash
heroku login
heroku create voting-app-lab-ВАШ_НИК
heroku addons:create heroku-postgresql:essential-0
heroku config:set SECRET_KEY=ваш-секрет
git push heroku master
heroku open
heroku logs --tail
```

`Procfile` и `runtime.txt` уже в репозитории.

## Контрольные вопросы (кратко)

1. **Agile** — частые итерации и обратная связь; удобно быстро выкатывать версии в облако.
2. **PaaS vs IaaS** — PaaS: платформа даёт рантайм, БД-add-on, деплой из Git; IaaS: вы сами ставите ОС, Docker, firewall (ваш купленный VPS).
3. **Git add / commit / push** — подготовить изменения, зафиксировать снимок, отправить на remote (триггер деплоя на PaaS).
4. **Heroku/PaaS** — не нужна своя инфраструктура; один `git push` — новая версия в интернете.

## Важно: не путать с лабой 3

Docker Swarm на **своём сервере** — это **IaaS/оркестрация**, не замена этой лабы. PaaS сдаётся отдельно через Railway/Render/Heroku.