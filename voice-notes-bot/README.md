# Voice → Text → Яндекс Заметки Bot (Max)

Production-ready SaaS сервис для обработки голосовых сообщений из Max:
- принимает voice webhook от Max;
- распознаёт речь через Yandex SpeechKit;
- создаёт заметку в Яндекс (через Disk API);
- управляет подписками и лимитами;
- принимает оплату через ЮKassa;
- работает в асинхронной архитектуре FastAPI + Celery + Redis + PostgreSQL.

## План разработки (этапы)

1. **Foundation**
   - Каркас репозитория, конфиги, Docker, базовые зависимости.
2. **Domain + Data**
   - Модели `User`, `Subscription`, `Message`, `Payment`, слой сервисов.
3. **Integrations**
   - Клиенты Max API, Yandex STT, Yandex Disk/Notes, ЮKassa.
4. **Async Pipeline**
   - Celery worker, ретраи, очереди, обработка voice pipeline.
5. **API Layer**
   - Webhooks, платежные эндпоинты, healthcheck, ограничение запросов.
6. **Security + Reliability**
   - HMAC-подпись webhook, шифрование токенов, логирование, error middleware.
7. **Quality**
   - Unit + integration тесты, README, deploy docs, seed + Makefile.

## Архитектура

Компоненты:
- **FastAPI app** — REST/Webhook API (`app/main.py`, `app/api/routes.py`)
- **PostgreSQL** — пользователи, сообщения, подписки, платежи
- **Redis** — broker/result backend + runtime cache
- **Celery worker** — обработка тяжелых задач STT/Notes
- **Yandex SpeechKit** — STT
- **Yandex Disk API** — сохранение заметок
- **ЮKassa API** — оплата подписки

Поток voice:
1. Max отправляет webhook `/api/v1/webhooks/max`.
2. Подпись webhook валидируется (`X-Max-Signature`).
3. Создаётся Celery task `process_voice_task`.
4. Worker скачивает voice → распознаёт STT → форматирует заметку → создаёт файл в Яндекс.
5. В БД сохраняются сообщение и usage.

## Тарифы

- `FREE` — 10 сообщений
- `BASIC` — 299 ₽
- `PRO` — 599 ₽
- `BUSINESS` — 1490 ₽

## Структура

```text
voice-notes-bot/
 ├── app/
 │   ├── api/
 │   ├── services/
 │   ├── models/
 │   ├── workers/
 │   ├── core/
 │   └── utils/
 ├── migrations/
 ├── tests/
 ├── docker/
 ├── .env.example
 ├── docker-compose.yml
 ├── requirements.txt
 ├── README.md
 └── run.sh
```

## Быстрый старт локально

```bash
cd voice-notes-bot
cp .env.example .env
# заполните секреты

docker compose up --build
```

Swagger UI: `http://localhost:8000/docs`

Healthcheck: `GET /api/v1/health`

---

## Подробная инструкция «с нуля» для установки на сервер (для новичка)

Ниже — пошаговый сценарий, который можно выполнять буквально по пунктам, даже без опыта программирования.

### 0) Что вам понадобится заранее

Подготовьте:
1. **Сервер (VPS)** с Ubuntu 22.04/24.04, минимум 2 CPU, 4 GB RAM.
2. **Домен** (например `bot.yourdomain.ru`) и доступ к панели DNS.
3. Аккаунты и доступы:
   - Max Bot API (токен бота + секрет подписи webhook);
   - Yandex Cloud (SpeechKit + сервисный ключ/API key + `folder_id`);
   - Yandex 360 / Яндекс Диск (куда будут складываться заметки);
   - YooKassa (shop id + secret key);
4. Локальный компьютер с Terminal (macOS/Linux) или PowerShell (Windows).

> Важно: не публикуйте секреты (токены/ключи) в открытый доступ и не отправляйте их в мессенджеры.

### 1) Первичная настройка сервера Ubuntu

Подключитесь по SSH (данные выдаёт хостинг):

```bash
ssh root@<IP_СЕРВЕРА>
```

Обновите пакеты:

```bash
apt update && apt upgrade -y
```

Создайте отдельного пользователя (безопаснее, чем работать из root):

```bash
adduser deploy
usermod -aG sudo deploy
```

Разрешите firewall:

```bash
ufw allow OpenSSH
ufw allow 80
ufw allow 443
ufw enable
```

