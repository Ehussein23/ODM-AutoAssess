from flask import (
    send_from_directory,
    Blueprint,
    jsonify,
    render_template,
    render_template_string,
    request,
    send_file,
    session,
    flash,
    redirect,
    url_for,
    current_app,
)
from werkzeug.utils import secure_filename
import os
import sys
import json
from threading import Thread
import time
import re
import socket
import subprocess
from subprocess import Popen
import xml.etree.ElementTree as ET
import logging
import psutil  # Requires installation: pip install psutil
import shutil  # Import shutil for file operations

from celery.result import AsyncResult
from app.celery_config import celery
from app.main.tasks import run_selenium_tests

from bs4 import BeautifulSoup  # Import BeautifulSoup for HTML parsing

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
    convert_json_to_html,
    make_editable_html,
    allowed_file,
    get_user_folder,
    read_content_from_file,
    create_dynamic_handler,
    wait_for_server,
)
from metadata_processing.test_case_generation import generate_test_cases

ALLOWED_EXTENSIONS = {"xml"}
UPLOAD_FOLDER = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "data")
)

STATUS_FOLDER = "/tmp/test_status"
os.makedirs(STATUS_FOLDER, exist_ok=True)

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
    """Main route for displaying application content without file processing."""
    try:
        # Get user folders
        (
            user_folder,
            log_folder,
            allure_results_folder,
            new_methods_coditions_folder,
            user_id,
        ) = get_user_folder(UPLOAD_FOLDER)
        session["user_folder"] = user_folder
        session["log_folder"] = log_folder
        session["new_methods_coditions_folder"] = new_methods_coditions_folder

        # Load data from session paths
        def load_file_content(filepath):
            return (
                read_content_from_file(filepath)
                if filepath and os.path.exists(filepath)
                else None
            )

        metadata_html = load_file_content(session.get("metadata_path"))
        testCases_html = load_file_content(session.get("testcases_path"))
        table_item_defs_html = load_file_content(session.get("table_item_defs_path"))
        table_method_defs_html = load_file_content(
            session.get("table_method_defs_path")
        )
        table_condition_defs_html = load_file_content(
            session.get("table_condition_defs_path")
        )
        ODMFileName = session.get("ODMFileName")

        # Lade den XML-Inhalt aus der gespeicherten Datei
        xml_path = os.path.join(session.get("user_folder", ""), "uploaded_ODM_file.xml")
        odm_info = None
        stats = None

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
        )

    except Exception as e:
        flash(str(e), "error")
        return redirect(url_for("main.index"))


