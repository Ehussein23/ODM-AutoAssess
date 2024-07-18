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

        user_folder, log_folder, allure_results_folder, user_id = get_user_folder(UPLOAD_FOLDER)
        
        delete_all_files_in_folder(user_folder)
        delete_all_files_in_folder(allure_results_folder)
        delete_all_files_in_folder(log_folder)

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

                # Konvertieren der Tabellen in HTML und markieren der FormalExpression-Zellen als bearbeitbar
                table_method_defs_html = make_editable_html(table_method_defs, ['Formal Expression'])
                table_condition_defs_html = make_editable_html(table_condition_defs, ['Formal Expression'])
                table_item_defs_html = make_editable_html(table_item_defs, ['OID'])

                # Speichern der aktualisierten Tabellen unter neuen Namen
                updated_table_method_defs = table_method_defs_html  # Annahme: Hier speichern Sie die aktualisierten Method Definitions
                updated_table_condition_defs = table_method_defs_html  # Annahme: Hier speichern Sie die aktualisierten Condition Definitions

                # Speichern der aktualisierten Tabellen unter neuen Namen (z.B. in einer Session)
                session['updated_table_method_defs'] = updated_table_method_defs
                session['updated_table_condition_defs'] = updated_table_condition_defs
                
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
        
        user_folder, log_folder, allure_results_folder, user_id = get_user_folder(UPLOAD_FOLDER)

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
        user_folder, log_folder, allure_results_folder, user_id = get_user_folder(UPLOAD_FOLDER)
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
        user_folder, log_folder, allure_results_folder, user_id = get_user_folder(UPLOAD_FOLDER)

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
        if not ODMFileName:
            return 'No ODM file processed for this session'
        
        user_folder, log_folder, allure_results_folder, user_id = get_user_folder(UPLOAD_FOLDER)
        log_path = os.path.join(log_folder, f"{ODMFileName}.log")

        if os.path.exists(log_path):
            with open(log_path, 'r') as file:
                log_content = file.read()
            return jsonify(log_content=log_content), 200
        else:
            return jsonify(log_content="Log file not found"), 404

    except Exception as e:
        return jsonify(error=str(e)), 500

"""
@main.route('/formula_editor', methods=['GET', 'POST'])
def formula_editor():
    if request.method == 'POST':
        formula = request.form['formula']

        user_folder, _, _, _ = get_user_folder()
        formula_path = os.path.join(user_folder, 'user_formula.txt')
        with open(formula_path, 'w') as f:
            f.write(formula)
        
        # Evaluate the user formula
        try:
            user_result = evaluate_expression(formula)
        except Exception as e:
            return render_template('formula_editor.html', message=f"Error evaluating user formula: {e}")
        
        # Assume tool_result is obtained from your tool's logic
        # Placeholder for demonstration
        tool_result = 68  # You need to replace this with actual tool result

        comparison_result = compare_formulas(user_result, tool_result)
        message = f"User formula result: {user_result}. Tool result: {tool_result}. Comparison result: {'Match' if comparison_result else 'Mismatch'}"

        return render_template('formula_editor.html', message=message)

    return render_template('formula_editor.html')
"""

@main.route('/update_formal_expression2', methods=['POST'])
def update_formal_expression2():
    try:
        data = request.get_json()
        tables = data.get('tables')

        """# Verarbeiten Sie die Tabellen und speichern Sie sie entsprechend
        # Zum Beispiel: speichern Sie die Daten in einer Datei oder einer Datenbank
        with open('saved_tables.json', 'w') as file:
            json.dump(tables, file, indent=4)

        with open(os.path.join(user_folder, f"{ODMFileName}.html"), 'w', encoding='utf-8') as file:
                    file.write(combined_html_content)"""

        return jsonify({"status": "success", "message": "Table data saved successfully"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@main.route('/update_formal_expression', methods=['POST'])
def update_formal_expression():
    try:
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
        elif data_format == 'html':
            print("HTML tables data:", tables)

        return jsonify({"status": "success", "message": "Table data printed successfully"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500