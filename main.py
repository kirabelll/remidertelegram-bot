from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import os
from typing import List
import uvicorn

from database import Database
from models import LicenseCreate, LicenseResponse
from bot import TelegramBot

# Initialize FastAPI app
app = FastAPI(title="License Reminder Bot API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
db = Database()

# Initialize bot
bot_instance = None

@app.on_event("startup")
async def startup_event():
    """Initialize database and start bot on startup"""
    await db.init_db()
    
    # Start Telegram bot
    global bot_instance
    bot_instance = TelegramBot(db)
    await bot_instance.start()

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    if bot_instance:
        await bot_instance.stop()

# Mount static files (webapp)
app.mount("/static", StaticFiles(directory="webapp"), name="static")

@app.get("/")
async def serve_webapp():
    """Serve the main webapp"""
    return FileResponse("webapp/index.html")

@app.get("/api/licenses/{telegram_id}", response_model=List[LicenseResponse])
async def get_licenses(telegram_id: int):
    """Get all licenses for a user"""
    user = await db.get_user_by_telegram_id(telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    licenses = await db.get_user_licenses(user["id"])
    return licenses

@app.post("/api/licenses")
async def add_license(license_data: LicenseCreate):
    """Add a new license"""
    user = await db.get_user_by_telegram_id(license_data.telegramId)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    license_id = await db.add_license(
        user["id"],
        license_data.title,
        license_data.description,
        license_data.expireDate.isoformat()
    )
    
    return {"id": license_id, "message": "License added successfully"}

@app.delete("/api/licenses/{license_id}/{telegram_id}")
async def delete_license(license_id: int, telegram_id: int):
    """Delete a license"""
    user = await db.get_user_by_telegram_id(telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    changes = await db.delete_license(license_id, user["id"])
    if changes == 0:
        raise HTTPException(status_code=404, detail="License not found")
    
    return {"message": "License deleted successfully"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)