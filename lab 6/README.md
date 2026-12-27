# Лабораторная работа №6 — чат с GigaChat

Flask-приложение для общения с GigaChat через API. В проекте уже всё подготовлено: нужно только вставить свой ключ в файл `.env`.

## 1. Получение ключа

Создайте API-ключ в кабинете GigaChat. Нужен именно **Authorization Key** (обычно это строка в формате Base64), а не готовый OAuth-токен.

## 2. Установка

Откройте PowerShell в папке проекта:

```powershell
cd "C:\Users\Ярослав\Desktop\ai\lab 6"
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 3. Вставка API-ключа

Создайте копию `.env.example` с именем `.env`:

```powershell
Copy-Item .env.example .env
notepad .env
```

Замените значение:

```env
GIGACHAT_AUTH_KEY=ваш_ключ_сюда
```

Ключ хранится только локально и не должен публиковаться в GitHub.

## 4. Запуск

Убедитесь, что виртуальное окружение активно, затем выполните:

```powershell
python app.py
```

Откройте в браузере:

```text
http://127.0.0.1:5000
```

Остановка сервера: `Ctrl+C`.

## Структура проекта

```text
lab 6/
├── app.py                 # Flask-сервер и маршрут чата
├── models.py              # авторизация и запросы к GigaChat
├── requirements.txt       # зависимости
├── .env.example           # шаблон настроек API
├── templates/index.html   # HTML-интерфейс
└── static/                # CSS и JavaScript
```

Если появляется ошибка авторизации, проверьте, что вставлен именно Authorization Key, без кавычек и пробелов.
