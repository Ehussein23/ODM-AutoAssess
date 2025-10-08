from flask import (
    send_from_directory,
    Blueprint,
    jsonify,
    render_template,
    request,
    send_file,
    session,
    flash,
    redirect,
    url_for,
    Response,
)
from werkzeug.utils import secure_filename
import os
import sys
import json
from threading import Thread
import time
import subprocess
import xml.etree.ElementTree as ET
import logging
import shutil  # Import shutil for file operations
import sqlite3

from celery.result import AsyncResult
from app.celery_config import celery
from app.main.tasks import run_selenium_tests

# Authentication imports
from app.auth import (
    login_required,
    get_current_user,
    get_project_folder_for_db,
    load_user_data_to_session,
)
from app.models import db_manager
from app.session_manager import SessionManager

# Local imports (from within the project)
from metadata_processing.er_diagram import parse_metadata_er_diagram
from . import main

sys.path.append(
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "metadata_processing")
    )
)
from metadata_processing.metadata_utils import extract_metadata
from metadata_processing.logging_utils import initialize_logging
from metadata_processing.recalculate_testcases_logic import recalculate_test_cases_logic
from metadata_processing.file_utils import delete_all_files_in_folder
from app.helpers.utils import (
    make_editable_html,
    allowed_file,
    read_content_from_file,
    create_dynamic_handler,
    save_to_pdf,
    save_to_word,
)
from metadata_processing.test_case_generation import generate_test_cases

ALLOWED_EXTENSIONS = {"xml"}
UPLOAD_FOLDER = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "data")
)

STATUS_FOLDER = "/tmp/test_status"
os.makedirs(STATUS_FOLDER, exist_ok=True)


def setup_folder_paths_for_session(
    current_user=None, project_id=None, base_folder=UPLOAD_FOLDER
):
    """
    Set up folder paths in session for both guest and authenticated users.
    This ensures consistent folder structure regardless of user type.

    Guest users: SessionManager creates folder paths directly
    Authenticated users: Which project → SessionManager → folder paths
    """
    if current_user and project_id:
        # Authenticated user with specific project
        try:
            (
                project_folder,
                log_folder,
                allure_results_folder,
                new_methods_conditions_folder,
                session_data_folder,
                user_id,
                returned_project_id,
            ) = get_project_folder_for_db(current_user["id"], project_id, base_folder)

            # Set all folder paths in session
            SessionManager.set_session_data("project_folder", project_folder)
            SessionManager.set_session_data("user_folder", project_folder)
            SessionManager.set_session_data("log_folder", log_folder)
            SessionManager.set_session_data(
                "allure_results_folder", allure_results_folder
            )
            SessionManager.set_session_data(
                "new_methods_conditions_folder", new_methods_conditions_folder
            )
            SessionManager.set_session_data(
                "new_methods_conditions_folder", new_methods_conditions_folder
            )  # Backward compatibility
            SessionManager.set_session_data("session_data_folder", session_data_folder)
            SessionManager.set_session_data("current_project_id", project_id)

            return True

        except Exception as e:
            print(f"Error setting up authenticated user folder paths: {e}")
            return False

    else:
        # Guest user - create folder paths in session directory with project level
        session_id = SessionManager.get_session_data("session_id", "temp")
        guest_folder = os.path.join(base_folder, f"guest_{session_id}")
        project_folder = os.path.join(guest_folder, "project_1_default")

        # Create folder paths (same structure as project-based)
        user_folder = project_folder
        log_folder = os.path.join(project_folder, "logs")
        allure_results_folder = os.path.join(project_folder, "allure_results")
        new_methods_conditions_folder = os.path.join(
            project_folder, "NewMethods&Conditions"
        )
        session_data_folder = os.path.join(project_folder, "sessiondata")

        # Create directories
        os.makedirs(user_folder, exist_ok=True)
        os.makedirs(log_folder, exist_ok=True)
        os.makedirs(allure_results_folder, exist_ok=True)
        os.makedirs(new_methods_conditions_folder, exist_ok=True)
        os.makedirs(session_data_folder, exist_ok=True)

        # Set all folder paths in session
        SessionManager.set_session_data("project_folder", project_folder)
        SessionManager.set_session_data("user_folder", user_folder)
        SessionManager.set_session_data("log_folder", log_folder)
        SessionManager.set_session_data("allure_results_folder", allure_results_folder)
        SessionManager.set_session_data(
            "new_methods_conditions_folder", new_methods_conditions_folder
        )
        SessionManager.set_session_data(
            "new_methods_conditions_folder", new_methods_conditions_folder
        )  # Backward compatibility
        SessionManager.set_session_data("session_data_folder", session_data_folder)

        return True


task_pid_map = {}

# routes.py
logging.basicConfig(
    level=logging.DEBUG, format="%(asctime)s - %(levelname)s - %(message)s"
)

# Completely disable HTTP request logs
# logging.getLogger('werkzeug').setLevel(logging.ERROR)
# logging.getLogger('werkzeug').disabled = True


@main.route("/")
def index():
    """Main route for displaying application content - now accessible without authentication."""
    try:
        # Set session as permanent at the very beginning
        session.permanent = True

        # Debug: Log session information
        current_session_id = session.get("session_id", "None")
        print(f"DEBUG: Session ID at start: {current_session_id}")

        # Initialize session for guest users if not already set
        if not SessionManager.get_session_data("session_id"):
            import uuid

            new_session_id = str(uuid.uuid4())
            SessionManager.set_session_data("session_id", new_session_id)
            print(f"DEBUG: Created new session ID: {new_session_id}")
        else:
            existing_session_id = SessionManager.get_session_data("session_id")
            print(f"DEBUG: Using existing session ID: {existing_session_id}")

        # Check if user is authenticated (optional)
        current_user = get_current_user()
        is_authenticated = current_user is not None and "id" in current_user

        # Initialize variables for both authenticated and guest users
        metadata_html = None
        testCases_html = None
        table_item_defs_html = None
        table_method_defs_html = None
        table_condition_defs_html = None
        ODMFileName = None
        odm_info = None
        stats = None

        if is_authenticated:
            # For authenticated users: Which project → SessionManager → folder paths
            current_project_id = request.args.get(
                "project_id"
            ) or SessionManager.get_session_data("current_project_id")

            if not current_project_id:
                # No project specified - get user's most recent project
                user_projects = db_manager.get_user_projects(current_user["id"])
                if user_projects:
                    current_project_id = user_projects[0]["id"]
                    print(f"Using most recent project for index: {current_project_id}")
                else:
                    # No projects yet, skip project setup
                    current_project_id = None

            if current_project_id:
                # Set up folder paths using the unified helper function
                setup_folder_paths_for_session(
                    current_user, current_project_id, UPLOAD_FOLDER
                )

                # Load project data from database for backward compatibility
                load_user_data_to_session(current_user["id"])

                # Try to restore project-specific session data
                project_folder = SessionManager.get_session_data("project_folder")
                if project_folder:
                    SessionManager.restore_guest_session_data(project_folder)
            else:
                current_project_id = None

            # Load data from session paths
            def load_file_content(filepath):
                return (
                    read_content_from_file(filepath)
                    if filepath and os.path.exists(filepath)
                    else None
                )

            metadata_html = load_file_content(
                SessionManager.get_session_data("metadata_path")
            )
            testCases_html = load_file_content(
                SessionManager.get_session_data("testcases_path")
            )
            table_item_defs_html = load_file_content(
                SessionManager.get_session_data("table_item_defs_path")
            )
            table_method_defs_html = load_file_content(
                SessionManager.get_session_data("table_method_defs_path")
            )
            table_condition_defs_html = load_file_content(
                SessionManager.get_session_data("table_condition_defs_path")
            )
            ODMFileName = SessionManager.get_session_data("ODMFileName")

            # Lade den XML-Inhalt aus der gespeicherten Datei
            xml_path = os.path.join(
                SessionManager.get_session_data("user_folder", ""),
                "uploaded_ODM_file.xml",
            )

            if os.path.exists(xml_path):
                with open(xml_path, "r", encoding="utf-8") as f:
                    xml_content = f.read()
                try:
                    odm_info, stats = analyze_odm(xml_content)
                except ValueError as e:
                    print("Fehler beim Analysieren des ODM:", e)
        else:
            # For guest users: SessionManager creates folder paths directly
            setup_folder_paths_for_session()

            # Try to restore session data from existing files
            user_folder = SessionManager.get_session_data("user_folder")
            if user_folder:
                print(f"DEBUG: About to restore guest session data from {user_folder}")
                SessionManager.restore_guest_session_data(user_folder)
                print("DEBUG: Guest session data restored")

            # Debug: Check what session data we have
            metadata_path = SessionManager.get_session_data("metadata_path")
            odm_filename = SessionManager.get_session_data("ODMFileName")
            print(
                f"DEBUG: After restore - metadata_path: {metadata_path}, ODMFileName: {odm_filename}"
            )

            # Load data from session paths for guest users (similar to authenticated users)
            def load_file_content(filepath):
                return (
                    read_content_from_file(filepath)
                    if filepath and os.path.exists(filepath)
                    else None
                )

            metadata_html = load_file_content(
                SessionManager.get_session_data("metadata_path")
            )
            testCases_html = load_file_content(
                SessionManager.get_session_data("testcases_path")
            )
            table_item_defs_html = load_file_content(
                SessionManager.get_session_data("table_item_defs_path")
            )
            table_method_defs_html = load_file_content(
                SessionManager.get_session_data("table_method_defs_path")
            )
            table_condition_defs_html = load_file_content(
                SessionManager.get_session_data("table_condition_defs_path")
            )
            ODMFileName = SessionManager.get_session_data("ODMFileName")

            # Lade den XML-Inhalt aus der gespeicherten Datei
            xml_path = os.path.join(
                SessionManager.get_session_data("project_folder")
                or SessionManager.get_session_data("user_folder", ""),
                "uploaded_ODM_file.xml",
            )

            if os.path.exists(xml_path):
                with open(xml_path, "r", encoding="utf-8") as f:
                    xml_content = f.read()
                try:
                    odm_info, stats = analyze_odm(xml_content)
                except ValueError as e:
                    print("Fehler beim Analysieren des ODM:", e)

        # Wir verwenden nun das strukturierte Template-System
        return render_template(
            "index.html",
            html_content_1=metadata_html,
            html_content_2=testCases_html,
            table_item_defs=table_item_defs_html,
            table_method_defs_html=table_method_defs_html,
            table_condition_defs_html=table_condition_defs_html,
            ODMFileName=ODMFileName,
            odm_info=odm_info,
            stats=stats,
            is_authenticated=is_authenticated,
            current_user=current_user,
            user_projects=[]
            if not is_authenticated
            else [],  # TODO: Implement user projects
            current_project_id=current_project_id if is_authenticated else None,
        )

    except Exception as e:
        print(f"Error in index route: {e}")
        # Don't redirect to avoid infinite loops, render with minimal data
        return render_template(
            "index.html",
            html_content_1=None,
            html_content_2=None,
            table_item_defs=None,
            table_method_defs_html=None,
            table_condition_defs_html=None,
            ODMFileName=None,
            odm_info=None,
            stats=None,
            is_authenticated=False,
            current_user=None,
            user_projects=[],
            current_project_id=None,
            error_message=str(e),
        )


@main.route("/set_project_name", methods=["POST"])
def set_project_name():
    """Set the project name for pending project creation."""
    try:
        current_user = get_current_user()
        if not current_user:
            return jsonify(
                {"status": "error", "message": "Authentication required"}
            ), 401

        data = request.get_json()
        project_name = data.get("project_name")

        if not project_name:
            return jsonify({"status": "error", "message": "Project name required"}), 400

        # Store in session for later use in upload
        SessionManager.set_session_data("pending_project_name", project_name)

        return jsonify(
            {
                "status": "success",
                "message": f"Project name '{project_name}' set for creation",
            }
        ), 200

    except Exception as e:
        logging.error(f"Set project name error: {str(e)}", exc_info=True)
        return jsonify({"status": "error", "message": str(e)}), 500


