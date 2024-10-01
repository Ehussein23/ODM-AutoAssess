import os
import uuid
import pdfkit
import json
from prettytable import PrettyTable
from bs4 import BeautifulSoup
from docx import Document
from flask import send_file, session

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
    new_methods_coditions_folder = os.path.join(user_folder, 'NewMethods&Coditions')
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

def convert_json_to_html(json_file_path):
    """Converts a JSON file to an HTML table representation."""
    try:
        with open(json_file_path, 'r') as json_file:
            data = json.load(json_file)

        # Bestimme den Titel basierend auf dem Dateinamen
        base_name = os.path.basename(json_file_path)
        if "method" in base_name:
            title = "New Method Definitions"
        elif "condition" in base_name:
            title = "New Condition Definitions"
        else:
            title = "New Definitions"  # Fallback-Titel

        # Erstelle die HTML-Tabelle
        html_content = f"""
            <html>
            <head>
                <meta charset="UTF-8">
                <title>{title}</title>
                <style>
                    table {{
                        border-collapse: collapse;
                        width: 100%;
                    }}
                    th, td {{
                        border: 1px solid #ddd;
                        padding: 8px;
                        text-align: left;
                    }}
                    th {{
                        background-color: #f2f2f2;
                    }}
                </style>
            </head>
            <body>
                <h2>{title}</h2>
                <table>
                    <tr>
                        <th> </th>
                        <th>OID</th>
                        <th>Name</th>
                        <th>Description</th>
                        <th>Formal Expression</th>
                        <th>In Use Status</th>
                    </tr>
        """

        # Füge die Datenzeilen hinzu
        for item in data:
            html_content += f"""
                <tr>
                    <td>{item.get("Item", "")}</td>
                    <td>{item.get("OID", "")}</td>
                    <td>{item.get("Name", "")}</td>
                    <td>{item.get("Description", "")}</td>
                    <td>{item.get("FormalExpression", "")}</td>
                    <td>{item.get("InUseStatus", "")}</td>
                </tr>
            """

        html_content += """
                </table>
            </body>
            </html>
        """

        return html_content
    except Exception as e:
        return str(e)

def handle_log(log_path):
    return send_file(log_path, as_attachment=True)

def handle_all_above(file_base_path, user_folder):
    # Implement logic to gather all files and offer them as a zip file or similar
    pass  # Implement this based on your requirements

def combine_html_files(html_files, output_file_path):
    """
    Combines multiple HTML contents into a single HTML file.

    Parameters:
        html_files (list): List of paths to HTML files to combine.
        output_file_path (str): Path where the combined HTML file will be saved.

    Returns:
        str: Success message or error message.
    """
    try:
        combined_content_path = os.path.join(output_file_path, 'combined_content.html')
        
        combined_content = ""

        for html_file in html_files:
            with open(html_file, 'r', encoding='utf-8') as file:
                combined_content += file.read() + "\n"  # Adding a newline between contents

        with open(combined_content_path, 'w', encoding='utf-8') as output_file:
            output_file.write(combined_content)

        return combined_content_path  # Return the path to the combined HTML file

    except Exception as e:
        return str(e)

def convert_all_json_to_html(directory_path):
    """Converts all JSON files in a directory to HTML and combines them into one HTML file."""
    try:
        html_files = []
        combined_content = ""

        # Durchlaufe alle Dateien im Verzeichnis
        for filename in os.listdir(directory_path):
            if filename.endswith('.json'):
                json_file_path = os.path.join(directory_path, filename)
                
                # Konvertiere JSON zu HTML
                html_content = convert_json_to_html(json_file_path)
                
                # Speichern des HTML-Inhalts in einer temporären Datei
                temp_html_path = os.path.join(directory_path, f"{filename}.html")
                with open(temp_html_path, 'w', encoding='utf-8') as file:
                    file.write(html_content)
                
                html_files.append(html_content)

        # Kombiniere alle temporären HTML-Dateien in eine endgültige HTML-Datei
        if html_files:
            for html_file in html_files:
                combined_content += html_file + "\n"

            combine_html_files_path = os.path.join(directory_path, "combined_files.html")    
            with open(combine_html_files_path, 'w', encoding='utf-8') as file:
                file.write(combined_content)
            return combine_html_files_path  # Rückgabe des Pfads zur kombinierten Datei
        else:
            return 'No JSON files found in the directory.'

    except Exception as e:
        return str(e)
    
def create_dynamic_handler(file_type, option_type, user_folder, ODMFileName, log_path):
    
    handlers = {
        'onlyMetadata': lambda: handle_file_with_option(user_folder, ODMFileName,  f"{ODMFileName}_metadata", file_type),
        'MataData&TestCases': lambda: handle_file_with_option(user_folder, ODMFileName,  f"{ODMFileName}", file_type),
        'newDefinition&TestCases': lambda: handle_file_with_option(user_folder, ODMFileName, 'newDefinition&TestCases', file_type),
        'Log report': lambda: handle_log(log_path),
        'All above': lambda: handle_file_with_option(user_folder, ODMFileName, 'allFiles', file_type),
    }
    
    return handlers.get(option_type)

# def handle_file_with_option(file_base_path, ODMFileName, option_suffix, file_type):
    
