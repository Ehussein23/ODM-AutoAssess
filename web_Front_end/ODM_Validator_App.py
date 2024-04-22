from flask import Flask, render_template, request, send_file
from Analyze_ODM import extract_metadata
from docx import Document
from docx.shared import Pt
from docx.enum.table import WD_TABLE_ALIGNMENT
from bs4 import BeautifulSoup
import pdfkit

global_ODMFileName = None
app = Flask(__name__)

@app.route('/', methods=['GET', 'POST'])
def index():
    global global_ODMFileName
    try:

        metadata_html = None
        testCases_html = None
        ODMFileName = None 

        if request.method == 'POST':
            # Assuming extract_metadata generates metadata_html and testCases_html
            xml_file = request.form['xml_file']
            num_test_cases = int(request.form['num_test_cases'])
            ODMFileName = extract_metadata(xml_file, num_test_cases)

            # ODM.xml für das Selenium-Tests speichern 
            utlisFolder = 'tests\spec\utils'
            ODMFilePath = os.path.join(utlisFolder, 'temp_xml_file.xml') # hier weiter

            global_ODMFileName = ODMFileName

            MetaFilePath= rf"web_Front_end\generated_files\{ODMFileName}_metadata.html"
            metadata_html = read_content_from_file(MetaFilePath)
            testCases_html = read_content_from_file(r"web_Front_end\generated_files\test_cases.html") 

            # Kombiniere den Inhalt der HTML-Dateien
            combined_html_content = metadata_html + '\n' + testCases_html

            #combined_html_content = render_template('download_template.html', metadata_html=metadata_html, testCases_html=testCases_html)
            # HTML-Inhalt in eine Datei schreiben
            with open(rf"web_Front_end\generated_files\{ODMFileName}.html", 'w', encoding='utf-8') as file:
                file.write(combined_html_content)

        # Render the webApp.html template and pass the HTML contents as variables
        return render_template('webApp.html', html_content_1=metadata_html, html_content_2=testCases_html, ODMFileName=ODMFileName)
    
    except Exception as e:
        # Fehler behandeln  
        return str(e)

@app.route('/download_html', methods=['POST'])
def download_html():
    global global_ODMFileName
    try:
        
        # HTML-Datei als Anhang zurücksenden
        return send_file(rf"generated_files\{global_ODMFileName}.html", as_attachment=True)

    except Exception as e:
        # Fehler behandeln  
        return str(e)

@app.route('/download_pdf', methods=['POST'])
def download_pdf():
    global global_ODMFileName
    try:
       
        # PDF speichern
        pdf_name = rf"web_Front_end\generated_files\{global_ODMFileName}.pdf"
        save_to_pdf(rf"web_Front_end\generated_files\{global_ODMFileName}.html", pdf_name)

        # PDF-Datei als Anhang zurücksenden
        return send_file(rf"generated_files\{global_ODMFileName}.pdf", as_attachment=True)

    except Exception as e:
        # Fehler behandeln
        return str(e)
    
@app.route('/download_log', methods=['POST'])
def download_log():
    global global_ODMFileName
    try:

        # PDF-Datei als Anhang zurücksenden
        return send_file(rf"logs\{global_ODMFileName}.log", as_attachment=True)

    except Exception as e:
        # Fehler behandeln
        return str(e)

@app.route('/download_word', methods=['POST'])
def download_word():
    global global_ODMFileName
    try:
        # Word-Datei speichern
        word_name = rf"web_Front_end\generated_files\{global_ODMFileName}.docx"
        save_to_word(rf"web_Front_end\generated_files\{global_ODMFileName}.html", word_name)

        # Word-Datei als Anhang zurücksenden
        return send_file(rf"generated_files\{global_ODMFileName}.docx", as_attachment=True)

    except Exception as e:
        # Fehler behandeln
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


def read_content_from_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        content = file.read()
    return content

if __name__ == '__main__':
    app.run(debug=True)
