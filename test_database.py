#!/usr/bin/env python3
"""
Test script to verify database operations.
"""

import os
import sys

# Add the web_app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "web_app"))

from app.models import db_manager


def test_database():
    """Test basic database operations."""
    print("Testing Database Operations")
    print("=" * 30)

    try:
        # Test 1: Verify admin user exists
        print("1. Testing admin user authentication...")
        admin_user = db_manager.authenticate_user("admin", "admin123")
        if admin_user:
            print(f"   ✅ Admin user authenticated: {admin_user['username']}")
        else:
            print("   ❌ Admin user authentication failed")
            return False

        # Test 2: Create a test user
        print("2. Creating test user...")
        try:
            test_user_id = db_manager.create_user(
                username="testuser",
                password="testpass123",
                email="test@example.com",
                security_question="What is your favorite color?",
                security_answer="blue",
            )
            print(f"   ✅ Test user created with ID: {test_user_id}")
        except ValueError as e:
            if "already exists" in str(e):
                print("   ℹ️  Test user already exists")
                test_user = db_manager.authenticate_user("testuser", "testpass123")
                test_user_id = test_user["id"] if test_user else None
            else:
                raise

        # Test 3: Test user authentication
        print("3. Testing user authentication...")
        test_user = db_manager.authenticate_user("testuser", "testpass123")
        if test_user:
            print(f"   ✅ Test user authenticated: {test_user['username']}")
        else:
            print("   ❌ Test user authentication failed")
            return False

        # Test 4: Create user session
        print("4. Testing session creation...")
        session_token = db_manager.create_user_session(test_user["id"], "Test Device")
        print(f"   ✅ Session created: {session_token[:20]}...")

        # Test 5: Validate session
        print("5. Testing session validation...")
        session_data = db_manager.validate_session(session_token)
        if session_data:
            print(f"   ✅ Session valid for user: {session_data['username']}")
        else:
            print("   ❌ Session validation failed")
            return False

        # Test 6: Save user data
        print("6. Testing user data storage...")
        db_manager.save_user_data(
            test_user["id"], "test_key", {"message": "Hello World"}
        )
        print("   ✅ User data saved")

        # Test 7: Retrieve user data
        print("7. Testing user data retrieval...")
        user_data = db_manager.get_user_data(test_user["id"], "test_key")
        if user_data and user_data.get("message") == "Hello World":
            print("   ✅ User data retrieved successfully")
        else:
            print("   ❌ User data retrieval failed")
            return False

        # Test 8: Password recovery
        print("8. Testing password recovery...")
        security_question = db_manager.get_security_question("testuser")
        if security_question == "What is your favorite color?":
            print("   ✅ Security question retrieved")

            # Test password reset
            reset_success = db_manager.reset_password_with_security_question(
                "testuser", "blue", "newpassword123"
            )
            if reset_success:
                print("   ✅ Password reset successful")

                # Verify new password works
                updated_user = db_manager.authenticate_user(
                    "testuser", "newpassword123"
                )
                if updated_user:
                    print("   ✅ New password authentication successful")
                else:
                    print("   ❌ New password authentication failed")
                    return False
            else:
                print("   ❌ Password reset failed")
                return False
        else:
            print("   ❌ Security question retrieval failed")
            return False

        print("\n" + "=" * 30)
        print("✅ All database tests passed!")
        return True

    except Exception as e:
        print(f"\n❌ Database test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_database()
    sys.exit(0 if success else 1)
