#!/usr/bin/env python3
"""
Database initialization and application startup script.
"""

import os
import sys

# Add the web_app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "web_app"))

from app.models import db_manager


def init_database():
    """Initialize the database with default settings."""
    print("Initializing database...")
    try:
        db_manager.init_database()
        print("✅ Database initialized successfully!")

        # Create a default admin user if none exists
        try:
            admin_user = db_manager.authenticate_user("admin", "admin123")
            if not admin_user:
                print("Creating default admin user...")
                db_manager.create_user(
                    username="admin",
                    password="admin123",
                    email="admin@example.com",
                    security_question="What was the name of your first pet?",
                    security_answer="fluffy",
                )
                print("✅ Default admin user created!")
                print("   Username: admin")
                print("   Password: admin123")
                print("   Security Question: What was the name of your first pet?")
                print("   Security Answer: fluffy")
                print("   ⚠️  Please change these credentials after first login!")
            else:
                print("ℹ️  Admin user already exists")
        except Exception as e:
            print(f"⚠️  Could not create admin user: {e}")

    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return False

    return True


def main():
    """Main function to initialize database and start the application."""
    print("ODM AutoAssess - Database Setup")
    print("=" * 40)

    # Initialize database
    if not init_database():
        sys.exit(1)

    print("\n" + "=" * 40)
    print("Database setup complete!")
    print("You can now start the application using:")
    print("  python web_app/wsgi.py")
    print("or")
    print("  python web_app/run.py")
    print("=" * 40)


if __name__ == "__main__":
    main()
