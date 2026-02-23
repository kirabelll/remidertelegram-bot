from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import os
import json
from typing import List
from datetime import datetime, date
import asyncio

# Import our modules
import sys
sys.path.append('..')
from database import Database
from models import LicenseCreate, LicenseResponse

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

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    try:
        await db.init_db()
        print("✅ Database initialized successfully")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        raise e

# Serve the main webapp
@app.get("/")
async def serve_webapp():
    """Serve the main webapp"""
    try:
        with open("webapp/index.html", "r", encoding="utf-8") as f:
            content = f.read()
        return JSONResponse(
            content={"html": content},
            headers={"Content-Type": "application/json"}
        )
    except FileNotFoundError:
        return JSONResponse(
            content={"html": """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>License Manager</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
</head>
<body class="bg-gray-50 min-h-screen">
    <div class="max-w-md mx-auto p-5">
        <h1 class="text-2xl font-bold text-center mb-6">🔐 License Manager</h1>
        <p class="text-center text-gray-600 mb-8">Web app is loading...</p>
        <div class="flex justify-center">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
        </div>
    </div>
    <script>
    if (window.Telegram && window.Telegram.WebApp) {
        window.location.href = '/webapp';
    }
    </script>
</body>
</html>
            """},
            headers={"Content-Type": "application/json"}
        )

@app.get("/webapp")
async def serve_webapp_direct():
    """Serve the webapp directly"""
    try:
        with open("webapp/index.html", "r", encoding="utf-8") as f:
            content = f.read()
        return JSONResponse(
            content=content,
            media_type="text/html"
        )
    except FileNotFoundError:
        return HTMLResponse("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>License Manager</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <script>
        tailwind.config = {
            theme: {
                extend: {
                    colors: {
                        'tg-bg': 'var(--tg-theme-bg-color, #ffffff)',
                        'tg-text': 'var(--tg-theme-text-color, #000000)',
                        'tg-hint': 'var(--tg-theme-hint-color, #999999)',
                        'tg-button': 'var(--tg-theme-button-color, #0088cc)',
                        'tg-button-text': 'var(--tg-theme-button-text-color, #ffffff)',
                        'tg-secondary-bg': 'var(--tg-theme-secondary-bg-color, #f0f0f0)',
                    }
                }
            }
        }
    </script>
</head>
<body class="bg-tg-bg text-tg-text min-h-screen">
    <div class="max-w-md mx-auto p-5">
        <header class="text-center mb-8">
            <h1 class="text-2xl font-bold text-tg-text mb-2">🔐 License Manager</h1>
            <p class="text-tg-hint text-sm">Manage your licenses and expiry dates</p>
        </header>

        <div class="flex mb-6 bg-tg-secondary-bg rounded-lg overflow-hidden">
            <button class="tab-button flex-1 py-3 px-4 text-sm font-medium bg-tg-button text-tg-button-text" onclick="showTab('add')" id="add-tab-btn">
                ➕ Add License
            </button>
            <button class="tab-button flex-1 py-3 px-4 text-sm font-medium text-tg-text hover:bg-gray-100" onclick="showTab('list')" id="list-tab-btn">
                📋 My Licenses
            </button>
        </div>

        <div id="add-tab" class="tab-content">
            <form id="license-form" class="space-y-5">
                <div>
                    <label class="block text-sm font-medium text-tg-text mb-2">Title *</label>
                    <input type="text" id="title" required placeholder="e.g., Driver's License"
                           class="w-full px-3 py-3 border border-gray-300 rounded-lg text-base bg-tg-bg text-tg-text placeholder-tg-hint focus:outline-none focus:ring-2 focus:ring-tg-button focus:border-transparent">
                </div>
                <div>
                    <label class="block text-sm font-medium text-tg-text mb-2">Description</label>
                    <textarea id="description" placeholder="Additional details" rows="3"
                              class="w-full px-3 py-3 border border-gray-300 rounded-lg text-base bg-tg-bg text-tg-text placeholder-tg-hint focus:outline-none focus:ring-2 focus:ring-tg-button focus:border-transparent resize-vertical"></textarea>
                </div>
                <div>
                    <label class="block text-sm font-medium text-tg-text mb-2">Expiry Date *</label>
                    <input type="date" id="expireDate" required
                           class="w-full px-3 py-3 border border-gray-300 rounded-lg text-base bg-tg-bg text-tg-text focus:outline-none focus:ring-2 focus:ring-tg-button focus:border-transparent">
                </div>
                <button type="submit" class="w-full bg-tg-button text-tg-button-text py-3 px-6 rounded-lg text-base font-medium hover:opacity-90 transition-opacity duration-200">
                    Add License
                </button>
            </form>
        </div>

        <div id="list-tab" class="tab-content hidden">
            <div id="licenses"></div>
        </div>
    </div>

    <script>
        const tg = window.Telegram.WebApp;
        tg.expand();
        const user = tg.initDataUnsafe?.user;
        const telegramId = user?.id;
        
        function showTab(tabName) {
            document.querySelectorAll('.tab-content').forEach(tab => tab.classList.add('hidden'));
            document.querySelectorAll('.tab-button').forEach(btn => {
                btn.classList.remove('bg-tg-button', 'text-tg-button-text');
                btn.classList.add('text-tg-text', 'hover:bg-gray-100');
            });
            
            document.getElementById(tabName + '-tab').classList.remove('hidden');
            const activeBtn = document.getElementById(tabName + '-tab-btn');
            activeBtn.classList.remove('text-tg-text', 'hover:bg-gray-100');
            activeBtn.classList.add('bg-tg-button', 'text-tg-button-text');
            
            if (tabName === 'list') loadLicenses();
        }
        
        document.getElementById('license-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const data = {
                telegramId: telegramId,
                title: document.getElementById('title').value,
                description: document.getElementById('description').value || null,
                expireDate: document.getElementById('expireDate').value
            };
            
            try {
                const response = await fetch('/api/licenses', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                
                if (response.ok) {
                    showMessage('✅ License added successfully!', 'success');
                    document.getElementById('license-form').reset();
                    showTab('list');
                } else {
                    showMessage('❌ Error adding license', 'error');
                }
            } catch (error) {
                showMessage('❌ Network error', 'error');
            }
        });
        
        async function loadLicenses() {
            if (!telegramId) return;
            const container = document.getElementById('licenses');
            container.innerHTML = '<div class="text-center py-10"><div class="animate-spin rounded-full h-8 w-8 border-b-2 border-tg-button mx-auto mb-4"></div><p class="text-tg-hint">Loading...</p></div>';
            
            try {
                const response = await fetch(`/api/licenses/${telegramId}`);
                const licenses = await response.json();
                
                if (licenses.length === 0) {
                    container.innerHTML = '<div class="text-center py-10"><div class="text-6xl mb-4">📝</div><h3 class="text-lg font-semibold mb-2">No licenses yet</h3><p class="text-tg-hint">Add your first license above</p></div>';
                    return;
                }
                
                container.innerHTML = licenses.map(license => {
                    const expireDate = new Date(license.expire_date);
                    const today = new Date();
                    const daysLeft = Math.ceil((expireDate - today) / (1000 * 60 * 60 * 24));
                    
                    let statusClass = 'text-green-600 bg-green-50';
                    let statusText = '✅ Active';
                    let borderClass = 'border-l-green-500';
                    
                    if (daysLeft < 0) {
                        statusClass = 'text-red-600 bg-red-50';
                        statusText = '❌ Expired';
                        borderClass = 'border-l-red-500';
                    } else if (daysLeft <= 7) {
                        statusClass = 'text-yellow-600 bg-yellow-50';
                        statusText = `⚠️ ${daysLeft} days left`;
                        borderClass = 'border-l-yellow-500';
                    } else {
                        statusText = `✅ ${daysLeft} days left`;
                    }
                    
                    return `
                        <div class="bg-tg-secondary-bg rounded-xl p-4 mb-4 border-l-4 ${borderClass}">
                            <div class="flex justify-between items-start mb-3">
                                <h3 class="text-lg font-semibold">${license.title}</h3>
                                <button onclick="deleteLicense(${license.id})" class="text-red-500 hover:text-red-700 p-1 rounded">🗑️</button>
                            </div>
                            ${license.description ? `<p class="text-tg-hint text-sm mb-3">${license.description}</p>` : ''}
                            <div class="flex justify-between items-center text-sm">
                                <span>📅 ${expireDate.toLocaleDateString()}</span>
                                <span class="px-3 py-1 rounded-full text-xs font-medium ${statusClass}">${statusText}</span>
                            </div>
                        </div>
                    `;
                }).join('');
            } catch (error) {
                container.innerHTML = '<div class="text-center py-10 text-red-500">Error loading licenses</div>';
            }
        }
        
        async function deleteLicense(id) {
            if (!confirm('Delete this license?')) return;
            try {
                const response = await fetch(`/api/licenses/${id}/${telegramId}`, { method: 'DELETE' });
                if (response.ok) {
                    showMessage('🗑️ License deleted', 'success');
                    loadLicenses();
                }
            } catch (error) {
                showMessage('❌ Error deleting license', 'error');
            }
        }
        
        function showMessage(message, type) {
            const div = document.createElement('div');
            div.textContent = message;
            div.className = `fixed top-5 left-1/2 transform -translate-x-1/2 px-5 py-3 rounded-lg text-white font-medium z-50 ${type === 'success' ? 'bg-green-500' : 'bg-red-500'}`;
            document.body.appendChild(div);
            setTimeout(() => div.remove(), 3000);
        }
        
        if (telegramId) loadLicenses();
        document.getElementById('expireDate').min = new Date().toISOString().split('T')[0];
    </script>
