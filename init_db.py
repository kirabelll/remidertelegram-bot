#!/usr/bin/env python3
"""
Database initialization script for License Reminder Bot
Run this script to set up the database tables and indexes
"""
import asyncio
import os
from dotenv import load_dotenv
from api.database import Database

# Load environment variables
load_dotenv()

async def init_database():
    """Initialize the database"""
    print("🔄 Initializing database...")
    
    try:
        db = Database()
        await db.init_db()
        print("✅ Database initialized successfully!")
        
        # Test the connection
        print("🔄 Testing database connection...")
        test_user_id = await db.add_user(123456789, "test_user")
        print(f"✅ Test user created with ID: {test_user_id}")
        
        # Clean up test user
        print("🔄 Cleaning up test data...")
        # Note: We'll leave the test user for now since we don't have a delete user method
        
        print("🎉 Database setup completed successfully!")
        
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        raise e

if __name__ == "__main__":
    asyncio.run(init_database())