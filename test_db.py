#!/usr/bin/env python3
"""
Database connection test script
"""
import asyncio
import os
from dotenv import load_dotenv
from api.database import Database

# Load environment variables
load_dotenv()

async def test_database():
    """Test database connection and operations"""
    print("🔄 Testing database connection...")
    
    try:
        db = Database()
        
        # Test 1: Initialize database
        print("1. Initializing database...")
        await db.init_db()
        print("   ✅ Database initialized")
        
        # Test 2: Add a test user
        print("2. Adding test user...")
        user_id = await db.add_user(987654321, "test_user_db")
        print(f"   ✅ User created with ID: {user_id}")
        
        # Test 3: Get user by telegram ID
        print("3. Retrieving user...")
        user = await db.get_user_by_telegram_id(987654321)
        print(f"   ✅ User retrieved: {user}")
        
        # Test 4: Add a test license
        print("4. Adding test license...")
        license_id = await db.add_license(
            user_id, 
            "Test License", 
            "This is a test license", 
            "2024-12-31"
        )
        print(f"   ✅ License created with ID: {license_id}")
        
        # Test 5: Get user licenses
        print("5. Retrieving user licenses...")
        licenses = await db.get_user_licenses(user_id)
        print(f"   ✅ Found {len(licenses)} licenses")
        for license in licenses:
            print(f"      - {license['title']} (expires: {license['expire_date']})")
        
        # Test 6: Get user stats
        print("6. Getting user statistics...")
        stats = await db.get_user_stats(user_id)
        print(f"   ✅ Stats: {stats}")
        
        # Test 7: Search licenses
        print("7. Searching licenses...")
        search_results = await db.search_licenses(user_id, "test")
        print(f"   ✅ Found {len(search_results)} licenses matching 'test'")
        
        # Test 8: Delete license
        print("8. Deleting test license...")
        deleted = await db.delete_license(license_id, user_id)
        print(f"   ✅ Deleted {deleted} license(s)")
        
        print("\n🎉 All database tests passed successfully!")
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        import traceback
        traceback.print_exc()
        raise e

if __name__ == "__main__":
    asyncio.run(test_database())