</body>
</html>
        """)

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
    # First, ensure user exists
    await db.add_user(license_data.telegramId, f"user_{license_data.telegramId}")
    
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

@app.post("/api/webhook")
async def telegram_webhook(request: Request):
    """Handle Telegram webhook"""
    try:
        data = await request.json()
        from bot_webhook import handle_webhook
        result = await handle_webhook(data)
        return result
    except Exception as e:
        return {"error": str(e)}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Test database connection
        user = await db.get_user_by_telegram_id(1)  # Test query
        return {
            "status": "healthy", 
            "timestamp": datetime.now().isoformat(),
            "database": "connected"
        }
    except Exception as e:
        return {
            "status": "unhealthy", 
            "timestamp": datetime.now().isoformat(),
            "database": "disconnected",
            "error": str(e)
        }

@app.get("/api/users/{telegram_id}/stats")
async def get_user_stats(telegram_id: int):
    """Get user license statistics"""
    user = await db.get_user_by_telegram_id(telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    stats = await db.get_user_stats(user["id"])
    return stats

@app.get("/api/licenses/{telegram_id}/search")
async def search_licenses(telegram_id: int, q: str):
    """Search user's licenses"""
    user = await db.get_user_by_telegram_id(telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    licenses = await db.search_licenses(user["id"], q)
    return licenses

# For Vercel, we need to export the app
handler = app