# Telegram License Reminder Bot (Vercel Deployment)

A Telegram bot that helps you track licenses and sends reminders before they expire. Features a mini web app for easy license management. Optimized for deployment on Vercel.

## Features

- 📱 **Mini Web App**: Easy-to-use interface for managing licenses
- 🔔 **Webhook-based Bot**: Efficient serverless bot using Telegram webhooks
- 📋 **License Management**: Add, view, and delete licenses
- 📅 **Expiry Tracking**: Visual status indicators for active, expiring, and expired licenses
- 💾 **PostgreSQL Database**: Persistent database storage with Neon/Supabase
- 🚀 **Vercel Deployment**: Optimized for serverless deployment

## Database Setup

### Option 1: Neon Database (Recommended for Production)

1. **Create a Neon account** at [neon.tech](https://neon.tech)
2. **Create a new project** and database
3. **Copy the connection string** from your Neon dashboard
4. **Add to your .env file**:
```env
DATABASE_URL=postgresql://username:password@host/database?sslmode=require
```

### Option 2: Local PostgreSQL (Development)

1. **Install PostgreSQL** locally
2. **Create a database**:
```sql
CREATE DATABASE license_bot;
```
3. **Update .env file**:
```env
DATABASE_URL=postgresql://username:password@localhost:5432/license_bot
```

### Option 3: Other PostgreSQL Providers

- **Supabase**: Free tier with PostgreSQL
- **Railway**: PostgreSQL addon
- **Render**: Managed PostgreSQL
- **AWS RDS**: Production-grade PostgreSQL

## Database Initialization

After setting up your database connection:

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Initialize the database**:
```bash
python init_db.py
```

3. **Test the connection**:
```bash
python test_db.py
```

4. **Run migrations** (if needed):
```bash
python migrate.py
```

## Quick Deploy to Vercel

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/yourusername/telegram-license-bot)

## Manual Setup

### 1. Create a Telegram Bot

1. Message [@BotFather](https://t.me/BotFather) on Telegram
2. Send `/newbot` and follow the instructions
3. Save the bot token you receive

### 2. Deploy to Vercel

#### Option A: Deploy from GitHub
1. Fork this repository
2. Connect your GitHub account to Vercel
3. Import the repository
4. Add environment variables (see step 3)
5. Deploy

#### Option B: Deploy with Vercel CLI
```bash
npm i -g vercel
vercel
```

### 3. Configure Environment Variables

In your Vercel dashboard, add these environment variables:

```
BOT_TOKEN=your_telegram_bot_token_here
WEBAPP_URL=https://your-vercel-app.vercel.app
DATABASE_URL=postgresql://username:password@host/database?sslmode=require
```

### 4. Set Telegram Webhook

After deployment, set your bot's webhook URL:

```bash
curl -X POST "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook" \
     -H "Content-Type: application/json" \
     -d '{"url": "https://your-vercel-app.vercel.app/api/webhook"}'
```

Replace `<YOUR_BOT_TOKEN>` with your actual bot token and `your-vercel-app` with your Vercel app name.

### 5. Configure Bot Web App

1. Message [@BotFather](https://t.me/BotFather)
2. Send `/setmenubutton`
3. Select your bot
4. Send your web app URL: `https://your-vercel-app.vercel.app`
5. Send a button text (e.g., "Manage Licenses")

## Bot Commands

- `/start` - Start the bot and register
- `/webapp` - Open the license management web app
- `/list` - View all your licenses
- `/help` - Show help message

## API Endpoints

- `GET /api/licenses/{telegram_id}` - Get user's licenses
- `POST /api/licenses` - Add a new license
- `DELETE /api/licenses/{id}/{telegram_id}` - Delete a license
- `POST /api/webhook` - Telegram webhook endpoint
- `GET /health` - Health check endpoint

## Project Structure

```
telegram-license-bot/
├── api/
│   ├── index.py          # Main FastAPI application
│   ├── database.py       # SQLite database operations
│   ├── models.py         # Pydantic models
│   └── bot_webhook.py    # Telegram webhook handler
├── webapp/               # Mini app frontend
│   ├── index.html
│   ├── style.css
│   └── script.js
├── vercel.json          # Vercel configuration
├── requirements.txt     # Python dependencies
└── README.md
```

## Database

The bot uses SQLite with the database file stored in `/tmp/` for Vercel's serverless environment. Note that data will be ephemeral in serverless deployments.

For persistent data, consider:
- Using Vercel's KV storage
- Connecting to an external database (PostgreSQL, MySQL)
- Using a cloud database service

## Local Development

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Create `.env` file with your bot token
4. Run locally: `uvicorn api.index:app --reload`
5. Use ngrok for webhook testing: `ngrok http 8000`

## Environment Variables

- `BOT_TOKEN` (required): Your Telegram bot token from BotFather
- `WEBAPP_URL` (required): Your deployed Vercel app URL

## Webhook vs Polling

This version uses webhooks instead of polling for better performance on serverless platforms:

- **Webhooks**: Efficient, event-driven, perfect for serverless
- **Polling**: Continuous running, not suitable for Vercel

## Limitations

- **Database**: SQLite data is ephemeral on Vercel (resets on each deployment)
- **Scheduled Tasks**: No built-in cron jobs (reminders need external scheduling)
- **File Storage**: Limited to `/tmp/` directory

## Upgrading for Production

For production use, consider:

1. **Persistent Database**: Use PostgreSQL, MySQL, or Vercel KV
2. **Scheduled Reminders**: Use Vercel Cron Jobs or external services
3. **Error Monitoring**: Add Sentry or similar monitoring
4. **Rate Limiting**: Implement rate limiting for API endpoints

## Troubleshooting

1. **Bot not responding**: Check webhook URL and bot token
2. **Webhook errors**: Check Vercel function logs
3. **Database issues**: Data resets on each deployment (expected with SQLite)
4. **CORS errors**: Web app should work within Telegram

## Support

For issues and questions:
1. Check Vercel deployment logs
2. Verify environment variables are set
3. Test webhook endpoint manually
4. Ensure bot token is valid