import atexit
import os
import subprocess
import sys
import pdfkit

# Sicherstellen, dass das Verzeichnis DQM im Python-Pfad ist
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from metadata_processing.metadata_utils import extract_metadata
from metadata_processing.file_utils import delete_all_files_in_folder
from bs4 import BeautifulSoup
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Pt
from flask import (Flask, jsonify, redirect, render_template,
                   render_template_string, request, send_file, url_for)
from werkzeug.utils import secure_filename

global_ODMFileName = None

# Konfigurieren Sie die Pfade
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'data')  # Der Ordner für hochgeladene Dateien
LOG_FOLDER = os.path.join(UPLOAD_FOLDER, 'logs')
ALLURE_RESULTS_FOLDER = os.path.join(BASE_DIR, 'allure-results')  # Der Ordner für Testresultate
ALLOWED_EXTENSIONS = {'xml'}  # Erlaubte Dateierweiterungen

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['ALLURE_RESULTS_FOLDER'] = ALLURE_RESULTS_FOLDER

def allowed_file(filename):
    # Überprüfen, ob die Dateierweiterung erlaubt ist
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/', methods=['GET', 'POST'])
def index():
    global global_ODMFileName
    global UPLOAD_FOLDER
    try:

        metadata_html = None
        testCases_html = None
        ODMFileName = None 
        delete_all_files_in_folder(UPLOAD_FOLDER)
        delete_all_files_in_folder(ALLURE_RESULTS_FOLDER)

        if request.method == 'POST':
            # Assuming extract_metadata generates metadata_html and testCases_html
            #xml_file = request.form['xml_file']
           
            if 'xml_file' not in request.files:
                return 'No file part'
            xml_file = request.files['xml_file']

            if xml_file.filename == '':
                return 'No selected file'

            if xml_file and allowed_file(xml_file.filename):
                # Speichern der hochgeladenen Datei
                filename = 'uploaded_ODM_file.xml'
                filename = secure_filename(filename)

                ODMFilePath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                xml_file.save(ODMFilePath)

                num_test_cases = int(request.form['num_test_cases'])
                ODMFileName = extract_metadata(ODMFilePath, num_test_cases)

                if global_ODMFileName:
                    delete_uploaded_file(os.path.join(app.config['UPLOAD_FOLDER'], global_ODMFileName))

                global_ODMFileName = ODMFileName

                MetaFilePath= rf"{UPLOAD_FOLDER}\{ODMFileName}_metadata.html"
                metadata_html = read_content_from_file(MetaFilePath)
                testCases_html = read_content_from_file(rf"{UPLOAD_FOLDER}\test_cases.html") 

                # Kombiniere den Inhalt der HTML-Dateien
                combined_html_content = metadata_html + '\n' + testCases_html

                #combined_html_content = render_template('download_template.html', metadata_html=metadata_html, testCases_html=testCases_html)
                # HTML-Inhalt in eine Datei schreiben
                with open(rf"{UPLOAD_FOLDER}\{ODMFileName}.html", 'w', encoding='utf-8') as file:
                    file.write(combined_html_content)

                # Laden des Log-Files
                #log_file_path = rf" \data\logs\{ODMFileName}.log"
                #log_file = read_content_from_file(log_file_path)   

        # Render the webApp.html template and pass the HTML contents as variables
        return render_template('index.html', html_content_1=metadata_html, html_content_2=testCases_html, ODMFileName=ODMFileName)
    
    except Exception as e:
        # Fehler behandeln  
        return str(e)
    
