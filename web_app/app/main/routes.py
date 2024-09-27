from flask import Blueprint, jsonify, render_template, render_template_string, request, send_file, session
from werkzeug.utils import secure_filename
from subprocess import Popen
import os
import sys
import json  
    
from bs4 import BeautifulSoup  # Import BeautifulSoup for HTML parsing


# Local imports (from within the project)
from . import main
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'metadata_processing')))
from metadata_processing.metadata_utils import extract_metadata 
from metadata_processing.recalculate_testcases_logic import recalculate_test_cases_logic
from metadata_processing.file_utils import delete_all_files_in_folder
from app.helpers.utils import make_editable_html, save_to_pdf, save_to_word, allowed_file, get_user_folder, read_content_from_file

ALLOWED_EXTENSIONS = {'xml'}
UPLOAD_FOLDER =os.path.abspath( os.path.join(os.path.dirname(__file__), '..', '..', '..', 'data'))

#main = Blueprint('main', __name__)

@main.route('/', methods=['GET', 'POST'])
def index():
    """
    Index route for the ODM Validator.

    GET: Renders the index.html template with metadata and test cases content.
    POST: Handles file upload, metadata extraction, and file processing.

    Returns:
        Rendered HTML template with metadata and test cases content.
    """
    try:
        metadata_html = None
        testCases_html = None
        ODMFileName = None
        table_method_defs_html = None
        table_condition_defs_html = None
        table_item_defs_html = None
    
        user_folder, log_folder, allure_results_folder, new_methods_coditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)
        
        delete_all_files_in_folder(user_folder)
        delete_all_files_in_folder(allure_results_folder)
        delete_all_files_in_folder(log_folder)
        delete_all_files_in_folder(new_methods_coditions_folder)

        session['user_folder'] = user_folder 
        session['log_folder'] = log_folder
        session['new_methods_coditions_folder'] = new_methods_coditions_folder 

        if request.method == 'POST':
            if 'xml_file' not in request.files:
                return 'No file part'
            xml_file = request.files['xml_file']

            if xml_file.filename == '':
                return 'No selected file'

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

                #session['test_cases.html'] = testCases_html

                # Konvertieren der Tabellen in HTML und markieren der FormalExpression-Zellen als bearbeitbar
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
        return str(e)

@main.route('/download_file', methods=['POST'])
def download_file():
    """
    Endpoint to handle file downloads based on file_type.

    Returns:
        File download response based on the requested file_type.
    """
    try:
        file_type = request.form['file_type']
        ODMFileName = session.get('ODMFileName')
        if not ODMFileName:
            return 'No ODM file processed for this session'
        
        user_folder, log_folder, allure_results_folder, new_methods_coditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)

        file_base_path = os.path.join(user_folder, ODMFileName)
        log_path = os.path.join(log_folder, f"{ODMFileName}.log")

        if file_type == 'html':
            return send_file(f"{file_base_path}.html", as_attachment=True)
        elif file_type == 'pdf':
            pdf_name = f"{file_base_path}.pdf"
            save_to_pdf(f"{file_base_path}.html", pdf_name)
            return send_file(pdf_name, as_attachment=True)
        elif file_type == 'word':
            word_name = f"{file_base_path}.docx"
            save_to_word(f"{file_base_path}.html", word_name)
            return send_file(word_name, as_attachment=True)
        elif file_type == 'onlyMetaDataPdf':
            pdf_name = f"{file_base_path}_metadata.pdf"
            save_to_pdf(f"{file_base_path}_metadata.html", pdf_name)
            return send_file(pdf_name, as_attachment=True)
        elif file_type == 'onlyMetaDataWord':
            word_name = f"{file_base_path}_metadata.docx"
            save_to_word(f"{file_base_path}_metadata.html", word_name)
            return send_file(word_name, as_attachment=True)
        elif file_type == 'log':
            return send_file(log_path, as_attachment=True)
        else:
            return 'Invalid file type selected'
    except Exception as e:
        return str(e)

