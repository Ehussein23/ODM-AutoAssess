from multiprocessing import process
from flask import send_from_directory, Blueprint, jsonify, render_template, render_template_string, request, send_file, session, flash, redirect, url_for
from werkzeug.utils import secure_filename
import os
import sys
import json
import gevent
import gevent.subprocess as subprocess
from  gevent.subprocess import Popen
from gevent import monkey
monkey.patch_all()
from threading import Thread
import time
import re
import socket

import logging
import psutil  # Requires installation: pip install psutil
import shutil  # Import shutil for file operations


from bs4 import BeautifulSoup  # Import BeautifulSoup for HTML parsing

# Local imports (from within the project)
from . import main
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'metadata_processing')))
from metadata_processing.metadata_utils import extract_metadata
from metadata_processing.logging_utils import initialize_logging
from metadata_processing.recalculate_testcases_logic import recalculate_test_cases_logic
from metadata_processing.file_utils import delete_all_files_in_folder
from app.helpers.utils import convert_json_to_html, make_editable_html, allowed_file, get_user_folder, read_content_from_file, create_dynamic_handler, wait_for_server

ALLOWED_EXTENSIONS = {'xml'}
UPLOAD_FOLDER = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'data'))

STATUS_FOLDER = "/tmp/test_status"  
os.makedirs(STATUS_FOLDER, exist_ok=True)

task_pid_map = {}

@main.route('/', methods=['GET', 'POST'])
def index():
    try:
        metadata_html = None
        testCases_html = None
        ODMFileName = None
        table_method_defs_html = None
        table_condition_defs_html = None
        table_item_defs_html = None

        user_folder, log_folder, allure_results_folder, new_methods_coditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)
        session['new_methods_coditions_folder'] = new_methods_coditions_folder
        session['log_folder'] = log_folder
        
        if request.method == 'POST' and 'xml_file' in request.files:
            xml_file = request.files['xml_file']
            
            if xml_file.filename:  # Ensure a file is uploaded
                delete_all_files_in_folder(user_folder)
                delete_all_files_in_folder(allure_results_folder)
                delete_all_files_in_folder(log_folder)
                delete_all_files_in_folder(new_methods_coditions_folder)

            else:
                flash("No new XML file uploaded. Skipping file deletion.", "warning")
                return redirect(url_for('main.index'))

        session['user_folder'] = user_folder  

        if request.method == 'POST':
            if 'xml_file' not in request.files:
                flash('No file part', 'error')
                return redirect(url_for('main.index'))

            xml_file = request.files['xml_file']

            if xml_file.filename == '':
                flash('No selected file', 'error')
                return redirect(url_for('main.index'))

            if xml_file and allowed_file(xml_file.filename, ALLOWED_EXTENSIONS):
                filename = secure_filename('uploaded_ODM_file.xml')
                ODMFilePath = os.path.join(user_folder, filename)
                xml_file.save(ODMFilePath)

                num_test_cases = int(request.form['num_test_cases'])
                initialize_logging(log_folder)
                ODMFileName, table_item_defs, table_condition_defs, table_method_defs = extract_metadata(ODMFilePath, num_test_cases, user_folder)

                session['ODMFileName'] = ODMFileName

                MetaFilePath = os.path.join(user_folder, f"{ODMFileName}_metadata.html")
                metadata_html = read_content_from_file(MetaFilePath)
                testCases_html = read_content_from_file(os.path.join(user_folder, "test_cases.html"))
                MetaDataTestCases = metadata_html + testCases_html
                with open(os.path.join(user_folder, f"{ODMFileName}.html"), 'w', encoding='utf-8') as file:
                    file.write(MetaDataTestCases)

                method_defs_html_path = os.path.join(new_methods_coditions_folder, "table_method_defs.html")
                condition_defs_html_path = os.path.join(new_methods_coditions_folder, "table_condition_defs.html")
                item_defs_html_path = os.path.join(new_methods_coditions_folder, "table_item_defs.html")

                table_method_defs_html = make_editable_html(table_method_defs, ['Formal Expression'])
                table_condition_defs_html = make_editable_html(table_condition_defs, ['Formal Expression'])
                table_item_defs_html = make_editable_html(table_item_defs, ['OID'])

                # Save updated HTML in the new_methods_coditions_folder
                with open(method_defs_html_path, 'w', encoding='utf-8') as file:
                    file.write(table_method_defs_html)

                with open(condition_defs_html_path, 'w', encoding='utf-8') as file:
                    file.write(table_condition_defs_html)

                with open(item_defs_html_path, 'w', encoding='utf-8') as file:
                    file.write(table_item_defs_html)

                # **🔹 Save paths in session**
                session['metadata_path'] = MetaFilePath
                session['testcases_path'] = os.path.join(user_folder, "test_cases.html")
                session['table_item_defs_path'] = item_defs_html_path
                session['table_method_defs_path'] = method_defs_html_path
                session['table_condition_defs_path'] = condition_defs_html_path
                session['svg_path'] = os.path.join(user_folder, f"{ODMFileName}.svg")

                # Redirect to prevent duplicate form submission
                flash("File uploaded and processed successfully!", "success")
                return redirect(url_for('main.index'))
                
        # **Handle GET request - Load data from session paths**
        def load_file_content(filepath):
            return read_content_from_file(filepath) if filepath and os.path.exists(filepath) else None
                
        metadata_html = load_file_content(session.get('metadata_path'))
        testCases_html = load_file_content(session.get('testcases_path'))
        table_item_defs_html = load_file_content(session.get('table_item_defs_path'))
        table_method_defs_html = load_file_content(session.get('table_method_defs_path'))
        table_condition_defs_html = load_file_content(session.get('table_condition_defs_path'))
        ODMFileName = session.get('ODMFileName')
        

        return render_template('index.html', 
                               html_content_1=metadata_html, 
                               html_content_2=testCases_html, 
                               table_item_defs=table_item_defs_html,
                               table_method_defs_html=table_method_defs_html,
                               table_condition_defs_html=table_condition_defs_html,
                               ODMFileName=ODMFileName)

    except Exception as e:
        flash(str(e), 'error')
        return redirect(url_for('main.index'))

