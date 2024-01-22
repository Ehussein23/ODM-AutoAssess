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

        html_content_1 = read_content_from_file(r'web_Front_end\odm_metadata_tables.html')
        html_content_2 = read_content_from_file(r'web_Front_end\test_cases.html') 

    # Render the index.html template and pass the HTML contents as variables
    return render_template('index.html', html_content_1=html_content_1, html_content_2=html_content_2)

@app.route('/download_pdf', methods=['POST'])
def download_pdf():
    # Assuming extract_metadata generates html_content_1 and html_content_2
    xml_file = 'path_to_your_default_xml_file.xml'  # Provide a default XML file path
    num_test_cases = 10  # Provide a default number of test cases
    extract_metadata(xml_file, num_test_cases)

    html_content_1 = read_content_from_file(r'web_Front_end\odm_metadata_tables.html')
    html_content_2 = read_content_from_file(r'web_Front_end\test_cases.html')

    # Generate PDF using html_content_1 and html_content_2
    save_to_pdf(html_content_1, 'pdf_file_1')
    save_to_pdf(html_content_2, 'pdf_file_2')

    # Return the file for download
    return send_file('pdf_file_1.pdf', as_attachment=True)

@app.route('/download_html', methods=['POST'])
def download_html():
    xml_file = request.form['xml_file']
    num_test_cases = int(request.form['num_test_cases'])
    extract_metadata(xml_file, num_test_cases)

    html_content_1 = read_content_from_file(r'web_Front_end\odm_metadata_tables.html')
    html_content_2 = read_content_from_file(r'web_Front_end\test_cases.html') 

    # Save HTML content to file
    with open('metadata_html.html', 'w', encoding='utf-8') as file:
        file.write(html_content_1)

    with open('testcases_html.html', 'w', encoding='utf-8') as file:
        file.write(html_content_2)

    # Return the HTML file for download
    return send_file('metadata_html.html', as_attachment=True)

def save_to_pdf(html_content, pdf_name):
    options = {
        'quiet': '',
        'no-images': '',
    }
    pdfkit.from_string(html_content, f'{pdf_name}.pdf', options=options)

def read_content_from_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        content = file.read()
    return content

if __name__ == '__main__':
    app.run(debug=True)
