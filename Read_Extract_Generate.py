from lxml import etree
from prettytable import PrettyTable
import random
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from reportlab.lib import colors
import shutil

# Pfad zur ODM-XML-Datei
odm_file_path = r"C:\Users\Elyas Hussein\Downloads\42580_WHO-5.xml"

# XML-Datei analysieren
tree = etree.parse(odm_file_path)
root = tree.getroot()

# Namespace-Deklaration
namespaces = {"ns": "http://www.cdisc.org/ns/odm/v1.3", "xml": "http://www.w3.org/XML/1998/namespace"}

# XPath-Ausdruck, um alle deutschen Übersetzungen der Fragen zu finden
xpath_description = ".//ns:Description/ns:TranslatedText[@xml:lang='de']"
xpath_question = ".//ns:Question/ns:TranslatedText[@xml:lang='de']"

# Funktion zur rekursiven Suche nach ItemDef-Elementen und deren Informationen
def find_itemdef_info(element, parent_item_group_oid=None):
    itemdef_info = []
    for child in element:
        itemdef_data = {}

        if child.tag.endswith('ItemGroupDef'):
            item_group_oid = child.get('OID')
            parent_item_group_oid = item_group_oid

        elif child.tag.endswith('ItemDef'):
            itemdef_data['OID'] = child.get('OID')
            itemdef_data['Name'] = child.get('Name')

            # Suche nach deutscher Übersetzung der Frage
            for description in child.xpath(xpath_description, namespaces=namespaces):
                itemdef_data['Description (de)'] = description.text
            for question in child.xpath(xpath_question, namespaces=namespaces):
                itemdef_data['Question'] = question.text
            
            # Suche nach CodeListRef
            code_list_ref = child.find(".//ns:CodeListRef", namespaces=namespaces)
            if code_list_ref is not None:
                code_list_oid = code_list_ref.get('CodeListOID')
                itemdef_data['CodeListOIDRef'] = code_list_oid
           
            if parent_item_group_oid:
                itemdef_data['ItemGroupOID'] = parent_item_group_oid

            itemdef_info.append(itemdef_data)  
        itemdef_info.extend(find_itemdef_info(child, parent_item_group_oid))

    return itemdef_info

# Rufe die rekursive Funktion auf, um alle ItemDef-Informationen zu finden
all_itemdef_info = find_itemdef_info(root)


# Erstellen Sie ein leeres Wörterbuch, um die Daten zu speichern
data_dict = {}

# XPath-Ausdruck, um alle `CodeList`-Elemente zu finden
xpath_codelists = ".//ns:CodeList"

# Durchlaufe alle `CodeList`-Elemente
for codelist in root.findall(xpath_codelists, namespaces=namespaces):
    codelist_oid = codelist.get("OID")
    
    # Erstellen Sie eine leere Liste, um `CodeListItem`-Daten zu speichern
    code_list_items = []
    
    # XPath-Ausdruck, um die `CodeListItem`-Elemente unter dieser `CodeList` zu finden
    xpath_codelist_items = "./ns:CodeListItem"
    
    # Durchlaufe alle `CodeListItem`-Elemente unter dieser `CodeList`
    for codeitem in codelist.findall(xpath_codelist_items, namespaces=namespaces):
        code_value = codeitem.get("CodedValue")
        
        # Finden Sie den Text der übersetzten Antwort für diese `CodeListItem`
        answer_text = codeitem.find(".//ns:TranslatedText[@xml:lang='de']", namespaces=namespaces).text
        
        # Fügen Sie die `CodeListItem`-Daten zur Liste hinzu
        code_list_items.append({"Antwort-Text (Deutsch)": answer_text, "CodedValue": code_value })
    
    # Fügen Sie die `CodeList`-Daten zum Wörterbuch hinzu
    data_dict[codelist_oid] = code_list_items

# Erstelle eine Liste von Tabellen
question_tables = {}

# Durchlaufe alle gefundenen ItemDef-Informationen
for itemdef_data in all_itemdef_info:
    current_item_group_oid = itemdef_data.get('ItemGroupOID', '')
    current_item_def_oid = itemdef_data['OID']
    current_question = itemdef_data.get('Question', 'Nicht verfügbar')

    if current_question not in question_tables:
        code_list_oid_ref = itemdef_data.get('CodeListOIDRef', 'Nicht verfügbar')
        table = PrettyTable()
        table.field_names = ["ItemGroup-OID", "ItemDef-OID", "Frage", "CodeListOIDRef", "Antwort-Text (Deutsch)", "CodedValue"]
        table.add_row([current_item_group_oid, current_item_def_oid, current_question, code_list_oid_ref, "", ""])
        question_tables[current_question] = table

    table = question_tables[current_question]

    code_list_oid_ref = itemdef_data.get('CodeListOIDRef', 'Nicht verfügbar')
    if code_list_oid_ref in data_dict:
        code_list_items = data_dict[code_list_oid_ref]
        first_row = True
        for item in code_list_items:
            if first_row:
                table.add_row(["", "", "", "", item['Antwort-Text (Deutsch)'], item['CodedValue']])
                first_row = False
            else:
                table.add_row(["", "", "", "", item['Antwort-Text (Deutsch)'], item['CodedValue']])