@main.route("/upload", methods=["POST"])
def upload_file():
    """Route dedicated to handling file uploads and processing - works for both authenticated and guest users."""
    try:
        # Check if user is authenticated (optional)
        current_user = get_current_user()
        is_authenticated = (
            current_user is not None and current_user.get("id") is not None
        )

        if is_authenticated:
            # For authenticated users, require an existing project
            project_id = request.form.get(
                "project_id"
            ) or SessionManager.get_session_data("current_project_id")

            # If still no project_id, try to use the most recent project
            if not project_id:
                user_projects = db_manager.get_user_projects(current_user["id"])
                if user_projects:
                    project_id = user_projects[0]["id"]  # Use most recent project
                    SessionManager.set_session_data("current_project_id", project_id)
                else:
                    return jsonify(
                        {
                            "status": "error",
                            "message": "No projects found. Please create a project first.",
                        }
                    ), 400

            if project_id:
                # Set up folder paths using project function
                from app.auth import get_project_folder_for_db

                (
                    project_folder,
                    log_folder,
                    allure_results_folder,
                    new_methods_conditions_folder,
                    session_data_folder,
                    user_id,
                    project_id,
                ) = get_project_folder_for_db(
                    current_user["id"], project_id, UPLOAD_FOLDER
                )

                # Set folder paths in session
                SessionManager.set_session_data("user_folder", project_folder)
                SessionManager.set_session_data("project_folder", project_folder)
                SessionManager.set_session_data("log_folder", log_folder)
                SessionManager.set_session_data(
                    "allure_results_folder", allure_results_folder
                )
                SessionManager.set_session_data(
                    "new_methods_conditions_folder", new_methods_conditions_folder
                )
                SessionManager.set_session_data(
                    "session_data_folder", session_data_folder
                )
        else:
            # For guest users, set up folder paths using unified function
            setup_folder_paths_for_session(None, None, UPLOAD_FOLDER)

        # Get folder paths from session (now set by setup_folder_paths_for_session)
        user_folder = SessionManager.get_session_data("user_folder")
        log_folder = SessionManager.get_session_data("log_folder")
        allure_results_folder = SessionManager.get_session_data("allure_results_folder")
        new_methods_conditions_folder = SessionManager.get_session_data(
            "new_methods_conditions_folder"
        )
        project_folder = SessionManager.get_session_data("project_folder")

        # Handle uploaded file
        if "xml_file" not in request.files:
            return jsonify({"status": "error", "message": "No file part"}), 400

        xml_file = request.files["xml_file"]

        if xml_file.filename == "":
            return jsonify({"status": "error", "message": "No selected file"}), 400

        # Close all log handlers before deleting files
        for handler in logging.getLogger().handlers[:]:
            if isinstance(handler, logging.FileHandler):
                # Check if the handler uses a file in the folder to be deleted
                log_path = os.path.abspath(handler.baseFilename)
                if os.path.dirname(log_path) == os.path.abspath(
                    log_folder
                ) or os.path.dirname(log_path) == os.path.abspath(user_folder):
                    logging.info(f"Close log handler for: {log_path}")
                    handler.close()
                    logging.getLogger().removeHandler(handler)

        # If there's a valid file, delete existing files
        if xml_file.filename:
            delete_all_files_in_folder(user_folder)
            delete_all_files_in_folder(allure_results_folder)
            delete_all_files_in_folder(log_folder)
            delete_all_files_in_folder(new_methods_conditions_folder)

            # Explicitly delete the test cases file if it exists
            test_cases_path = SessionManager.get_session_data("testcases_path")
            if test_cases_path and os.path.exists(test_cases_path):
                try:
                    os.remove(test_cases_path)
                    logging.info(f"Test cases deleted: {test_cases_path}")
                except Exception as e:
                    logging.warning(f"Error when deleting the test case file: {e}")

            # Testfälle aus der Session entfernen
            SessionManager.set_session_data("testCases_html", "")
        else:
            return jsonify(
                {
                    "status": "error",
                    "message": "No new XML file uploaded. Skipping file deletion.",
                }
            ), 400

        # Process uploaded file
        SessionManager.set_session_data("user_folder", user_folder)

        if xml_file and allowed_file(xml_file.filename, ALLOWED_EXTENSIONS):
            filename = secure_filename("uploaded_ODM_file.xml")
            ODMFilePath = os.path.join(project_folder or user_folder, filename)
            xml_file.save(ODMFilePath)

            # Prüfe die XML-Syntax bevor die Datei weiterverarbeitet wird
            try:
                with open(ODMFilePath, "r", encoding="utf-8") as f:
                    xml_content = f.read()

                # Versuche, den XML-Inhalt zu parsen
                ET.fromstring(xml_content)
                logging.info(f"✅ XML syntax is correct for file: {xml_file.filename}")

            except ET.ParseError as e:
                # Bei Syntaxfehler: Fehler zurückgeben und Verarbeitung stoppen
                logging.error(f"❌ XML syntax error in {xml_file.filename}: {e}")

                # Lösche die fehlerhafte Datei
                if os.path.exists(ODMFilePath):
                    os.remove(ODMFilePath)

                return jsonify(
                    {
                        "status": "error",
                        "message": f"Syntax errors in the XML file: {str(e)}",
                        "error_type": "xml_syntax_error",
                    }
                ), 400

            except Exception as e:
                # Andere Fehler beim Lesen der Datei
                logging.error(f"Error when reading the XML file: {e}")

                if os.path.exists(ODMFilePath):
                    os.remove(ODMFilePath)

                return jsonify(
                    {
                        "status": "error",
                        "message": f"Error when processing the file: {str(e)}",
                    }
                ), 500

            num_test_cases = 0  # Keine Testfälle beim Upload generieren
            initialize_logging(log_folder)

            # Jetzt erst die Metadaten extrahieren, nachdem die Syntax geprüft wurde
            (
                ODMFileName,
                table_item_defs,
                table_condition_defs,
                table_method_defs,
                item_defs,
                code_lists,
                method_defs,
                condition_defs,
                study_events,
                forms,
                item_group_defs,
                measurement_units,
                odm_info,
            ) = extract_metadata(
                ODMFilePath, num_test_cases, project_folder or user_folder
            )

            SessionManager.set_session_data("ODMFileName", ODMFileName)

            # Update project name if it's a temporary project (skip for temp uploads)
            if (
                is_authenticated
                and ODMFileName
                and not SessionManager.get_session_data("is_temp_upload")
            ):
                current_project_id = SessionManager.get_session_data(
                    "current_project_id"
                )
                if current_project_id:
                    projects = db_manager.get_user_projects(current_user["id"])
                    project = next(
                        (p for p in projects if p["id"] == current_project_id), None
                    )
                    if project and project["project_name"] == "Temporary Project":
                        # Update project name to ODM filename
                        with sqlite3.connect(db_manager.db_path) as conn:
                            cursor = conn.cursor()
                            cursor.execute(
                                "UPDATE user_projects SET project_name = ?, odm_filename = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                                (ODMFileName, ODMFileName, current_project_id),
                            )
                            conn.commit()
                        print(f"Updated project name to: {ODMFileName}")

            # Generate and save metadata HTML
            MetaFilePath = os.path.join(
                project_folder or user_folder, f"{ODMFileName}_metadata.html"
            )
            metadata_html = read_content_from_file(MetaFilePath)

            # Hier ist die Änderung: Nicht mehr versuchen, test_cases.html zu lesen
            testCases_html = ""  # Leerer String statt Datei laden

            # Speichere die Metadaten ohne Testfälle
            with open(
                os.path.join(project_folder or user_folder, f"{ODMFileName}.html"),
                "w",
                encoding="utf-8",
            ) as file:
                file.write(metadata_html)  # Nur Metadaten speichern, keine Testfälle

            # Generate and save definitions HTML
            method_defs_html_path = os.path.join(
                new_methods_conditions_folder, "table_method_defs.html"
            )
            condition_defs_html_path = os.path.join(
                new_methods_conditions_folder, "table_condition_defs.html"
            )
            item_defs_html_path = os.path.join(
                new_methods_conditions_folder, "table_item_defs.html"
            )

            table_method_defs_html = make_editable_html(
                table_method_defs, ["Formal Expression"]
            )
            table_condition_defs_html = make_editable_html(
                table_condition_defs, ["Formal Expression"]
            )
            table_item_defs_html = make_editable_html(table_item_defs, ["OID"])

            # Save updated HTML in the new_methods_conditions_folder
            with open(method_defs_html_path, "w", encoding="utf-8") as file:
                file.write(table_method_defs_html)

            with open(condition_defs_html_path, "w", encoding="utf-8") as file:
                file.write(table_condition_defs_html)

            with open(item_defs_html_path, "w", encoding="utf-8") as file:
                file.write(table_item_defs_html)

            # Zusätzlich als JSON speichern
            method_json_path = os.path.join(
                new_methods_conditions_folder, "method_table.json"
            )
            condition_json_path = os.path.join(
                new_methods_conditions_folder, "condition_table.json"
            )

            # Konvertiere table_method_defs für JSON
            # Da PrettyTable keine items()-Methode hat, müssen wir es in eine Liste von Dicts umwandeln
            method_json_data = []
            for (
                method_def
            ) in method_defs:  # Verwende method_defs statt table_method_defs
                method_item = {}
                for key, value in method_def.items():
                    # Ersetze Leerzeichen durch Unterstriche in Schlüsseln
                    json_key = key.replace(" ", "_")
                    method_item[json_key] = value
                method_json_data.append(method_item)

            # Konvertiere table_condition_defs für JSON
            condition_json_data = []
            for (
                condition_def
            ) in condition_defs:  # Verwende condition_defs statt table_condition_defs
                condition_item = {}
                for key, value in condition_def.items():
                    # Ersetze Leerzeichen durch Unterstriche in Schlüsseln
                    json_key = key.replace(" ", "_")
                    condition_item[json_key] = value
                condition_json_data.append(condition_item)

            # Speichere JSON-Dateien
            with open(method_json_path, "w", encoding="utf-8") as file:
                json.dump(method_json_data, file, ensure_ascii=False, indent=2)

            with open(condition_json_path, "w", encoding="utf-8") as file:
                json.dump(condition_json_data, file, ensure_ascii=False, indent=2)

            # Save paths in session using SessionManager
            SessionManager.set_session_data("metadata_path", MetaFilePath)
            SessionManager.set_session_data(
                "testcases_path",
                os.path.join(project_folder or user_folder, "test_cases.json"),
            )
            SessionManager.set_session_data("table_item_defs_path", item_defs_html_path)
            SessionManager.set_session_data(
                "table_method_defs_path", method_defs_html_path
            )
            SessionManager.set_session_data(
                "table_condition_defs_path", condition_defs_html_path
            )
            SessionManager.set_session_data(
                "svg_path",
                os.path.join(project_folder or user_folder, f"{ODMFileName}.svg"),
            )

            # Save session data to database for persistence across devices (only for authenticated users)
            # Removed: Now save to files first, then user can save to database via API
            pass

            # session['item_defs'] = item_defs
            # session['code_lists'] = code_lists
            # session['method_defs'] = method_defs
            # session['condition_defs'] = condition_defs
            # Neu: große Strukturen in Dateien ablegen
            with open(
                os.path.join(user_folder, "item_defs.json"), "w", encoding="utf-8"
            ) as f:
                json.dump(item_defs, f, ensure_ascii=False, indent=2)

            with open(
                os.path.join(user_folder, "code_lists.json"), "w", encoding="utf-8"
            ) as f:
                json.dump(code_lists, f, ensure_ascii=False, indent=2)

            with open(
                os.path.join(user_folder, "method_defs.json"), "w", encoding="utf-8"
            ) as f:
                json.dump(method_defs, f, ensure_ascii=False, indent=2)

            with open(
                os.path.join(user_folder, "condition_defs.json"), "w", encoding="utf-8"
            ) as f:
                json.dump(condition_defs, f, ensure_ascii=False, indent=2)

            # Save additional JSON files
            with open(
                os.path.join(user_folder, "study_events.json"), "w", encoding="utf-8"
            ) as f:
                json.dump(study_events, f, ensure_ascii=False, indent=2)

            with open(
                os.path.join(user_folder, "forms.json"), "w", encoding="utf-8"
            ) as f:
                json.dump(forms, f, ensure_ascii=False, indent=2)

            with open(
                os.path.join(user_folder, "item_group_defs.json"), "w", encoding="utf-8"
            ) as f:
                json.dump(item_group_defs, f, ensure_ascii=False, indent=2)

            with open(
                os.path.join(user_folder, "measurement_units.json"),
                "w",
                encoding="utf-8",
            ) as f:
                json.dump(measurement_units, f, ensure_ascii=False, indent=2)

            with open(
                os.path.join(user_folder, "odm_info.json"), "w", encoding="utf-8"
            ) as f:
                json.dump(odm_info, f, ensure_ascii=False, indent=2)

            # Save structured data to database for cross-device access (only for authenticated users)
            if is_authenticated and project_id:
                # For authenticated users with projects, save session data to the project
                session_data = {
                    "item_defs": item_defs,
                    "code_lists": code_lists,
                    "method_defs": method_defs,
                    "condition_defs": condition_defs,
                    "metadata_path": MetaFilePath,
                    "testcases_path": os.path.join(
                        project_folder or user_folder, "test_cases.json"
                    ),
                    "testcases_html_path": os.path.join(
                        project_folder or user_folder, f"{ODMFileName}_test_cases.html"
                    ),
                    "table_item_defs_path": item_defs_html_path,
                    "table_method_defs_path": method_defs_html_path,
                    "table_condition_defs_path": condition_defs_html_path,
                    "svg_path": os.path.join(
                        project_folder or user_folder, f"{ODMFileName}.svg"
                    ),
                    "odm_info": odm_info,
                    "study_events": study_events,
                    "forms": forms,
                    "item_group_defs": item_group_defs,
                    "measurement_units": measurement_units,
                    "ODMFileName": ODMFileName,
                }
                db_manager.save_project_session_data(project_id, session_data)
            elif is_authenticated:
                # For authenticated users without projects (fallback), save to user_data
                db_manager.save_user_data(current_user["id"], "item_defs", item_defs)
                db_manager.save_user_data(current_user["id"], "code_lists", code_lists)
                db_manager.save_user_data(
                    current_user["id"], "method_defs", method_defs
                )
                db_manager.save_user_data(
                    current_user["id"], "condition_defs", condition_defs
                )
                db_manager.save_user_data(
                    current_user["id"], "study_events", study_events
                )
                db_manager.save_user_data(current_user["id"], "forms", forms)
                db_manager.save_user_data(
                    current_user["id"], "item_group_defs", item_group_defs
                )
                db_manager.save_user_data(
                    current_user["id"], "measurement_units", measurement_units
                )
                db_manager.save_user_data(current_user["id"], "odm_info", odm_info)

            # Extrahiere ODM-Informationen für JSON-Antwort
            odm_info = None
            stats = None

            try:
                with open(ODMFilePath, "r", encoding="utf-8") as f:
                    xml_content = f.read()
                odm_info, stats = analyze_odm(xml_content)
            except Exception as e:
                logging.error(f"Error when analyzing the ODM: {e}")

            selected_language = SessionManager.get_session_data(
                "selected_language", "de"
            )
            svg_path = os.path.join(user_folder, ODMFileName)
            parse_metadata_er_diagram(ODMFilePath, svg_path, selected_language)

            # Erfolgreiche JSON-Antwort zurückgeben
            response_data = {
                "status": "success",
                "message": "File uploaded and processed successfully!",
                "odm_info": odm_info,
                "stats": stats,
                "metadata_html": metadata_html,
                "testCases_html": testCases_html,  # Leerer String für Testfälle
                "table_item_defs_html": table_item_defs_html,
                "table_method_defs_html": table_method_defs_html,
                "table_condition_defs_html": table_condition_defs_html,
                "ODMFileName": ODMFileName,
            }

            # Include project_id for authenticated users
            if is_authenticated:
                current_project_id = SessionManager.get_session_data(
                    "current_project_id"
                )
                if current_project_id:
                    response_data["project_id"] = current_project_id

            return jsonify(response_data), 200

        return jsonify(
            {
                "status": "error",
                "message": "Invalid file type. Please upload an XML file.",
            }
        ), 400

    except Exception as e:
        logging.error(
            f"Upload-Fehler: {str(e)}", exc_info=True
        )  # Füge exc_info=True hinzu für einen ausführlicheren Stacktrace
        return jsonify({"status": "error", "message": str(e)}), 500