### 2) Установка Docker и Docker Compose plugin

Выполните:

```bash
apt install -y ca-certificates curl gnupg
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

apt update
apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

Проверка:

```bash
docker --version
docker compose version
```

### 3) Клонирование проекта на сервер

Переключитесь на пользователя `deploy`:

```bash
su - deploy
```

Склонируйте репозиторий:

```bash
git clone <URL_ВАШЕГО_GITHUB_РЕПО>
cd V2T1/voice-notes-bot
```

Создайте `.env`:

```bash
cp .env.example .env
```

### 4) Подключение Max Bot API

1. В кабинете Max создайте бота.
2. Получите:
   - `MAX_BOT_TOKEN`
   - `MAX_WEBHOOK_SECRET`
3. После запуска сервиса (на шаге 9) задайте webhook URL:
   - `https://bot.yourdomain.ru/api/v1/webhooks/max`
4. Убедитесь, что Max шлёт подпись в заголовке `X-Max-Signature`.

Что внести в `.env`:
- `MAX_BOT_TOKEN=...`
- `MAX_WEBHOOK_SECRET=...`

### 5) Подключение Yandex SpeechKit (распознавание речи)

1. Войдите в Yandex Cloud.
2. Создайте каталог (folder), запомните `folder_id`.
3. Подключите сервис SpeechKit.
4. Создайте API-ключ/сервисный ключ с правами на STT.

Что внести в `.env`:
- `YANDEX_API_KEY=...`
- `YANDEX_FOLDER_ID=...`

Проверка перед боем: отправьте короткое тестовое аудио, убедитесь, что ответ содержит текст распознавания.

### 6) Подключение Яндекс Заметок / Диска

В текущем проекте заметка создаётся как текстовый файл через Yandex Disk API.

1. Подготовьте OAuth-токен/доступ к Яндекс Диску (с правами записи).
2. Укажите путь папки, куда будут сохраняться заметки.
3. Убедитесь, что токен не истёк и имеет доступ к записи файлов.

Что внести в `.env`:
- используйте API-ключ/токен Яндекса в `YANDEX_API_KEY` (или отдельный секрет, если вы расширите конфиг).

### 7) Подключение YooKassa (оплата подписок)

1. Зарегистрируйте магазин в YooKassa.
2. В личном кабинете получите:
   - `shopId`
   - `secret key`
3. Настройте webhook в YooKassa на URL:
   - `https://bot.yourdomain.ru/api/v1/webhooks/payment`
4. Включите события успешной оплаты (`payment.succeeded`).

Что внести в `.env`:
- `YOOKASSA_SHOP_ID=...`
- `YOOKASSA_SECRET=...`

### 8) Заполнение `.env` полностью

Откройте файл:

```bash
nano .env
```

Минимально заполните все обязательные параметры:

```env
ENVIRONMENT=production
API_PREFIX=/api/v1

DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/voice_notes
SYNC_DATABASE_URL=postgresql://postgres:postgres@postgres:5432/voice_notes
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2

MAX_BOT_TOKEN=...
MAX_BOT_API_BASE=https://botapi.max.ru
MAX_WEBHOOK_SECRET=...

YANDEX_API_KEY=...
YANDEX_FOLDER_ID=...
YANDEX_NOTES_API_URL=https://cloud-api.yandex.net/v1/disk/resources/upload

YOOKASSA_SHOP_ID=...
YOOKASSA_SECRET=...

ENCRYPTION_KEY=...
FREE_MESSAGES_LIMIT=10
RATE_LIMIT_PER_MINUTE=30
SUBSCRIPTION_BASIC_PRICE=299
SUBSCRIPTION_PRO_PRICE=599
SUBSCRIPTION_BUSINESS_PRICE=1490
```

Сгенерировать `ENCRYPTION_KEY` можно командой:

```bash
python3 - <<'PY'
from cryptography.fernet import Fernet
print(Fernet.generate_key().decode())
PY
```

### 9) Запуск сервиса

Из папки `voice-notes-bot`:

```bash
docker compose up -d --build
```

Проверка контейнеров:

```bash
docker compose ps
```

Проверка здоровья API:

```bash
curl http://localhost:8000/api/v1/health
```

Ожидается JSON со статусом `ok`.

### 10) Подключение домена и HTTPS (Nginx + Certbot)

