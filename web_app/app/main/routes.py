from flask import Blueprint, jsonify, render_template, render_template_string, request, send_file, session, flash, redirect, url_for
from werkzeug.utils import secure_filename
from subprocess import Popen
import os
import sys
import json
import subprocess

from bs4 import BeautifulSoup  # Import BeautifulSoup for HTML parsing

# Local imports (from within the project)
from . import main
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'metadata_processing')))
from metadata_processing.metadata_utils import extract_metadata 
from metadata_processing.recalculate_testcases_logic import recalculate_test_cases_logic
from metadata_processing.file_utils import delete_all_files_in_folder
from app.helpers.utils import make_editable_html, allowed_file, get_user_folder, read_content_from_file, create_dynamic_handler

ALLOWED_EXTENSIONS = {'xml'}
UPLOAD_FOLDER = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'data'))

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
        
        if request.method == 'POST' and 'xml_file' in request.files:
            delete_all_files_in_folder(user_folder)
            delete_all_files_in_folder(allure_results_folder)
            delete_all_files_in_folder(log_folder)
            delete_all_files_in_folder(new_methods_coditions_folder)

        session['user_folder'] = user_folder 
        session['log_folder'] = log_folder
        session['new_methods_coditions_folder'] = new_methods_coditions_folder 
        session['allure_results_folder'] = allure_results_folder 

        if request.method == 'POST':
            if 'xml_file' not in request.files:
                flash('No file part', 'error')
                return redirect(request.url)
            xml_file = request.files['xml_file']

            if xml_file.filename == '':
                flash('No selected file', 'error')
                return redirect(request.url)

            if xml_file and allowed_file(xml_file.filename, ALLOWED_EXTENSIONS):
                filename = secure_filename('uploaded_ODM_file.xml')
                ODMFilePath = os.path.join(user_folder, filename)
                xml_file.save(ODMFilePath)

                num_test_cases = int(request.form['num_test_cases'])
                ODMFileName, table_item_defs, table_condition_defs, table_method_defs = extract_metadata(ODMFilePath, num_test_cases, user_folder)

                session['ODMFileName'] = ODMFileName

                MetaFilePath = os.path.join(user_folder, f"{ODMFileName}_metadata.html")
                metadata_html = read_content_from_file(MetaFilePath)
                testCases_html = read_content_from_file(os.path.join(user_folder, "test_cases.html"))
                combined_html_content = metadata_html + '\n' + testCases_html

                table_method_defs_html = make_editable_html(table_method_defs, ['Formal Expression'])
                table_condition_defs_html = make_editable_html(table_condition_defs, ['Formal Expression'])
                table_item_defs_html = make_editable_html(table_item_defs, ['OID'])
                
                with open(os.path.join(user_folder, f"{ODMFileName}.html"), 'w', encoding='utf-8') as file:
                    file.write(combined_html_content)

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

        if not ODMFileName:
            flash('No ODM file processed for this session', 'error')
            return redirect(url_for('main.index'))

        user_folder, log_folder, allure_results_folder, new_methods_conditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)

        file_base_path = os.path.join(user_folder, ODMFileName)
        log_path = os.path.join(log_folder, f"{ODMFileName}.log")

        handler = create_dynamic_handler(file_type, option_type, user_folder, ODMFileName, log_path)
        
        if handler:
            return handler()
        flash('Invalid file type or option type selected', 'error')
        return redirect(url_for('main.index'))

    except Exception as e:
        flash(str(e), 'error')
        return redirect(url_for('main.index'))

@main.route('/run_selenium_tests', methods=['POST'])
def run_selenium_tests():
    try:
        user_folder, log_folder, allure_results_folder, new_methods_coditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)
        delete_all_files_in_folder(allure_results_folder)
        os.environ['FILE_PATH'] = user_folder
        Popen(['cmd', '/c', 'start', 'cmd', '/k','npx', 'jest'])
        
        # Subprozess ausführen
        subprocess(
            [r"C:\Program Files\nodejs\npx.cmd", 'jest'],
            cwd=r"E:\Git-Repos\DQM-Projekt\DQM",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=os.environ,  # Umgebungsvariablen des Prozesses
            text=True
        )

        # Warte auf die Ausführung und fange die Ausgabe ein
        # stdout, stderr = process.communicate()
        # # Logge die Ausgabe
        # if process.returncode == 0:
        #     print("Tests erfolgreich ausgeführt:", stdout)
        # else:
        #     print("Fehler bei der Testausführung:", stderr)

        popup_script = '''
        <script>
            var notification = document.createElement('div');
            notification.textContent = 'Selenium tests are running in a new terminal window.';
            notification.style.cssText = 'position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); padding: 20px; background-color: #4caf50; color: #fff; border-radius: 5px; box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2); z-index: 9999;';
            document.body.appendChild(notification);
            setTimeout(function() {
                document.body.removeChild(notification);
            }, 3000);
        </script>
        '''

        return render_template_string('<h1>ODM Validator</h1>' + popup_script)

    except Exception as e:
        flash(str(e), 'error')
        return redirect(url_for('main.index'))

