#!/usr/bin/env python3
"""
Database migration script
"""
import asyncio
import os
from dotenv import load_dotenv
import asyncpg

# Load environment variables
load_dotenv()

async def run_migrations():
    """Run database migrations"""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL environment variable is required")
    
    if "sslmode=require" not in database_url:
        database_url += "?sslmode=require"
    
    print("🔄 Running database migrations...")
    
    conn = await asyncpg.connect(database_url)
    try:
        # Migration 1: Create users table
        print("1. Creating users table...")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                telegram_id BIGINT UNIQUE NOT NULL,
                username TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("   ✅ Users table created")
        
        # Migration 2: Create licenses table
        print("2. Creating licenses table...")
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
        print("   ✅ Licenses table created")
        
        # Migration 3: Create indexes
        print("3. Creating indexes...")
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_licenses_user_id ON licenses(user_id)
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_licenses_expire_date ON licenses(expire_date)
        """)
        print("   ✅ Indexes created")
        
        # Migration 4: Add any additional columns (future migrations)
        print("4. Checking for additional columns...")
        
        # Check if we need to add any new columns
        try:
            await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS last_active TIMESTAMP")
            print("   ✅ Added last_active column to users")
        except Exception as e:
            print(f"   ⚠️  Column might already exist: {e}")
        
        try:
            await conn.execute("ALTER TABLE licenses ADD COLUMN IF NOT EXISTS priority INTEGER DEFAULT 1")
            print("   ✅ Added priority column to licenses")
        except Exception as e:
            print(f"   ⚠️  Column might already exist: {e}")
        
        print("\n🎉 All migrations completed successfully!")
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        raise e
    finally:
        await conn.close()

if __name__ == "__main__":
    asyncio.run(run_migrations())