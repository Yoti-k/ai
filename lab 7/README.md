# Лабораторная работа №7 — Telegram-бот с GigaChat

Исходное задание использует YandexGPT (`YA_API_KEY` и `YA_FOLDER_ID`). В этой версии интеграция заменена на GigaChat: нужен Telegram-токен и Authorization Key GigaChat.

## Установка на Windows

```powershell
cd "C:\Users\Ярослав\Desktop\ai\lab 7"
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

В `.env` заполните:

- `TELEGRAM_BOT_TOKEN` — токен бота от [@BotFather](https://t.me/BotFather);
- `GIGACHAT_AUTH_KEY` — **Authorization Key** из кабинета GigaChat, не OAuth-токен.

## Запуск

```powershell
python bot.py
```

Откройте Telegram, найдите своего бота и отправьте `/start`, затем обычное сообщение. Для очистки контекста используется `/clear`. Остановка: `Ctrl+C`.

## Структура

```text
lab 7/
├── bot.py                 # Telegram-обработчики и запуск polling
├── model.py               # авторизация и запросы к GigaChat
├── prompts/prompt_1.txt   # системный промпт
├── requirements.txt
├── .env.example
└── README.md
```

Ключи не вставляйте в код и не публикуйте файл `.env`.