# Drucke die einzelnen Tabellen
for question, table in question_tables.items():
    print("Tabelle für die Frage:", question)
    print(table)  # Starte den Tabellenausdruck ab der zweiten Zeile, um die leere erste Zeile zu entfernen
    print()


# Erstellen Sie eine HTML-Datei und öffnen Sie sie zum Schreiben
html_filename = "ODM_question_tables.html"
with open(html_filename, "w", encoding="utf-8") as html_file:
    # Schreiben Sie den HTML-Header und den Tabellenstil
    html_file.write("<html>\n<head>\n<title>Tabellen</title>\n")
    html_file.write("<style>")
    html_file.write("table { border-collapse: collapse; width: 100%; }")
    html_file.write("th, td { border: 1px solid #dddddd; text-align: left; padding: 8px; }")
    html_file.write("tr:nth-child(even) { background-color: #f2f2f2; }")
    html_file.write("</style>")
    html_file.write("</head>\n<body>\n")
    
    # Schreiben Sie die Tabellen in die HTML-Datei
    for question, table in question_tables.items():
        html_file.write(f"<h2>Tabelle für die Frage: {question}</h2>\n")
        # Fügen Sie den Tabellenstil zur Tabelle hinzu
        table_html = table.get_html_string()
        html_file.write(table_html.replace("<table>", "<table style='border-collapse: collapse; width: 100%;'>"))
        html_file.write("\n")
    
    # Schließen Sie den HTML-Body und das HTML-Dokument
    html_file.write("</body>\n</html>\n")

print(f"Die Tabellen wurden in '{html_filename}' mit einem Tabellenstil gespeichert.")


# Annahme: test_cases_count ist die Anzahl der gewünschten Testfälle
test_cases_count = int(input("Geben Sie die Anzahl der gewünschten Testfälle ein: "))

# Erstellen Sie ein Dictionary, um die Testfall zu speichern
results = {}

# Iterieren Sie durch die Testfälle
for test_case_index in range(1, test_cases_count + 1):
    test_case = f"Testfall {test_case_index}"
    test_case_data = {}
    total_score = 0  # Gesamtscore für den Testfall
    
    # Iterieren Sie durch die gefundenen Fragen
    for question, table in question_tables.items():
        # Holen Sie die Liste der Antworten und ihre entsprechenden Codewerte für diese Frage
        answer_start = table.field_names.index("Antwort-Text (Deutsch)")
        coded_value_start = table.field_names.index("CodedValue")
        answers = [row[answer_start] for row in table._rows if row[answer_start]]
        coded_values = [int(row[coded_value_start]) for row in table._rows if row[answer_start]]
        
        # Wählen Sie zufällig eine Antwort für diese Frage für den Testfall aus
        random_answer_index = random.randint(0, len(answers) - 1)
        selected_answer = answers[random_answer_index]
        selected_coded_value = coded_values[random_answer_index]
        
        # Berechnen Sie den Score für diese Frage und addieren Sie ihn zum Gesamtscore
        question_score = selected_coded_value * 4
        total_score += question_score
        
        # Speichern Sie die ausgewählte Antwort, ihren Codewert und Score für diese Frage
        test_case_data[question] = {"Answer": selected_answer, "CodedValue": selected_coded_value, "Score": question_score}
    
    # Fügen Sie die Testfalldaten mit ihren ausgewählten Antworten und Gesamtscore zur Ergebnisliste hinzu
    results[test_case] = {"Results": test_case_data, "TotalScore": total_score}

# Drucken Sie die Tabellen für jeden Testfall
for test_case, test_case_data in results.items():
    total_score = test_case_data["TotalScore"]
    print(f"{test_case}, Gesamtscore: {total_score}")
    
    result_table = PrettyTable()
    result_table.field_names = ["Frage", "Antwort", "CodedValue", "Score"]

    # Iterieren Sie durch die ausgewählten Antworten und Scores des Testfalls
    for question, answer_data in test_case_data["Results"].items():
        answer = answer_data["Answer"]
        coded_value = answer_data["CodedValue"]
        score = answer_data["Score"]
        
        # Fügen Sie die Daten zur Ergebnistabelle hinzu
        result_table.add_row([question, answer, coded_value, score])

    print(result_table)
    print()