@main.route("/get_test_cases", methods=["GET"])
def get_test_cases():
    """Liefert die Test Cases JSON-Daten für ein spezifisches Projekt oder aktuelle Session zurück."""
    try:
        current_user = get_current_user()
        is_authenticated = current_user is not None

        project_id = request.args.get("project_id")

        # If authenticated user with project_id, try to get data from project database
        if is_authenticated and project_id:
            # Verify project belongs to user
            projects = db_manager.get_user_projects(current_user["id"])
            project = next(
                (p for p in projects if str(p["id"]) == str(project_id)), None
            )

            if project:
                project_data = db_manager.get_project_data(int(project_id))

                # Check if test cases are stored in project data
                if "test_cases_json" in project_data:
                    return jsonify(
                        {
                            "status": "success",
                            "testCases_data": project_data["test_cases_json"],
                        }
                    )

        # Fall back to file-based approach (works for both guest and authenticated users)
        user_folder = SessionManager.get_session_data("user_folder")

        if not user_folder:
            return jsonify(
                {
                    "status": "error",
                    "message": "No Test Cases available for this session",
                }
            ), 404

        json_testcases_path = os.path.join(user_folder, "test_cases.json")

        if not os.path.exists(json_testcases_path):
            return jsonify(
                {
                    "status": "info",
                    "message": "No test cases available. Please generate test cases.",
                    "testCases_data": None,
                }
            )

        # JSON-Datei lesen
        with open(json_testcases_path, "r", encoding="utf-8") as f:
            test_cases_data = json.load(f)

        return jsonify({"status": "success", "testCases_data": test_cases_data})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@main.route("/update_test_case_answer", methods=["POST"])
def update_test_case_answer():
    try:
        # Daten aus dem Request holen
        data = request.get_json()
        if not data:
            return jsonify({"status": "error", "message": "No data received"}), 400

        test_case_id = data.get("testCaseId")
        item_oid = data.get("itemOID")
        new_answer_coded_value = data.get("newAnswerCodedValue")
        new_answer_text = data.get("newAnswerText")

        logging.info(f"Testfall ID: {test_case_id}")
        logging.info(f"Item OID: {item_oid}")
        logging.info(f"Neue Antwort: {new_answer_coded_value} ({new_answer_text})")

        # Pfad zur JSON-Datei
        user_folder = SessionManager.get_session_data("user_folder")
        if not user_folder:
            return jsonify({"status": "error", "message": "No user session found"}), 400

        json_file_path = os.path.join(user_folder, "test_cases.json")
        if not os.path.exists(json_file_path):
            return jsonify(
                {"status": "error", "message": "Test case file not found"}
            ), 404

        # JSON-Datei einlesen
        with open(json_file_path, "r", encoding="utf-8") as f:
            test_cases = json.load(f)

        # Testfall und Item finden
        test_case = None
        for tc in test_cases:
            if tc["test_case_id"] == test_case_id:
                test_case = tc
                break

        if not test_case:
            return jsonify(
                {
                    "status": "error",
                    "message": f"Test case with ID {test_case_id} not found",
                }
            ), 404

        # Item finden und aktualisieren
        item_updated = False
        for item in test_case["items"]:
            if item["ItemOID"] == item_oid:
                # Antwort aktualisieren
                item["Answers-Text"] = new_answer_text
                item["CodedValue"] = new_answer_coded_value

                # available_answers aktualisieren
                if "available_answers" in item:
                    for answer in item["available_answers"]:
                        answer["selected"] = (
                            answer["coded_value"] == new_answer_coded_value
                        )

                item_updated = True
                break

        if not item_updated:
            return jsonify(
                {"status": "error", "message": f"Item with OID {item_oid} not found"}
            ), 404

        # NEUBERECHNUNG VON BEDINGUNGEN UND SCORES
        logging.info("Recalculation of all conditions for the test case")

        # Methoden und Bedingungen aus Session holen
        method_defs = SessionManager.get_session_data("method_defs", [])
        condition_defs = SessionManager.get_session_data("condition_defs", [])

        # Alle Items mit Bedingungen durchgehen und neu berechnen
        for item in test_case["items"]:
            condition_oid = item.get("ConditionOID")

            # Sicherstellen, dass condition_oid nicht None ist und die Bedingung prüfen
            if (
                condition_oid
                and condition_oid != "-"
                and isinstance(condition_oid, str)
                and " Condition " in condition_oid
            ):
                # Extrahiere die reine OID ohne den Status
                pure_condition_oid = condition_oid.split(" Condition ")[0]

                # Finde die Definition der Bedingung
                condition_def = None
                for cd in condition_defs:
                    if cd.get("OID") == pure_condition_oid:
                        condition_def = cd
                        break

                if condition_def:
                    # Importiere calculate_method_value für die Berechnung
                    from metadata_processing.expression_utils import (
                        calculate_method_value,
                    )

                    # Berechne das Ergebnis der Bedingung
                    logging.info(f"Recalculate condition {pure_condition_oid}")
                    result = calculate_method_value(condition_def, test_case["items"])

                    if result is not None:
                        # WICHTIG: Konsistente Logik mit der Testfallgenerierung verwenden!
                        # Wenn result False ist, ist die Bedingung erfüllt
                        if result:
                            item["ConditionOID"] = (
                                f"{pure_condition_oid} Condition is met"
                            )
                            logging.info(
                                f"Bedingung {pure_condition_oid} ist erfüllt (result: {result})"
                            )
                        else:
                            item["ConditionOID"] = (
                                f"{pure_condition_oid} Condition is not met"
                            )
                            logging.info(
                                f"Bedingung {pure_condition_oid} ist nicht erfüllt (result: {result})"
                            )
                    else:
                        item["ConditionOID"] = (
                            f"{pure_condition_oid} Condition can not be calculated"
                        )
                        logging.info(
                            f"Bedingung {pure_condition_oid} kann nicht berechnet werden"
                        )

        # DANN alle Scores (Methods) neu berechnen
        for item in test_case["items"]:
            method_oid = item.get("MethodOID")

            if method_oid and method_oid != "-":
                # Finde die passende Methodendefinition
                method_def = None
                for md in method_defs:
                    if md.get("OID") == method_oid:
                        method_def = md
                        break

                if method_def:
                    from metadata_processing.expression_utils import (
                        calculate_method_value,
                    )

                    logging.info(f"Berechne Score mit Methode {method_oid} neu")
                    score = calculate_method_value(method_def, test_case["items"])

                    if score is not None:
                        item["Answers-Text"] = score
                        item["CodedValue"] = score
                        logging.info(
                            f"Score für Item {item['ItemOID']} neu berechnet: {score}"
                        )
                    else:
                        logging.warning(
                            f"Score für Item {item['ItemOID']} konnte nicht berechnet werden"
                        )

        # Aktualisierte Daten speichern
        with open(json_file_path, "w", encoding="utf-8") as f:
            json.dump(test_cases, f, indent=2, ensure_ascii=False)

        # Auch die HTML-Datei aktualisieren
        from metadata_processing.html_utils import save_test_cases_to_html

        html_file_path = os.path.join(user_folder, "test_cases.html")
        save_test_cases_to_html("test_cases.html", test_cases, user_folder)

        return jsonify({"status": "success", "message": "Answer successfully updated"})

    except Exception as e:
        logging.error(f"Error when updating the answer: {e}", exc_info=True)
        return jsonify({"status": "error", "message": f"Server error: {str(e)}"}), 500


@main.route("/download_file", methods=["POST"])
def download_file():
    try:
        file_type = request.form["file_type"]
        option_type = request.form["option_type"]
        project_id = request.form.get("project_id")  # Optional project_id parameter

        if project_id:
            # Handle project-specific downloads
            current_user = get_current_user()
            if not current_user:
                flash("User not authenticated", "error")
                return redirect(url_for("main.index"))

            # Verify project belongs to user
            projects = db_manager.get_user_projects(current_user["id"])
            project = next((p for p in projects if str(p["id"]) == project_id), None)
            if not project:
                flash("Project not found", "error")
                return redirect(url_for("main.index"))

            # Get project data
            project_data = db_manager.get_project_data(int(project_id))
            ODMFileName = project["odm_filename"] or "project"

            # Create temporary files for download
            import tempfile

            with tempfile.TemporaryDirectory() as temp_dir:
                # Create files from project data
                if option_type == "onlyMetadata":
                    metadata_html = project_data.get("metadata_html", "")
                    file_path = os.path.join(temp_dir, f"{ODMFileName}_metadata.html")
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(metadata_html)

                elif option_type == "MataData&TestCases":
                    # Combine metadata and test cases (prefer recalculated if available)
                    metadata_html = project_data.get("metadata_html", "")
                    test_cases_html = project_data.get(
                        "recalculated_test_cases_html"
                    ) or project_data.get("test_cases_html", "")
                    combined_content = metadata_html + test_cases_html

                    file_path = os.path.join(temp_dir, f"{ODMFileName}.html")
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(combined_content)

                elif option_type in ["newDefinition&TestCases", "All above"]:
                    # Create combined HTML with definitions and test cases (prefer recalculated if available)
                    metadata_html = project_data.get("metadata_html", "")
                    test_cases_html = project_data.get(
                        "recalculated_test_cases_html"
                    ) or project_data.get("test_cases_html", "")
                    method_defs_html = project_data.get("table_method_defs_html", "")
                    condition_defs_html = project_data.get(
                        "table_condition_defs_html", ""
                    )

                    combined_content = metadata_html
                    if method_defs_html:
                        combined_content += (
                            f"<h2>Method Definitions</h2>{method_defs_html}"
                        )
                    if condition_defs_html:
                        combined_content += (
                            f"<h2>Condition Definitions</h2>{condition_defs_html}"
                        )
                    combined_content += test_cases_html

                    file_path = os.path.join(temp_dir, f"{ODMFileName}_complete.html")
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(combined_content)

                # Convert to requested format
                if file_type == "html":
                    return send_file(
                        file_path,
                        as_attachment=True,
                        download_name=f"{ODMFileName}_{option_type}.html",
                    )
                elif file_type == "pdf":
                    # Convert HTML to PDF
                    pdf_path = os.path.join(
                        temp_dir, f"{ODMFileName}_{option_type}.pdf"
                    )
                    save_to_pdf(file_path, pdf_path)
                    return send_file(
                        pdf_path,
                        as_attachment=True,
                        download_name=f"{ODMFileName}_{option_type}.pdf",
                    )
                elif file_type == "word":
                    # Convert HTML to Word
                    word_path = os.path.join(
                        temp_dir, f"{ODMFileName}_{option_type}.docx"
                    )
                    save_to_word(file_path, word_path)
                    return send_file(
                        word_path,
                        as_attachment=True,
                        download_name=f"{ODMFileName}_{option_type}.docx",
                    )

        else:
            # Original logic for guest users
            ODMFileName = SessionManager.get_session_data("ODMFileName")
            svg_path = SessionManager.get_session_data("svg_path")

            if not ODMFileName:
                flash("No ODM file processed for this session", "error")
                return redirect(url_for("main.index"))

            # Use the correct guest folder from SessionManager
            user_folder = SessionManager.get_session_data("user_folder")
            log_folder = SessionManager.get_session_data("log_folder")
            allure_results_folder = SessionManager.get_session_data(
                "allure_results_folder"
            )
            new_methods_conditions_folder = SessionManager.get_session_data(
                "new_methods_conditions_folder"
            )

            if not user_folder:
                flash("No user session found", "error")
                return redirect(url_for("main.index"))

            file_base_path = os.path.join(user_folder, ODMFileName)
            log_path = os.path.join(log_folder, "log_file.log") if log_folder else None

            handler = create_dynamic_handler(
                file_type, option_type, user_folder, ODMFileName, log_path, svg_path
            )

            if handler:
                return handler()
            flash("Invalid file type or option type selected", "error")
            return redirect(url_for("main.index"))

    except Exception as e:
        flash(str(e), "error")
        return redirect(url_for("main.index"))


