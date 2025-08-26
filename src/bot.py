"""
Main Telegram Bot for AI Image Generation
Handles user interactions, image generation, and payment processing
"""

import os
import logging
import asyncio
from datetime import datetime
from typing import Optional

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    filters, ContextTypes
)
from dotenv import load_dotenv

from database import BotDatabase
from image_generator import ImageGenerator
from payment_handler import PaymentHandler
from content_filter import ContentFilter

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TelegramAIBot:
    def __init__(self):
        """Initialize the bot with all required components"""
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN not found in environment variables")
        
        # Initialize components
        self.db = BotDatabase(os.getenv('DATABASE_PATH', 'bot_database.db'))
        self.image_generator = ImageGenerator()
        self.payment_handler = PaymentHandler()
        self.content_filter = ContentFilter()
        
        # Bot configuration
        self.monthly_price = float(os.getenv('MONTHLY_SUBSCRIPTION_PRICE', '5.00'))
        self.admin_id = int(os.getenv('ADMIN_USER_ID', '0'))
        
        # Create application
        self.application = Application.builder().token(self.token).build()
        self.setup_handlers()
    
    def setup_handlers(self):
        """Setup all command and message handlers"""
        # Command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("balance", self.balance_command))
        self.application.add_handler(CommandHandler("subscribe", self.subscribe_command))
        self.application.add_handler(CommandHandler("stats", self.stats_command))
        
        # Message handlers
        self.application.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND, self.handle_text_message
        ))
        
        # Callback query handler for inline keyboards
        self.application.add_handler(CallbackQueryHandler(self.handle_callback_query))
        
        logger.info("Bot handlers setup completed")
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user = update.effective_user
        user_id = user.id
        
        # Update user activity
        self.db.update_user_activity(user_id)
        
        # Check if user exists, create if not
        existing_user = self.db.get_user(user_id)
        if not existing_user:
            self.db.create_user(
                user_id=user_id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name
            )
            welcome_message = (
                f"🎉 Welcome to AI Image Generator Bot, {user.first_name}!\n\n"
                f"🎁 You've received 1 FREE image generation credit!\n\n"
                f"Simply send me a text description and I'll create an amazing image for you.\n\n"
                f"💡 Example: 'A beautiful sunset over mountains'\n\n"
                f"Use /help to see all available commands."
            )
        else:
            credits = self.db.get_user_credits(user_id)
            is_subscribed = self.db.is_user_subscribed(user_id)
            
            if is_subscribed:
                status = "🌟 Premium Subscriber (Unlimited images)"
            else:
                status = f"💳 Credits: {credits}"
            
            welcome_message = (
                f"👋 Welcome back, {user.first_name}!\n\n"
                f"Status: {status}\n\n"
                f"Send me a text description to generate an image!\n\n"
                f"Use /help for more information."
            )
        
        await update.message.reply_text(welcome_message)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = (
            "🤖 **AI Image Generator Bot Help**\n\n"
            "**Commands:**\n"
            "• /start - Start the bot and get welcome message\n"
            "• /help - Show this help message\n"
            "• /balance - Check your credit balance\n"
            "• /subscribe - View subscription options\n\n"
            "**How to use:**\n"
            "1. Send me a text description of the image you want\n"
            "2. Wait for the AI to generate your image\n"
            "3. Receive your custom image!\n\n"
            "**Examples:**\n"
            "• 'A cute cat wearing sunglasses'\n"
            "• 'Futuristic city at night with neon lights'\n"
            "• 'Beautiful landscape with mountains and lake'\n\n"
            "**Pricing:**\n"
            f"• New users get 1 FREE image\n"
            f"• Monthly subscription: ${self.monthly_price}/month for unlimited images\n\n"
            "**Need more credits?** Use /subscribe to see payment options!"
        )
        
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def balance_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /balance command"""
        user_id = update.effective_user.id
        self.db.update_user_activity(user_id)
        
        credits = self.db.get_user_credits(user_id)
        is_subscribed = self.db.is_user_subscribed(user_id)
        
        if is_subscribed:
            balance_text = (
                "🌟 **Premium Subscription Active**\n\n"
                "You have unlimited image generations!\n"
                "Your subscription includes:\n"
                "• Unlimited AI image generation\n"
                "• Priority processing\n"
                "• Premium support\n\n"
                "Thank you for being a premium subscriber! 💎"
            )
        else:
            balance_text = (
                f"💳 **Your Balance**\n\n"
                f"Credits: {credits}\n\n"
                f"Each image generation costs 1 credit.\n"
                f"Need more credits? Use /subscribe to see options!"
            )
        
        await update.message.reply_text(balance_text, parse_mode='Markdown')
    
    async def subscribe_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /subscribe command"""
        user_id = update.effective_user.id
        self.db.update_user_activity(user_id)
        
        is_subscribed = self.db.is_user_subscribed(user_id)
        
        if is_subscribed:
            subscribe_text = (
                "🌟 You're already a premium subscriber!\n\n"
                "Enjoy unlimited image generations! 🎨"
            )
            await update.message.reply_text(subscribe_text)
            return
        
        # Create payment options keyboard
        keyboard = [
            [InlineKeyboardButton("💳 PayPal", callback_data="pay_paypal")],
            [InlineKeyboardButton("💎 Stripe", callback_data="pay_stripe")],
            [InlineKeyboardButton("₿ Bitcoin (BTC)", callback_data="pay_btc")],
            [InlineKeyboardButton("💰 USDT (Tether)", callback_data="pay_usdt")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        subscribe_text = (
            f"🌟 **Premium Subscription**\n\n"
            f"💰 Price: ${self.monthly_price}/month\n\n"
            f"✅ **What you get:**\n"
            f"• Unlimited AI image generation\n"
            f"• Priority processing\n"
            f"• Premium support\n"
            f"• No waiting time\n\n"
            f"💳 **Choose your payment method:**"
        )
        
        await update.message.reply_text(
            subscribe_text, 
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stats command (admin only)"""
        user_id = update.effective_user.id
        
        if user_id != self.admin_id:
            await update.message.reply_text("❌ This command is only available for administrators.")
            return
        
        stats = self.db.get_user_stats()
        stats_text = (
            f"📊 **Bot Statistics**\n\n"
            f"👥 Total Users: {stats['total_users']}\n"
            f"🌟 Active Subscribers: {stats['active_subscribers']}\n"
            f"🎨 Total Images Generated: {stats['total_images']}\n\n"
            f"📅 Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        
        await update.message.reply_text(stats_text, parse_mode='Markdown')
    
    async def handle_text_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages for image generation"""
        user_id = update.effective_user.id
        prompt = update.message.text.strip()
        
        # Update user activity
        self.db.update_user_activity(user_id)
        
        # Check if user exists
        user = self.db.get_user(user_id)
        if not user:
            await update.message.reply_text(
                "❌ Please start the bot first using /start command."
            )
            return
        
        # Check content filter
        if not self.content_filter.is_safe_prompt(prompt):
            await update.message.reply_text(
                "❌ Sorry, I cannot generate images for this request. "
                "Please ensure your prompt doesn't contain inappropriate content."
            )
            return
        
        # Check if user has credits or subscription
        is_subscribed = self.db.is_user_subscribed(user_id)
        credits = self.db.get_user_credits(user_id)
        
        if not is_subscribed and credits <= 0:
            await self.send_payment_request(update)
            return
        
        # Send processing message
        processing_msg = await update.message.reply_text(
            "🎨 Generating your image... This may take a few seconds."
        )
        
        try:
            # Generate image
            image_url = await self.image_generator.generate_image(prompt)
            
            if image_url:
                # Deduct credit if not subscribed
                if not is_subscribed:
                    self.db.deduct_credit(user_id)
                
                # Save generation history
                self.db.save_image_generation(user_id, prompt, image_url)
                
                # Send image to user
                await update.message.reply_photo(
                    photo=image_url,
                    caption=f"🎨 Generated image for: '{prompt}'"
                )
                
                # Delete processing message
                await processing_msg.delete()
                
                # Show remaining credits if not subscribed
                if not is_subscribed:
                    remaining_credits = self.db.get_user_credits(user_id)
                    if remaining_credits > 0:
                        await update.message.reply_text(
                            f"✅ Image generated successfully!\n"
                            f"💳 Remaining credits: {remaining_credits}"
                        )
                    else:
                        await update.message.reply_text(
                            f"✅ Image generated successfully!\n"
                            f"💳 You've used all your credits. Use /subscribe to get unlimited access!"
                        )
                
            else:
                await processing_msg.edit_text(
                    "❌ Sorry, I couldn't generate the image. Please try again with a different prompt."
                )
                
        except Exception as e:
            logger.error(f"Error generating image: {e}")
            await processing_msg.edit_text(
                "❌ An error occurred while generating the image. Please try again later."
            )
    
    async def handle_callback_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle callback queries from inline keyboards"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        data = query.data
        
        if data.startswith("pay_"):
            payment_method = data.replace("pay_", "")
            await self.process_payment_request(query, payment_method)
    
    async def process_payment_request(self, query, payment_method: str):
        """Process payment request based on method"""
        user_id = query.from_user.id
        
        try:
            payment_info = self.payment_handler.create_payment_link(
                user_id, self.monthly_price, payment_method
            )
            
            if payment_info:
                if payment_method in ['paypal', 'stripe']:
                    message = (
                        f"💳 **Payment Link Generated**\n\n"
                        f"Click the link below to complete your payment:\n"
                        f"{payment_info['payment_url']}\n\n"
                        f"After successful payment, your subscription will be activated automatically!"
                    )
                else:  # Crypto payments
                    message = (
                        f"₿ **Crypto Payment Instructions**\n\n"
                        f"Send exactly **${self.monthly_price} USD** worth of {payment_method.upper()} to:\n\n"
                        f"`{payment_info['wallet_address']}`\n\n"
                        f"⚠️ **Important:**\n"
                        f"• Send the exact amount in USD equivalent\n"
                        f"• Include this reference: `{payment_info['reference']}`\n"
                        f"• Payment will be verified within 1-2 hours\n\n"
                        f"Contact support if you need assistance!"
                    )
                
                await query.edit_message_text(message, parse_mode='Markdown')
                
                # Save pending transaction
                self.db.save_transaction(
                    user_id, self.monthly_price, "USD", payment_method,
                    payment_info.get('transaction_id', ''), "pending"
                )
            else:
                await query.edit_message_text(
                    "❌ Sorry, payment processing is temporarily unavailable. Please try again later."
                )
                
        except Exception as e:
            logger.error(f"Payment processing error: {e}")
            await query.edit_message_text(
                "❌ An error occurred while processing your payment request. Please try again."
            )
    
    async def send_payment_request(self, update: Update):
        """Send payment request when user has no credits"""
        keyboard = [
            [InlineKeyboardButton("🌟 Get Unlimited Access", callback_data="pay_options")],
            [InlineKeyboardButton("💳 PayPal", callback_data="pay_paypal")],
            [InlineKeyboardButton("💎 Stripe", callback_data="pay_stripe")],
            [InlineKeyboardButton("₿ Bitcoin", callback_data="pay_btc")],
            [InlineKeyboardButton("💰 USDT", callback_data="pay_usdt")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        message = (
            f"💳 **No Credits Remaining**\n\n"
            f"You've used all your free credits!\n\n"
            f"🌟 **Get Premium Subscription:**\n"
            f"• Price: ${self.monthly_price}/month\n"
            f"• Unlimited image generation\n"
            f"• Priority processing\n"
            f"• Premium support\n\n"
            f"💳 **Choose payment method:**"
        )
        
        await update.message.reply_text(
            message,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    
    def run(self):
        """Start the bot"""
        logger.info("Starting Telegram AI Image Bot...")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    try:
        bot = TelegramAIBot()
        bot.run()
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")
        print(f"Error: {e}")
        print("Please check your configuration and try again.")

