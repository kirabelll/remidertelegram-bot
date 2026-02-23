import os
import asyncio
from datetime import datetime, date, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import logging
from dotenv import load_dotenv

from database import Database

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TelegramBot:
    def __init__(self, database: Database):
        self.db = database
        self.token = os.getenv("BOT_TOKEN")
        self.webapp_url = os.getenv("WEBAPP_URL", "http://localhost:8000")
        
        if not self.token:
            raise ValueError("BOT_TOKEN is required in .env file")
        
        # Initialize bot application
        self.application = Application.builder().token(self.token).build()
        
        # Add handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("webapp", self.webapp_command))
        self.application.add_handler(CommandHandler("list", self.list_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, self.web_app_data))
        
        # Initialize scheduler for reminders
        self.scheduler = AsyncIOScheduler()
        self.scheduler.add_job(
            self.check_expiring_licenses,
            CronTrigger(hour=9, minute=0),  # Daily at 9 AM
            id='license_reminder'
        )
    
    async def start(self):
        """Start the bot"""
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling()
        
        # Start scheduler
        self.scheduler.start()
        logger.info("Telegram bot started successfully")
    
    async def stop(self):
        """Stop the bot"""
        self.scheduler.shutdown()
        await self.application.updater.stop()
        await self.application.stop()
        await self.application.shutdown()
        logger.info("Telegram bot stopped")
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user = update.effective_user
        chat_id = update.effective_chat.id
        
        try:
            # Add user to database
            await self.db.add_user(user.id, user.username or user.first_name)
            
            welcome_message = """
🔐 Welcome to License Reminder Bot!

I'll help you track your licenses and remind you before they expire.

Commands:
/webapp - Open license management app
/list - View your licenses
/help - Show this help message

Use the web app to add, edit, and manage your licenses easily!
            """
            
            keyboard = [[InlineKeyboardButton("📱 Open Web App", web_app=WebAppInfo(url=self.webapp_url))]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(welcome_message, reply_markup=reply_markup)
            
        except Exception as e:
            logger.error(f"Error in start command: {e}")
            await update.message.reply_text("Sorry, something went wrong. Please try again.")
    
    async def webapp_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /webapp command"""
        keyboard = [[InlineKeyboardButton("🔐 Manage Licenses", web_app=WebAppInfo(url=self.webapp_url))]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "📱 Click the button below to open the License Manager:",
            reply_markup=reply_markup
        )
    
    async def list_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /list command"""
        user = update.effective_user
        chat_id = update.effective_chat.id
        
        try:
            db_user = await self.db.get_user_by_telegram_id(user.id)
            if not db_user:
                await update.message.reply_text("Please start the bot first with /start")
                return
            
            licenses = await self.db.get_user_licenses(db_user["id"])
            
            if not licenses:
                keyboard = [[InlineKeyboardButton("➕ Add License", web_app=WebAppInfo(url=self.webapp_url))]]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await update.message.reply_text(
                    "📝 You have no licenses registered. Use the web app to add some!",
                    reply_markup=reply_markup
                )
                return
            
            message = "🔐 Your Licenses:\n\n"
            for i, license in enumerate(licenses, 1):
                expire_date = datetime.strptime(license["expire_date"], "%Y-%m-%d").date()
                today = date.today()
                days_left = (expire_date - today).days
                
                if days_left < 0:
                    status = "❌ EXPIRED"
                elif days_left <= 7:
                    status = "⚠️ EXPIRING SOON"
                else:
                    status = "✅ Active"
                
                message += f"{i}. {license['title']}\n"
                message += f"   📅 Expires: {expire_date.strftime('%Y-%m-%d')}\n"
                message += f"   📊 Status: {status}\n"
                if license["description"]:
                    message += f"   📝 {license['description']}\n"
                message += "\n"
            
            keyboard = [[InlineKeyboardButton("📱 Manage in Web App", web_app=WebAppInfo(url=self.webapp_url))]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(message, reply_markup=reply_markup)
            
        except Exception as e:
            logger.error(f"Error in list command: {e}")
            await update.message.reply_text("Sorry, something went wrong. Please try again.")
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_message = """
🔐 License Reminder Bot Help

Commands:
/start - Start the bot and register
/webapp - Open the license management web app
/list - View all your licenses
/help - Show this help message

Features:
✅ Add licenses with title, description, and expiry date
✅ Automatic reminders before expiration
✅ Easy-to-use web interface
✅ View all licenses in Telegram

The web app allows you to:
• Add new licenses
• Edit existing licenses
• Delete licenses
• View expiration status

I'll automatically remind you 7 days before any license expires!
        """
        
        await update.message.reply_text(help_message)
    
    async def web_app_data(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle web app data"""
        try:
            import json
            data = json.loads(update.effective_message.web_app.data)
            
            if data.get("action") == "license_added":
                await update.message.reply_text(f"✅ License \"{data.get('title')}\" has been added successfully!")
            elif data.get("action") == "license_deleted":
                await update.message.reply_text("🗑️ License has been deleted successfully!")
                
        except Exception as e:
            logger.error(f"Error handling web app data: {e}")
    
    async def check_expiring_licenses(self):
        """Check for expiring licenses and send reminders"""
        logger.info("Checking for expiring licenses...")
        
        try:
            expiring_licenses = await self.db.get_expiring_licenses(7)
            
            for license in expiring_licenses:
                expire_date = datetime.strptime(license["expire_date"], "%Y-%m-%d").date()
                today = date.today()
                days_left = (expire_date - today).days
                
                if days_left <= 0:
                    message = f"❌ EXPIRED: Your license \"{license['title']}\" has expired!"
                elif days_left == 1:
                    message = f"⚠️ URGENT: Your license \"{license['title']}\" expires tomorrow!"
                else:
                    message = f"⚠️ REMINDER: Your license \"{license['title']}\" expires in {days_left} days."
                
                if license["description"]:
                    message += f"\n📝 {license['description']}"
                
                message += f"\n📅 Expiry Date: {expire_date.strftime('%Y-%m-%d')}"
                
                keyboard = [[InlineKeyboardButton("📱 Manage Licenses", web_app=WebAppInfo(url=self.webapp_url))]]
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await self.application.bot.send_message(
                    chat_id=license["telegram_id"],
                    text=message,
                    reply_markup=reply_markup
                )
                
                await self.db.mark_as_notified(license["id"])
            
            logger.info(f"Sent {len(expiring_licenses)} expiration reminders")
            
        except Exception as e:
            logger.error(f"Error in check_expiring_licenses: {e}")

# For running the bot standalone
if __name__ == "__main__":
    async def main():
        db = Database()
        await db.init_db()
        
        bot = TelegramBot(db)
        await bot.start()
        
        try:
            # Keep the bot running
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("Shutting down bot...")
            await bot.stop()
    
    asyncio.run(main())