@main.route('/download_file', methods=['POST'])
def download_file():
    try:
        file_type = request.form['file_type']
        option_type = request.form['option_type']
        ODMFileName = session.get('ODMFileName')
        svg_path = session.get('svg_path')
        
        if not ODMFileName:
            flash('No ODM file processed for this session', 'error')
            return redirect(url_for('main.index'))

        user_folder, log_folder, allure_results_folder, new_methods_conditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)

        file_base_path = os.path.join(user_folder, ODMFileName)
        log_path = os.path.join(log_folder, "log_file.log")
        
        handler = create_dynamic_handler(file_type, option_type, user_folder, ODMFileName, log_path, svg_path)
        
        if handler:
            return handler()
        flash('Invalid file type or option type selected', 'error')
        return redirect(url_for('main.index'))

    except Exception as e:
        flash(str(e), 'error')
        return redirect(url_for('main.index'))

logging.basicConfig(level=logging.DEBUG, format="%(asctime)s - %(levelname)s - %(message)s")

@main.route('/run_selenium_tests', methods=['POST'])
def run_selenium_tests():
    try:
        user_folder, log_folder, allure_results_folder, new_methods_conditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)
        delete_all_files_in_folder(allure_results_folder)
        os.environ['FILE_PATH'] = user_folder
        project_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))

        is_windows = sys.platform == "win32"
        command = ['npx', '--no-install', 'jest']
        if not is_windows:
            command.append('--runInBand')

        # Generate a unique task ID
        task_id = str(id(gevent.getcurrent()))
        status_file = os.path.join(STATUS_FOLDER, f"status_{task_id}.txt")

        def run_tests(task_id):
            logging.info(f"🚀 run_tests() started for Task ID: {task_id}")

            log_file_path = os.path.join(log_folder, 'selenium_tests.log')
            logging.info(f"📂 Writing log file to: {log_file_path}")

            try:
                # Immediately set status to "running"
                with open(status_file, "w") as f:
                    f.write("running")

                with open(log_file_path, 'w', encoding='utf-8') as log_file:
                    process = Popen(
                        command,
                        cwd=project_dir,
                        shell=is_windows,
                        stdout=log_file,
                        stderr=log_file,
                        start_new_session=True
                    )

                if process.pid is None:
                    logging.error(f"❌ Process failed to start! Task ID: {task_id}")
                    return

                logging.info(f"✅ Process started for Task ID: {task_id}")

                # Wait for process completion
                process.wait()

                # Update status file when done
                with open(status_file, "w") as f:
                    f.write("completed")

                logging.info(f"✅ Test completed! Task ID: {task_id}")

            except Exception as e:
                logging.error(f"❌ Error in run_tests() for Task ID {task_id}: {str(e)}")

        # Spawn Gevent process with the generated task_id
        gevent.spawn(run_tests, task_id)

        logging.info(f"✅ Gevent task started with Task ID: {task_id}")

        return jsonify({'status': 'Testing started', 'task_id': task_id})  # Return Task ID

    except Exception as e:
        logging.error(f"❌ Error in /run_selenium_tests: {str(e)}")
        return jsonify({'error': str(e)}), 500