@main.route("/run_selenium_tests", methods=["POST"])
def run_selenium_tests_route():
    try:
        current_user = get_current_user()
        is_authenticated = current_user is not None

        # Check for project_id parameter
        project_id = request.form.get("project_id") or SessionManager.get_session_data(
            "current_project_id"
        )

        if is_authenticated and project_id:
            # Set up folder paths using unified function
            setup_folder_paths_for_session(current_user, project_id, UPLOAD_FOLDER)
        else:
            # For guest users, ensure folder paths are set
            if not SessionManager.get_session_data("user_folder"):
                setup_folder_paths_for_session(None, None, UPLOAD_FOLDER)

        # Get folder paths from session
        user_folder = SessionManager.get_session_data("user_folder")
        log_folder = SessionManager.get_session_data("log_folder")
        allure_results_folder = SessionManager.get_session_data("allure_results_folder")

        if not user_folder or not log_folder or not allure_results_folder:
            return jsonify(
                {"error": "Session data not found. Please upload an ODM file first."}
            ), 400

        # Get user_id from session or use session_id for guest users
        user_id = (
            current_user["id"]
            if current_user
            else SessionManager.get_session_data("session_id", "guest")
        )

        delete_all_files_in_folder(allure_results_folder)

        delete_all_files_in_folder(allure_results_folder)

        # Hole die ausgewählte Sprache aus der Session
        selected_language = SessionManager.get_session_data("selected_language", "de")

        project_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "..")
        )

        # Get user_id from session or use session_id for guest users
        current_user = get_current_user()
        user_id = (
            current_user["id"]
            if current_user
            else SessionManager.get_session_data("session_id", "guest")
        )

        # Run task asynchronously mit Sprache
        task = run_selenium_tests.apply_async(
            args=[
                project_dir,
                user_id,
                user_folder,
                log_folder,
                allure_results_folder,
                selected_language,
            ]
        )

        # Hole die ausgewählte Sprache aus der Session
        selected_language = SessionManager.get_session_data("selected_language", "de")

        project_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "..")
        )

        # Run task asynchronously mit Sprache
        task = run_selenium_tests.apply_async(
            args=[
                project_dir,
                user_id,
                user_folder,
                log_folder,
                allure_results_folder,
                selected_language,
            ]
        )

        logging.info(
            f"✅ Celery task started with Task ID: {task.id} and language: {selected_language}"
        )

        return jsonify(
            {"status": "Testing started", "task_id": task.id}
        )  # Return Celery Task ID

    except Exception as e:
        logging.error(f"❌ Error in /run_selenium_tests: {str(e)}")
        return jsonify({"error": str(e)}), 500


@main.route("/test_status/<task_id>")
def test_status(task_id):
    # logging.info(f"Received request to check status for task ID: {task_id}")

    task = AsyncResult(task_id, app=celery)
    # logging.info(f"Task state for {task_id}: {task.state}")

    if task.state == "SUCCESS":
        logging.info(
            f"Task {task_id} completed successfully with result: {task.result}"
        )
        return jsonify({"status": "completed"})

    elif task.state == "FAILURE":
        logging.error(f"Task {task_id} failed with error: {task.result}")
        return jsonify({"status": "failed"})
    else:
        return jsonify({"status": "pending", "state": task.state}), 200


@main.route("/run_allure_server", methods=["POST"])
def run_allure_server():
    try:
        current_user = get_current_user()
        is_authenticated = current_user is not None

        # Check for project_id parameter
        project_id = request.form.get("project_id") or SessionManager.get_session_data(
            "current_project_id"
        )

        if is_authenticated and project_id:
            # Set up folder paths using unified function
            setup_folder_paths_for_session(current_user, project_id, UPLOAD_FOLDER)
        else:
            # For guest users, ensure folder paths are set
            if not SessionManager.get_session_data("user_folder"):
                setup_folder_paths_for_session(None, None, UPLOAD_FOLDER)

        # Get folder paths from session
        user_folder = SessionManager.get_session_data("user_folder")
        allure_results_folder = SessionManager.get_session_data("allure_results_folder")

        if not user_folder or not allure_results_folder:
            return jsonify(
                {"error": "Session data not found. Please upload an ODM file first."}
            ), 400

        # 🔹 Prepare folder
        ODMFileName = SessionManager.get_session_data("ODMFileName")
        allure_report_folder = os.path.join(user_folder, "allure-report")

        # 🔹 Delete old report (optional)
        if os.path.exists(allure_report_folder):
            shutil.rmtree(allure_report_folder)

        # 🔹 Generate new Allure report
        command = [
            "allure",
            "generate",
            allure_results_folder,
            "-o",
            allure_report_folder,
            "--name",
            ODMFileName,
        ]
        shell_mode = sys.platform == "win32"
        process = subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=shell_mode,
            start_new_session=True,
        )

        # 🔹 Check if report exists
        while process.poll() is None:
            time.sleep(2)  # Check every 2 seconds

        base_url = request.url_root.rstrip("/")
        script_root = request.script_root.rstrip("/")
        relative_url = url_for(
            "main.serve_allure_report", filename="index.html", _external=False
        )

        allure_url = f"{base_url}{script_root}{relative_url}"

        logging.info(
            f"Base URL: {base_url}, Script Root: {script_root}, Relative URL: {relative_url}, Allure URL: {allure_url}"
        )
        return jsonify({"message": "Allure Report Generated", "url": allure_url})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@main.route("/test_results/<path:filename>")
def serve_allure_report(filename):
    """Serves generated Allure reports via Flask."""
    current_user = get_current_user()
    is_authenticated = current_user is not None

    # Check for project_id parameter
    project_id = request.args.get("project_id") or SessionManager.get_session_data(
        "current_project_id"
    )

    if is_authenticated and project_id:
        # Set up folder paths using unified function
        setup_folder_paths_for_session(current_user, project_id, UPLOAD_FOLDER)
    else:
        # For guest users, ensure folder paths are set
        if not SessionManager.get_session_data("user_folder"):
            setup_folder_paths_for_session(None, None, UPLOAD_FOLDER)

    # Get user folder from session
    user_folder = SessionManager.get_session_data("user_folder")

    if not user_folder:
        return jsonify({"error": "Session data not found"}), 404

    allure_report_folder = os.path.join(user_folder, "allure-report")

    if not os.path.exists(allure_report_folder):
        return jsonify({"error": "Allure report has not been generated yet"}), 404

    return send_from_directory(allure_report_folder, filename)


@main.route("/get_logs", methods=["GET"])
def get_logs():
    try:
        log_folder = SessionManager.get_session_data("log_folder")

        if not log_folder:
            return jsonify(error="Log folder not set for this session"), 400

        log_path = os.path.join(log_folder, "log_file.log")

        if os.path.exists(log_path):
            with open(log_path, "r", encoding="utf-8") as file:
                lines = file.readlines()

            # Convert log content to HTML with red errors
            formatted_log = "<pre>"
            for line in lines:
                safe_line = line.replace("\n", "<br>")  # Ensure proper new lines
                if "ERROR" in line or "Error" in line:
                    formatted_log += f'<span style="color: red; font-weight: bold;">{safe_line}</span>'
                else:
                    formatted_log += safe_line
            formatted_log += "</pre>"

            return jsonify(log_content=formatted_log), 200

        else:
            return jsonify(error="Log file not found"), 404

    except Exception as e:
        return jsonify(error=f"An unexpected error occurred: {str(e)}"), 500


@main.route("/recalculate_test_cases", methods=["POST"])
def recalculate_test_cases():
    try:
        current_user = get_current_user()
        is_authenticated = current_user is not None

        # Check for project_id parameter
        project_id = request.args.get("project_id")

        # If authenticated user with project_id, verify project belongs to user
        if is_authenticated and project_id:
            projects = db_manager.get_user_projects(current_user["id"])
            project = next(
                (p for p in projects if str(p["id"]) == str(project_id)), None
            )
            if not project:
                return jsonify({"error": "Project not found"}), 404

        user_folder = SessionManager.get_session_data("user_folder")
        new_methods_conditions_folder = SessionManager.get_session_data(
            "new_methods_conditions_folder"
        )
        log_folder = SessionManager.get_session_data("log_folder")

        # Check if session data is available (user might not have uploaded a file yet)
        if not user_folder or not log_folder:
            return jsonify(
                {
                    "status": "error",
                    "message": "No data available. Please upload an ODM file first.",
                }
            ), 400

        initialize_logging(log_folder)

        # JSON-Dateien für Methods und Conditions lesen
        with open(
            os.path.join(new_methods_conditions_folder, "method_table.json"),
            "r",
            encoding="utf-8",
        ) as file:
            NewMethodTable = json.load(file)

        with open(
            os.path.join(new_methods_conditions_folder, "condition_table.json"),
            "r",
            encoding="utf-8",
        ) as file:
            NewConditionTable = json.load(file)

        # Die vorhandenen Testfälle lesen
        json_test_cases_path = os.path.join(user_folder, "test_cases.json")
        if not os.path.exists(json_test_cases_path):
            return jsonify({"status": "error", "message": "No test cases found"}), 404

        with open(json_test_cases_path, "r", encoding="utf-8") as file:
            test_cases = json.load(file)

        if not all([NewMethodTable, NewConditionTable, test_cases, user_folder]):
            return jsonify({"status": "error", "message": "Missing data"}), 400

        # NEU: Verwende die korrigierte recalculate_test_cases_logic Funktion
        from metadata_processing.recalculate_testcases_logic import (
            recalculate_test_cases_logic,
        )

        # KORRIGIERT: Lade item_defs aus der korrekten Datei
        item_defs_path = os.path.join(user_folder, "item_defs.json")
        if not os.path.exists(item_defs_path):
            return jsonify(
                {"status": "error", "message": "Item definitions not found"}
            ), 404

        with open(item_defs_path, "r", encoding="utf-8") as file:
            item_defs = json.load(file)

        logging.info(f"Loaded {len(item_defs)} item definitions")

        # Rufe die korrigierte Funktion auf
        recalculated_test_cases = recalculate_test_cases_logic(
            NewMethodTable, NewConditionTable, item_defs, user_folder
        )

        if not recalculated_test_cases:
            return jsonify(
                {"status": "error", "message": "No test cases were recalculated"}
            ), 500

        # Konvertiere zurück zum erwarteten Format für das Frontend
        formatted_test_cases = []
        for i, test_case in enumerate(recalculated_test_cases):
            formatted_test_case = {"test_case_id": i + 1, "items": test_case}
            formatted_test_cases.append(formatted_test_case)

        # Speichere HTML und JSON Versionen
        from metadata_processing.html_utils import save_test_cases_to_html

        save_test_cases_to_html(
            "new_test_cases.html", recalculated_test_cases, user_folder
        )

        # Speichere auch JSON für Debugging
        recalculated_json_path = os.path.join(
            user_folder, "recalculated_test_cases.json"
        )
        with open(recalculated_json_path, "w", encoding="utf-8") as f:
            json.dump(formatted_test_cases, f, indent=2, ensure_ascii=False)

        # If authenticated user with project_id, save HTML content to database
        if is_authenticated and project_id:
            try:
                # Read the HTML content
                html_file_path = os.path.join(user_folder, "new_test_cases.html")
                with open(html_file_path, "r", encoding="utf-8") as f:
                    recalculated_html_content = f.read()

                # Get metadata HTML to create combined HTML
                project_data = db_manager.get_project_data(int(project_id))
                metadata_html = project_data.get("metadata_html", "")
                combined_html = metadata_html + recalculated_html_content

                db_manager.save_project_data(
                    int(project_id),
                    "recalculated_test_cases_json",
                    formatted_test_cases,
                )
                db_manager.save_project_data(
                    int(project_id),
                    "recalculated_test_cases_html",
                    recalculated_html_content,
                )
                db_manager.save_project_data(
                    int(project_id), "combined_recalculated_html", combined_html
                )
                logging.info(
                    f"Saved recalculated test cases and combined HTML to project {project_id}"
                )
            except Exception as e:
                logging.warning(
                    f"Could not save recalculated test cases to project database: {e}"
                )

        logging.info(
            f"Successfully recalculated {len(formatted_test_cases)} test cases"
        )

        return jsonify(
            {
                "status": "success",
                "message": "Test cases successfully recalculated",
                "recalculated_test_cases": formatted_test_cases,
            }
        ), 200

    except Exception as e:
        logging.error(f"Error when recalculating the test cases: {e}", exc_info=True)
        return jsonify({"status": "error", "message": str(e)}), 500