@app.route('/download_file', methods=['POST'])
def download_file():
    global global_ODMFileName
    try:
        file_type = request.form['file_type']

        if file_type == 'html':
            # HTML-Datei als Anhang zurücksenden
            return send_file(rf"{global_ODMFileName}.html", as_attachment=True)
        elif file_type == 'pdf':
            # PDF speichern
            pdf_name = rf"{UPLOAD_FOLDER}\{global_ODMFileName}.pdf"
            save_to_pdf(rf" {UPLOAD_FOLDER}\{global_ODMFileName}.html", pdf_name)
            # PDF-Datei als Anhang zurücksenden
            return send_file(rf"{UPLOAD_FOLDER}\{global_ODMFileName}.pdf", as_attachment=True)
        elif file_type == 'word':
            # Word-Datei speichern
            word_name = rf" {UPLOAD_FOLDER}\{global_ODMFileName}.docx"
            save_to_word(rf" {UPLOAD_FOLDER}\{global_ODMFileName}.html", word_name)
            # Word-Datei als Anhang zurücksenden
            return send_file(rf"{UPLOAD_FOLDER}\{global_ODMFileName}.docx", as_attachment=True)
        elif file_type == 'onlyMetaDataPdf':
            # PDF speichern
            pdf_name = rf" {UPLOAD_FOLDER}\{global_ODMFileName}_metadata.pdf"
            save_to_pdf(rf" {UPLOAD_FOLDER}\{global_ODMFileName}_metadata.html", pdf_name)
            # PDF-Datei als Anhang zurücksenden
            return send_file(rf"{UPLOAD_FOLDER}\{global_ODMFileName}_metadata.pdf", as_attachment=True)     
        elif file_type == 'onlyMetaDataWord':             # Word-Datei speichern
            word_name = rf" {UPLOAD_FOLDER}\{global_ODMFileName}_metadata.docx"
            save_to_word(rf" {UPLOAD_FOLDER}\{global_ODMFileName}_metadata.html", word_name)
            # Word-Datei als Anhang zurücksenden
            return send_file(rf" {UPLOAD_FOLDER}\{global_ODMFileName}_metadata.docx", as_attachment=True)        
        elif file_type == 'log':
            # Logdatei als Anhang zurücksenden
            return send_file(rf"{LOG_FOLDER}\{global_ODMFileName}.log", as_attachment=True)
        else:
            return 'Invalid file type selected'
    except Exception as e:
        # Fehler behandeln
        return str(e)

@app.route('/run_selenium_tests', methods=['POST'])
def run_selenium_tests():
    try:
        # Führe den Befehl "npx jest" in einem neuen Terminal aus
        subprocess.Popen(['cmd', '/c', 'start', 'cmd', '/k', 'npx', 'jest'])

        # JavaScript-Code, um das Popup anzuzeigen
        popup_script = '''
        <script>
            // Benachrichtigung erstellen
            var notification = document.createElement('div');
            notification.textContent = 'Selenium tests are running in a new terminal window.';
            notification.style.cssText = 'position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); padding: 20px; background-color: #4caf50; color: #fff; border-radius: 5px; box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2); z-index: 9999;';

            // Benachrichtigung zum Dokument hinzufügen
            document.body.appendChild(notification);

            // Nach 3 Sekunden die Benachrichtigung ausblenden
            setTimeout(function() {
                document.body.removeChild(notification);
            }, 3000);
        </script>
        '''

        # HTML-Code, um das Popup anzuzeigen
        return render_template_string('<hx>ODM Validator</hx>' + popup_script)

    except Exception as e:
        # Fehlerbehandlung, falls ein Fehler auftritt
        return str(e)
    
@app.route('/run_allure_server', methods=['POST'])
def run_allure_server():
    try:
        # Allure serve command ausführen und die Befehlsausgabe erfassen
        subprocess.Popen(['cmd', '/c', 'start', 'cmd', '/k','allure', 'serve', 'allure-results'])
        # JavaScript-Code, um das Popup anzuzeigen
        popup_script = '''
        <script>
            // Benachrichtigung erstellen
            var notification = document.createElement('div');
            notification.textContent = 'Test reports are executed in a new window.';
            notification.style.cssText = 'position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); padding: 20px; background-color: #4498AD; color: #fff; border-radius: 5px; box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2); z-index: 9999;';

            // Benachrichtigung zum Dokument hinzufügen
            document.body.appendChild(notification);

            // Nach 3 Sekunden die Benachrichtigung ausblenden
            setTimeout(function() {
                document.body.removeChild(notification);
            }, 3000);
        </script>
        '''

        # HTML-Code, um das Popup anzuzeigen
        return render_template_string('<hx>ODM Validator</hx>' + popup_script)
    except Exception as e:
        # Fehlerbehandlung, falls ein Fehler auftritt
        return str(e)