@main.route('/test_status/<task_id>', methods=['GET'])
def test_status(task_id):
    status_file = os.path.join(STATUS_FOLDER, f"status_{task_id}.txt")

    logging.info(f"🔎 Checking status for Task ID {task_id} in file: {status_file}")
    
    # Retry up to 5 seconds if file doesn't exist
    retries = 5  
    while not os.path.exists(status_file) and retries > 0:
        logging.warning(f"⚠️ Status file {status_file} not found! Retrying... ({retries} left)")
        time.sleep(1)  # Wait 1 second before retrying
        retries -= 1
    
    if os.path.exists(status_file):
        with open(status_file, "r") as f:
            status = f.read().strip()
        logging.info(f"📜 Status found: {status}")
        return jsonify({'status': status})
    
    logging.error(f"❌ Status file {status_file} still not found after retries!")
    return jsonify({'status': 'unknown'}), 404

# @main.route('/run_allure_serverxx', methods=['POST'])
# def run_allure_serverxx():
#     try:
#         ODMFileName = session.get('ODMFileName')
#         user_folder, log_folder, allure_results_folder, new_methods_coditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)

#         if not os.path.exists(allure_results_folder):
#             return jsonify({"error": f"Allure results folder '{allure_results_folder}' does not exist"}), 400

#         free_port = 5002

#         # 🔹 Step 1: Kill process using port 5002 (Faster method)
#         for proc in psutil.process_iter(attrs=['pid', 'name']):
#             try:
#                 if any(conn.laddr.port == free_port for conn in proc.connections(kind='inet')):
#                     print(f"Killing process {proc.pid} running on port {free_port}")
#                     proc.kill()  # ✅ Faster than terminate() + wait()
#             except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
#                 continue  # Skip processes we can't access

#         # 🔹 Step 2: Start Allure Server
#         command = ['allure', 'serve', allure_results_folder, '--name', ODMFileName, '-p', str(free_port)]
#         shell_mode = sys.platform == "win32"  # Windows needs shell=True

#         process = subprocess.Popen(
#             command,
#             stdout=subprocess.DEVNULL,
#             stderr=subprocess.DEVNULL,
#             shell=shell_mode,
#             start_new_session=True
#         )

#         allure_url = f"http://localhost:{free_port}"

#         # 🔹 Step 3: Wait for Allure server to start
#         if not wait_for_server(allure_url, timeout=10):  # ⏩ Reduced timeout for faster feedback
#             return jsonify({"error": "Allure server is taking too long to start."}), 500

#         return jsonify({
#             "message": "Allure Server Started",
#             "url": allure_url
#         })

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

@main.route('/run_allure_server', methods=['POST'])
def run_allure_server():
    try:
        # 🔹 Ordner vorbereiten
        ODMFileName = session.get('ODMFileName')
        user_folder, log_folder, allure_results_folder, new_methods_coditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)

        allure_report_folder = os.path.join(user_folder, "allure-report")

        # 🔹 Lösche alten Report (optional)
        if os.path.exists(allure_report_folder):
            shutil.rmtree(allure_report_folder)

        # 🔹 Generiere neuen Allure-Report
        command = ['allure', 'generate', allure_results_folder, '-o', allure_report_folder, '--name', ODMFileName]
        shell_mode = sys.platform == "win32"
        process = subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=shell_mode,
            start_new_session=True
        )

        # 🔹 Überprüfe, ob Report existiert
        #if not os.path.exists(allure_report_folder):
        #    return jsonify({"error": "Fehler beim Generieren des Allure-Reports"}), 500
        process.wait()
        allure_url = url_for('main.serve_allure_report', filename='index.html', _external=True)
        return jsonify({"message": "Allure Report Generated", "url": allure_url})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@main.route('/test_results/<path:filename>')
def serve_allure_report(filename):
    """Liefert generierte Allure-Reports über Flask aus."""
    user_folder, *_ = get_user_folder(UPLOAD_FOLDER)
    allure_report_folder = os.path.join(user_folder, "allure-report")

    if not os.path.exists(allure_report_folder):
        return jsonify({"error": "Allure Report wurde noch nicht generiert"}), 404

    return send_from_directory(allure_report_folder, filename)

