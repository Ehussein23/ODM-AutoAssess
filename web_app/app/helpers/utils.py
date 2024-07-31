import os
import uuid
import pdfkit
from prettytable import PrettyTable
from bs4 import BeautifulSoup
from docx import Document
from flask import session

def allowed_file(filename, allowed_extensions):
    """Check if the file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

def get_user_folder(base_folder):
    """Get the folder specific to the user session."""
    user_id = session.get('user_id')
    if not user_id:
        user_id = str(uuid.uuid4())
        session['user_id'] = user_id
    
    user_folder = os.path.join(base_folder, user_id)
    os.makedirs(user_folder, exist_ok=True)
    log_folder = os.path.join(user_folder, 'logs')
    allure_results_folder = os.path.join(user_folder, 'allure-results')
    new_methods_coditions_folder = os.path.join(user_folder, 'NewMethods&coditions')
    os.makedirs(log_folder, exist_ok=True)
    os.makedirs(allure_results_folder, exist_ok=True)
    os.makedirs(new_methods_coditions_folder, exist_ok=True)

    
    return user_folder, log_folder, allure_results_folder, new_methods_coditions_folder, user_id

def read_content_from_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()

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


def compare_formulas(user_result, tool_result):
    """ Function to compare user-defined formula result with the tool's result """
    return user_result == tool_result

def make_editable_html(pretty_table, editable_columns):
    html = pretty_table.get_html_string(attributes={'class': 'table'})
    soup = BeautifulSoup(html, 'html.parser')
    
    # Get column indices for editable columns
    header_row = soup.find('tr')
    headers = {th.text.strip(): i for i, th in enumerate(header_row.find_all('th'))}
    
    for row in soup.find_all('tr')[1:]:  # Skip the header row
        cells = row.find_all('td')
        for col in editable_columns:
            if col in headers:
                cell = cells[headers[col]]
                cell['class'] = cell.get('class', []) + ['editable']
                cell['data-column'] = col

    return str(soup)