#     if option_suffix == 'newDefinition&TestCases' or option_suffix == 'allFiles':
#         #newDefinitionTestCases_path = None
#         new_methods_conditions_path = os.path.join(file_base_path, 'NewMethods&coditions')
#         new_test_case_path = os.path.join(file_base_path, 'new_test_cases.html')
        
#         # Convert all JSON files to HTML and combine them
#         combined_html_path = convert_all_json_to_html(new_methods_conditions_path)
        
#         if os.path.exists(combined_html_path):
#             # Read the combined HTML content from the file
#             with open(combined_html_path, 'r', encoding='utf-8') as combined_file:
#                 new_def_html_content = combined_file.read()

#             with open(new_test_case_path, 'r', encoding='utf-8') as file:
#                 new_test_cases_content = file.read()

#             newDefinitionTestCases_html_content = new_def_html_content + new_test_cases_content
#             newDefinitionTestCases_path = os.path.join(file_base_path, 'newDefinition&TestCases.html')
           
#             # Save the combined HTML content to a file
#             with open(newDefinitionTestCases_path, 'w', encoding='utf-8') as newDefinitionTestCases:
#                 newDefinitionTestCases.write(newDefinitionTestCases_html_content)
        
#         if os.path.exists(newDefinitionTestCases_path):
           
#            MataData_TestCases_path = os.path.join(file_base_path, ODMFileName)
#            with open(f"{MataData_TestCases_path}.html", 'r', encoding='utf-8') as file:
#                 MataData_TestCases = file.read()

#            all_files_content = MataData_TestCases + newDefinitionTestCases_html_content 
#            all_files_content_path = os.path.join(file_base_path, 'allFiles.html')

#            # Save the combined HTML content to a file
#            with open(all_files_content_path, 'w', encoding='utf-8') as allFiles:
#               allFiles.write(all_files_content)

#            file_name = os.path.join(file_base_path, option_suffix)
#     else:
#         file_name = os.path.join(file_base_path, option_suffix)
#         print(file_name)
#     if file_type == 'html':
#         return send_file(f"{file_name}.html", as_attachment=True)
#     elif file_type == 'pdf':
#         pdf_name = f"{file_name}.pdf"
#         save_to_pdf(f"{file_name}.html", pdf_name)
#         return send_file(pdf_name, as_attachment=True)
#     elif file_type == 'word':
#         word_name = f"{file_name}.docx"
#         save_to_word(f"{file_name}.html", word_name)
#         return send_file(word_name, as_attachment=True)
#     return 'Invalid file type selected'



def handle_file_with_option(file_base_path, ODMFileName, option_suffix, file_type):
    try:
        if option_suffix in ['newDefinition&TestCases', 'allFiles']:
            newDefinitionTestCases_path = create_html_content(file_base_path)
            
            if newDefinitionTestCases_path and os.path.exists(newDefinitionTestCases_path):
                MataData_TestCases_path = os.path.join(file_base_path, ODMFileName)
                with open(f"{MataData_TestCases_path}.html", 'r', encoding='utf-8') as file:
                    MataData_TestCases = file.read()

                all_files_content = MataData_TestCases + open(newDefinitionTestCases_path, 'r', encoding='utf-8').read() 
                all_files_content_path = os.path.join(file_base_path, 'allFiles.html')

                # Speichere den kombinierten HTML-Inhalt in eine Datei
                with open(all_files_content_path, 'w', encoding='utf-8') as allFiles:
                    allFiles.write(all_files_content)

                file_name = os.path.join(file_base_path, option_suffix)
            else:
                return 'No HTML content generated.'

        else:
            file_name = os.path.join(file_base_path, option_suffix)
        
        if file_type == 'html':
            return send_file(f"{file_name}.html", as_attachment=True)
        elif file_type == 'pdf':
            pdf_name = f"{file_name}.pdf"
            save_to_pdf(f"{file_name}.html", pdf_name)
            return send_file(pdf_name, as_attachment=True)
        elif file_type == 'word':
            word_name = f"{file_name}.docx"
            save_to_word(f"{file_name}.html", word_name)
            return send_file(word_name, as_attachment=True)
        
        return 'Invalid file type selected.'
    except Exception as e:
        return str(e)


def create_html_content(file_base_path):
    try:
        new_methods_conditions_path = os.path.join(file_base_path, 'NewMethods&coditions')
        new_test_case_path = os.path.join(file_base_path, 'new_test_cases.html')

        # Konvertiere alle JSON-Dateien in HTML und kombiniere sie
        combined_html_path = convert_all_json_to_html(new_methods_conditions_path)

        newDefinitionTestCases_html_content = ""
        
        if os.path.exists(combined_html_path):
            with open(combined_html_path, 'r', encoding='utf-8') as combined_file:
                new_def_html_content = combined_file.read()

            if os.path.exists(new_test_case_path):
                with open(new_test_case_path, 'r', encoding='utf-8') as file:
                    new_test_cases_content = file.read()

                newDefinitionTestCases_html_content = new_def_html_content + new_test_cases_content
                
                newDefinitionTestCases_path = os.path.join(file_base_path, 'newDefinition&TestCases.html')

                # Speichere den kombinierten HTML-Inhalt in eine Datei
                with open(newDefinitionTestCases_path, 'w', encoding='utf-8') as newDefinitionTestCases:
                    newDefinitionTestCases.write(newDefinitionTestCases_html_content)

                return newDefinitionTestCases_path

        return None
    except Exception as e:
        return str(e)
