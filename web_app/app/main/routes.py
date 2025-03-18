from flask import send_from_directory, Blueprint, jsonify, render_template, render_template_string, request, send_file, session, flash, redirect, url_for, current_app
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
from app.main.tasks  import run_selenium_tests
#from .task_utils import stop_user_tasks


from bs4 import BeautifulSoup  # Import BeautifulSoup for HTML parsing

# Local imports (from within the project)
from . import main
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'metadata_processing')))
from metadata_processing.metadata_utils import extract_metadata
from metadata_processing.logging_utils import initialize_logging
from metadata_processing.recalculate_testcases_logic import recalculate_test_cases_logic
from metadata_processing.file_utils import delete_all_files_in_folder
from app.helpers.utils import convert_json_to_html, make_editable_html, allowed_file, get_user_folder, read_content_from_file, create_dynamic_handler, wait_for_server
from metadata_processing.test_case_generation import generate_test_cases
ALLOWED_EXTENSIONS = {'xml'}
UPLOAD_FOLDER = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'data'))

STATUS_FOLDER = "/tmp/test_status"  
os.makedirs(STATUS_FOLDER, exist_ok=True)

task_pid_map = {}

# routes.py
logging.basicConfig(level=logging.DEBUG, format="%(asctime)s - %(levelname)s - %(message)s")

@main.route('/')
def index():
    """Main route for displaying application content without file processing."""
    try:
        # Get user folders
        user_folder, log_folder, allure_results_folder, new_methods_coditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)
        session['user_folder'] = user_folder
        session['log_folder'] = log_folder
        session['new_methods_coditions_folder'] = new_methods_coditions_folder
        
        # Load data from session paths
        def load_file_content(filepath):
            return read_content_from_file(filepath) if filepath and os.path.exists(filepath) else None
                
        metadata_html = load_file_content(session.get('metadata_path'))
        testCases_html = load_file_content(session.get('testcases_path'))
        table_item_defs_html = load_file_content(session.get('table_item_defs_path'))
        table_method_defs_html = load_file_content(session.get('table_method_defs_path'))
        table_condition_defs_html = load_file_content(session.get('table_condition_defs_path'))
        ODMFileName = session.get('ODMFileName')
        # Lade den XML-Inhalt aus der gespeicherten Datei
        xml_path = os.path.join(session.get('user_folder', ''), 'uploaded_ODM_file.xml')
        odm_info = None
        stats = None
        
        if os.path.exists(xml_path):
            with open(xml_path, 'r', encoding='utf-8') as f:
                xml_content = f.read()
            try:
                odm_info, stats = analyze_odm(xml_content)
                #print(odm_info, stats)
            except ValueError as e:
                print("Fehler beim Analysieren des ODM:", e)
        
        return render_template('index.html', 
                            html_content_1=metadata_html, 
                            html_content_2=testCases_html, 
                            table_item_defs=table_item_defs_html,
                            table_method_defs_html=table_method_defs_html,
                            table_condition_defs_html=table_condition_defs_html,
                            ODMFileName=ODMFileName,
                            odm_info=odm_info,
                            stats=stats)
    
    except Exception as e:
        flash(str(e), 'error')
        return redirect(url_for('main.index'))