@main.route("/upload", methods=["POST"])
def upload_file():
    """Route dedicated to handling file uploads and processing."""
    try:
        # Get user folders
        (
            user_folder,
            log_folder,
            allure_results_folder,
            new_methods_coditions_folder,
            user_id,
        ) = get_user_folder(UPLOAD_FOLDER)
        session["new_methods_coditions_folder"] = new_methods_coditions_folder
        session["log_folder"] = log_folder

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
            delete_all_files_in_folder(new_methods_coditions_folder)

            # Explicitly delete the test cases file if it exists
            test_cases_path = session.get("testcases_path")
            if test_cases_path and os.path.exists(test_cases_path):
                try:
                    os.remove(test_cases_path)
                    logging.info(f"Test cases deleted: {test_cases_path}")
                except Exception as e:
                    logging.warning(f"Error when deleting the test case file: {e}")

            # Testfälle aus der Session entfernen
            session["testCases_html"] = ""
        else:
            return jsonify(
                {
                    "status": "error",
                    "message": "No new XML file uploaded. Skipping file deletion.",
                }
            ), 400

        # Process uploaded file
        session["user_folder"] = user_folder

        if xml_file and allowed_file(xml_file.filename, ALLOWED_EXTENSIONS):
            filename = secure_filename("uploaded_ODM_file.xml")
            ODMFilePath = os.path.join(user_folder, filename)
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
            ) = extract_metadata(ODMFilePath, num_test_cases, user_folder)

            session["ODMFileName"] = ODMFileName

            # Generate and save metadata HTML
            MetaFilePath = os.path.join(user_folder, f"{ODMFileName}_metadata.html")
            metadata_html = read_content_from_file(MetaFilePath)

            # Hier ist die Änderung: Nicht mehr versuchen, test_cases.html zu lesen
            testCases_html = ""  # Leerer String statt Datei laden

            # Speichere die Metadaten ohne Testfälle
            with open(
                os.path.join(user_folder, f"{ODMFileName}.html"), "w", encoding="utf-8"
            ) as file:
                file.write(metadata_html)  # Nur Metadaten speichern, keine Testfälle

            # Generate and save definitions HTML
            method_defs_html_path = os.path.join(
                new_methods_coditions_folder, "table_method_defs.html"
            )
            condition_defs_html_path = os.path.join(
                new_methods_coditions_folder, "table_condition_defs.html"
            )
            item_defs_html_path = os.path.join(
                new_methods_coditions_folder, "table_item_defs.html"
            )

            table_method_defs_html = make_editable_html(
                table_method_defs, ["Formal Expression"]
            )
            table_condition_defs_html = make_editable_html(
                table_condition_defs, ["Formal Expression"]
            )
            table_item_defs_html = make_editable_html(table_item_defs, ["OID"])

            # Save updated HTML in the new_methods_coditions_folder
            with open(method_defs_html_path, "w", encoding="utf-8") as file:
                file.write(table_method_defs_html)

            with open(condition_defs_html_path, "w", encoding="utf-8") as file:
                file.write(table_condition_defs_html)

            with open(item_defs_html_path, "w", encoding="utf-8") as file:
                file.write(table_item_defs_html)

            # Zusätzlich als JSON speichern
            method_json_path = os.path.join(
                new_methods_coditions_folder, "method_table.json"
            )
            condition_json_path = os.path.join(
                new_methods_coditions_folder, "condition_table.json"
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

            # Save paths in session
            session["metadata_path"] = MetaFilePath
            # session['testcases_path'] = os.path.join(user_folder, "test_cases.html")  # Pfad speichern, auch wenn Datei noch nicht existiert
            # In der upload_file-Funktion
            session["testcases_path"] = os.path.join(
                user_folder, "test_cases.json"
            )  # Von .html auf .json geändert
            session["table_item_defs_path"] = item_defs_html_path
            session["table_method_defs_path"] = method_defs_html_path
            session["table_condition_defs_path"] = condition_defs_html_path
            session["svg_path"] = os.path.join(user_folder, f"{ODMFileName}.svg")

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

            # Extrahiere ODM-Informationen für JSON-Antwort
            odm_info = None
            stats = None

            try:
                with open(ODMFilePath, "r", encoding="utf-8") as f:
                    xml_content = f.read()
                odm_info, stats = analyze_odm(xml_content)
            except Exception as e:
                logging.error(f"Error when analyzing the ODM: {e}")

            selected_language = session.get("selected_language", "de")
            svg_path = os.path.join(user_folder, ODMFileName)
            parse_metadata_er_diagram(ODMFilePath, svg_path, selected_language)

            # Erfolgreiche JSON-Antwort zurückgeben
            return jsonify(
                {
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
            ), 200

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
    """Liefert die Test Cases JSON-Daten zurück."""
    try:
        user_folder = session.get("user_folder")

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
        user_folder = session.get("user_folder")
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
        method_defs = session.get("method_defs", [])
        condition_defs = session.get("condition_defs", [])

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
        ODMFileName = session.get("ODMFileName")
        svg_path = session.get("svg_path")

        if not ODMFileName:
            flash("No ODM file processed for this session", "error")
            return redirect(url_for("main.index"))

        (
            user_folder,
            log_folder,
            allure_results_folder,
            new_methods_conditions_folder,
            user_id,
        ) = get_user_folder(UPLOAD_FOLDER)

        file_base_path = os.path.join(user_folder, ODMFileName)
        log_path = os.path.join(log_folder, "log_file.log")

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
        (
            user_folder,
            log_folder,
            allure_results_folder,
            new_methods_conditions_folder,
            user_id,
        ) = get_user_folder(UPLOAD_FOLDER)
        delete_all_files_in_folder(allure_results_folder)

        # Hole die ausgewählte Sprache aus der Session
        selected_language = session.get("selected_language", "de")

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
        # 🔹 Prepare folder
        ODMFileName = session.get("ODMFileName")
        (
            user_folder,
            log_folder,
            allure_results_folder,
            new_methods_coditions_folder,
            user_id,
        ) = get_user_folder(UPLOAD_FOLDER)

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
    user_folder, *_ = get_user_folder(UPLOAD_FOLDER)
    allure_report_folder = os.path.join(user_folder, "allure-report")

    if not os.path.exists(allure_report_folder):
        return jsonify({"error": "Allure report has not been generated yet"}), 404

    return send_from_directory(allure_report_folder, filename)


@main.route("/get_logs", methods=["GET"])
def get_logs():
    try:
        log_folder = session.get("log_folder")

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
        user_folder = session.get("user_folder")
        new_methods_coditions_folder = session.get("new_methods_coditions_folder")
        log_folder = session.get("log_folder")

        initialize_logging(log_folder)

        # JSON-Dateien für Methods und Conditions lesen
        with open(
            os.path.join(new_methods_coditions_folder, "method_table.json"),
            "r",
            encoding="utf-8",
        ) as file:
            NewMethodTable = json.load(file)

        with open(
            os.path.join(new_methods_coditions_folder, "condition_table.json"),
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
    """Returns an existing SVG file."""
    try:
        ODMFileName = session.get("ODMFileName")
        svg_path = session.get("svg_path")

        if not ODMFileName or not svg_path:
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
        ODMFileName = session.get("ODMFileName")
        svg_path = session.get("svg_path")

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
        data = request.get_json()
        num_test_cases = int(data.get("num_test_cases", 1))
        use_ai = data.get("use_ai", True)  # Neue Option für AI-Verwendung

        # Pfad zum Benutzerordner
        user_folder = session.get("user_folder")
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
        item_defs = session.get('item_defs')
        code_lists = session.get('code_lists')
        method_defs = session.get('method_defs')
        condition_defs = session.get('condition_defs')
        """

        # Laden aus Dateien im user_folder
        def load_json(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)

        item_defs = load_json(os.path.join(user_folder, "item_defs.json"))
        code_lists = load_json(os.path.join(user_folder, "code_lists.json"))
        method_defs = load_json(os.path.join(user_folder, "method_defs.json"))
        condition_defs = load_json(os.path.join(user_folder, "condition_defs.json"))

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

        # Extract generation method from result
        generation_method = (
            result.get("generation_method", "rule-based")
            if isinstance(result, dict)
            else "rule-based"
        )

        # JSON-Datei für Testfälle
        json_test_cases_path = os.path.join(user_folder, "test_cases.json")

        if not os.path.exists(json_test_cases_path):
            logging.warning(f"Test case JSON file not found: {json_test_cases_path}")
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

        html_file_path = os.path.join(user_folder, "test_cases.html")
        save_test_cases_to_html("test_cases.html", test_cases_data, user_folder)

        # Pfade in Session aktualisieren
        session["testcases_path"] = json_test_cases_path
        session["testcases_html_path"] = html_file_path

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
        user_folder = session.get("user_folder")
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
        user_folder = session.get("user_folder")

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


@main.route("/health")
def health():
    """Health check endpoint for Docker container monitoring."""
    try:
        # Check if the application is running
        import redis
        from app.celery_config import celery

        # Basic health status
        health_status = {
            "status": "healthy",
            "timestamp": time.time(),
            "service": "ODM-AutoAssess",
        }

        # Check Redis connection (optional - don't fail if Redis is not available)
        try:
            redis_host = os.getenv(
                "REDIS_HOST", "redis"
            )  # Use 'redis' for docker-compose, 'localhost' for local dev
            r = redis.Redis(host=redis_host, port=6379, db=0, socket_timeout=1)
            r.ping()
            health_status["redis"] = "connected"
        except Exception:
            health_status["redis"] = "disconnected"

        # Check Celery status (optional)
        try:
            celery.control.active()
            health_status["celery"] = "available"
        except Exception:
            health_status["celery"] = "unavailable"

        return jsonify(health_status), 200

    except Exception as e:
        return jsonify(
            {"status": "unhealthy", "error": str(e), "timestamp": time.time()}
        ), 500


@main.route("/get_metadata_definitions", methods=["GET"])
def get_metadata_definitions():
    definition_type = request.args.get("type", "")

    try:
        (
            user_folder,
            log_folder,
            allure_results_folder,
            new_methods_coditions_folder,
            user_id,
        ) = get_user_folder(UPLOAD_FOLDER)

        if not os.path.exists(new_methods_coditions_folder):
            return jsonify(
                {"error": "Definitions directory does not exist", "definitions": []}
            ), 404

        file_path = ""
        if definition_type == "methods":
            file_path = os.path.join(new_methods_coditions_folder, "method_table.json")
        elif definition_type == "conditions":
            file_path = os.path.join(
                new_methods_coditions_folder, "condition_table.json"
            )
        else:
            return jsonify({"error": "Invalid definition type", "definitions": []}), 400

        if not os.path.exists(file_path):
            return jsonify(
                {"error": f"File {definition_type} does not exist", "definitions": []}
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
        (
            user_folder,
            log_folder,
            allure_results_folder,
            new_methods_coditions_folder,
            user_id,
        ) = get_user_folder(UPLOAD_FOLDER)

        if not os.path.exists(new_methods_coditions_folder):
            return jsonify(
                {"error": "Definitions directory does not exist", "success": False}
            ), 404

        file_path = ""
        if definition_type == "methods":
            file_path = os.path.join(new_methods_coditions_folder, "method_table.json")
        elif definition_type == "conditions":
            file_path = os.path.join(
                new_methods_coditions_folder, "condition_table.json"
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
    """Returns the JSON metadata."""
    try:
        file_type = request.args.get("type")
        user_folder = session.get("user_folder")

        if not user_folder:
            return jsonify({"error": "No user session found"}), 404

        # Bestimme den Dateipfad basierend auf dem file_type
        file_path = None
        if file_type == "metadata_complete":
            odm_file_name = session.get("ODMFileName")
            if odm_file_name:
                file_path = os.path.join(user_folder, f"{odm_file_name}_metadata.json")
        else:
            file_path = os.path.join(user_folder, f"{file_type}.json")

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
        user_folder = session.get("user_folder")

        if not user_folder:
            return jsonify({"error": "No user session found"}), 404

        # Bestimme den Dateipfad basierend auf dem file_type
        file_path = None
        download_name = f"{file_type}.json"

        if file_type == "metadata_complete":
            odm_file_name = session.get("ODMFileName")
            if odm_file_name:
                file_path = os.path.join(user_folder, f"{odm_file_name}_metadata.json")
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
        session["selected_language"] = selected_language

        # ODM-Datei neu verarbeiten mit der neuen Sprache
        xml_path = os.path.join(session.get("user_folder", ""), "uploaded_ODM_file.xml")

        if not os.path.exists(xml_path):
            return jsonify({"status": "error", "message": "ODM file not found"}), 404

        # Benutzerordner abrufen
        user_folder = session.get("user_folder")
        num_test_cases = 0  # Keine neuen Testfälle generieren

        # Metadaten mit neuer Sprache extrahieren
        initialize_logging(session.get("log_folder"))
        (
            ODMFileName,
            table_item_defs,
            table_condition_defs,
            table_method_defs,
            item_defs,
            code_lists,
            method_defs,
            condition_defs,
        ) = extract_metadata(
            xml_path,
            num_test_cases,
            user_folder,
            selected_language,  # Die ausgewählte Sprache übergeben
        )

        # WICHTIG: SVG-Diagramm mit neuer Sprache neu generieren
        svg_path = os.path.join(user_folder, ODMFileName)
        parse_metadata_er_diagram(xml_path, svg_path, selected_language)

        # SVG-Pfad in Session aktualisieren
        session["svg_path"] = os.path.join(user_folder, f"{ODMFileName}.svg")

        # Speicherpfade aktualisieren
        MetaFilePath = os.path.join(user_folder, f"{ODMFileName}_metadata.html")
        method_defs_html_path = os.path.join(
            session.get("new_methods_coditions_folder"), "table_method_defs.html"
        )
        condition_defs_html_path = os.path.join(
            session.get("new_methods_coditions_folder"), "table_condition_defs.html"
        )
        item_defs_html_path = os.path.join(
            session.get("new_methods_coditions_folder"), "table_item_defs.html"
        )

        # HTML-Inhalte lesen
        metadata_html = read_content_from_file(MetaFilePath)
        table_method_defs_html = read_content_from_file(method_defs_html_path)
        table_condition_defs_html = read_content_from_file(condition_defs_html_path)
        table_item_defs_html = read_content_from_file(item_defs_html_path)

        def load_json(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)

        # Aktualisiere auch die Items in der Session
        # session['item_defs'] = item_defs
        # session['code_lists'] = code_lists
        # session['method_defs'] = method_defs
        session["item_defs"] = load_json(os.path.join(user_folder, "item_defs.json"))
        session["code_lists"] = load_json(os.path.join(user_folder, "code_lists.json"))
        session["method_defs"] = load_json(
            os.path.join(user_folder, "method_defs.json")
        )
        session["condition_defs"] = condition_defs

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
        user_folder = session.get("user_folder")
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
                "odm_filename": session.get("ODMFileName"),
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
        user_folder = session.get("user_folder")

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
        log_folder = session.get("log_folder")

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