#### 10.1 DNS
В панели домена создайте `A`-запись:
- `bot.yourdomain.ru` → IP вашего сервера.

#### 10.2 Установка Nginx + Certbot

```bash
sudo apt install -y nginx certbot python3-certbot-nginx
```

#### 10.3 Конфиг Nginx

Создайте файл `/etc/nginx/sites-available/voice-notes-bot`:

```nginx
server {
    listen 80;
    server_name bot.yourdomain.ru;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Активируйте:

```bash
sudo ln -s /etc/nginx/sites-available/voice-notes-bot /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

#### 10.4 HTTPS сертификат

```bash
sudo certbot --nginx -d bot.yourdomain.ru
```

После этого у вас будет рабочий HTTPS URL для webhook’ов Max и YooKassa.

### 11) Финальное подключение webhook’ов

После HTTPS настройки:
1. В Max укажите webhook:
   - `https://bot.yourdomain.ru/api/v1/webhooks/max`
2. В YooKassa укажите webhook:
   - `https://bot.yourdomain.ru/api/v1/webhooks/payment`

### 12) Проверка «всё работает» (чек-лист)

1. Открывается Swagger: `https://bot.yourdomain.ru/docs`
2. Работает health: `https://bot.yourdomain.ru/api/v1/health`
3. Голос из Max приходит в webhook (смотрите логи).
4. Worker обрабатывает задачу без ошибок.
5. На Яндекс Диске появляется заметка-файл.
6. Успешный платёж в YooKassa меняет подписку пользователя.

Проверка логов:

```bash
docker compose logs -f app
docker compose logs -f worker
```

### 13) Если что-то не работает

- `401/403` в webhook — проверьте `MAX_WEBHOOK_SECRET` и подпись `X-Max-Signature`.
- Ошибки STT — проверьте `YANDEX_API_KEY`, `YANDEX_FOLDER_ID`, права ключа.
- Нет заметок в Яндексе — проверьте права на запись в Диск/папку.
- Платежи не активируют подписку — проверьте webhook URL и событие `payment.succeeded` в YooKassa.
- Контейнеры не поднимаются — проверьте `.env` и `docker compose logs`.

---

## Переменные окружения

См. `.env.example`:
- `DATABASE_URL`, `REDIS_URL`
- `YANDEX_API_KEY`, `YANDEX_FOLDER_ID`
- `YOOKASSA_SHOP_ID`, `YOOKASSA_SECRET`
- `MAX_BOT_TOKEN`, `MAX_WEBHOOK_SECRET`
- `ENCRYPTION_KEY`

## Запуск без Docker

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Worker:

```bash
celery -A app.workers.celery_app:celery_app worker --loglevel=INFO -Q voice
```

## Тесты

```bash
pytest -q
```

## Деплой

### Docker (рекомендуется)
1. Скопировать проект на сервер Ubuntu.
2. Создать `.env` на основе `.env.example`.
3. `docker compose up -d --build`.
4. Настроить reverse proxy (Nginx) на `localhost:8000`.

### VPS (Ubuntu) + Nginx + HTTPS
1. Установить Docker + Docker Compose plugin.
2. Поднять сервисы `app`, `worker`, `postgres`, `redis`.
3. Конфиг Nginx:
   - upstream `127.0.0.1:8000`
   - proxy headers + websocket support
4. Выпустить TLS через Certbot:
   - `sudo certbot --nginx -d your-domain.ru`
5. Ограничить firewall (80/443), скрыть внутренние порты.

## Примеры запросов

### Webhook Max

```bash
curl -X POST http://localhost:8000/api/v1/webhooks/max \
  -H 'Content-Type: application/json' \
  -H 'X-Max-Signature: <hmac_sha256>' \
  -d '{"event_id":"e1","user_id":"u1","voice_file_id":"f1","timestamp":"2026-03-27T10:00:00"}'
```

### Создать платеж

```bash
curl -X POST http://localhost:8000/api/v1/payments/create \
  -H 'Content-Type: application/json' \
  -d '{"user_id":"u1","plan":"PRO"}'
```

## Подготовка к GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin <repo_url>
git push -u origin main
```

## Надёжность и безопасность

- HMAC webhook signature verification
- Retry задач Celery (exponential backoff)
- Глобальная обработка ошибок API
- Структурированное логирование
- Шифрование токенов в БД (`CryptoService`)
- Rate limiting через `slowapi`