@main.route('/upload', methods=['POST'])
def upload_file():
    """Route dedicated to handling file uploads and processing."""
    try:
        # Get user folders
        user_folder, log_folder, allure_results_folder, new_methods_coditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)
        session['new_methods_coditions_folder'] = new_methods_coditions_folder
        session['log_folder'] = log_folder
        
        # Handle uploaded file
        if 'xml_file' not in request.files:
            return jsonify({
                'status': 'error',
                'message': 'No file part'
            }), 400

        xml_file = request.files['xml_file']

        if xml_file.filename == '':
            return jsonify({
                'status': 'error',
                'message': 'No selected file'
            }), 400

        # Schließe alle Log-Handler, bevor Dateien gelöscht werden
        for handler in logging.getLogger().handlers[:]:
            if isinstance(handler, logging.FileHandler):
                # Überprüfe, ob der Handler eine Datei im zu löschenden Ordner verwendet
                log_path = os.path.abspath(handler.baseFilename)
                if (os.path.dirname(log_path) == os.path.abspath(log_folder) or
                    os.path.dirname(log_path) == os.path.abspath(user_folder)):
                    logging.info(f"Schließe Log-Handler für: {log_path}")
                    handler.close()
                    logging.getLogger().removeHandler(handler)

        # If there's a valid file, delete existing files
        if xml_file.filename:
            delete_all_files_in_folder(user_folder)
            delete_all_files_in_folder(allure_results_folder)
            delete_all_files_in_folder(log_folder)
            delete_all_files_in_folder(new_methods_coditions_folder)
            
            # Explizit die Testfälle-Datei löschen, falls sie existiert
            test_cases_path = session.get('testcases_path')
            if test_cases_path and os.path.exists(test_cases_path):
                try:
                    os.remove(test_cases_path)
                    logging.info(f"Testfälle-Datei gelöscht: {test_cases_path}")
                except Exception as e:
                    logging.warning(f"Fehler beim Löschen der Testfälle-Datei: {e}")
            
            # Testfälle aus der Session entfernen
            session['testCases_html'] = ""
        else:
            return jsonify({
                'status': 'error',
                'message': 'No new XML file uploaded. Skipping file deletion.'
            }), 400

        # Process uploaded file
        session['user_folder'] = user_folder
        
        if xml_file and allowed_file(xml_file.filename, ALLOWED_EXTENSIONS):
            filename = secure_filename('uploaded_ODM_file.xml')
            ODMFilePath = os.path.join(user_folder, filename)
            xml_file.save(ODMFilePath)

            num_test_cases = 0  # Keine Testfälle beim Upload generieren
            initialize_logging(log_folder)
            ODMFileName, table_item_defs, table_condition_defs, table_method_defs, item_defs, code_lists, method_defs, condition_defs = extract_metadata(
                ODMFilePath, 
                num_test_cases, 
                user_folder
            )

            session['ODMFileName'] = ODMFileName
            
            # Generate and save metadata HTML
            MetaFilePath = os.path.join(user_folder, f"{ODMFileName}_metadata.html")
            metadata_html = read_content_from_file(MetaFilePath)
            
            # Hier ist die Änderung: Nicht mehr versuchen, test_cases.html zu lesen
            testCases_html = ""  # Leerer String statt Datei laden
            
            # Speichere die Metadaten ohne Testfälle
            with open(os.path.join(user_folder, f"{ODMFileName}.html"), 'w', encoding='utf-8') as file:
                file.write(metadata_html)  # Nur Metadaten speichern, keine Testfälle

            # Generate and save definitions HTML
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

            # Save paths in session
            session['metadata_path'] = MetaFilePath
            session['testcases_path'] = os.path.join(user_folder, "test_cases.html")  # Pfad speichern, auch wenn Datei noch nicht existiert
            session['table_item_defs_path'] = item_defs_html_path
            session['table_method_defs_path'] = method_defs_html_path
            session['table_condition_defs_path'] = condition_defs_html_path
            session['svg_path'] = os.path.join(user_folder, f"{ODMFileName}.svg")
            session['item_defs'] = item_defs
            session['code_lists'] = code_lists
            session['method_defs'] = method_defs
            session['condition_defs'] = condition_defs

            # Extrahiere ODM-Informationen für JSON-Antwort
            odm_info = None
            stats = None
            
            try:
                with open(ODMFilePath, 'r', encoding='utf-8') as f:
                    xml_content = f.read()
                odm_info, stats = analyze_odm(xml_content)
            except Exception as e:
                logging.error(f"Fehler beim Analysieren des ODM: {e}")
            
            # Erfolgreiche JSON-Antwort zurückgeben
            return jsonify({
                'status': 'success',
                'message': 'File uploaded and processed successfully!',
                'odm_info': odm_info,
                'stats': stats,
                'metadata_html': metadata_html,
                'testCases_html': testCases_html,  # Leerer String für Testfälle
                'table_item_defs_html': table_item_defs_html,
                'table_method_defs_html': table_method_defs_html,
                'table_condition_defs_html': table_condition_defs_html,
                'ODMFileName': ODMFileName
            }), 200
        
        return jsonify({
            'status': 'error',
            'message': 'Invalid file type. Please upload an XML file.'
        }), 400
        
    except Exception as e:
        logging.error(f"Upload-Fehler: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@main.route('/get_test_cases', methods=['GET'])
def get_test_cases():
    """Liefert die Test Cases HTML-Daten zurück."""
    try:
        testcases_path = session.get('testcases_path')
        
        if not testcases_path:
            return jsonify({
                'status': 'error',
                'message': 'Keine Test Cases für diese Session verfügbar'
            }), 404
            
        if not os.path.exists(testcases_path):
            return jsonify({
                'status': 'info',
                'message': 'Keine Testfälle vorhanden. Bitte generieren Sie Testfälle.',
                'testCases_html': '<div class="alert alert-info">Keine Testfälle vorhanden. Bitte generieren Sie Testfälle über das Formular.</div>'
            })
            
        testCases_html = read_content_from_file(testcases_path)
        
        return jsonify({
            'status': 'success',
            'testCases_html': testCases_html
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500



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




@main.route('/run_selenium_tests', methods=['POST'])
def run_selenium_tests_route():
    try:
        user_folder, log_folder, allure_results_folder, new_methods_conditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)
        delete_all_files_in_folder(allure_results_folder)
        
        project_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
        
        # Run task asynchronously
        task = run_selenium_tests.apply_async(args=[project_dir, user_id, user_folder, log_folder, allure_results_folder])

        logging.info(f"✅ Celery task started with Task ID: {task.id}")

        return jsonify({'status': 'Testing started', 'task_id': task.id})  # Return Celery Task ID

    except Exception as e:
        logging.error(f"❌ Error in /run_selenium_tests: {str(e)}")
        return jsonify({'error': str500(e)}), 

@main.route('/test_status/<task_id>')
def test_status(task_id):
    #logging.info(f"Received request to check status for task ID: {task_id}")
    
    task = AsyncResult(task_id, app=celery)
    #logging.info(f"Task state for {task_id}: {task.state}")
    
    if task.state == "SUCCESS":
        logging.info(f"Task {task_id} completed successfully with result: {task.result}")
        return jsonify({'status': 'completed'})

    elif task.state == "FAILURE":
        logging.error(f"Task {task_id} failed with error: {task.result}")
        return jsonify({'status': 'failed'})
    else:
        return jsonify({'status': 'pending', 'state': task.state}), 200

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
        while process.poll() is None:
            time.sleep(2)  # Check every 3 seconds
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

            #print("JSON-Dateien wurden erfolgreich gespeichert.")

            # 🔹 Erzeuge neue HTML-Dateien basierend auf dem JSON
            table_method_defs_html = convert_json_to_html(method_table_path)
            table_condition_defs_html = convert_json_to_html(condition_table_path)

            # 🔹 Speichere die neuen HTML-Dateien
            with open(method_defs_html_path, 'w', encoding='utf-8') as file:
                file.write(table_method_defs_html)

            with open(condition_defs_html_path, 'w', encoding='utf-8') as file:
                file.write(table_condition_defs_html)

            #print("HTML-Dateien wurden erfolgreich generiert und gespeichert.")

            return jsonify({"status": "success", "message": "Tables updated and saved"}), 200

        return jsonify({"status": "error", "message": "Invalid data format"}), 400

    except Exception as e:
        #print(f"Fehler: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500



@main.route('/get_svg', methods=['GET'])
def get_svg():
    """Liefert eine vorhandene SVG-Datei."""
    try:
        ODMFileName = session.get('ODMFileName')
        user_folder = session.get('user_folder')
        svg_path = session.get('svg_path')

        if not ODMFileName or not svg_path:
            return jsonify({"error": "Kein ODM-Diagramm verfügbar"}), 404

        if not os.path.exists(svg_path):
            return jsonify({"error": "SVG-Datei nicht gefunden"}), 404

        return send_file(svg_path, mimetype='image/svg+xml')

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@main.route('/download_svg', methods=['GET'])
def download_svg():
    """Liefert die SVG-Datei als Download."""
    try:
        ODMFileName = session.get('ODMFileName')
        svg_path = session.get('svg_path')

        if not ODMFileName or not svg_path:
            return jsonify({"error": "Kein ODM-Diagramm verfügbar"}), 404

        if not os.path.exists(svg_path):
            return jsonify({"error": "SVG-Datei nicht gefunden"}), 404

        # Verwendung von download_name statt attachment_filename (für neuere Flask-Versionen)
        return send_file(
            svg_path,
            mimetype='image/svg+xml',
            as_attachment=True,
            download_name=f"{ODMFileName}.svg"
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    

def strip_namespace(tag):
    """Entfernt den Namensraum aus einem Tag, falls vorhanden."""
    if '}' in tag:
        return tag.split('}', 1)[1]
    else:
        return tag

def analyze_odm(xml_content):
    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as e:
        raise ValueError("Ungültiger XML-Inhalt") from e

    # Überprüfe, ob das Root-Element 'ODM' (ohne Namensraum) heißt
    if strip_namespace(root.tag) == 'ODM':
        odm_elem = root
    else:
        # Suche nach einem Element, dessen lokaler Name 'ODM' ist
        odm_elem = None
        for elem in root.iter():
            if strip_namespace(elem.tag) == 'ODM':
                odm_elem = elem
                break

    if odm_elem is None:
        raise ValueError("Ungültige ODM XML-Datei. Das ODM-Element wurde nicht gefunden.")

    odm_info = {
        'fileOID': odm_elem.attrib.get('FileOID', ''),
        'description': odm_elem.attrib.get('Description', ''),
        'creationDateTime': odm_elem.attrib.get('CreationDateTime', ''),
        'odmVersion': odm_elem.attrib.get('ODMVersion', '')
    }

    # Suche nach Study-Elementen (unter Berücksichtigung des Namensraums)
    study_elem = None
    for elem in odm_elem.iter():
        if strip_namespace(elem.tag) == 'Study':
            study_elem = elem
            break

    if study_elem is not None:
        global_vars = None
        for elem in study_elem.iter():
            if strip_namespace(elem.tag) == 'GlobalVariables':
                global_vars = elem
                break
        if global_vars is not None:
            def get_element_text(parent, tag):
                for child in parent:
                    if strip_namespace(child.tag) == tag:
                        return child.text.strip() if child.text else ''
                return ''
            odm_info['studyName'] = get_element_text(global_vars, 'StudyName')
            odm_info['protocolName'] = get_element_text(global_vars, 'ProtocolName')
        else:
            odm_info['studyName'] = ''
            odm_info['protocolName'] = ''
    else:
        odm_info['studyName'] = ''
        odm_info['protocolName'] = ''

    # Suche nach MetaDataVersion-Element
    meta_data_version = None
    for elem in odm_elem.iter():
        if strip_namespace(elem.tag) == 'MetaDataVersion':
            meta_data_version = elem
            break
    odm_info['metaDataVersionOID'] = meta_data_version.attrib.get('OID', '') if meta_data_version is not None else ''

    # Statistiken zählen
    stats = {
        'forms': sum(1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == 'FormDef'),
        'itemGroups': sum(1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == 'ItemGroupDef'),
        'items': sum(1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == 'ItemDef'),
        'codeLists': sum(1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == 'CodeList'),
        'codeListItems': sum(1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == 'CodeListItem'),
        'conditions': sum(1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == 'ConditionDef'),
        'methods': sum(1 for elem in odm_elem.iter() if strip_namespace(elem.tag) == 'MethodDef')
    }

    # Sprachen extrahieren
    languages = set()
    for elem in odm_elem.iter():
        if strip_namespace(elem.tag) == 'TranslatedText':
            # Das xml:lang-Attribut hat den Namensraum 'http://www.w3.org/XML/1998/namespace'
            lang = elem.attrib.get('{http://www.w3.org/XML/1998/namespace}lang')
            if lang:
                languages.add(lang)
    stats['languages'] = len(languages)

    return odm_info, stats

@main.route('/generate_test_cases', methods=['POST'])
def generate_test_cases_route():
    try:
        data = request.get_json()
        num_test_cases = int(data.get('num_test_cases', 1))
        
        # Pfad zum Benutzerordner
        user_folder = session.get('user_folder')
        if not user_folder:
            return jsonify({
                'status': 'error',
                'message': 'Keine Benutzersitzung gefunden. Bitte laden Sie zuerst eine ODM-Datei hoch.'
            })
        
        # Überprüfen, ob die erforderlichen Daten in der Session vorhanden sind
        if not all(key in session for key in ['item_defs', 'code_lists', 'method_defs', 'condition_defs']):
            return jsonify({
                'status': 'error',
                'message': 'Bitte laden Sie zuerst eine ODM-Datei hoch.'
            })
        
        # Daten aus der Session abrufen
        item_defs = session.get('item_defs')
        code_lists = session.get('code_lists')
        method_defs = session.get('method_defs')
        condition_defs = session.get('condition_defs')
        
        # Debugging-Ausgaben
        print(f"Generiere {num_test_cases} Testfälle im Ordner: {user_folder}")
        
        # Testfälle generieren
        
        test_cases = generate_test_cases(item_defs, code_lists, method_defs, condition_defs, user_folder, num_test_cases)
        
        # HTML-Datei für Testfälle laden
        test_cases_html_path = os.path.join(user_folder, "test_cases.html")
        test_cases_html = ""
        if os.path.exists(test_cases_html_path):
            with open(test_cases_html_path, 'r', encoding='utf-8') as f:
                test_cases_html = f.read()
        else:
            logging.warning(f"Testfall-Datei nicht gefunden: {test_cases_html_path}")
            return jsonify({
                'status': 'error',
                'message': f'Testfälle wurden generiert, aber die HTML-Datei konnte nicht gefunden werden: {test_cases_html_path}'
            })
        
        # Aktualisiere den Pfad in der Session
        session['testcases_path'] = test_cases_html_path
        
        return jsonify({
            'status': 'success',
            'message': f'{num_test_cases} Testfälle wurden erfolgreich generiert.',
            'testCases_html': test_cases_html
        })
    except Exception as e:
        logging.error(f"Fehler beim Generieren der Testfälle: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': f'Fehler beim Generieren der Testfälle: {str(e)}'
        })