@main.route('/run_allure_server', methods=['POST'])
def run_allure_server():
    try:
        user_folder, log_folder, allure_results_folder, new_methods_coditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)

        command = f"allure serve {allure_results_folder}"

        Popen(['cmd', '/c', 'start', 'cmd', '/k', command])

        popup_script = '''
        <script>
            var notification = document.createElement('div');
            notification.textContent = 'Test reports are executed in a new window.';
            notification.style.cssText = 'position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); padding: 20px; background-color: #4498AD; color: #fff; border-radius: 5px; box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2); z-index: 9999;';
            document.body.appendChild(notification);
            setTimeout(function() {
                document.body.removeChild(notification);
            }, 3000);
        </script>
        '''

        return render_template_string('<h1>ODM Validator</h1>' + popup_script)
    except Exception as e:
        flash(str(e), 'error')
        return redirect(url_for('main.index'))

@main.route('/get_logs', methods=['GET'])
def get_logs():
    try:
        ODMFileName = session.get('ODMFileName')
        log_folder = session.get('log_folder')

        if not ODMFileName:
            return jsonify(error='No ODM file processed for this session'), 400

        if not log_folder:
            return jsonify(error='Log folder not set for this session'), 400

        log_path = os.path.join(log_folder, f"{ODMFileName}.log")

        if os.path.exists(log_path):
            with open(log_path, 'r') as file:
                log_content = file.read()
            return jsonify(log_content=log_content), 200
        else:
            return jsonify(error="Log file not found"), 404

    except Exception as e:
        return jsonify(error=f"An unexpected error occurred: {str(e)}"), 500

@main.route('/update_formal_expression', methods=['POST'])
def update_formal_expression():
    try:
        new_methods_coditions_folder = session.get('new_methods_coditions_folder')
        data = request.get_json()
        if not data:
            return jsonify({"status": "error", "message": "Missing data"}), 400

        if 'methodTable' in data and 'conditionTable' in data:
            methodTable = data.get('methodTable')
            conditionTable = data.get('conditionTable')
            data_format = 'json'
        elif 'html' in data:
            tables = data.get('html')
            data_format = 'html'
        else:
            return jsonify({"status": "error", "message": "Missing 'methodTable', 'conditionTable', or 'html' in data"}), 400

        if data_format == 'json':
            method_table_path = os.path.join(new_methods_coditions_folder, 'method_table.json')
            condition_table_path = os.path.join(new_methods_coditions_folder, 'condition_table.json')
            with open(method_table_path, 'w', encoding='utf-8') as file:
                json.dump(methodTable, file)

            with open(condition_table_path, 'w', encoding='utf-8') as file:
                json.dump(conditionTable, file)

            return jsonify({"status": "success", "message": "Tables saved in session folder"}), 200

        elif data_format == 'html':
            print("HTML tables data:", tables)

        return jsonify({"status": "success", "message": "Table data printed successfully"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@main.route('/recalculate_test_cases', methods=['POST'])
def recalculate_test_cases():
    try:
        user_folder = session.get('user_folder')
        new_methods_coditions_folder = session.get('new_methods_coditions_folder')
        
        with open(os.path.join(new_methods_coditions_folder, 'method_table.json'), 'r', encoding='utf-8') as file:
            NewMethodTable = json.load(file)

        with open(os.path.join(new_methods_coditions_folder, 'condition_table.json'), 'r', encoding='utf-8') as file:
            NewConditionTable = json.load(file)

        with open(os.path.join(user_folder, 'test_cases.html'), 'r', encoding='utf-8') as file:
            table_testCases = file.read()

        if not all([NewMethodTable, NewConditionTable, table_testCases, user_folder]):
            return jsonify({"status": "error", "message": "Missing table data"}), 400

        new_test_cases_path = os.path.join(user_folder, "new_test_cases.html")
        
        if os.path.exists(new_test_cases_path):
            os.remove(new_test_cases_path)

        recalculate_test_cases_logic(NewMethodTable, NewConditionTable, table_testCases, user_folder)
        new_test_cases = read_content_from_file(new_test_cases_path)

        return jsonify({"status": "success", "new_test_cases_html": new_test_cases}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500