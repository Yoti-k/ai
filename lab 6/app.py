from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from models import GigaChatError, chat_with_gigachat

load_dotenv()

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/chat")
def chat():
    data: dict[str, Any] = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    history = data.get("history", [])

    if not message:
        return jsonify(error="Введите сообщение."), 400

    try:
        answer = chat_with_gigachat(message, history)
        return jsonify(answer=answer)
    except GigaChatError as exc:
        return jsonify(error=str(exc)), 502
    except Exception:
        app.logger.exception("Unexpected GigaChat error")
        return jsonify(error="Произошла внутренняя ошибка сервера."), 500


if __name__ == "__main__":
    # 0.0.0.0 разрешает подключения с других устройств в вашей сети.
    # Для доступа только с этого ПК используйте HOST=127.0.0.1 в .env.
    app.run(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "5000")),
        debug=True,
    )
