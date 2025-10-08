"""
Authentication utilities for user management.
"""

from functools import wraps
from flask import session, request, jsonify, redirect, url_for
from .models import db_manager
import logging


def login_required(f):
    """Decorator to require user login for protected routes."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check if user is logged in via session
        user_data = get_current_user()
        if not user_data:
            if request.is_json:
                return jsonify(
                    {"error": "Authentication required", "redirect": "/login"}
                ), 401
            return redirect(url_for("main.login"))

        # Make user data available to the route
        request.current_user = user_data
        return f(*args, **kwargs)

    return decorated_function


def get_current_user():
    """Get the current user from session or database."""
    try:
        # First check if user is in Flask session
        if "user_id" in session and "username" in session:
            # Validate session token if available
            session_token = session.get("session_token")
            if session_token:
                user_data = db_manager.validate_session(session_token)
                if user_data:
                    return user_data
                else:
                    # Session expired, clear it
                    clear_user_session()
                    return None

            # Fallback to session data (for backward compatibility)
            return {
                "id": session["user_id"],
                "username": session["username"],
                "email": session.get("email"),
            }

        return None

    except Exception as e:
        logging.error(f"Error getting current user: {e}")
        return None


def set_user_session(user_data, remember_me=False):
    """Set user session data."""
    try:
        session["user_id"] = user_data["id"]
        session["username"] = user_data["username"]
        session["email"] = user_data.get("email")

        # Create database session for cross-device persistence
        device_info = request.headers.get("User-Agent", "Unknown")
        expires_hours = (
            24 * 30 if remember_me else 24
        )  # 30 days if remember me, else 24 hours

        session_token = db_manager.create_user_session(
            user_data["id"], device_info, expires_hours
        )
        session["session_token"] = session_token

        # Set session to permanent if remember me is checked
        session.permanent = remember_me

        logging.info(f"User session set for: {user_data['username']}")

    except Exception as e:
        logging.error(f"Error setting user session: {e}")
        raise


def clear_user_session():
    """Clear user session data."""
    try:
        # Logout from database session
        session_token = session.get("session_token")
        if session_token:
            db_manager.logout_user(session_token)

        # Clear Flask session completely to ensure proper logout
        session.clear()

        logging.info("User session cleared successfully")

    except Exception as e:
        logging.error(f"Error clearing user session: {e}")


def get_user_folder_for_db(user_id, base_folder):
    """Get user folder based on database user ID instead of session UUID.
    DEPRECATED: Use get_project_folder_for_db for new implementations.
    """
    import os

    user_folder = os.path.join(base_folder, f"user_{user_id}")
    os.makedirs(user_folder, exist_ok=True)

    log_folder = os.path.join(user_folder, "logs")
    allure_results_folder = os.path.join(user_folder, "allure-results")
    new_methods_conditions_folder = os.path.join(user_folder, "NewMethods&Conditions")

    os.makedirs(log_folder, exist_ok=True)
    os.makedirs(allure_results_folder, exist_ok=True)
    os.makedirs(new_methods_conditions_folder, exist_ok=True)

    return (
        user_folder,
        log_folder,
        allure_results_folder,
        new_methods_conditions_folder,
        user_id,
    )


def get_project_folder_for_db(user_id, project_id, base_folder, project_name=None):
    """Get project-specific folder structure for authenticated users with multiple projects.

    User folder structure:
    data/user_{user_id}/
    └── project_{project_id}_{project_name}/
        ├── logs/ (common)
        ├── allure_results/ (common)
        ├── NewMethods&Conditions/ (common)
        └── sessiondata/ (common)
    """
    import os

    # Get project name if not provided
    if project_name is None:
        try:
            projects = db_manager.get_user_projects(user_id)
            project = next(
                (p for p in projects if str(p["id"]) == str(project_id)), None
            )
            project_name = (
                project["project_name"] if project else f"project_{project_id}"
            )
        except Exception:
            project_name = f"project_{project_id}"

    # Sanitize project name for folder creation
    safe_project_name = "".join(
        c for c in project_name if c.isalnum() or c in (" ", "-", "_")
    ).rstrip()
    safe_project_name = safe_project_name.replace(" ", "_")

    # User folder path
    user_folder = os.path.join(base_folder, f"user_{user_id}")

    # Create project folder: user_{user_id}/project_{project_id}_{project_name}/
    project_folder = os.path.join(
        user_folder, f"project_{project_id}_{safe_project_name}"
    )
    os.makedirs(project_folder, exist_ok=True)

    # Check if common folders exist, create them if this is the first time
    log_folder = os.path.join(project_folder, "logs")
    allure_results_folder = os.path.join(project_folder, "allure_results")
    new_methods_conditions_folder = os.path.join(
        project_folder, "NewMethods&Conditions"
    )
    session_data_folder = os.path.join(project_folder, "sessiondata")

    # Create common folders if they don't exist
    if not os.path.exists(log_folder):
        db_manager.setup_user_common_folders(user_id, project_id, project_name)

    return (
        project_folder,  # project-specific folder
        log_folder,  # project-level common folders
        allure_results_folder,
        new_methods_conditions_folder,
        session_data_folder,
        user_id,
        project_id,
    )


def migrate_session_data_to_user(user_id):
    """Migrate existing session data to database for a logged-in user."""
    try:
        # List of session keys that should be migrated to database
        session_keys_to_migrate = [
            "ODMFileName",
            "metadata_path",
            "testcases_path",
            "table_item_defs_path",
            "table_method_defs_path",
            "table_condition_defs_path",
            "svg_path",
            "selected_language",
            "item_defs",
            "code_lists",
            "method_defs",
            "condition_defs",
        ]

        migrated_data = {}
        for key in session_keys_to_migrate:
            if key in session:
                migrated_data[key] = session[key]

        if migrated_data:
            # Save to database
            for key, value in migrated_data.items():
                db_manager.save_user_data(user_id, key, value)

            logging.info(
                f"Migrated {len(migrated_data)} session items to database for user {user_id}"
            )

    except Exception as e:
        logging.error(f"Error migrating session data: {e}")


def load_user_data_to_session(user_id):
    """Load only essential user data during login to avoid cookie size issues."""
    try:
        # Only load essential authentication data during login
        essential_keys = ["username", "email", "session_token"]

        for key in essential_keys:
            value = db_manager.get_user_data(user_id, key)
            if value:
                session[key] = value

        # Always set user_id and authentication status
        session["user_id"] = str(user_id)
        session["is_authenticated"] = True

        logging.info(f"Loaded essential user data to session for user {user_id}")

    except Exception as e:
        logging.error(f"Error loading user data to session: {e}")


def save_session_data_to_db(user_id, key, value):
    """Save specific session data to database."""
    try:
        db_manager.save_user_data(user_id, key, value)
        logging.debug(f"Saved {key} to database for user {user_id}")

    except Exception as e:
        logging.error(f"Error saving session data to database: {e}")


def get_session_data_from_db(user_id, key, default=None):
    """Get specific session data from database."""
    try:
        value = db_manager.get_user_data(user_id, key)
        if value is not None:
            return value
        return default

    except Exception as e:
        logging.error(f"Error getting session data from database: {e}")
        return default
