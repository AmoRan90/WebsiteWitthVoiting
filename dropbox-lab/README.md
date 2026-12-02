# Лабораторная: Dropbox API

Веб-приложение (FastAPI) по методичке: профиль, квота, CRUD папок/файлов, метаданные, шаринг, поиск.

## 1. Приложение в Dropbox App Console

1. [dropbox.com/developers/apps](https://www.dropbox.com/developers/apps) → **Create app**
2. **Scoped access**, **Full Dropbox** (или App folder — тогда пути только внутри папки приложения)
3. Имя приложения — любое
4. Вкладка **Permissions** (включите и **Submit**):
   - `account_info.read`
   - `files.metadata.read`, `files.metadata.write`
   - `files.content.read`, `files.content.write`
   - `sharing.read`, `sharing.write`
5. **Settings** → **Redirect URIs**: `http://127.0.0.1:8080/oauth/callback`
6. Скопируйте **App key** и **App secret**

## 2. Запуск локально

```powershell
cd "c:\Users\amira\Pictures\УНИВЕР ЛАБЫ\Облачные\DropboxLab"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# отредактируйте .env — ключи Dropbox и SECRET_KEY
uvicorn app.main:app --reload --host 127.0.0.1 --port 8080
```

Откройте [http://127.0.0.1:8080](http://127.0.0.1:8080) → **Войти через Dropbox**.

## 3. Соответствие методичке

| Требование | Где в приложении |
|------------|------------------|
| 2a Профиль пользователя | `/dashboard` |
| 2b Свободное/занятое место | `/dashboard` |
| 2c Папки | `/browse` — создать, просмотр, перемещение, удаление |
| 2d Файлы | `/browse` — загрузка, скачивание, замена, копия, перемещение, удаление |
| 2e Метаданные | «Свойства» у объекта → `/meta` |
| 3 Шаринг | `/share` |
| 4 Поиск | `/search` |

## 4. Скриншоты для отчёта

Сделайте снимки: главная (вход), dashboard, список файлов, метаданные, созданная shared link, поиск.

## 5. Замечания

- Токен хранится в подписанной httpOnly-cookie (8 часов).
- Поиск по **содержимому** работает только при включённом scope `files.content.read` и пере-авторизации после смены прав.

## 6. Деплой на VPS (`votingapp@195.133.1.33`)

Порт **18092** (WordPress — 18090, voting — 18080).

### С ПК (PowerShell, не внутри SSH)

```powershell
cd "c:\Users\amira\Pictures\УНИВЕР ЛАБЫ\Облачные\DropboxLab\scripts"
.\upload-to-server.ps1
```

### На сервере (bash)

```bash
cd ~/dropbox-lab
cp .env.example .env
nano .env   # DROPBOX_APP_KEY, DROPBOX_APP_SECRET, SECRET_KEY
bash server/deploy.sh
```

В [Dropbox App Console](https://www.dropbox.com/developers/apps) → **Redirect URIs** добавьте:

`http://195.133.1.33:18092/oauth/callback`

В панели **RUVDS** откройте входящий TCP **18092**, если снаружи не открывается.

Сайт: **http://195.133.1.33:18092**

Пересборка после правок кода — снова `.\upload-to-server.ps1` на ПК, затем на сервере:

```bash
cd ~/dropbox-lab && bash server/deploy.sh
```