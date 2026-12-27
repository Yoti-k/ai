"""Клиент GigaChat API для Telegram-бота."""

from __future__ import annotations

import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

AUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
CHAT_URL = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
TOKEN_TTL_SECONDS = 25 * 60
_token_lock = threading.Lock()
_access_token = ""
_token_expires_at = 0.0


class GigaChatError(RuntimeError):
    """Понятная ошибка подключения или ответа GigaChat."""


def _auth_key() -> str:
    value = os.getenv("GIGACHAT_AUTH_KEY", "").strip()
    if not value:
        raise GigaChatError("Не найден GIGACHAT_AUTH_KEY. Вставьте Authorization Key в файл .env.")
    return value


def _token_from_response(response: requests.Response) -> str:
    if not response.ok:
        raise GigaChatError(f"Ошибка авторизации GigaChat ({response.status_code}): {response.text[:300]}")
    try:
        return str(response.json()["access_token"])
    except (KeyError, TypeError, ValueError) as exc:
        raise GigaChatError("GigaChat вернул некорректный токен авторизации.") from exc


def _get_access_token() -> str:
    global _access_token, _token_expires_at
    with _token_lock:
        if _access_token and time.time() < _token_expires_at:
            return _access_token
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
            raise GigaChatError("Не удалось подключиться к авторизации GigaChat.") from exc
        _access_token = _token_from_response(response)
        _token_expires_at = time.time() + TOKEN_TTL_SECONDS
        return _access_token


def _system_prompt() -> str:
    prompt_path = Path(__file__).with_name("prompts") / "prompt_1.txt"
    if prompt_path.exists():
        return prompt_path.read_text(encoding="utf-8")
    return "Отвечай вежливо, понятно и по существу."


def chat_with_llm(user_message: str, history: list[dict[str, str]] | None = None) -> str:
    messages: list[dict[str, str]] = [{"role": "system", "content": _system_prompt()}]
    if history:
        messages.extend(item for item in history[-10:] if item.get("role") in {"user", "assistant"})
    messages.append({"role": "user", "content": user_message})
    payload: dict[str, Any] = {
        "model": os.getenv("GIGACHAT_MODEL", "GigaChat"),
        "messages": messages,
        "stream": False,
        "temperature": float(os.getenv("GIGACHAT_TEMPERATURE", "0.3")),
        "max_tokens": int(os.getenv("GIGACHAT_MAX_TOKENS", "512")),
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
        raise GigaChatError(f"Ошибка GigaChat ({response.status_code}): {response.text[:300]}")
    try:
        answer = response.json()["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise GigaChatError("GigaChat вернул некорректный ответ.") from exc
    if not answer:
        raise GigaChatError("GigaChat не вернул текст ответа.")
    return answer
