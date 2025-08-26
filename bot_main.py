from telegram import Bot
from telegram.ext import Application, CommandHandler
from bot_config import BotConfig

class TelegramBot:
    def __init__(self, config: BotConfig):
        self.config = config
        self.app = Application.builder().token(config.telegram_token).build()

        # Example command
        self.app.add_handler(CommandHandler("start", self.start_command))

    async def start_command(self, update, context):
        await update.message.reply_text("🤖 Welcome to the AI Image Generator Bot!")

    def start(self):
        self.app.run_polling()
