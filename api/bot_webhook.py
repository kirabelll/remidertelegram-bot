"""
Telegram Bot Webhook Handler for Vercel
This handles the bot functionality through webhooks instead of polling
"""
import os
import json
from typing import Dict, Any
from datetime import datetime, date
import asyncio

# Telegram Bot API helpers
class TelegramBot:
    def __init__(self, token: str, webapp_url: str):
        self.token = token
        self.webapp_url = webapp_url
        self.api_url = f"https://api.telegram.org/bot{token}"
    
    async def send_message(self, chat_id: int, text: str, reply_markup: Dict = None):
        """Send a message to Telegram"""
        import aiohttp
        
        data = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML"
        }
        
        if reply_markup:
            data["reply_markup"] = json.dumps(reply_markup)
        
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{self.api_url}/sendMessage", json=data) as response:
                return await response.json()
    
    async def set_webhook(self, webhook_url: str):
        """Set webhook URL"""
        import aiohttp
        
        data = {"url": webhook_url}
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{self.api_url}/setWebhook", json=data) as response:
                return await response.json()
    
    def get_webapp_keyboard(self):
        """Get inline keyboard with web app button"""
        return {
            "inline_keyboard": [[
                {
                    "text": "🔐 Manage Licenses",
                    "web_app": {"url": self.webapp_url}
                }
            ]]
        }
    
    async def handle_start_command(self, chat_id: int, user_id: int, username: str):
        """Handle /start command"""
        from .database import Database
        
        db = Database()
        await db.init_db()
        await db.add_user(user_id, username or f"user_{user_id}")
        
        welcome_message = """
🔐 <b>Welcome to License Reminder Bot!</b>

I'll help you track your licenses and remind you before they expire.

<b>Commands:</b>
/webapp - Open license management app
/list - View your licenses
/help - Show this help message

Use the web app to add, edit, and manage your licenses easily!
        """
        
        await self.send_message(chat_id, welcome_message, self.get_webapp_keyboard())
    
    async def handle_webapp_command(self, chat_id: int):
        """Handle /webapp command"""
        message = "📱 Click the button below to open the License Manager:"
        await self.send_message(chat_id, message, self.get_webapp_keyboard())
    
    async def handle_list_command(self, chat_id: int, user_id: int):
        """Handle /list command"""
        from .database import Database
        
        db = Database()
        await db.init_db()
        
        user = await db.get_user_by_telegram_id(user_id)
        if not user:
            await self.send_message(chat_id, "Please start the bot first with /start")
            return
        
        licenses = await db.get_user_licenses(user["id"])
        
        if not licenses:
            message = "📝 You have no licenses registered. Use the web app to add some!"
            keyboard = {
                "inline_keyboard": [[
                    {
                        "text": "➕ Add License",
                        "web_app": {"url": self.webapp_url}
                    }
                ]]
            }
            await self.send_message(chat_id, message, keyboard)
            return
        
        message = "🔐 <b>Your Licenses:</b>\n\n"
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
            
            message += f"{i}. <b>{license['title']}</b>\n"
            message += f"   📅 Expires: {expire_date.strftime('%Y-%m-%d')}\n"
            message += f"   📊 Status: {status}\n"
            if license["description"]:
                message += f"   📝 {license['description']}\n"
            message += "\n"
        
        await self.send_message(chat_id, message, self.get_webapp_keyboard())
    
    async def handle_help_command(self, chat_id: int):
        """Handle /help command"""
        help_message = """
🔐 <b>License Reminder Bot Help</b>

<b>Commands:</b>
/start - Start the bot and register
/webapp - Open the license management web app
/list - View all your licenses
/help - Show this help message

<b>Features:</b>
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
        
        await self.send_message(chat_id, help_message)

async def handle_webhook(update_data: Dict[str, Any]) -> Dict[str, Any]:
    """Handle incoming webhook from Telegram"""
    token = os.getenv("BOT_TOKEN")
    webapp_url = os.getenv("WEBAPP_URL", "https://your-vercel-app.vercel.app")
    
    if not token:
        return {"error": "BOT_TOKEN not configured"}
    
    bot = TelegramBot(token, webapp_url)
    
    try:
        message = update_data.get("message", {})
        chat_id = message.get("chat", {}).get("id")
        user = message.get("from", {})
        user_id = user.get("id")
        username = user.get("username") or user.get("first_name", "")
        text = message.get("text", "")
        
        if not chat_id or not user_id:
            return {"error": "Invalid update format"}
        
        # Handle commands
        if text.startswith("/start"):
            await bot.handle_start_command(chat_id, user_id, username)
        elif text.startswith("/webapp"):
            await bot.handle_webapp_command(chat_id)
        elif text.startswith("/list"):
            await bot.handle_list_command(chat_id, user_id)
        elif text.startswith("/help"):
            await bot.handle_help_command(chat_id)
        else:
            # Unknown command
            await bot.send_message(chat_id, "Unknown command. Use /help to see available commands.")
        
        return {"status": "ok"}
        
    except Exception as e:
        return {"error": str(e)}