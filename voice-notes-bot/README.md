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

