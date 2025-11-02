# Bot.py
import os
import logging
import nest_asyncio
from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters

nest_asyncio.apply()
load_dotenv()

import Db, Handlers

BOT_TOKEN = os.getenv("BOT_TOKEN")
DB_PATH = os.getenv("DB_PATH", "loanbot.db")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN در .env تنظیم نشده است.")

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)

async def main():
    # init db
    Db.init_db(DB_PATH)
    app = ApplicationBuilder().token(BOT_TOKEN).concurrent_updates(True).build()

    # handlers
    app.add_handler(CommandHandler("start", Handlers.start))
    app.add_handler(CallbackQueryHandler(Handlers.callback_router))
    app.add_handler(CallbackQueryHandler(Handlers.bank_choice_cb, pattern="^bank\\|"))
    app.add_handler(CallbackQueryHandler(Handlers.action_cb, pattern="^action\\|"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, Handlers.text_handler))
    app.add_handler(MessageHandler(filters.PHOTO | filters.Document.ALL, Handlers.receipt_handler))

    # job queue: cleanup
    job_interval_seconds = 60 * 60  # hourly
    app.job_queue.run_repeating(Handlers.cleanup_job, interval=job_interval_seconds, first=30)

    print("Bot started")
    await app.run_polling()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())