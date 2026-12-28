import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from model import generate


async def start(update, context):
    await update.message.reply_text(
        "Привет! Задайте вопрос на русском языке. /reset — забыть диалог, /help — справка."
    )


async def help_command(update, context):
    await update.message.reply_text(
        "Пришлите текст до 2000 символов. Я учитываю последние четыре пары реплик. "
        "Команда /reset очищает контекст."
    )


async def reset(update, context):
    context.chat_data.clear()
    await update.message.reply_text("История очищена. Начнём заново!")


async def reply(update, context):
    message = update.message
    question = message.text.strip()
    if not 1 <= len(question) <= 2000:
        await message.reply_text("Введите от 1 до 2000 символов.")
        return
    history = context.chat_data.get("history", [])
    user = {"role": "user", "content": question}
    system = {"role": "system", "content": "Отвечай на русском языке, кратко и понятно."}
    try:
        answer = await generate([system, *history, user])
    except httpx.TimeoutException:
        await message.reply_text("Время ожидания истекло. Попробуйте ещё раз.")
        return
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        await message.reply_text("Модель недоступна. Проверьте подключение и настройки.")
        return

    # Оставляем запас до ограничения Telegram на длину сообщения.
    for offset in range(0, len(answer), 4000):
        await message.reply_text(answer[offset:offset + 4000])
    context.chat_data["history"] = (history + [user, {"role": "assistant", "content": answer}])[-8:]


async def show_address(app):
    print(f"Бот готов. Откройте https://t.me/{app.bot.username} и отправьте /start.", flush=True)


def build_app(token):
    app = Application.builder().token(token).post_init(show_address).build()
    private = filters.ChatType.PRIVATE
    app.add_handler(CommandHandler("start", start, filters=private))
    app.add_handler(CommandHandler("help", help_command, filters=private))
    app.add_handler(CommandHandler("reset", reset, filters=private))
    app.add_handler(MessageHandler(private & filters.TEXT & ~filters.COMMAND, reply))
    return app


if __name__ == "__main__":
    load_dotenv(Path(__file__).with_name(".env"))
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("Создайте .env по образцу .env.example и укажите TELEGRAM_BOT_TOKEN.")
    build_app(token).run_polling(allowed_updates=[Update.MESSAGE])
