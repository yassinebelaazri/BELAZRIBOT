import os

class BotConfig:
    def __init__(self):
        self.telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.openai_key = os.getenv("OPENAI_API_KEY")
        self.monthly_subscription = float(os.getenv("MONTHLY_SUBSCRIPTION_PRICE", 5.0))
        self.free_credits = int(os.getenv("FREE_CREDITS_PER_USER", 1))
        self.database_path = os.getenv("DATABASE_PATH", "bot_database.db")
        self.admin_id = int(os.getenv("ADMIN_USER_ID", 0))
