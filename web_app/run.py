#!/usr/bin/env python3
"""
ODM-AutoAssess - Automated ODM Validation Platform
Copyright (c) 2025 Heidelberg University Medical Informatics - ODM-AutoAssess Team

MIT License - see LICENSE file for details
"""

import sys
import os
import shutil
import glob
import sqlite3

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.models import db_manager
import logging
from flask.logging import default_handler


def cleanup_orphaned_user_folders():
    """Clean up orphaned user folders and ensure user folders exist for active users."""
    try:
        data_dir = os.path.join(os.path.dirname(__file__), "..", "data")

        # Get all users from database
        db_path = os.path.join(os.path.dirname(__file__), "app_database.db")
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, username FROM users WHERE is_active = 1")
            all_users = cursor.fetchall()

        # Get all existing user folders
        user_folders = glob.glob(os.path.join(data_dir, "user_*"))
        existing_user_ids = set()

        for user_folder in user_folders:
            folder_name = os.path.basename(user_folder)
            if folder_name.startswith("user_"):
                try:
                    user_id = int(folder_name.split("_")[1])
                    existing_user_ids.add(user_id)
                except (ValueError, IndexError):
                    pass

        # Check each user
        for user_row in all_users:
            user_id = user_row[0]
            user_projects = db_manager.get_user_projects(user_id)

            if user_projects:
                # User has projects - ensure folder exists and clean up orphaned project folders
                user_folder = os.path.join(data_dir, f"user_{user_id}")
                if user_id not in existing_user_ids:
                    try:
                        os.makedirs(user_folder, exist_ok=True)
                        print(f"Created missing user folder: {user_folder}")
                    except Exception as e:
                        print(f"Error creating user folder {user_folder}: {e}")
                        continue

                # Clean up orphaned project folders
                if os.path.exists(user_folder):
                    # Get valid project IDs for this user
                    valid_project_ids = {str(p["id"]) for p in user_projects}

                    # Check all project folders
                    for item in os.listdir(user_folder):
                        item_path = os.path.join(user_folder, item)
                        if os.path.isdir(item_path) and item.startswith("project_"):
                            try:
                                # Extract project ID from folder name (project_123_name -> 123)
                                parts = item.split("_")
                                if len(parts) >= 2:
                                    project_id = parts[1]
                                    if project_id not in valid_project_ids:
                                        print(
                                            f"Cleaning up orphaned project folder: {item_path} (project {project_id} not in database)"
                                        )
                                        try:
                                            shutil.rmtree(item_path)
                                        except OSError as e:
                                            if (
                                                hasattr(e, "winerror")
                                                and e.winerror == 32
                                            ):  # File in use (Windows)
                                                print(
                                                    f"Skipping {item_path} - files in use by another process"
                                                )
                                            else:
                                                print(
                                                    f"Error deleting {item_path}: {e}"
                                                )
                                        except Exception as e:
                                            print(f"Error deleting {item_path}: {e}")
                            except (ValueError, IndexError, Exception) as e:
                                print(
                                    f"Error processing project folder {item_path}: {e}"
                                )

                    # Also run the database manager's cleanup for this user
                    try:
                        db_manager.cleanup_orphan_project_folders(user_id)
                    except Exception as e:
                        print(f"Error running database cleanup for user {user_id}: {e}")
            else:
                # User has no projects - clean up folder if it exists
                if user_id in existing_user_ids:
                    user_folder = os.path.join(data_dir, f"user_{user_id}")
                    try:
                        print(
                            f"Cleaning up orphaned user folder: {user_folder} (user {user_id} has no projects)"
                        )
                        shutil.rmtree(user_folder)
                    except Exception as e:
                        print(f"Error cleaning up {user_folder}: {e}")

    except Exception as e:
        print(f"Error during folder management: {e}")


app, celery = create_app()
app.logger.setLevel(logging.INFO)
app.logger.removeHandler(default_handler)

# Disable Werkzeug HTTP request logging
werkzeug_logger = logging.getLogger("werkzeug")
werkzeug_logger.setLevel(logging.WARNING)

if __name__ == "__main__":
    # Clean up orphaned user folders on startup
    cleanup_orphaned_user_folders()

    app.run(host="0.0.0.0", port=5000, debug=False)
