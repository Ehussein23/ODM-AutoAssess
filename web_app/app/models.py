"""
Database models for user management and data storage.
"""

import sqlite3
import hashlib
import os
import uuid
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import logging


class DatabaseManager:
    """Manages all database operations for the application."""

    def __init__(self, db_path: str = None):
        if db_path is None:
            # Default database path in the web_app directory
            db_path = os.path.join(os.path.dirname(__file__), "..", "app_database.db")
        self.db_path = os.path.abspath(db_path)
        self.init_database()

    def init_database(self):
        """Initialize the database with required tables."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Users table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE NOT NULL,
                        email TEXT UNIQUE,
                        password_hash TEXT NOT NULL,
                        security_question TEXT NOT NULL,
                        security_answer_hash TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_login TIMESTAMP,
                        is_active BOOLEAN DEFAULT 1
                    )
                """)

                # User sessions table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_sessions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        session_token TEXT UNIQUE NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        expires_at TIMESTAMP NOT NULL,
                        is_active BOOLEAN DEFAULT 1,
                        device_info TEXT,
                        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                    )
                """)

                # User data storage table (replaces file-based storage)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_data (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        data_key TEXT NOT NULL,
                        data_value TEXT,
                        data_type TEXT DEFAULT 'json',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                        UNIQUE(user_id, data_key)
                    )
                """)

                # User projects table (for organizing work sessions)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_projects (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        project_name TEXT NOT NULL,
                        odm_filename TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        is_active BOOLEAN DEFAULT 1,
                        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                    )
                """)

                # User project data (specific data for each project)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_project_data (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        project_id INTEGER NOT NULL,
                        data_key TEXT NOT NULL,
                        data_value TEXT,
                        data_type TEXT DEFAULT 'json',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (project_id) REFERENCES user_projects (id) ON DELETE CASCADE,
                        UNIQUE(project_id, data_key)
                    )
                """)

                conn.commit()
                logging.info("Database initialized successfully")

        except Exception as e:
            logging.error(f"Error initializing database: {e}")
            raise

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using SHA-256."""
        return hashlib.sha256(password.encode()).hexdigest()

    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        """Verify a password against its hash."""
        return hashlib.sha256(password.encode()).hexdigest() == hashed

    def create_user(
        self,
        username: str,
        password: str,
        email: str = None,
        security_question: str = None,
        security_answer: str = None,
    ) -> Optional[int]:
        """Create a new user account."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Check if username already exists
                cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
                if cursor.fetchone():
                    raise ValueError("Username already exists")

                # Check if email already exists (if provided)
                if email:
                    cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
                    if cursor.fetchone():
                        raise ValueError("Email already exists")

                password_hash = self.hash_password(password)
                security_answer_hash = (
                    self.hash_password(security_answer) if security_answer else None
                )

                cursor.execute(
                    """
                    INSERT INTO users (username, email, password_hash, security_question, security_answer_hash)
                    VALUES (?, ?, ?, ?, ?)
                """,
                    (
                        username,
                        email,
                        password_hash,
                        security_question,
                        security_answer_hash,
                    ),
                )

                user_id = cursor.lastrowid
                conn.commit()
                logging.info(f"User created successfully: {username}")
                return user_id

        except Exception as e:
            logging.error(f"Error creating user: {e}")
            raise

    def authenticate_user(
        self, username: str, password: str
    ) -> Optional[Dict[str, Any]]:
        """Authenticate a user and return user data."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT id, username, email, password_hash, is_active
                    FROM users WHERE username = ? AND is_active = 1
                """,
                    (username,),
                )

                user = cursor.fetchone()
                if not user:
                    return None

                user_id, username, email, password_hash, is_active = user

                if self.verify_password(password, password_hash):
                    # Update last login
                    cursor.execute(
                        """
                        UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?
                    """,
                        (user_id,),
                    )
                    conn.commit()

                    return {
                        "id": user_id,
                        "username": username,
                        "email": email,
                        "is_active": is_active,
                    }

                return None

        except Exception as e:
            logging.error(f"Error authenticating user: {e}")
            return None

    def create_user_session(
        self, user_id: int, device_info: str = None, expires_hours: int = 24
    ) -> str:
        """Create a new user session and return session token."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                session_token = str(uuid.uuid4())
                expires_at = datetime.now() + timedelta(hours=expires_hours)

                cursor.execute(
                    """
                    INSERT INTO user_sessions (user_id, session_token, expires_at, device_info)
                    VALUES (?, ?, ?, ?)
                """,
                    (user_id, session_token, expires_at, device_info),
                )

                conn.commit()
                return session_token

        except Exception as e:
            logging.error(f"Error creating user session: {e}")
            raise

    def validate_session(self, session_token: str) -> Optional[Dict[str, Any]]:
        """Validate a session token and return user data."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT u.id, u.username, u.email, s.expires_at
                    FROM users u
                    JOIN user_sessions s ON u.id = s.user_id
                    WHERE s.session_token = ? AND s.is_active = 1 AND u.is_active = 1
                """,
                    (session_token,),
                )

                result = cursor.fetchone()
                if not result:
                    return None

                user_id, username, email, expires_at = result
                expires_at = datetime.fromisoformat(expires_at)

                if expires_at <= datetime.now():
                    # Session expired, deactivate it
                    cursor.execute(
                        """
                        UPDATE user_sessions SET is_active = 0 WHERE session_token = ?
                    """,
                        (session_token,),
                    )
                    conn.commit()
                    return None

                return {
                    "id": user_id,
                    "username": username,
                    "email": email,
                    "session_token": session_token,
                }

        except Exception as e:
            logging.error(f"Error validating session: {e}")
            return None

    def logout_user(self, session_token: str) -> bool:
        """Logout a user by deactivating their session."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    UPDATE user_sessions SET is_active = 0 WHERE session_token = ?
                """,
                    (session_token,),
                )
                conn.commit()
                return cursor.rowcount > 0

        except Exception as e:
            logging.error(f"Error logging out user: {e}")
            return False

    def reset_password_with_security_question(
        self, username: str, security_answer: str, new_password: str
    ) -> bool:
        """Reset password using security question."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                cursor.execute(
                    """
                    SELECT security_answer_hash FROM users WHERE username = ? AND is_active = 1
                """,
                    (username,),
                )

                result = cursor.fetchone()
                if not result:
                    return False

                security_answer_hash = result[0]

                if self.verify_password(security_answer, security_answer_hash):
                    new_password_hash = self.hash_password(new_password)
                    cursor.execute(
                        """
                        UPDATE users SET password_hash = ? WHERE username = ?
                    """,
                        (new_password_hash, username),
                    )
                    conn.commit()
                    return True

                return False

        except Exception as e:
            logging.error(f"Error resetting password: {e}")
            return False

    def get_security_question(self, username: str) -> Optional[str]:
        """Get the security question for a user."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT security_question FROM users WHERE username = ? AND is_active = 1
                """,
                    (username,),
                )

                result = cursor.fetchone()
                return result[0] if result else None

        except Exception as e:
            logging.error(f"Error getting security question: {e}")
            return None

    # Data storage methods
    def save_user_data(
        self, user_id: int, data_key: str, data_value: Any, data_type: str = "json"
    ):
        """Save user data to the database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                if data_type == "json":
                    data_value = json.dumps(data_value)

                cursor.execute(
                    """
                    INSERT OR REPLACE INTO user_data 
                    (user_id, data_key, data_value, data_type, updated_at)
                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                    (user_id, data_key, data_value, data_type),
                )

                conn.commit()

        except Exception as e:
            logging.error(f"Error saving user data: {e}")
            raise

    def get_user_data(self, user_id: int, data_key: str = None) -> Any:
        """Get user data from the database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                if data_key:
                    cursor.execute(
                        """
                        SELECT data_value, data_type FROM user_data 
                        WHERE user_id = ? AND data_key = ?
                    """,
                        (user_id, data_key),
                    )

                    result = cursor.fetchone()
                    if result:
                        data_value, data_type = result
                        if data_type == "json":
                            return json.loads(data_value)
                        return data_value
                    return None
                else:
                    cursor.execute(
                        """
                        SELECT data_key, data_value, data_type FROM user_data 
                        WHERE user_id = ?
                    """,
                        (user_id,),
                    )

                    results = cursor.fetchall()
                    data = {}
                    for data_key, data_value, data_type in results:
                        if data_type == "json":
                            data[data_key] = json.loads(data_value)
                        else:
                            data[data_key] = data_value
                    return data

        except Exception as e:
            logging.error(f"Error getting user data: {e}")
            return None

    def delete_user_data(self, user_id: int, data_key: str = None):
        """Delete user data from the database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                if data_key:
                    cursor.execute(
                        """
                        DELETE FROM user_data WHERE user_id = ? AND data_key = ?
                    """,
                        (user_id, data_key),
                    )
                else:
                    cursor.execute(
                        """
                        DELETE FROM user_data WHERE user_id = ?
                    """,
                        (user_id,),
                    )

                conn.commit()

        except Exception as e:
            logging.error(f"Error deleting user data: {e}")
            raise

    # Project management methods
    def create_project(
        self, user_id: int, project_name: str, odm_filename: str = None
    ) -> int:
        """Create a new project for a user."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Check if project name already exists for this user
                cursor.execute(
                    """
                    SELECT id FROM user_projects 
                    WHERE user_id = ? AND project_name = ? AND is_active = 1
                """,
                    (user_id, project_name),
                )
                
                if cursor.fetchone():
                    raise ValueError(f"Project name '{project_name}' already exists")

                cursor.execute(
                    """
                    INSERT INTO user_projects (user_id, project_name, odm_filename)
                    VALUES (?, ?, ?)
                """,
                    (user_id, project_name, odm_filename),
                )

                project_id = cursor.lastrowid
                conn.commit()
                return project_id

        except Exception as e:
            logging.error(f"Error creating project: {e}")
            raise

    def get_user_projects(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all projects for a user."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT id, project_name, odm_filename, created_at, updated_at
                    FROM user_projects
                    WHERE user_id = ? AND is_active = 1
                    ORDER BY updated_at DESC
                """,
                    (user_id,),
                )

                projects = []
                for row in cursor.fetchall():
                    projects.append(
                        {
                            "id": row[0],
                            "project_name": row[1],
                            "odm_filename": row[2],
                            "created_at": row[3],
                            "updated_at": row[4],
                        }
                    )

                return projects

        except Exception as e:
            logging.error(f"Error getting user projects: {e}")
            return []

    def save_project_data(
        self, project_id: int, data_key: str, data_value: Any, data_type: str = "json"
    ):
        """Save project-specific data."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                if data_type == "json":
                    data_value = json.dumps(data_value)

                cursor.execute(
                    """
                    INSERT OR REPLACE INTO user_project_data 
                    (project_id, data_key, data_value, data_type, updated_at)
                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                    (project_id, data_key, data_value, data_type),
                )

                # Also update the parent project's updated_at timestamp
                cursor.execute(
                    """
                    UPDATE user_projects 
                    SET updated_at = CURRENT_TIMESTAMP 
                    WHERE id = ?
                """,
                    (project_id,),
                )

                conn.commit()

        except Exception as e:
            logging.error(f"Error saving project data: {e}")
            raise

    def get_project_data(self, project_id: int, data_key: str = None) -> Any:
        """Get project-specific data."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                if data_key:
                    cursor.execute(
                        """
                        SELECT data_value, data_type FROM user_project_data 
                        WHERE project_id = ? AND data_key = ?
                    """,
                        (project_id, data_key),
                    )

                    result = cursor.fetchone()
                    if result:
                        data_value, data_type = result
                        if data_type == "json":
                            return json.loads(data_value)
                        return data_value
                    return None
                else:
                    cursor.execute(
                        """
                        SELECT data_key, data_value, data_type FROM user_project_data 
                        WHERE project_id = ?
                    """,
                        (project_id,),
                    )

                    results = cursor.fetchall()
                    data = {}
                    for data_key, data_value, data_type in results:
                        if data_type == "json":
                            data[data_key] = json.loads(data_value)
                        else:
                            data[data_key] = data_value
                    return data

        except Exception as e:
            logging.error(f"Error getting project data: {e}")
            return None

    def clear_all_user_data(self, user_id: int) -> bool:
        """Clear all data for a user (projects and associated files)."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Delete all project data first
                cursor.execute(
                    "DELETE FROM project_data WHERE project_id IN (SELECT id FROM user_projects WHERE user_id = ?)",
                    (user_id,),
                )

                # Delete all user projects
                cursor.execute(
                    "DELETE FROM user_projects WHERE user_id = ?", (user_id,)
                )

                # Clear any user sessions
                cursor.execute(
                    "DELETE FROM user_sessions WHERE user_id = ?", (user_id,)
                )

                conn.commit()
                logging.info(f"Successfully cleared all data for user {user_id}")
                return True

        except Exception as e:
            logging.error(f"Error clearing user data: {e}")
            return False


# Global database manager instance
db_manager = DatabaseManager()
