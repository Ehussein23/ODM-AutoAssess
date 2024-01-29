from flask import Flask, render_template, request, send_file
from Analyze_ODM import extract_metadata
import pdfkit
import os

app = Flask(__name__)

@app.route('/', methods=['GET', 'POST'])
def index():

    html_content_1 = None
    html_content_2 = None

    if request.method == 'POST':
        # Assuming extract_metadata generates html_content_1 and html_content_2
        xml_file = request.form['xml_file']
        num_test_cases = int(request.form['num_test_cases'])
        extract_metadata(xml_file, num_test_cases)

        html_content_1 = read_content_from_file(r"web_Front_end\templates\ODM_metadata_tables.html")
        html_content_2 = read_content_from_file(r"web_Front_end\templates\test_cases.html") 

    # Render the index.html template and pass the HTML contents as variables
    return render_template('index.html', html_content_1=html_content_1, html_content_2=html_content_2)

@app.route('/download_html', methods=['POST'])
def download_html():
    try:
        # Pfade zu den HTML-Dateien
        html_content_1 = read_content_from_file(r"web_Front_end\templates\ODM_metadata_tables.html")
        html_content_2 = read_content_from_file(r"web_Front_end\templates\test_cases.html") 

        # Kombiniere den Inhalt der HTML-Dateien
        combined_html_content = html_content_1 + '\n' + html_content_2

        # HTML-Inhalt in eine Datei schreiben
        with open(r"web_Front_end\templates\ODM_Validator.html", 'w', encoding='utf-8') as file:
            file.write(combined_html_content)

        # HTML-Datei als Anhang zurücksenden
        return send_file(r"E:\Git-Repos\DQM-Projekt\DQM\web_Front_end\templates\ODM_Validator.html", as_attachment=True)

    except Exception as e:
        # Fehler behandeln
        return str(e)

@app.route('/download_pdf', methods=['POST'])
def download_pdf():
    try:
        # Pfade zu den HTML-Dateien
        html_content_1 = read_content_from_file(r"web_Front_end\templates\ODM_metadata_tables.html")
        html_content_2 = read_content_from_file(r"web_Front_end\templates\test_cases.html") 

        # Kombiniere den Inhalt der HTML-Dateien
        combined_html_content = html_content_1 + '\n' + html_content_2

        # PDF speichern
        pdf_name = 'PDF_ODM_Validator.pdf'
        save_to_pdf(combined_html_content, pdf_name)

        # Pfad zur PDF-Datei
        pdf_path = os.path.join("E:", "Git-Repos", "DQM-Projekt", "DQM", "web_Front_end", "templates", pdf_name)

        # PDF-Datei als Anhang zurücksenden
        return send_file(pdf_path, as_attachment=True)

    except Exception as e:
        # Fehler behandeln
        return str(e)


def save_to_pdf(html_content, pdf_name):
    options = {
        'quiet': '',
        'no-images': '',
    }
    # Verwende pdfkit ohne manuelle Konfiguration
    pdfkit.from_file(html_content, pdf_name, options=options)

def read_content_from_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        content = file.read()
    return content

if __name__ == '__main__':
    app.run(debug=True)