@main.route("/get_svg", methods=["GET"])
def get_svg():
    """Returns an existing SVG file for a specific project or current session."""
    try:
        current_user = get_current_user()
        is_authenticated = current_user is not None

        project_id = request.args.get("project_id")

        # If authenticated user with project_id, try to get SVG from project database
        if is_authenticated and project_id:
            # Verify project belongs to user
            projects = db_manager.get_user_projects(current_user["id"])
            project = next(
                (p for p in projects if str(p["id"]) == str(project_id)), None
            )

            if project:
                # Try to get SVG data from project database
                svg_data = db_manager.get_project_data(int(project_id), "svg_content")
                if svg_data:
                    # Return SVG data from database
                    return Response(svg_data, mimetype="image/svg+xml")

                # If no SVG in database, try to get from session and save it to project
                svg_path = SessionManager.get_session_data("svg_path")
                if svg_path and os.path.exists(svg_path):
                    try:
                        with open(svg_path, "r", encoding="utf-8") as f:
                            svg_content = f.read()
                            db_manager.save_project_data(
                                int(project_id), "svg_content", svg_content, "text"
                            )
                        return send_file(svg_path, mimetype="image/svg+xml")
                    except Exception as e:
                        logging.warning(f"Could not save SVG to project database: {e}")

        # Fall back to session-based approach (works for both guest and authenticated users)
        ODMFileName = SessionManager.get_session_data("ODMFileName")
        svg_path = SessionManager.get_session_data("svg_path")

        if not svg_path:
            return jsonify({"error": "No ODM diagram available"}), 404

        if not os.path.exists(svg_path):
            return jsonify({"error": "SVG file not found"}), 404

        return send_file(svg_path, mimetype="image/svg+xml")

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@main.route("/download_svg", methods=["GET"])
def download_svg():
    """Delivers the SVG file as download."""
    try:
        project_id = request.args.get("project_id")

        if project_id:
            # Handle project-specific SVG downloads
            current_user = get_current_user()
            if not current_user:
                return jsonify({"error": "User not authenticated"}), 401

            # Verify project belongs to user
            projects = db_manager.get_user_projects(current_user["id"])
            project = next((p for p in projects if str(p["id"]) == project_id), None)
            if not project:
                return jsonify({"error": "Project not found"}), 404

            # Try to get SVG data from database
            svg_data = db_manager.get_project_data(int(project_id), "svg_content")
            if svg_data:
                # Create a temporary file for download
                import tempfile
                import os

                with tempfile.NamedTemporaryFile(
                    mode="w", suffix=".svg", delete=False
                ) as temp_file:
                    temp_file.write(svg_data)
                    temp_file_path = temp_file.name

                # Send the file
                response = send_file(
                    temp_file_path,
                    mimetype="image/svg+xml",
                    as_attachment=True,
                    download_name=f"{project['odm_filename'] or 'project'}.svg",
                )

                # Clean up temp file after sending
                import atexit

                atexit.register(
                    lambda: os.unlink(temp_file_path)
                    if os.path.exists(temp_file_path)
                    else None
                )

                return response
            else:
                return jsonify({"error": "SVG data not found for project"}), 404

        else:
            # Original logic for guest users
            ODMFileName = SessionManager.get_session_data("ODMFileName")
            svg_path = SessionManager.get_session_data("svg_path")

            if not ODMFileName or not svg_path:
                return jsonify({"error": "No ODM diagram available"}), 404

            if not os.path.exists(svg_path):
                return jsonify({"error": "SVG file not found"}), 404

            # Verwendung von download_name statt attachment_filename (für neuere Flask-Versionen)
            return send_file(
                svg_path,
                mimetype="image/svg+xml",
                as_attachment=True,
                download_name=f"{ODMFileName}.svg",
            )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


def strip_namespace(tag):
    """Removes the namespace from a tag, if present."""
    if "}" in tag:
        return tag.split("}", 1)[1]
    else:
        return tag


def analyze_odm(xml_content):
    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as e:
        raise ValueError("Invalid XML content") from e

    # Überprüfe, ob das Root-Element 'ODM' (ohne Namensraum) heißt
    if strip_namespace(root.tag) == "ODM":
        odm_elem = root
    else:
        # Suche nach einem Element, dessen lokaler Name 'ODM' ist
        odm_elem = None
        for elem in root.iter():
            if strip_namespace(elem.tag) == "ODM":
                odm_elem = elem
                break

    if odm_elem is None:
        raise ValueError("Invalid ODM XML file. The ODM element was not found.")

    odm_info = {
        "fileOID": odm_elem.attrib.get("FileOID", ""),
        "description": odm_elem.attrib.get("Description", ""),
        "creationDateTime": odm_elem.attrib.get("CreationDateTime", ""),
        "odmVersion": odm_elem.attrib.get("ODMVersion", ""),
    }

    # Suche nach Study-Elementen (unter Berücksichtigung des Namensraums)
    study_elem = None
    for elem in odm_elem.iter():
        if strip_namespace(elem.tag) == "Study":
            study_elem = elem
            break

    if study_elem is not None:
        global_vars = None
        for elem in study_elem.iter():
            if strip_namespace(elem.tag) == "GlobalVariables":
                global_vars = elem
                break
        if global_vars is not None:

            def get_element_text(parent, tag):
                for child in parent:
                    if strip_namespace(child.tag) == tag:
                        return child.text.strip() if child.text else ""
                return ""

            odm_info["studyName"] = get_element_text(global_vars, "StudyName")
            odm_info["protocolName"] = get_element_text(global_vars, "ProtocolName")
        else:
            odm_info["studyName"] = ""
            odm_info["protocolName"] = ""
    else:
        odm_info["studyName"] = ""
        odm_info["protocolName"] = ""

    # Suche nach MetaDataVersion-Element
    meta_data_version = None
    for elem in odm_elem.iter():
        if strip_namespace(elem.tag) == "MetaDataVersion":
            meta_data_version = elem
            break
    odm_info["metaDataVersionOID"] = (
        meta_data_version.attrib.get("OID", "") if meta_data_version is not None else ""
    )

    # Statistiken zählen
    stats = {
        "forms": sum(
            1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == "FormDef"
        ),
        "itemGroups": sum(
            1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == "ItemGroupDef"
        ),
        "items": sum(
            1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == "ItemDef"
        ),
        "codeLists": sum(
            1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == "CodeList"
        ),
        "codeListItems": sum(
            1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == "CodeListItem"
        ),
        "conditions": sum(
            1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == "ConditionDef"
        ),
        "methods": sum(
            1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == "MethodDef"
        ),
    }

    # Sprachen extrahieren
    languages = []
    for elem in odm_elem.iter():
        if strip_namespace(elem.tag) == "TranslatedText":
            # Das xml:lang-Attribut hat den Namensraum 'http://www.w3.org/XML/1998/namespace'
            lang = elem.attrib.get("{http://www.w3.org/XML/1998/namespace}lang")
            if lang:
                languages.append(lang)

    # Einzigartige Sprachen als sortierte Liste
    unique_languages = sorted(list(set(languages)))
    stats["languages"] = len(unique_languages)
    stats["available_languages"] = unique_languages

    return odm_info, stats


@main.route("/generate_test_cases", methods=["POST"])
def generate_test_cases_route():
    try:
        current_user = get_current_user()
        is_authenticated = current_user is not None

        data = request.get_json()
        num_test_cases = int(data.get("num_test_cases", 1))
        use_ai = data.get("use_ai", True)
        project_id = data.get("project_id")

        # If authenticated user with project_id, verify it belongs to user
        if is_authenticated and project_id:
            projects = db_manager.get_user_projects(current_user["id"])
            project = next(
                (p for p in projects if str(p["id"]) == str(project_id)), None
            )
            if not project:
                return jsonify({"error": "Project not found"}), 404
        elif not is_authenticated and project_id:
            return jsonify(
                {"error": "Guest users cannot use project-specific features"}
            ), 400
        # For guest users without project_id, continue with session-based approach

        # Pfad zum Benutzerordner
        user_folder = SessionManager.get_session_data("user_folder")
        project_folder = SessionManager.get_session_data("project_folder")
        if not user_folder:
            return jsonify(
                {
                    "status": "error",
                    "message": "No user session found. Please upload an ODM file first.",
                }
            )

        """
        # Überprüfen, ob die erforderlichen Daten in der Session vorhanden sind
        if not all(key in session for key in ['item_defs', 'code_lists', 'method_defs', 'condition_defs']):
            return jsonify({
                'status': 'error',
                'message': 'Please upload an ODM file first.'
            })
        
        # Daten aus der Session abrufen
        item_defs = SessionManager.get_session_data('item_defs')
        code_lists = SessionManager.get_session_data('code_lists')
        method_defs = SessionManager.get_session_data('method_defs')
        condition_defs = SessionManager.get_session_data('condition_defs')
        """

        # Laden aus Dateien im user_folder
        def load_json(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)

        item_defs = load_json(os.path.join(user_folder, "item_defs.json"))
        code_lists_list = load_json(os.path.join(user_folder, "code_lists.json"))
        method_defs = load_json(os.path.join(user_folder, "method_defs.json"))
        condition_defs = load_json(os.path.join(user_folder, "condition_defs.json"))

        # Convert code_lists from list to dictionary with OID as key
        code_lists = (
            {cl.get("OID"): cl for cl in code_lists_list}
            if isinstance(code_lists_list, list)
            else code_lists_list
        )
        logging.info(f"Converted code_lists: {len(code_lists)} items")

        # Testfälle generieren (mit AI-Option)
        result = generate_test_cases(
            item_defs,
            code_lists,
            method_defs,
            condition_defs,
            user_folder,
            num_test_cases,
            use_ai,
        )

        # Debug: Log what the function returned
        logging.info(
            f"generate_test_cases returned: type={type(result)}, result={result}"
        )

        # Extract generation method from result
        generation_method = (
            result.get("generation_method", "rule-based")
            if isinstance(result, dict)
            else "rule-based"
        )

        # Handle the result properly - the function returns a dict with paths
        if isinstance(result, dict) and "json_path" in result:
            # The function returned paths, use the actual JSON path
            json_test_cases_path = result["json_path"]
            logging.info(f"Using JSON path from result: {json_test_cases_path}")
        else:
            # Fallback to default path
            json_test_cases_path = os.path.join(
                project_folder or user_folder, "test_cases.json"
            )

        # Debug: List all files in user_folder
        if os.path.exists(user_folder):
            files_in_folder = os.listdir(user_folder)
            logging.info(
                f"Files in user_folder after test generation: {files_in_folder}"
            )

        # Check if the JSON file exists
        if not os.path.exists(json_test_cases_path):
            logging.warning(f"Test case JSON file not found: {json_test_cases_path}")
            logging.warning(f"Expected path: {json_test_cases_path}")

            # Try to find test_cases.json anywhere in the user folder
            for root, dirs, files in os.walk(user_folder):
                for file in files:
                    if "test_cases" in file.lower():
                        found_path = os.path.join(root, file)
                        logging.info(f"Found test case file at: {found_path}")

            return jsonify(
                {
                    "status": "error",
                    "message": f"Test cases were generated, but the JSON file could not be found: {json_test_cases_path}",
                }
            )

        # JSON-Datei lesen
        with open(json_test_cases_path, "r", encoding="utf-8") as f:
            test_cases_data = json.load(f)

        # HTML-Datei generieren
        from metadata_processing.html_utils import save_test_cases_to_html

        html_file_path = os.path.join(project_folder or user_folder, "test_cases.html")
        save_test_cases_to_html(
            "test_cases.html", test_cases_data, project_folder or user_folder
        )

        # Pfade in SessionManager aktualisieren
        SessionManager.set_session_data("testcases_path", json_test_cases_path)
        SessionManager.set_session_data("testcases_html_path", html_file_path)

        # Save test cases to project database (only for authenticated users with projects)
        if is_authenticated and project_id:
            try:
                # Read the HTML content
                with open(html_file_path, "r", encoding="utf-8") as f:
                    test_cases_html_content = f.read()

                # Get metadata HTML to create combined HTML
                project_data = db_manager.get_project_data(int(project_id))
                metadata_html = project_data.get("metadata_html", "")
                combined_html = metadata_html + test_cases_html_content

                db_manager.save_project_data(
                    int(project_id), "test_cases_json", test_cases_data
                )
                db_manager.save_project_data(
                    int(project_id), "test_cases_html", test_cases_html_content
                )
                db_manager.save_project_data(
                    int(project_id), "combined_html", combined_html
                )
                logging.info(
                    f"Saved test cases and combined HTML to project {project_id}"
                )
            except Exception as e:
                logging.warning(f"Could not save test cases to project database: {e}")

        success_message = f"{num_test_cases} Test cases were successfully generated."
        if use_ai:
            success_message += " (AI-generated data used)"
        else:
            success_message += " (Random data used)"

        return jsonify(
            {
                "status": "success",
                "message": success_message,
                "testCases_data": test_cases_data,
                "generation_method": generation_method,
            }
        )
    except Exception as e:
        logging.error(f"Error when generating the test cases: {e}", exc_info=True)
        return jsonify(
            {
                "status": "error",
                "message": f"Error when generating the test cases: {str(e)}",
            }
        )