# Erstellen Sie eine Liste von Tabellen, eine für jeden Testfall
tables = []

for test_case, test_case_data in results.items():
    total_score = test_case_data["TotalScore"]
    result_table = PrettyTable()
    result_table.field_names = ["Frage", "Antwort", "CodedValue", "Score"]

    # Iterieren Sie durch die ausgewählten Antworten und Scores des Testfalls
    for question, answer_data in test_case_data["Results"].items():
        answer = answer_data["Answer"]
        coded_value = answer_data["CodedValue"]
        score = answer_data["Score"]

        # Fügen Sie die Daten zur Ergebnistabelle hinzu
        result_table.add_row([question, answer, coded_value, score])

    # Erstellen Sie eine Tabelle für den aktuellen Testfall
    table_data = [result_table.field_names] + result_table.get_string().split('\n')[1:]
    table = Table(table_data)

    # Stil der Tabelle festlegen
    style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ])
    table.setStyle(style)

    # Fügen Sie die Tabelle zur Liste der Tabellen hinzu
    tables.append(table)

# Erstellen Sie ein PDF-Dokument, das die Tabellen enthält
doc = SimpleDocTemplate("Created_Test_Case.html", pagesize=letter)
doc.build(tables)

# Erstellen Sie eine HTML-Datei und öffnen Sie sie zum Schreiben
html_filename = "Created_Test_Case.html"
with open(html_filename, "w", encoding="utf-8") as html_file:
    # Schreiben Sie den HTML-Header
    html_file.write("<html>\n<head>\n<title>Test Results</title>\n</head>\n<body>\n")
    
    # Schreiben Sie die Ergebnisse in die HTML-Datei
    for test_case, test_case_data in results.items():
        total_score = test_case_data["TotalScore"]
        html_file.write(f"<h1>{test_case}, Gesamtscore: {total_score}</h1>\n")
        html_file.write("<table border='1'>\n")
        html_file.write("<tr><th>Frage</th><th>Antwort</th><th>CodedValue</th><th>Score</th></tr>\n")

        for question, answer_data in test_case_data["Results"].items():
            answer = answer_data["Answer"]
            coded_value = answer_data["CodedValue"]
            score = answer_data["Score"]

            html_file.write(f"<tr><td>{question}</td><td>{answer}</td><td>{coded_value}</td><td>{score}</td></tr>\n")

        html_file.write("</table>\n")
    
    # Schließen Sie den HTML-Body und das HTML-Dokument
    html_file.write("</body>\n</html>\n")

print(f"Die Ergebnisse wurden in '{html_filename}' gespeichert.")

# Laden Sie den Inhalt der ersten HTML-Datei (Fragen)
with open("ODM_question_tables.html", "r", encoding="utf-8") as html_file_1:
    questions_html = html_file_1.read()

# Laden Sie den Inhalt der zweiten HTML-Datei (Testfälle)
with open("Created_Test_Case.html", "r", encoding="utf-8") as html_file_2:
    Created_Test_Case_html = html_file_2.read()

"""# Erstellen Sie eine HTML-Datei und öffnen Sie sie zum Schreiben
combined_html_filename = "Gesamt_Testbericht.html"
with open(combined_html_filename, "w", encoding="utf-8") as combined_html_file:
    # Schreiben Sie den HTML-Header für die kombinierte Datei
    combined_html_file.write("<html>\n<head>\n<title>Kombinierte Tabellen</title>\n</head>\n<body>\n")
    
    # Schreiben Sie zuerst die Tabellen für Fragen
    combined_html_file.write("<h1>Fragen</h1>\n")
    combined_html_file.write(questions_html)
    
    # Schreiben Sie dann die Tabellen für Testfälle
    combined_html_file.write("<h1>Testfälle</h1>\n")
    combined_html_file.write(Created_Test_Case_html)
    
    # Schließen Sie den HTML-Body und das HTML-Dokument
    combined_html_file.write("</body>\n</html>\n")

print(f"Die kombinierten Tabellen wurden in '{combined_html_filename}' gespeichert.")
"""
shutil.move("Created_Test_Case.html", "TestReports/Created_Test_Case.html")
shutil.move("ODM_question_tables.html", "TestReports/ODM_question_tables.html")
