import aiosqlite
import asyncio
from datetime import datetime, date
from typing import List, Optional, Dict, Any

class Database:
    def __init__(self, db_path: str = "licenses.db"):
        self.db_path = db_path
        
    async def init_db(self):
        """Initialize database tables"""
        async with aiosqlite.connect(self.db_path) as db:
            # Users table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    telegram_id INTEGER UNIQUE,
                    username TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Licenses table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS licenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    title TEXT NOT NULL,
                    description TEXT,
                    expire_date DATE NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    notified BOOLEAN DEFAULT FALSE,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            """)
            
            await db.commit()
    
    async def add_user(self, telegram_id: int, username: str) -> int:
        """Add or update user"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO users (telegram_id, username) VALUES (?, ?)",
                (telegram_id, username)
            )
            await db.commit()
            
            cursor = await db.execute(
                "SELECT id FROM users WHERE telegram_id = ?", (telegram_id,)
            )
            result = await cursor.fetchone()
            return result[0] if result else None
    
    async def get_user_by_telegram_id(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        """Get user by telegram ID"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
            )
            result = await cursor.fetchone()
            if result:
                return {
                    "id": result[0],
                    "telegram_id": result[1],
                    "username": result[2],
                    "created_at": result[3]
                }
            return None
    
    async def add_license(self, user_id: int, title: str, description: str, expire_date: str) -> int:
        """Add a new license"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "INSERT INTO licenses (user_id, title, description, expire_date) VALUES (?, ?, ?, ?)",
                (user_id, title, description, expire_date)
            )
            await db.commit()
            return cursor.lastrowid
    
    async def get_user_licenses(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all licenses for a user"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT * FROM licenses WHERE user_id = ? ORDER BY expire_date ASC",
                (user_id,)
            )
            results = await cursor.fetchall()
            
            licenses = []
            for result in results:
                licenses.append({
                    "id": result[0],
                    "user_id": result[1],
                    "title": result[2],
                    "description": result[3],
                    "expire_date": result[4],
                    "created_at": result[5],
                    "notified": bool(result[6])
                })
            return licenses
    
    async def get_expiring_licenses(self, days: int = 7) -> List[Dict[str, Any]]:
        """Get licenses expiring within specified days"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT l.*, u.telegram_id, u.username 
                FROM licenses l 
                JOIN users u ON l.user_id = u.id 
                WHERE DATE(l.expire_date) <= DATE('now', '+{} days') 
                AND l.notified = FALSE
            """.format(days))
            results = await cursor.fetchall()
            
            licenses = []
            for result in results:
                licenses.append({
                    "id": result[0],
                    "user_id": result[1],
                    "title": result[2],
                    "description": result[3],
                    "expire_date": result[4],
                    "created_at": result[5],
                    "notified": bool(result[6]),
                    "telegram_id": result[7],
                    "username": result[8]
                })
            return licenses
    
    async def mark_as_notified(self, license_id: int):
        """Mark license as notified"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE licenses SET notified = TRUE WHERE id = ?",
                (license_id,)
            )
            await db.commit()
    
    async def delete_license(self, license_id: int, user_id: int) -> int:
        """Delete a license"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM licenses WHERE id = ? AND user_id = ?",
                (license_id, user_id)
            )
            await db.commit()
            return cursor.rowcount