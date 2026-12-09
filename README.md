# Pull Hisobot

Telegram-бот для учёта расходов и доходов + Mini App с отчётами.

- Записать расход одним сообщением: текстом (`tushlik 45k`, `такси 18 000, хлеб 6000`), голосовым или фото чека.
- Google Gemini распознаёт сумму, категорию, дату и способ оплаты (наличные/карта). Чек разбивается по позициям.
- Кнопки под каждой записью: сменить категорию, счёт или удалить. `/undo` отменяет последнюю запись.
- Команды: `/today`, `/week`, `/month`, `/balance`, `/lang`, `/help`.
- Ежедневный отчёт в 21:00 (Ташкент), напоминание, если за день ничего не записано, и недельный отчёт по воскресеньям.
- Mini App: главная (потрачено сегодня, баланс, быстрый ввод, фото чека), история с поиском и корзиной,
  добавление вручную с клавиатурой, отчёт за месяц (категории, график с прогнозом, по дням, AI-совет),
  бюджеты, счета и начальный баланс, свои категории, выгрузка CSV, языки узбекский и русский.

Стек: Python 3.13, aiogram 3, FastAPI, SQLAlchemy (SQLite или PostgreSQL), Google Gemini, Mini App на чистом HTML/JS.
Бот и Mini App работают в одном процессе (`python main.py`).

## 1. Ключ Gemini (бесплатно)

1. Откройте https://aistudio.google.com/apikey и войдите в Google-аккаунт.
2. Нажмите **Create API key** и сохраните ключ, он пойдёт в `GEMINI_API_KEY`.

Без ключа бот всё равно понимает простой текст («taksi 18k»), но не голос и не фото.

## 2. Бесплатный запуск: Render + Neon

Render бесплатно запускает сам бот, Neon бесплатно хранит базу данных (на Render бесплатная база удаляется через 30 дней).
На Render бот автоматически работает через webhook, поэтому «засыпание» сервиса после 15 минут простоя не теряет сообщения:
первое сообщение будит его примерно за минуту.

**База (Neon):** https://neon.com → Sign up → Create project (регион Europe/Frankfurt) → на панели нажмите **Connect**
и скопируйте строку подключения `postgresql://...`.

**Сервер (Render):** https://render.com → Sign up через GitHub → **New → Web Service** → выберите репозиторий `pull_hisobot`
→ Language: **Docker**, Instance type: **Free** → в **Environment Variables** добавьте:
- `BOT_TOKEN` — токен от @BotFather
- `GEMINI_API_KEY` — ключ Gemini
- `DATABASE_URL` — строка из Neon

→ **Deploy Web Service**. Адрес вида `https://pull-hisobot.onrender.com` бот подхватит сам (`WEBAPP_URL` указывать не нужно).

**Mini App:** в @BotFather `/mybots → Pull_Hisobot → Bot Settings → Configure Mini App → Enable Mini App` и вставьте адрес сервиса.

**Чтобы не засыпал** (иначе ежедневный отчёт в 21:00 может не прийти): https://uptimerobot.com → Add New Monitor → HTTP(s),
адрес `https://<ваш-сервис>.onrender.com/health`, интервал 5 минут. Бесплатных 750 часов Render в месяц хватает на один сервис.

## 2б. Railway (платно, от $5 в месяц, без засыпания)

1. https://railway.com → **New Project → Deploy from GitHub repo** → выберите репозиторий.
2. **+ New → Database → PostgreSQL**, в сервисе бота добавьте `DATABASE_URL=${{Postgres.DATABASE_URL}}`.
3. Добавьте `BOT_TOKEN` и `GEMINI_API_KEY`.
4. **Settings → Networking → Generate Domain** и добавьте переменную `WEBAPP_URL` с этим адресом.
5. В @BotFather включите Mini App с тем же адресом.

Важно: в режиме polling (локально, Railway) должен работать только один экземпляр бота.

## 3. Запуск на своём компьютере / VPS

```bash
cp .env.example .env        # заполните BOT_TOKEN и GEMINI_API_KEY
python -m venv venv && . venv/bin/activate
pip install -r requirements.txt
python main.py
```

Mini App в Telegram открывается только по HTTPS. Для локальной проверки можно использовать туннель
(например `cloudflared tunnel --url http://localhost:8080`) и указать его адрес в `WEBAPP_URL`.
Чтобы посмотреть Mini App в обычном браузере без Telegram, задайте `DEV_USER_ID=<ваш Telegram id>`
(только локально, не на сервере).

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `BOT_TOKEN` | токен бота от @BotFather |
| `GEMINI_API_KEY` | ключ Google AI Studio |
| `GEMINI_MODEL` | модель, по умолчанию `gemini-2.5-flash` |
| `WEBAPP_URL` | публичный HTTPS-адрес сервиса (на Render берётся автоматически) |
| `BOT_MODE` | `webhook` или `polling`; на Render по умолчанию webhook, иначе polling |
| `DATABASE_URL` | SQLite по умолчанию, PostgreSQL для продакшена |
| `TZ_NAME` | часовой пояс, по умолчанию `Asia/Tashkent` |
| `DAILY_REPORT_TIME` | время ежедневного отчёта, по умолчанию `21:00` |

## Структура

```
main.py            запуск: веб-сервер + бот
app/bot.py         обработчики Telegram
app/ai.py          разбор текста, голоса и чеков через Gemini (+ запасной парсер)
app/api.py         API для Mini App (проверка подписи Telegram initData)
app/services.py    работа с базой, отчёты, баланс, бюджеты
app/texts.py       тексты на узбекском и русском, категории
webapp/            Mini App (index.html, style.css, app.js)
```
