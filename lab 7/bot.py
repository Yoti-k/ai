"""Telegram-бот-консультант с ответами GigaChat."""

from __future__ import annotations

import asyncio
import logging
import os
from logging.handlers import RotatingFileHandler

from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from model import GigaChatError, chat_with_llm

load_dotenv()


def configure_logging() -> None:
    os.makedirs("logs", exist_ok=True)
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    file_handler = RotatingFileHandler("logs/bot.log", maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logging.basicConfig(level=logging.INFO, handlers=[file_handler, logging.StreamHandler()], format=formatter._fmt)


logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.chat_data["history"] = []
    await update.message.reply_text(
        "Здравствуйте! Я консультант на базе GigaChat. Задайте вопрос, и я постараюсь помочь.\n\n"
        "Для очистки истории используйте /clear."
    )


async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.chat_data["history"] = []
    await update.message.reply_text("История диалога очищена.")


async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    user_message = update.message.text.strip()
    if not user_message:
        return

    history = context.chat_data.setdefault("history", [])
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.TYPING)
    try:
        answer = await asyncio.to_thread(chat_with_llm, user_message, history)
    except GigaChatError as exc:
        logger.exception("GigaChat request failed")
        await update.message.reply_text(f"Не удалось получить ответ: {exc}")
        return
    except Exception:
        logger.exception("Unexpected bot error")
        await update.message.reply_text("Произошла внутренняя ошибка. Попробуйте ещё раз.")
        return

    history.extend([
        {"role": "user", "content": user_message},
        {"role": "assistant", "content": answer},
    ])
    del history[:-20]
    await update.message.reply_text(answer)


def main() -> None:
    configure_logging()
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token or token.startswith("PASTE_"):
        raise RuntimeError(
            "Не найден настоящий TELEGRAM_BOT_TOKEN. Получите новый токен у @BotFather "
            "и вставьте его в файл .env."
        )

    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("clear", clear))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
    logger.info("Telegram-бот запущен")
    # Python 3.14 больше не создаёт event loop автоматически.
    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
