# Ensure the DQM directory is in the Python path
import atexit
from subprocess import Popen
import uuid
import pdfkit
from werkzeug.utils import secure_filename
from bs4 import BeautifulSoup
from docx import Document
from flask import (Flask, jsonify, render_template, render_template_string, request, send_file, session)
from docx.enum.table import WD_TABLE_ALIGNMENT

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from metadata_processing.metadata_utils import extract_metadata
from metadata_processing.file_utils import delete_all_files_in_folder




# Configuration
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'data')
ALLURE_RESULTS_FOLDER = os.path.join(BASE_DIR, 'allure-results')
ALLOWED_EXTENSIONS = {'xml'}

# Flask app initialization
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['SECRET_KEY'] = 'IMI_ODM_AUTO_ASSESS'

app.config['SESSION_COOKIE_NAME'] = 'your_unique_session_cookie_name'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Strict'
app.config['SESSION_COOKIE_SECURE'] = True  # Für HTTPS-Umgebungen empfohlen

# Global variable for the ODM file name
ODM_FILE_NAME = None

def allowed_file(filename):
    """Check if the file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_user_folder():
    """Get the folder specific to the user session."""
    user_id = session.get('user_id')
    if not user_id:
        user_id = str(uuid.uuid4())
        session['user_id'] = user_id
    
    # Erstellen der Benutzerordner
    user_folder = os.path.join(UPLOAD_FOLDER, user_id)
    os.makedirs(user_folder, exist_ok=True)
    
    # Erstellen der Log- und Allure Ergebnisordner im Benutzerordner
    log_folder = os.path.join(user_folder, 'logs')
    allure_results_folder = os.path.join(user_folder, 'allure-results')
    os.makedirs(log_folder, exist_ok=True)
    os.makedirs(allure_results_folder, exist_ok=True)
    
    return user_folder, log_folder, allure_results_folder, user_id


@app.route('/', methods=['GET', 'POST'])
def index():
    global ODM_FILE_NAME
    try:
        metadata_html = None
        testCases_html = None
        ODMFileName = None

        # Benutzerordner und zugehörige Ordner erhalten
        user_folder, log_folder, allure_results_folder, user_id = get_user_folder()
        
        delete_all_files_in_folder(user_folder)
        delete_all_files_in_folder(allure_results_folder)
        delete_all_files_in_folder(log_folder)

        if request.method == 'POST':
            if 'xml_file' not in request.files:
                return 'No file part'
            xml_file = request.files['xml_file']

            if xml_file.filename == '':
                return 'No selected file'

            if xml_file and allowed_file(xml_file.filename):
                filename = secure_filename('uploaded_ODM_file.xml')
                ODMFilePath = os.path.join(user_folder, filename)
                xml_file.save(ODMFilePath)

                num_test_cases = int(request.form['num_test_cases'])
                ODMFileName = extract_metadata(ODMFilePath, num_test_cases, user_folder)

                session['ODMFileName'] = ODMFileName

                MetaFilePath = os.path.join(user_folder, f"{ODMFileName}_metadata.html")
                metadata_html = read_content_from_file(MetaFilePath)
                testCases_html = read_content_from_file(os.path.join(user_folder, "test_cases.html"))

                combined_html_content = metadata_html + '\n' + testCases_html

                with open(os.path.join(user_folder, f"{ODMFileName}.html"), 'w', encoding='utf-8') as file:
                    file.write(combined_html_content)

        return render_template('index.html', html_content_1=metadata_html, html_content_2=testCases_html, ODMFileName=ODMFileName)
    
    except Exception as e:
        return str(e)

@app.route('/download_file', methods=['POST'])
def download_file():
    try:
        file_type = request.form['file_type']
        ODMFileName = session.get('ODMFileName')
        if not ODMFileName:
            return 'No ODM file processed for this session'
        
        # Benutzerordner und zugehörige Ordner erhalten
        user_folder, log_folder, allure_results_folder, user_id = get_user_folder()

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

@app.route('/run_selenium_tests', methods=['POST'])
def run_selenium_tests():
    try:
        user_folder, log_folder, allure_results_folder, user_id = get_user_folder()
        jest_config_path = create_jest_config(allure_results_folder, user_id)

        # Run Jest with the generated config file
        Popen(['cmd', '/c', 'start', 'cmd', '/k','npx', 'jest', '--config', jest_config_path])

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

@app.route('/run_allure_server', methods=['POST'])
def run_allure_server():
    try:
        Popen(['cmd', '/c', 'start', 'cmd', '/k', 'allure', 'serve', 'allure-results'])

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

def save_to_pdf(html_content, pdf_name):
    options = {
        "enable-local-file-access": "",
        'encoding': "UTF-8",
    }
    pdfkit.from_file(html_content, pdf_name, options=options)

def save_to_word(html_file, word_file):
    with open(html_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    soup = BeautifulSoup(html_content, 'html.parser')
    doc = Document()

    for element in soup.find_all():
        if element.name == 'p':
            doc.add_paragraph(element.text)
        elif element.name == 'h1':
            doc.add_heading(element.text, level=1)
        elif element.name == 'h2':
            doc.add_heading(element.text, level=2)
        elif element.name == 'ul' or element.name == 'ol':
            for li in element.find_all('li'):
                doc.add_paragraph(f'• {li.text}')
        elif element.name == 'table':
            table = doc.add_table(rows=1, cols=1)
            for i, tr in enumerate(element.find_all('tr')):
                cells = tr.find_all(['td', 'th'])
                if i == 0:
                    table = doc.add_table(rows=1, cols=len(cells))
                    table.style = 'Table Grid'
                    hdr_cells = table.rows[0].cells
                    for j, cell in enumerate(cells):
                        hdr_cells[j].text = cell.text.strip()
                else:
                    row = table.add_row().cells
                    for j, cell in enumerate(cells):
                        row[j].text = cell.text.strip()

    doc.save(word_file)

@app.route('/get_logs', methods=['GET'])
def get_logs():
    try:
        ODMFileName = session.get('ODMFileName')
        if not ODMFileName:
            return 'No ODM file processed for this session'
        
        user_folder, log_folder, allure_results_folder, user_id = get_user_folder()
        log_path = os.path.join(log_folder, f"{ODMFileName}.log")

        if os.path.exists(log_path):
            with open(log_path, 'r') as file:
                log_content = file.read()
            return jsonify(log_content=log_content), 200
        else:
            return jsonify(log_content="Log file not found"), 404

    except Exception as e:
        return jsonify(error=str(e)), 500

def read_content_from_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()

def delete_uploaded_file(filename):
    try:
        os.remove(filename)
    except FileNotFoundError:
        pass

def register_delete_function():
    atexit.register(delete_all_files_in_folder, UPLOAD_FOLDER)

def create_jest_config(allure_results_folder, user_id):
    jest_config_content = f"""
    module.exports = {{
        testEnvironment: 'allure-jest/node',
        testTimeout: 1000000,
        setupFilesAfterEnv: ['./jest.setup.js'],
        testEnvironmentOptions: {{
            url: "https://mdm.mi.uni-heidelberg.de/openedc/"
        }},
        reporters: [
            'default',
            ['jest-allure', {{ outputDir: '{allure_results_folder}' }}]
        ],
    }};
    """

    config_filename = f'jest.config.{user_id}.js'
    config_filepath = os.path.join(allure_results_folder, config_filename)

    with open(config_filepath, 'w') as f:
        f.write(jest_config_content)
    
    return config_filepath

if __name__ == '__main__':

    register_delete_function()
    app.run(debug=True)