@main.route('/get_logs', methods=['GET'])
def get_logs():
    try:
        log_folder = session.get('log_folder')

        if not log_folder:
            return jsonify(error='Log folder not set for this session'), 400

        log_path = os.path.join(log_folder, "log_file.log")

        if os.path.exists(log_path):
            with open(log_path, 'r', encoding='utf-8') as file:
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

@main.route('/recalculate_test_cases', methods=['POST'])
def recalculate_test_cases():
    try:
        user_folder = session.get('user_folder')
        new_methods_coditions_folder = session.get('new_methods_coditions_folder')
        log_folder = session.get('log_folder')

        initialize_logging(log_folder)
        
        with open(os.path.join(new_methods_coditions_folder, 'method_table.json'), 'r', encoding='utf-8') as file:
            NewMethodTable = json.load(file)

        with open(os.path.join(new_methods_coditions_folder, 'condition_table.json'), 'r', encoding='utf-8') as file:
            NewConditionTable = json.load(file)

        with open(os.path.join(user_folder, 'test_cases.html'), 'r', encoding='utf-8') as file:
            table_testCases = file.read()

        if not all([NewMethodTable, NewConditionTable, table_testCases, user_folder]):
            return jsonify({"status": "error", "message": "Missing table data"}), 400

        new_test_cases_path = os.path.join(user_folder, "new_test_cases.html")
        
        # if os.path.exists(new_test_cases_path):
        #     os.remove(new_test_cases_path)

        recalculate_test_cases_logic(NewMethodTable, NewConditionTable, table_testCases, user_folder)
        new_test_cases = read_content_from_file(new_test_cases_path)

        return jsonify({"status": "success", "new_test_cases_html": new_test_cases}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@main.route('/update_formal_expression', methods=['POST'])
def update_formal_expression():
    """Speichert die neuen Formal Expressions als JSON und erzeugt neue HTML-Dateien."""
    try:
        new_methods_coditions_folder = session.get('new_methods_coditions_folder')
        if not new_methods_coditions_folder:
            return jsonify({"status": "error", "message": "Session folder path missing"}), 400

        data = request.get_json()
        if not data:
            return jsonify({"status": "error", "message": "Missing data"}), 400

        method_table_path = os.path.join(new_methods_coditions_folder, 'method_table.json')
        condition_table_path = os.path.join(new_methods_coditions_folder, 'condition_table.json')
        method_defs_html_path = os.path.join(new_methods_coditions_folder, "table_method_defs.html")
        condition_defs_html_path = os.path.join(new_methods_coditions_folder, "table_condition_defs.html")

        if 'methodTable' in data and 'conditionTable' in data:
            methodTable = data['methodTable']
            conditionTable = data['conditionTable']

            # 🔹 Speichere JSON-Dateien
            with open(method_table_path, 'w', encoding='utf-8') as file:
                json.dump(methodTable, file, indent=4)

            with open(condition_table_path, 'w', encoding='utf-8') as file:
                json.dump(conditionTable, file, indent=4)

            print("JSON-Dateien wurden erfolgreich gespeichert.")

            # 🔹 Erzeuge neue HTML-Dateien basierend auf dem JSON
            table_method_defs_html = convert_json_to_html(method_table_path)
            table_condition_defs_html = convert_json_to_html(condition_table_path)

            # 🔹 Speichere die neuen HTML-Dateien
            with open(method_defs_html_path, 'w', encoding='utf-8') as file:
                file.write(table_method_defs_html)

            with open(condition_defs_html_path, 'w', encoding='utf-8') as file:
                file.write(table_condition_defs_html)

            print("HTML-Dateien wurden erfolgreich generiert und gespeichert.")

            return jsonify({"status": "success", "message": "Tables updated and saved"}), 200

        return jsonify({"status": "error", "message": "Invalid data format"}), 400

    except Exception as e:
        print(f"Fehler: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@main.route('/get_svg', methods=['GET'])
def get_svg():
    """Liefert eine vorhandene SVG-Datei."""
    try:
        ODMFileName = session.get('ODMFileName')
        user_folder = session.get('user_folder')

        if not ODMFileName:
            return jsonify({"error": "No ODM file chosen"}), 400

        svg_path = os.path.join(user_folder, f"{ODMFileName}.svg")

        if not os.path.exists(svg_path):
            return jsonify({"error": "SVG file not found"}), 404

        return send_file(svg_path, mimetype='image/svg+xml')

    except Exception as e:
        return jsonify({"error": str(e)}), 500