def debug_condition(condition_def, items):
    """Debug function to understand how a condition is evaluated."""
    try:
        from metadata_processing.expression_utils import calculate_method_value

        # Original calculation
        result = calculate_method_value(condition_def, items)

        # Debug outputs
        logging.info(f"Debug condition: {condition_def.get('OID')}")
        logging.info(f"FormalExpression: {condition_def.get('FormalExpression')}")
        logging.info(
            f"Items for calculation: {[(i.get('ItemOID'), i.get('CodedValue')) for i in items]}"
        )
        logging.info(f"Result: {result}")
        logging.info(
            f"Condition fulfilled? {not result if result is not None else 'Not calculable'}"
        )

        return result
    except Exception as e:
        logging.error(f"Error when debugging the condition: {e}")
        return None


@main.route("/debug_conditions/<test_case_id>", methods=["GET"])
def debug_conditions_route(test_case_id):
    """Endpoint for debugging the conditions of a specific test case."""
    try:
        user_folder = SessionManager.get_session_data("user_folder")
        if not user_folder:
            return jsonify({"error": "No user session found"}), 400

        json_file_path = os.path.join(user_folder, "test_cases.json")
        if not os.path.exists(json_file_path):
            return jsonify({"error": "Test case file not found"}), 404

        # Read JSON file
        with open(json_file_path, "r", encoding="utf-8") as f:
            test_cases = json.load(f)

        # Find test case
        test_case = next(
            (tc for tc in test_cases if str(tc.get("test_case_id")) == test_case_id),
            None,
        )
        if not test_case:
            return jsonify(
                {"error": f"Test case with ID {test_case_id} not found"}
            ), 404

        # Bedingungen und Methoden abrufen
        # condition_defs = session.get('condition_defs', [])
        # method_defs = session.get('method_defs', [])

        # Bevorzugt die Roh-Definitionen
        method_defs_path = os.path.join(user_folder, "method_defs.json")
        condition_defs_path = os.path.join(user_folder, "condition_defs.json")

        if os.path.exists(method_defs_path):
            with open(method_defs_path, "r", encoding="utf-8") as f:
                method_defs = json.load(f)
        else:
            method_defs = []

        if os.path.exists(condition_defs_path):
            with open(condition_defs_path, "r", encoding="utf-8") as f:
                condition_defs = json.load(f)
        else:
            condition_defs = []

        # Alle Items mit Bedingungen herausfiltern
        items_with_conditions = [
            item for item in test_case["items"] if item.get("ConditionOID") != "-"
        ]

        # Debug-Ausgaben für jede Bedingung
        debug_results = []
        for item in items_with_conditions:
            condition_oid = item.get("ConditionOID", "-")
            if " Condition " in condition_oid:
                pure_condition_oid = condition_oid.split(" Condition ")[0]
                condition_def = next(
                    (c for c in condition_defs if c.get("OID") == pure_condition_oid),
                    None,
                )

                if condition_def:
                    # Debug-Ausgabe für diese Bedingung
                    result = debug_condition(condition_def, test_case["items"])
                    debug_results.append(
                        {
                            "item_oid": item.get("ItemOID"),
                            "condition_oid": pure_condition_oid,
                            "result": result,
                            "condition_met": not result if result is not None else None,
                        }
                    )

        return jsonify({"test_case_id": test_case_id, "debug_results": debug_results})

    except Exception as e:
        logging.error(f"Error when debugging the conditions: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@main.route("/terminate_and_cleanup", methods=["POST"])
def terminate_and_cleanup():
    """Terminates the application and deletes user data."""
    try:
        # Benutzerordner aus der Session holen
        user_folder = SessionManager.get_session_data("user_folder")

        if not user_folder:
            return jsonify({"status": "error", "message": "No user session found"}), 400

        # Überprüfen, ob der Ordner existiert und innerhalb des UPLOAD_FOLDER liegt
        if not os.path.exists(user_folder) or not os.path.isdir(user_folder):
            return jsonify({"status": "error", "message": "User folder not found"}), 404

        # Sicherstellen, dass der Pfad wirklich innerhalb des UPLOAD_FOLDER liegt
        upload_folder = os.path.abspath(UPLOAD_FOLDER)
        user_folder_abs = os.path.abspath(user_folder)

        if not user_folder_abs.startswith(upload_folder):
            return jsonify(
                {"status": "error", "message": "Security restriction: Access denied"}
            ), 403

        # Ordner löschen
        try:
            # Close all log handlers before deleting files
            for handler in logging.getLogger().handlers[:]:
                if isinstance(handler, logging.FileHandler):
                    # Check if the handler uses a file in the folder to be deleted
                    log_path = os.path.abspath(handler.baseFilename)
                    if log_path.startswith(user_folder_abs):
                        logging.info(f"Closing log handler for: {log_path}")
                        handler.close()
                        logging.getLogger().removeHandler(handler)

            # Ordner löschen
            shutil.rmtree(user_folder)
            logging.info(f"User folder deleted: {user_folder}")

            # Session-Daten löschen
            session.clear()

            # Give the user time for cleanup completion
            def exit_app_delayed():
                time.sleep(6)  # Delay for cleanup completion
                logging.info("End application with os._exit(0)...")
                os._exit(0)  # Hard termination of the application

            exit_thread = Thread(target=exit_app_delayed)
            exit_thread.daemon = True
            exit_thread.start()

            return jsonify(
                {
                    "status": "success",
                    "message": "Application will be terminated and data will be deleted",
                }
            )

        except Exception as e:
            logging.error(f"Error when deleting the folder: {e}", exc_info=True)
            return jsonify(
                {"status": "error", "message": f"Error when deleting: {str(e)}"}
            ), 500

    except Exception as e:
        logging.error(f"Error when terminating the application: {e}", exc_info=True)
        return jsonify({"status": "error", "message": f"Server error: {str(e)}"}), 500


@main.route("/get_metadata_definitions", methods=["GET"])
def get_metadata_definitions():
    definition_type = request.args.get("type", "")
    project_id = request.args.get("project_id")

    try:
        # Check if this is for a project
        if project_id:
            # Verify user is authenticated and owns the project
            current_user = get_current_user()
            if not current_user:
                return jsonify(
                    {"error": "User not authenticated", "definitions": []}
                ), 401

            # Verify project belongs to user
            projects = db_manager.get_user_projects(current_user["id"])
            project = next((p for p in projects if str(p["id"]) == project_id), None)
            if not project:
                return jsonify({"error": "Project not found", "definitions": []}), 404

            # Get data from database
            session_data = db_manager.get_project_session_data(int(project_id))
            if definition_type == "methods":
                definitions = session_data.get("method_defs")
            elif definition_type == "conditions":
                definitions = session_data.get("condition_defs")
            else:
                return jsonify(
                    {"error": "Invalid definition type", "definitions": []}
                ), 400

            if definitions is None:
                return jsonify(
                    {
                        "error": f"No {definition_type} data found for project",
                        "definitions": [],
                    }
                ), 404

            return jsonify({"definitions": definitions})

        else:
            # Original logic for guest users
            new_methods_conditions_folder = SessionManager.get_session_data(
                "new_methods_conditions_folder"
            )

            if not new_methods_conditions_folder or not os.path.exists(
                new_methods_conditions_folder
            ):
                return jsonify(
                    {"error": "Definitions directory does not exist", "definitions": []}
                ), 404

            file_path = ""
            if definition_type == "methods":
                file_path = os.path.join(
                    new_methods_conditions_folder, "method_table.json"
                )
            elif definition_type == "conditions":
                file_path = os.path.join(
                    new_methods_conditions_folder, "condition_table.json"
                )
            else:
                return jsonify(
                    {"error": "Invalid definition type", "definitions": []}
                ), 400

            if not os.path.exists(file_path):
                return jsonify(
                    {
                        "error": f"File {definition_type} does not exist",
                        "definitions": [],
                    }
                ), 404

            with open(file_path, "r") as file:
                definitions = json.load(file)

            return jsonify({"definitions": definitions})

    except Exception as e:
        logging.error(f"Error getting metadata definitions: {str(e)}")
        return jsonify({"error": str(e), "definitions": []}), 500


@main.route("/update_metadata_definition", methods=["POST"])
def update_metadata_definition():
    data = request.json
    definition_type = data.get("type", "")
    oid = data.get("oid", "")
    formal_expression = data.get("formalExpression", "")

    if not all([definition_type, oid, formal_expression]):
        return jsonify({"error": "Missing required fields", "success": False}), 400

    try:
        new_methods_conditions_folder = SessionManager.get_session_data(
            "new_methods_conditions_folder"
        )

        if not new_methods_conditions_folder or not os.path.exists(
            new_methods_conditions_folder
        ):
            return jsonify(
                {"error": "Definitions directory does not exist", "success": False}
            ), 404

        file_path = ""
        if definition_type == "methods":
            file_path = os.path.join(new_methods_conditions_folder, "method_table.json")
        elif definition_type == "conditions":
            file_path = os.path.join(
                new_methods_conditions_folder, "condition_table.json"
            )
        else:
            return jsonify({"error": "Invalid definition type", "success": False}), 400

        if not os.path.exists(file_path):
            return jsonify(
                {"error": f"File {definition_type} does not exist", "success": False}
            ), 404

        # Lese die aktuelle Datei
        with open(file_path, "r") as file:
            definitions = json.load(file)

        # Finde und aktualisiere den Eintrag
        updated = False
        for item in definitions:
            if item.get("OID") == oid:
                item["FormalExpression"] = formal_expression
                updated = True
                break

        if not updated:
            return jsonify(
                {"error": f"Item with OID {oid} not found", "success": False}
            ), 404

        # Schreibe die aktualisierten Daten zurück
        with open(file_path, "w") as file:
            json.dump(definitions, file, indent=2)

        return jsonify({"message": "Definition updated successfully", "success": True})

    except Exception as e:
        logging.error(f"Error updating metadata definition: {str(e)}")
        return jsonify({"error": str(e), "success": False}), 500


@main.route("/get_json_metadata", methods=["GET"])
def get_json_metadata():
    """Returns the JSON metadata for a specific project or current session."""
    try:
        current_user = get_current_user()
        is_authenticated = current_user is not None

        file_type = request.args.get("type")
        project_id = request.args.get("project_id")

        print(
            f"DEBUG: get_json_metadata called with file_type={file_type}, project_id={project_id}, is_authenticated={is_authenticated}"
        )

        if not file_type:
            return jsonify({"error": "File type required"}), 400

        # If authenticated user with project_id, try to get data from project database
        if is_authenticated and project_id:
            # Verify project belongs to user
            projects = db_manager.get_user_projects(current_user["id"])
            project = next(
                (p for p in projects if str(p["id"]) == str(project_id)), None
            )

            print(f"DEBUG: Authenticated user, project found: {project is not None}")

            if project:
                project_data = db_manager.get_project_data(int(project_id))
                print(f"DEBUG: Project data keys: {list(project_data.keys())}")
                print(
                    f"DEBUG: Checking for {file_type} in project_data: {file_type in project_data}"
                )

                # Check if the requested data is stored in project data
                if file_type in project_data:
                    print(f"DEBUG: Returning data from database for {file_type}")
                    return jsonify(project_data[file_type])

        # Fall back to file-based approach (works for both guest and authenticated users)
        user_folder = SessionManager.get_session_data("user_folder")
        print(f"DEBUG: user_folder from session: {user_folder}")

        if not user_folder:
            return jsonify({"error": "No user session found"}), 404

        # Bestimme den Dateipfad basierend auf dem file_type
        file_path = None
        if file_type == "metadata_complete":
            odm_file_name = SessionManager.get_session_data("ODMFileName")
            if odm_file_name:
                file_path = os.path.join(user_folder, f"{odm_file_name}_metadata.json")
        else:
            file_path = os.path.join(user_folder, f"{file_type}.json")

        print(f"DEBUG: Looking for file: {file_path}")
        print(
            f"DEBUG: File exists: {os.path.exists(file_path) if file_path else False}"
        )

        if not file_path or not os.path.exists(file_path):
            return jsonify({"error": f"JSON file not found: {file_type}"}), 404

        # Lese und sende die JSON-Datei
        with open(file_path, "r", encoding="utf-8") as file:
            json_data = json.load(file)

        return jsonify(json_data)

    except Exception as e:
        logging.error(f"Error when retrieving the JSON metadata: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@main.route("/download_json_metadata", methods=["GET"])
def download_json_metadata():
    """Provides a JSON file for download."""
    try:
        file_type = request.args.get("type")
        project_id = request.args.get("project_id")

        if project_id:
            # Handle project-specific downloads
            current_user = get_current_user()
            if not current_user:
                return jsonify({"error": "User not authenticated"}), 401

            # Verify project belongs to user
            projects = db_manager.get_user_projects(current_user["id"])
            project = next((p for p in projects if str(p["id"]) == project_id), None)
            if not project:
                return jsonify({"error": "Project not found"}), 404

            # Get data from database
            data_key = file_type  # Use file_type directly, not with _json suffix
            if file_type == "metadata_complete":
                # For complete metadata, we need to combine all metadata
                metadata_parts = {}
                json_file_types = [
                    "odm_info",
                    "study_events",
                    "forms",
                    "item_group_defs",
                    "item_defs",
                    "code_lists",
                    "condition_defs",
                    "method_defs",
                    "measurement_units",
                ]
                for part_type in json_file_types:
                    part_data = db_manager.get_project_data(
                        int(project_id),
                        part_type,  # Use part_type directly
                    )
                    if part_data:
                        metadata_parts[part_type] = part_data

                if not metadata_parts:
                    return jsonify({"error": "No metadata found for project"}), 404

                json_data = metadata_parts
                download_name = f"{project['odm_filename'] or 'project'}_metadata.json"
            else:
                json_data = db_manager.get_project_data(int(project_id), data_key)
                if json_data is None:
                    return jsonify(
                        {"error": f"No {file_type} data found for project"}
                    ), 404
                download_name = f"{file_type}.json"

            # Create a temporary file for download
            import tempfile
            import json as json_module

            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", delete=False
            ) as temp_file:
                json_module.dump(json_data, temp_file, indent=2)
                temp_file_path = temp_file.name

            # Send the file
            response = send_file(
                temp_file_path,
                mimetype="application/json",
                as_attachment=True,
                download_name=download_name,
            )

            # Clean up temp file after sending
            import atexit
            import os

            atexit.register(
                lambda: os.unlink(temp_file_path)
                if os.path.exists(temp_file_path)
                else None
            )

            return response

        else:
            # Original logic for guest users
            user_folder = SessionManager.get_session_data("user_folder")

            if not user_folder:
                return jsonify({"error": "No user session found"}), 404

            # Bestimme den Dateipfad basierend auf dem file_type
            file_path = None
            download_name = f"{file_type}.json"

            if file_type == "metadata_complete":
                odm_file_name = SessionManager.get_session_data("ODMFileName")
                if odm_file_name:
                    file_path = os.path.join(
                        user_folder, f"{odm_file_name}_metadata.json"
                    )
                    download_name = f"{odm_file_name}_metadata.json"
            else:
                file_path = os.path.join(user_folder, f"{file_type}.json")

            if not file_path or not os.path.exists(file_path):
                return jsonify({"error": f"JSON file not found: {file_type}"}), 404

            # Sende die Datei zum Download
            return send_file(
                file_path,
                mimetype="application/json",
                as_attachment=True,
                download_name=download_name,
            )

    except Exception as e:
        logging.error(f"Error when downloading the JSON metadata: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@main.route("/change_language", methods=["POST"])
def change_language():
    try:
        data = request.get_json()
        selected_language = data.get("language")

        if not selected_language:
            return jsonify({"status": "error", "message": "No language selected"}), 400

        # Sprache in Session speichern
        SessionManager.set_session_data("selected_language", selected_language)

        # ODM-Datei neu verarbeiten mit der neuen Sprache
        user_folder = SessionManager.get_session_data("user_folder")
        project_folder = SessionManager.get_session_data("project_folder")
        xml_path = os.path.join(
            project_folder or user_folder or "", "uploaded_ODM_file.xml"
        )

        if not os.path.exists(xml_path):
            return jsonify({"status": "error", "message": "ODM file not found"}), 404

        num_test_cases = 0  # Keine neuen Testfälle generieren

        # Metadaten mit neuer Sprache extrahieren
        log_folder = SessionManager.get_session_data("log_folder")
        initialize_logging(log_folder)
        (
            ODMFileName,
            table_item_defs,
            table_condition_defs,
            table_method_defs,
            item_defs,
            code_lists,
            method_defs,
            condition_defs,
            study_events,
            forms,
            item_group_defs,
            measurement_units,
            odm_info,
        ) = extract_metadata(
            xml_path,
            num_test_cases,
            project_folder or user_folder,
            selected_language,  # Die ausgewählte Sprache übergeben
        )

        # WICHTIG: SVG-Diagramm mit neuer Sprache neu generieren
        svg_path = os.path.join(project_folder or user_folder, ODMFileName)
        parse_metadata_er_diagram(xml_path, svg_path, selected_language)

        # SVG-Pfad in SessionManager aktualisieren
        SessionManager.set_session_data(
            "svg_path", os.path.join(user_folder, f"{ODMFileName}.svg")
        )

        # Speicherpfade aktualisieren
        MetaFilePath = os.path.join(user_folder, f"{ODMFileName}_metadata.html")
        new_methods_conditions_folder = SessionManager.get_session_data(
            "new_methods_conditions_folder"
        )
        method_defs_html_path = os.path.join(
            new_methods_conditions_folder, "table_method_defs.html"
        )
        condition_defs_html_path = os.path.join(
            new_methods_conditions_folder, "table_condition_defs.html"
        )
        item_defs_html_path = os.path.join(
            new_methods_conditions_folder, "table_item_defs.html"
        )

        # HTML-Inhalte lesen
        metadata_html = read_content_from_file(MetaFilePath)
        table_method_defs_html = read_content_from_file(method_defs_html_path)
        table_condition_defs_html = read_content_from_file(condition_defs_html_path)
        table_item_defs_html = read_content_from_file(item_defs_html_path)

        def load_json(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)

        # Aktualisiere auch die Items in der Session using SessionManager for large data
        # session['item_defs'] = item_defs
        # session['code_lists'] = code_lists
        # session['method_defs'] = method_defs
        SessionManager.set_session_data(
            "item_defs", load_json(os.path.join(user_folder, "item_defs.json"))
        )
        SessionManager.set_session_data(
            "code_lists", load_json(os.path.join(user_folder, "code_lists.json"))
        )
        SessionManager.set_session_data(
            "method_defs", load_json(os.path.join(user_folder, "method_defs.json"))
        )
        SessionManager.set_session_data("condition_defs", condition_defs)

        with open(
            os.path.join(user_folder, "item_defs.json"), "w", encoding="utf-8"
        ) as f:
            json.dump(item_defs, f, ensure_ascii=False, indent=2)
        with open(
            os.path.join(user_folder, "code_lists.json"), "w", encoding="utf-8"
        ) as f:
            json.dump(code_lists, f, ensure_ascii=False, indent=2)
        with open(
            os.path.join(user_folder, "method_defs.json"), "w", encoding="utf-8"
        ) as f:
            json.dump(method_defs, f, ensure_ascii=False, indent=2)
        with open(
            os.path.join(user_folder, "condition_defs.json"), "w", encoding="utf-8"
        ) as f:
            json.dump(condition_defs, f, ensure_ascii=False, indent=2)

        # Vorhandene Testfälle aktualisieren (wenn vorhanden)
        test_cases_data = None
        json_test_cases_path = os.path.join(user_folder, "test_cases.json")
        if os.path.exists(json_test_cases_path):
            # Vorhandene Testfälle laden
            with open(json_test_cases_path, "r", encoding="utf-8") as f:
                existing_test_cases = json.load(f)

            # Aktualisiere die Testfälle mit den neuen Sprachdaten
            updated_test_cases = update_test_cases_language(
                existing_test_cases, item_defs, code_lists
            )

            # Speichere aktualisierte Testfälle
            with open(json_test_cases_path, "w", encoding="utf-8") as f:
                json.dump(updated_test_cases, f, indent=2, ensure_ascii=False)

            # HTML-Datei aktualisieren
            from metadata_processing.html_utils import save_test_cases_to_html

            html_file_path = os.path.join(user_folder, "test_cases.html")
            save_test_cases_to_html("test_cases.html", updated_test_cases, user_folder)

            test_cases_data = updated_test_cases

        response_data = {
            "status": "success",
            "message": f"Language changed to {selected_language}",
            "metadata_html": metadata_html,
            "table_item_defs_html": table_item_defs_html,
            "table_method_defs_html": table_method_defs_html,
            "table_condition_defs_html": table_condition_defs_html,
        }

        if test_cases_data:
            response_data["testCases_data"] = test_cases_data

        return jsonify(response_data)

    except Exception as e:
        logging.error(f"Error when changing the language: {e}", exc_info=True)
        return jsonify({"status": "error", "message": str(e)}), 500


def update_test_cases_language(
    existing_test_cases, updated_item_defs, updated_code_lists
):
    """
    Updates test cases with new language data without changing the answers.
    """
    # Erstelle ein Dictionary mit ItemOID als Schlüssel für schnellen Zugriff
    item_defs_by_oid = {item_def.get("OID"): item_def for item_def in updated_item_defs}

    # Durchlaufe alle Testfälle
    for test_case in existing_test_cases:
        # Durchlaufe alle Items des Testfalls
        for item in test_case.get("items", []):
            item_oid = item.get("ItemOID")
            if item_oid in item_defs_by_oid:
                # Aktualisiere nur die Texte, nicht die Antworten
                item_def = item_defs_by_oid[item_oid]
                item["QuestionText"] = item_def.get("Question", "-")

                # Aktualisiere die verfügbaren Antworten für CodeList-Items
                if item.get("CodeList") is not None and "available_answers" in item:
                    code_list_items = updated_code_lists.get(item["CodeList"], {}).get(
                        "CodeListItems", []
                    )
                    # Behalte die ausgewählte Antwort bei
                    current_coded_value = item.get("CodedValue")

                    # Aktualisiere alle verfügbaren Antworten
                    updated_answers = []
                    for code_item in code_list_items:
                        coded_value = code_item.get("CodedValue", "-")
                        decode = code_item.get("Decode", "-")
                        selected = coded_value == current_coded_value
                        updated_answers.append(
                            {
                                "coded_value": coded_value,
                                "decode": decode,
                                "selected": selected,
                            }
                        )

                    item["available_answers"] = updated_answers

                    # Aktualisiere den Answers-Text bei ausgewählten Antworten
                    if current_coded_value:
                        for answer in updated_answers:
                            if answer.get("coded_value") == current_coded_value:
                                item["Answers-Text"] = answer.get("decode", "-")
                                break

    return existing_test_cases


@main.route("/debug_download", methods=["GET"])
def debug_download():
    """Debug route to check available files."""
    try:
        user_folder = SessionManager.get_session_data("user_folder")
        if not user_folder:
            return jsonify({"error": "No user session found"}), 404

        # Liste alle verfügbaren Dateien auf
        files = {}
        if os.path.exists(user_folder):
            for root, dirs, filenames in os.walk(user_folder):
                for filename in filenames:
                    filepath = os.path.join(root, filename)
                    relative_path = os.path.relpath(filepath, user_folder)
                    file_size = os.path.getsize(filepath)
                    files[relative_path] = {
                        "size": file_size,
                        "exists": True,
                        "path": filepath,
                    }

        return jsonify(
            {
                "user_folder": user_folder,
                "files": files,
                "odm_filename": SessionManager.get_session_data("ODMFileName"),
                "session_keys": list(session.keys()),
            }
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@main.route("/reset_session", methods=["POST"])
def reset_session():
    """Reset the session and clean up user data without terminating the app."""
    try:
        # Get user folder from session
        user_folder = SessionManager.get_session_data("user_folder")

        if user_folder and os.path.exists(user_folder):
            # Check if path is within UPLOAD_FOLDER
            upload_folder = os.path.abspath(UPLOAD_FOLDER)
            user_folder_abs = os.path.abspath(user_folder)

            if user_folder_abs.startswith(upload_folder):
                # Close all log handlers before deleting files
                for handler in logging.getLogger().handlers[:]:
                    if isinstance(handler, logging.FileHandler):
                        log_path = os.path.abspath(handler.baseFilename)
                        if log_path.startswith(user_folder_abs):
                            logging.info(f"Closing log handler for: {log_path}")
                            handler.close()
                            logging.getLogger().removeHandler(handler)

                # Delete user folder
                shutil.rmtree(user_folder)
                logging.info(f"User folder deleted: {user_folder}")

        # Clear session data
        session.clear()

        return jsonify(
            {
                "status": "success",
                "message": "Session reset successfully. You can now upload a new file.",
            }
        )

    except Exception as e:
        logging.error(f"Error resetting session: {e}", exc_info=True)
        return jsonify(
            {"status": "error", "message": f"Error resetting session: {str(e)}"}
        ), 500


@main.route("/clear_logs", methods=["POST"])
def clear_logs():
    """Clear the log file for the current user session."""
    try:
        log_folder = SessionManager.get_session_data("log_folder")

        if not log_folder:
            return jsonify(
                {"status": "error", "message": "Log folder not set for this session"}
            ), 400

        log_path = os.path.join(log_folder, "log_file.log")

        if os.path.exists(log_path):
            # Close any existing log handlers for this file
            for handler in logging.getLogger().handlers[:]:
                if isinstance(handler, logging.FileHandler):
                    if os.path.abspath(handler.baseFilename) == os.path.abspath(
                        log_path
                    ):
                        handler.close()
                        logging.getLogger().removeHandler(handler)

            # Clear the log file by opening it in write mode
            with open(log_path, "w", encoding="utf-8") as f:
                f.write("")  # Write empty string to clear the file

            # Re-initialize logging to the same file
            initialize_logging(log_folder)

            logging.info("Log file cleared by user")

            return jsonify(
                {"status": "success", "message": "Logs cleared successfully"}
            ), 200
        else:
            return jsonify({"status": "success", "message": "No logs to clear"}), 200

    except Exception as e:
        logging.error(f"Error clearing logs: {e}", exc_info=True)
        return jsonify(
            {"status": "error", "message": f"Error clearing logs: {str(e)}"}
        ), 500


# ============================================================================
# PROJECT MANAGEMENT ROUTES
# ============================================================================


@main.route("/api/projects", methods=["GET"])
@login_required
def get_user_projects():
    """Get all projects for the current user."""
    try:
        current_user = get_current_user()
        if not current_user:
            return jsonify(
                {"status": "error", "message": "User not authenticated"}
            ), 401

        projects = db_manager.get_user_projects(current_user["id"])

        return jsonify({"status": "success", "projects": projects}), 200

    except Exception as e:
        logging.error(f"Error getting user projects: {e}", exc_info=True)
        return jsonify(
            {"status": "error", "message": f"Error retrieving projects: {str(e)}"}
        ), 500


@main.route("/api/projects", methods=["POST"])
@login_required
def create_project():
    """Create a new project for the current user."""
    try:
        current_user = get_current_user()
        if not current_user:
            return jsonify(
                {"status": "error", "message": "User not authenticated"}
            ), 401

        data = request.get_json()
        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400

        project_name = data.get("project_name", "").strip()

        if not project_name:
            return jsonify(
                {"status": "error", "message": "Project name is required"}
            ), 400

        # Create the project
        project_id = db_manager.create_project(
            user_id=current_user["id"],
            project_name=project_name,
        )

        return jsonify(
            {
                "status": "success",
                "message": "Project created successfully",
                "project": {
                    "id": project_id,
                    "project_name": project_name,
                },
            }
        ), 201

    except ValueError as e:
        # Handle validation errors (like duplicate project names)
        logging.warning(f"Validation error creating project: {e}")
        return jsonify({"status": "error", "message": str(e)}), 400
    except Exception as e:
        logging.error(f"Error creating project: {e}", exc_info=True)
        return jsonify(
            {"status": "error", "message": f"Error creating project: {str(e)}"}
        ), 500


@main.route("/api/projects/<int:project_id>", methods=["GET"])
@login_required
def get_project_details(project_id):
    """Get detailed information about a specific project."""
    try:
        current_user = get_current_user()
        if not current_user:
            return jsonify(
                {"status": "error", "message": "User not authenticated"}
            ), 401

        # Verify project belongs to user
        projects = db_manager.get_user_projects(current_user["id"])
        project = next((p for p in projects if p["id"] == project_id), None)

        if not project:
            return jsonify({"status": "error", "message": "Project not found"}), 404

        # Get all project session data
        session_data = db_manager.get_project_session_data(project_id)

        # Combine project info with session data
        result = {**project, **session_data}

        return jsonify({"status": "success", "project": result}), 200

    except Exception as e:
        logging.error(f"Error getting project details: {e}", exc_info=True)
        return jsonify(
            {"status": "error", "message": f"Error retrieving project: {str(e)}"}
        ), 500


@main.route("/api/projects/<int:project_id>", methods=["PUT"])
@login_required
def update_project(project_id):
    """Update project information."""
    try:
        current_user = get_current_user()
        if not current_user:
            return jsonify(
                {"status": "error", "message": "User not authenticated"}
            ), 401

        # Verify project belongs to user
        projects = db_manager.get_user_projects(current_user["id"])
        project = next((p for p in projects if p["id"] == project_id), None)

        if not project:
            return jsonify({"status": "error", "message": "Project not found"}), 404

        data = request.get_json()
        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400

        # Update project name if provided
        if "project_name" in data:
            project_name = data["project_name"].strip()
            if project_name:
                with sqlite3.connect(db_manager.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "UPDATE user_projects SET project_name = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                        (project_name, project_id),
                    )
                    conn.commit()

        return jsonify(
            {"status": "success", "message": "Project updated successfully"}
        ), 200

    except Exception as e:
        logging.error(f"Error updating project: {e}", exc_info=True)
        return jsonify(
            {"status": "error", "message": f"Error updating project: {str(e)}"}
        ), 500


@main.route("/api/projects/<int:project_id>", methods=["DELETE"])
@login_required
def delete_project(project_id):
    """Delete a project."""
    try:
        current_user = get_current_user()
        if not current_user:
            return jsonify(
                {"status": "error", "message": "User not authenticated"}
            ), 401

        # Verify project belongs to user
        projects = db_manager.get_user_projects(current_user["id"])
        project = next((p for p in projects if p["id"] == project_id), None)

        if not project:
            return jsonify({"status": "error", "message": "Project not found"}), 404

        # Delete the project
        with sqlite3.connect(db_manager.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM user_projects WHERE id = ?", (project_id,))
            conn.commit()

        # Delete project folder from file system
        success = db_manager.delete_project_folder(
            current_user["id"], project_id, project["project_name"]
        )
        if not success:
            logging.error(f"Failed to delete project folder for project {project_id}")
            # Continue anyway, as DB deletion is done

        return jsonify(
            {"status": "success", "message": "Project deleted successfully"}
        ), 200

    except Exception as e:
        logging.error(f"Error deleting project: {e}", exc_info=True)
        return jsonify(
            {"status": "error", "message": f"Error deleting project: {str(e)}"}
        ), 500


@main.route("/api/user/clear_all_data", methods=["POST"])
@login_required
def clear_all_user_data():
    """Clear all data for the current authenticated user."""
    try:
        current_user = get_current_user()
        if not current_user:
            return jsonify(
                {"status": "error", "message": "User not authenticated"}
            ), 401

        # Clear all user data
        success = db_manager.clear_all_user_data(current_user["id"])
        if success:
            return jsonify(
                {"status": "success", "message": "All user data cleared successfully"}
            ), 200
        else:
            return jsonify(
                {"status": "error", "message": "Failed to clear user data"}
            ), 500

    except Exception as e:
        logging.error(f"Error clearing all user data: {e}", exc_info=True)
        return jsonify(
            {"status": "error", "message": f"Error clearing data: {str(e)}"}
        ), 500


@main.route("/api/projects/<int:project_id>/load", methods=["POST"])
def load_project(project_id):
    """Load a project's data into the current session."""
    try:
        current_user = get_current_user()
        is_authenticated = current_user is not None

        if is_authenticated:
            # For authenticated users, verify project belongs to user
            projects = db_manager.get_user_projects(current_user["id"])
            project = next((p for p in projects if p["id"] == project_id), None)

            if not project:
                return jsonify({"status": "error", "message": "Project not found"}), 404

            # Set current project in session
            SessionManager.set_session_data("current_project_id", project_id)
        else:
            # For guest users, try to load project data anyway (may not work)
            project = {"id": project_id, "project_name": f"Project {project_id}"}
            # Don't set current_project_id for guests since they don't have persistent projects

            # Try to restore session data from existing project folder
            project_folder = SessionManager.get_session_data(
                "user_folder"
            ) or SessionManager.get_session_data("project_folder")
            if project_folder:
                print(
                    f"DEBUG: Restoring guest session data for project {project_id} from {project_folder}"
                )
                SessionManager.restore_guest_session_data(project_folder)

        # Set up folder paths for the project
        from app.auth import get_project_folder_for_db

        if is_authenticated:
            (
                project_folder,
                log_folder,
                allure_results_folder,
                new_methods_conditions_folder,
                session_data_folder,
                user_id,
                project_id,
            ) = get_project_folder_for_db(
                current_user["id"], project_id, UPLOAD_FOLDER, project["project_name"]
            )
        else:
            # For guest users, use a generic folder structure
            project_folder = SessionManager.get_session_data("user_folder", "")
            log_folder = os.path.join(project_folder, "logs") if project_folder else ""
            allure_results_folder = (
                os.path.join(project_folder, "allure-results") if project_folder else ""
            )
            new_methods_conditions_folder = (
                os.path.join(project_folder, "new_methods_conditions")
                if project_folder
                else ""
            )
            session_data_folder = (
                os.path.join(project_folder, "session_data") if project_folder else ""
            )
            user_id = "guest"
            project_id = project_id

        # Set folder paths in session
        SessionManager.set_session_data("user_folder", project_folder)
        SessionManager.set_session_data("project_folder", project_folder)
        SessionManager.set_session_data("log_folder", log_folder)
        SessionManager.set_session_data("allure_results_folder", allure_results_folder)
        SessionManager.set_session_data(
            "new_methods_conditions_folder", new_methods_conditions_folder
        )
        SessionManager.set_session_data("session_data_folder", session_data_folder)

        # Load project session data into SessionManager
        if is_authenticated:
            session_data = db_manager.get_project_session_data(project_id)
            for key, value in session_data.items():
                if value is not None:
                    SessionManager.set_session_data(key, value)
        else:
            # For guest users, collect session data by directly loading from JSON files
            print(f"DEBUG: Loading session data for guest user, project {project_id}")

            # Try to find the project folder and load session data directly from JSON files
            project_folder = SessionManager.get_session_data(
                "user_folder"
            ) or SessionManager.get_session_data("project_folder")
            session_data = {}

            if project_folder:
                sessiondata_dir = os.path.join(project_folder, "sessiondata")
                if os.path.exists(sessiondata_dir):
                    print(f"DEBUG: Loading from sessiondata dir: {sessiondata_dir}")
                    # Load all JSON files from sessiondata directory
                    for filename in os.listdir(sessiondata_dir):
                        if filename.endswith(".json"):
                            key = filename[:-5]  # Remove .json extension
                            file_path = os.path.join(sessiondata_dir, filename)
                            try:
                                with open(file_path, "r", encoding="utf-8") as f:
                                    session_data[key] = json.load(f)
                                    print(f"DEBUG: Loaded {key} from {file_path}")
                            except Exception as e:
                                print(f"DEBUG: Failed to load {key}: {e}")

                # Filter out None values
                session_data = {k: v for k, v in session_data.items() if v is not None}
                print(f"DEBUG: Final session data keys: {list(session_data.keys())}")
                if "odm_info" in session_data:
                    print(f"DEBUG: odm_info found: {session_data['odm_info']}")
            else:
                print("DEBUG: No project folder found for guest user")

        # Return project data with session data (JSON only for webpage display)
        response_data = {**project, **session_data}

        return jsonify(
            {
                "status": "success",
                "message": "Project loaded successfully",
                "project": response_data,
            }
        ), 200

    except Exception as e:
        logging.error(f"Error loading project: {e}", exc_info=True)
        return jsonify(
            {"status": "error", "message": f"Error loading project: {str(e)}"}
        ), 500


@main.route("/api/projects/<int:project_id>/save", methods=["POST"])
@login_required
def save_project_session(project_id):
    """Save current session data to a project."""
    try:
        current_user = get_current_user()
        if not current_user:
            return jsonify(
                {"status": "error", "message": "User not authenticated"}
            ), 401

        # Verify project belongs to user
        projects = db_manager.get_user_projects(current_user["id"])
        project = next((p for p in projects if p["id"] == project_id), None)

        if not project:
            return jsonify({"status": "error", "message": "Project not found"}), 404

        # Get current session data
        session_data = {
            "item_defs": SessionManager.get_session_data("item_defs"),
            "code_lists": SessionManager.get_session_data("code_lists"),
            "method_defs": SessionManager.get_session_data("method_defs"),
            "condition_defs": SessionManager.get_session_data("condition_defs"),
            "metadata_path": SessionManager.get_session_data("metadata_path"),
            "testcases_path": SessionManager.get_session_data("testcases_path"),
            "testcases_html_path": SessionManager.get_session_data(
                "testcases_html_path"
            ),
            "table_item_defs_path": SessionManager.get_session_data(
                "table_item_defs_path"
            ),
            "table_method_defs_path": SessionManager.get_session_data(
                "table_method_defs_path"
            ),
            "table_condition_defs_path": SessionManager.get_session_data(
                "table_condition_defs_path"
            ),
            "svg_path": SessionManager.get_session_data("svg_path"),
            "odm_info": SessionManager.get_session_data("odm_info"),
            "study_events": SessionManager.get_session_data("study_events"),
            "forms": SessionManager.get_session_data("forms"),
            "item_group_defs": SessionManager.get_session_data("item_group_defs"),
            "measurement_units": SessionManager.get_session_data("measurement_units"),
            "stats": SessionManager.get_session_data("stats"),
            "selected_language": SessionManager.get_session_data("selected_language"),
        }

        # Save to project
        db_manager.save_project_session_data(project_id, session_data)

        return jsonify(
            {"status": "success", "message": "Project session saved successfully"}
        ), 200

    except Exception as e:
        logging.error(f"Error saving project session: {e}", exc_info=True)
        return jsonify(
            {"status": "error", "message": f"Error saving project session: {str(e)}"}
        ), 500
