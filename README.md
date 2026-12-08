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

## 2. Запуск на Railway (рекомендуется)

1. Загрузите эту папку в приватный репозиторий GitHub.
2. https://railway.com → **New Project → Deploy from GitHub repo** → выберите репозиторий. Railway сам соберёт Dockerfile.
3. **+ New → Database → PostgreSQL**. В сервисе бота в **Variables** добавьте `DATABASE_URL=${{Postgres.DATABASE_URL}}`.
4. В **Variables** добавьте:
   - `BOT_TOKEN` — токен от @BotFather (только здесь, никому его не пересылайте)
   - `GEMINI_API_KEY` — ключ из шага 1
5. **Settings → Networking → Generate Domain**. Получите адрес вида `https://xxx.up.railway.app`
   и добавьте переменную `WEBAPP_URL` с этим адресом. Сервис перезапустится.
6. В @BotFather: `/mybots → Pull_Hisobot → Bot Settings → Configure Mini App → Enable Mini App` и укажите тот же `WEBAPP_URL`.
   Кнопка «Hisobot» у поля ввода бот выставляет сам.

Важно: должен работать только один экземпляр бота (polling). Не запускайте его одновременно локально и на сервере.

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
| `WEBAPP_URL` | публичный HTTPS-адрес сервиса |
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