@main.route('/run_selenium_tests', methods=['POST'])
def run_selenium_tests():
    """
    Endpoint to initiate and run Selenium tests.

    Returns:
        Rendered HTML with a popup script notifying the tests are running.
    """
    try:
        user_folder, log_folder, allure_results_folder, new_methods_coditions_folder, user_id = get_user_folder(UPLOAD_FOLDER)
        os.environ['FILE_PATH'] = user_folder
        Popen(['cmd', '/c', 'start', 'cmd', '/k','npx', 'jest'])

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
        return str(e)

@main.route('/run_allure_server', methods=['POST'])
def run_allure_server():
    """
    Endpoint to start Allure server for test reports.

    Returns:
        Rendered HTML with a popup script notifying the server is started.
    """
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
        return str(e)

@main.route('/get_logs', methods=['GET'])
def get_logs():
    """
    Endpoint to retrieve logs for the processed ODM file.

    Returns:
        JSON response with log content or error message.
    """
    try:
        ODMFileName = session.get('ODMFileName')
        log_folder = session.get('log_folder')

        if not ODMFileName:
            return jsonify(error='No ODM file processed for this session'), 400

        if not log_folder:
            return jsonify(error='Log folder not set for this session'), 400

        log_path = os.path.join(log_folder, f"{ODMFileName}.log")

        print(log_path)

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
        print (new_methods_coditions_folder)
        data = request.get_json()
        if not data:
            return jsonify({"status": "error", "message": "Missing data"}), 400

        # Check if 'methodTable' and 'conditionTable' are in data
        if 'methodTable' in data and 'conditionTable' in data:
            methodTable = data.get('methodTable')
            conditionTable = data.get('conditionTable')
            data_format = 'json'
        elif 'html' in data:
            tables = data.get('html')
            data_format = 'html'
        else:
            return jsonify({"status": "error", "message": "Missing 'methodTable', 'conditionTable', or 'html' in data"}), 400

        # Print the tables data to console based on the format
        if data_format == 'json':
            print("Method Table data:", methodTable)
            print("Condition Table data:", conditionTable)

            # Store the tables in the session
            #session['NewMethodTable'] = methodTable
            #session['NewConditionTable'] = conditionTable

            # Save the tables in the session folder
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
        # Holen Sie die bestehenden Tabellen aus der Session oder aus dem Speicherort, wo sie gespeichert sind

        user_folder = session.get('user_folder')
        new_methods_coditions_folder = session.get('new_methods_coditions_folder')
        
        with open(os.path.join(new_methods_coditions_folder, 'method_table.json'), 'r', encoding='utf-8') as file:
            NewMethodTable = json.load(file)

        with open(os.path.join(new_methods_coditions_folder, 'condition_table.json'), 'r', encoding='utf-8') as file:
            NewConditionTable = json.load(file)

        with open(os.path.join(user_folder, 'test_cases.html'), 'r', encoding='utf-8') as file:
            table_testCases = file.read()

        print("RE Method Table data:", NewMethodTable)
        print("RE Condition Table data:", NewConditionTable)
        print("RE table_testCases:", table_testCases)
        
        if not all([NewMethodTable, NewConditionTable, table_testCases, user_folder]):
            return jsonify({"status": "error", "message": "Missing table data"}), 400



        new_test_cases_path = os.path.join(user_folder, "new_test_cases.html")
        
         # Überprüfen, ob die Datei existiert
        if os.path.exists(new_test_cases_path):
            # Wenn die Datei existiert, lösche sie
            os.remove(new_test_cases_path)
            print(f"Die Datei {new_test_cases_path} wurde gelöscht.")

        # Logic for recalculating test cases
        recalculate_test_cases_logic(NewMethodTable, NewConditionTable, table_testCases, user_folder)
        new_test_cases = read_content_from_file(new_test_cases_path)

        print(new_test_cases)


        return jsonify({"status": "success", "new_test_cases_html": new_test_cases}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    
@main.route('/validate_expression', methods=['POST'])
def validate_expression():
    data = request.get_json()
    expression = data.get('expression')
    
    # Verwende deine existierende Validierungslogik oder eine neue Logik zur Syntaxprüfung
    if is_valid_expression(expression):
        return jsonify({"valid": True})
    else:
        return jsonify({"valid": False, "error": "Invalid syntax"})
    
def is_valid_expression(expression):
    # Deine Validierungslogik hier
    if "IF" in expression and "THEN" not in expression:
        return False, "Fehlendes 'THEN' nach 'IF'"
    return True, None