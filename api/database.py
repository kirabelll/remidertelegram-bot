import os
import asyncpg
from datetime import datetime, date
from typing import List, Optional, Dict, Any
import asyncio

class Database:
    def __init__(self):
        self.database_url = os.getenv("DATABASE_URL")
        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable is required")
        
        # Fix for Neon/Vercel SSL requirements
        if "sslmode=require" not in self.database_url:
            self.database_url += "?sslmode=require"
    
    async def get_connection(self):
        """Get database connection"""
        return await asyncpg.connect(self.database_url)
    
    async def init_db(self):
        """Initialize database tables"""
        conn = await self.get_connection()
        try:
            # Users table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    telegram_id BIGINT UNIQUE NOT NULL,
                    username TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Licenses table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS licenses (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    description TEXT,
                    expire_date DATE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    notified BOOLEAN DEFAULT FALSE
                )
            """)
            
            # Create indexes for better performance
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id)
            """)
            
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_licenses_user_id ON licenses(user_id)
            """)
            
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_licenses_expire_date ON licenses(expire_date)
            """)
            
        finally:
            await conn.close()
    
    async def add_user(self, telegram_id: int, username: str) -> int:
        """Add or update user"""
        conn = await self.get_connection()
        try:
            # Insert or update user
            result = await conn.fetchrow("""
                INSERT INTO users (telegram_id, username) 
                VALUES ($1, $2) 
                ON CONFLICT (telegram_id) 
                DO UPDATE SET username = $2, created_at = CURRENT_TIMESTAMP
                RETURNING id
            """, telegram_id, username)
            
            return result['id']
        finally:
            await conn.close()
    
    async def get_user_by_telegram_id(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        """Get user by telegram ID"""
        conn = await self.get_connection()
        try:
            result = await conn.fetchrow("""
                SELECT id, telegram_id, username, created_at 
                FROM users 
                WHERE telegram_id = $1
            """, telegram_id)
            
            if result:
                return {
                    "id": result['id'],
                    "telegram_id": result['telegram_id'],
                    "username": result['username'],
                    "created_at": result['created_at'].isoformat() if result['created_at'] else None
                }
            return None
        finally:
            await conn.close()
    
    async def add_license(self, user_id: int, title: str, description: str, expire_date: str) -> int:
        """Add a new license"""
        conn = await self.get_connection()
        try:
            result = await conn.fetchrow("""
                INSERT INTO licenses (user_id, title, description, expire_date) 
                VALUES ($1, $2, $3, $4) 
                RETURNING id
            """, user_id, title, description, expire_date)
            
            return result['id']
        finally:
            await conn.close()
    
    async def get_user_licenses(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all licenses for a user"""
        conn = await self.get_connection()
        try:
            results = await conn.fetch("""
                SELECT id, user_id, title, description, expire_date, created_at, notified
                FROM licenses 
                WHERE user_id = $1 
                ORDER BY expire_date ASC
            """, user_id)
            
            licenses = []
            for result in results:
                licenses.append({
                    "id": result['id'],
                    "user_id": result['user_id'],
                    "title": result['title'],
                    "description": result['description'],
                    "expire_date": result['expire_date'].isoformat() if result['expire_date'] else None,
                    "created_at": result['created_at'].isoformat() if result['created_at'] else None,
                    "notified": result['notified']
                })
            return licenses
        finally:
            await conn.close()
    
    async def get_expiring_licenses(self, days: int = 7) -> List[Dict[str, Any]]:
        """Get licenses expiring within specified days"""
        conn = await self.get_connection()
        try:
            results = await conn.fetch("""
                SELECT l.id, l.user_id, l.title, l.description, l.expire_date, 
                       l.created_at, l.notified, u.telegram_id, u.username
                FROM licenses l 
                JOIN users u ON l.user_id = u.id 
                WHERE l.expire_date <= CURRENT_DATE + INTERVAL '%s days'
                AND l.notified = FALSE
                ORDER BY l.expire_date ASC
            """ % days)
            
            licenses = []
            for result in results:
                licenses.append({
                    "id": result['id'],
                    "user_id": result['user_id'],
                    "title": result['title'],
                    "description": result['description'],
                    "expire_date": result['expire_date'].isoformat() if result['expire_date'] else None,
                    "created_at": result['created_at'].isoformat() if result['created_at'] else None,
                    "notified": result['notified'],
                    "telegram_id": result['telegram_id'],
                    "username": result['username']
                })
            return licenses
        finally:
            await conn.close()
    
    async def mark_as_notified(self, license_id: int):
        """Mark license as notified"""
        conn = await self.get_connection()
        try:
            await conn.execute("""
                UPDATE licenses 
                SET notified = TRUE 
                WHERE id = $1
            """, license_id)
        finally:
            await conn.close()
    
    async def delete_license(self, license_id: int, user_id: int) -> int:
        """Delete a license"""
        conn = await self.get_connection()
        try:
            result = await conn.execute("""
                DELETE FROM licenses 
                WHERE id = $1 AND user_id = $2
            """, license_id, user_id)
            
            # Extract number of affected rows from result
            return int(result.split()[-1]) if result else 0
        finally:
            await conn.close()
    
    async def get_user_stats(self, user_id: int) -> Dict[str, Any]:
        """Get user license statistics"""
        conn = await self.get_connection()
        try:
            result = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_licenses,
                    COUNT(CASE WHEN expire_date > CURRENT_DATE THEN 1 END) as active_licenses,
                    COUNT(CASE WHEN expire_date <= CURRENT_DATE + INTERVAL '7 days' 
                               AND expire_date > CURRENT_DATE THEN 1 END) as expiring_soon,
                    COUNT(CASE WHEN expire_date <= CURRENT_DATE THEN 1 END) as expired_licenses
                FROM licenses 
                WHERE user_id = $1
            """, user_id)
            
            return {
                "total_licenses": result['total_licenses'],
                "active_licenses": result['active_licenses'],
                "expiring_soon": result['expiring_soon'],
                "expired_licenses": result['expired_licenses']
            }
        finally:
            await conn.close()
    
    async def search_licenses(self, user_id: int, query: str) -> List[Dict[str, Any]]:
        """Search licenses by title or description"""
        conn = await self.get_connection()
        try:
            results = await conn.fetch("""
                SELECT id, user_id, title, description, expire_date, created_at, notified
                FROM licenses 
                WHERE user_id = $1 
                AND (title ILIKE $2 OR description ILIKE $2)
                ORDER BY expire_date ASC
            """, user_id, f"%{query}%")
            
            licenses = []
            for result in results:
                licenses.append({
                    "id": result['id'],
                    "user_id": result['user_id'],
                    "title": result['title'],
                    "description": result['description'],
                    "expire_date": result['expire_date'].isoformat() if result['expire_date'] else None,
                    "created_at": result['created_at'].isoformat() if result['created_at'] else None,
                    "notified": result['notified']
                })
            return licenses
        finally:
            await conn.close()

# Connection pool for better performance (optional)
class DatabasePool:
    def __init__(self):
        self.database_url = os.getenv("DATABASE_URL")
        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable is required")
        
        if "sslmode=require" not in self.database_url:
            self.database_url += "?sslmode=require"
        
        self.pool = None
    
    async def create_pool(self):
        """Create connection pool"""
        if not self.pool:
            self.pool = await asyncpg.create_pool(
                self.database_url,
                min_size=1,
                max_size=10,
                command_timeout=60
            )
        return self.pool
    
    async def close_pool(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()
            self.pool = None