def save_to_pdf(html_content, pdf_name):
    options = {
        "enable-local-file-access": "",
        'encoding': "UTF-8",
    }
    # Verwende pdfkit ohne manuelle Konfiguration
    pdfkit.from_file(html_content, pdf_name, options=options)

def save_to_word(html_file, word_file):
    # Öffnen und lesen Sie den HTML-Dateiinhalt
    with open(html_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    # Analysieren Sie den HTML-Inhalt mit BeautifulSoup
    soup = BeautifulSoup(html_content, 'html.parser')

    # Erstellen Sie ein neues Word-Dokument
    doc = Document()

    # Durchlaufen Sie jedes HTML-Element und konvertieren Sie es entsprechend
    for element in soup.find_all():
        if element.name == 'p':
            # Fügen Sie Textabsätze hinzu
            doc.add_paragraph(element.text)
        elif element.name == 'h1':
            # Fügen Sie Überschriften der ersten Ebene hinzu
            doc.add_heading(element.text, level=1)
        elif element.name == 'h2':
            # Fügen Sie Überschriften der zweiten Ebene hinzu
            doc.add_heading(element.text, level=2)
        elif element.name == 'ul' or element.name == 'ol':
            # Fügen Sie Listen hinzu
            for li in element.find_all('li'):
                doc.add_paragraph(f'• {li.text}')
        elif element.name == 'table':
            # Fügen Sie Tabellen hinzu
            table = doc.add_table(rows=1, cols=1)  # Erstellen Sie eine leere Tabelle
            for i, tr in enumerate(element.find_all('tr')):
                cells = tr.find_all(['td', 'th'])
                if i == 0:
                    # Fügen Sie Tabellenüberschriften hinzu
                    table = doc.add_table(rows=1, cols=len(cells))
                    table.style = 'Table Grid'  # Ändern Sie den Stil der Tabelle
                    hdr_cells = table.rows[0].cells
                    for j, cell in enumerate(cells):
                        hdr_cells[j].text = cell.text.strip()
                else:
                    # Fügen Sie Zeilen zur Tabelle hinzu
                    row = table.add_row().cells
                    for j, cell in enumerate(cells):
                        row[j].text = cell.text.strip()

    # Speichern Sie das Word-Dokument
    doc.save(word_file)

@app.route('/get_logs', methods=['GET'])
def get_logs():
    try:
        # Sicherer Pfad zum Log-Ordner
        log_file_path = os.path.join("{UPLOAD_FOLDER}", "logs", f"{global_ODMFileName}.log")

        # Laden des Log-Files
        if os.path.exists(log_file_path):
            with open(log_file_path, 'r') as file:
                log_content = file.read()
            return jsonify(log_content=log_content), 200
        else:
            return jsonify(log_content="Log file not found"), 404

    except Exception as e:
        # Fehler behandeln
        return jsonify(error=str(e)), 500
    
def read_content_from_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        content = file.read()
    return content

def delete_uploaded_file(filename):
    # Funktion zum Löschen der hochgeladenen Datei
    try:
        os.remove(filename)
    except FileNotFoundError:
        pass
# Funktion zum Registrieren der Löschfunktion beim Beenden der Anwendung
def register_delete_function():
    atexit.register(delete_all_files_in_folder, UPLOAD_FOLDER)

if __name__ == '__main__':
    register_delete_function()
    app.run(debug=True)
