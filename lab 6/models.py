from __future__ import annotations

import os
import uuid
from typing import Any

import requests


AUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
CHAT_URL = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"


class GigaChatError(RuntimeError):
    """Readable error returned to the Flask route."""


def _auth_key() -> str:
    key = os.getenv("GIGACHAT_AUTH_KEY", "").strip()
    if not key:
        raise GigaChatError("Не найден GIGACHAT_AUTH_KEY. Вставьте ключ в файл .env.")
    return key


def _get_access_token() -> str:
    headers = {
        "Authorization": f"Basic {_auth_key()}",
        "RqUID": str(uuid.uuid4()),
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
    }
    try:
        response = requests.post(
            AUTH_URL,
            headers=headers,
            data={"scope": os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS")},
            timeout=30,
            verify=False,
        )
    except requests.RequestException as exc:
        raise GigaChatError("Не удалось подключиться к серверу авторизации GigaChat.") from exc

    if not response.ok:
        detail = response.text[:300]
        raise GigaChatError(f"Ошибка авторизации GigaChat ({response.status_code}): {detail}")
    try:
        return str(response.json()["access_token"])
    except (KeyError, TypeError, ValueError) as exc:
        raise GigaChatError("GigaChat вернул некорректный токен авторизации.") from exc


def chat_with_gigachat(message: str, history: Any) -> str:
    messages: list[dict[str, str]] = []
    if isinstance(history, list):
        for item in history[-20:]:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = item.get("content")
            if role in {"user", "assistant", "system"} and isinstance(content, str) and content.strip():
                messages.append({"role": role, "content": content.strip()})
    messages.append({"role": "user", "content": message})

    payload = {
        "model": os.getenv("GIGACHAT_MODEL", "GigaChat"),
        "messages": messages,
        "stream": False,
        "temperature": float(os.getenv("GIGACHAT_TEMPERATURE", "0.7")),
        "max_tokens": int(os.getenv("GIGACHAT_MAX_TOKENS", "1024")),
    }
    try:
        response = requests.post(
            CHAT_URL,
            headers={"Authorization": f"Bearer {_get_access_token()}", "Content-Type": "application/json"},
            json=payload,
            timeout=120,
            verify=False,
        )
    except requests.RequestException as exc:
        raise GigaChatError("Не удалось подключиться к API GigaChat.") from exc

    if not response.ok:
        detail = response.text[:300]
        raise GigaChatError(f"Ошибка GigaChat ({response.status_code}): {detail}")
    try:
        answer = response.json()["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise GigaChatError("GigaChat вернул некорректный ответ.") from exc
    if not answer:
        raise GigaChatError("GigaChat не вернул текст ответа.")
    return answer
