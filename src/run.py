from bot_config import BotConfig
from bot_main import TelegramBot

def main():
    config = BotConfig()
    bot = TelegramBot(config)
    bot.start()

if __name__ == "__main__":
    main()
