from msilib import Table
import xml.etree.ElementTree as ET
from numpy import number
from prettytable import PrettyTable
from functools import reduce
import os
import random
import datetime
import string
import re
import logging


def initialize_logging(FileName):
    # Definiere den Dateipfad zum Ordner, in dem das Protokoll gespeichert werden soll
    log_folder = os.path.join("web_Front_end", "logs")

    # Erstelle den Ordner, wenn er nicht existiert
    os.makedirs(log_folder, exist_ok=True)

    # Generiere einen eindeutigen Dateinamen für das Protokoll basierend auf dem aktuellen Zeitstempel
    logfile = os.path.join(log_folder, f"{FileName}.log")

    # Überprüfe, ob bereits ein Handler für das Root-Logger-Objekt vorhanden ist
    if not any(isinstance(handler, logging.FileHandler) for handler in logging.getLogger().handlers):
        # Konfiguriere das Logging mit dem neuen Dateinamen
        logging.basicConfig(filename=logfile, level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        print(logfile) 

    
# Funktion zum Erstellen von PrettyTable mit CSS-Klasse
def create_pretty_table(fields, class_name):
    table = PrettyTable()
    table.field_names = fields
    #table.add_autoindex ("Index")
    table.max_table_width = 90
    return table

def extract_metadata(xml_file, num_test_cases):
    try:

        tree = ET.parse(xml_file)
        root = tree.getroot()

        # Namespace
        ns = {'odm': 'http://www.cdisc.org/ns/odm/v1.3', 'xs': 'http://www.w3.org/2001/XMLSchema'}
        
        # Extrahiere information from the ODM element und GlobalVariables
        MetaData_Version = root.find('.//odm:MetaDataVersion', ns)
        odm_info = {
            'Description': root.get('Description'),
            'FileOID': root.get('FileOID'),
            'CreationDateTime': root.get('CreationDateTime'),
            'ODMVersion': root.get('ODMVersion'), 
            'MetaDataVersionOID': MetaData_Version.get('OID')
        }
        
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M")
        FileOID = odm_info.get('FileOID')
        ODMFileName = f"{FileOID}_{timestamp}"
        initialize_logging(ODMFileName)

        # Extrahiere MeasurementUnits
        measurement_units = []
        for measurement_unit in root.findall('.//odm:MeasurementUnit', ns):
            symbol_translations = [
                {
                    'Language': symbol.get('{http://www.w3.org/XML/1998/namespace}lang'),
                    'Text': symbol.text
                } for symbol in measurement_unit.findall('./odm:Symbol/odm:TranslatedText', ns)
            ]

            measurement_info = {
                'OID': measurement_unit.get('OID'),
                'Name': measurement_unit.get('Name'),
                'Symbols': symbol_translations
                # Fügen Sie weitere relevante Informationen hinzu
            }
            measurement_units.append(measurement_info)
        
        # Extrahiere StudyEvents
        study_events = []
        for study_event_def in root.findall('.//odm:StudyEventDef', ns):
            study_event_info = {
                'OID': study_event_def.get('OID'),
                'Name': study_event_def.get('Name'),
                'Repeating': study_event_def.get('Repeating'),
                'Type': study_event_def.get('Type'),
                'Forms': [
                    {
                        'OrderNumber': form_ref.get('OrderNumber'),
                        'Mandatory': form_ref.get('Mandatory'),
                        'FormOID': form_ref.get('FormOID')
                    }
                    for form_ref in study_event_def.findall('./odm:FormRef', ns)
                ]
            }
            study_events.append(study_event_info)

        # Extrahiere Forms
        forms = []
        for form_def in root.findall('.//odm:FormDef', ns):
            form_info = {
                'OID': form_def.get('OID'),
                'Name': form_def.get('Name'),
                'Repeating': form_def.get('Repeating'),
                'ItemGroupRefs': [
                    {
                        'ItemGroupOID': item_group_ref.get('ItemGroupOID'),
                        'Mandatory': item_group_ref.get('Mandatory')
                    }
                    for item_group_ref in form_def.findall('./odm:ItemGroupRef', ns)
                ]
            }
            forms.append(form_info)
        
        all_form_refs = [form_ref for study_event_info in study_events for form_ref in study_event_info['Forms']]
        Forms_oid_order = [form_ref['FormOID'] for form_ref in all_form_refs]

        # Sortiere die ItemDefs basierend auf der Reihenfolge der ItemOIDs in item_oid_order
        forms = sorted(forms, key=lambda x: Forms_oid_order.index(x['OID']))

        # Extrahiere ItemGroupDef
        item_group_defs = []
        for item_group_def in root.findall('.//odm:ItemGroupDef', ns):
            forms_oid_list = [
                form_info['OID']
                for form_info in forms
                if any(item_group_ref['ItemGroupOID'] == item_group_def.get('OID') for item_group_ref in form_info['ItemGroupRefs'])
            ]

            item_group_info = {
                'OID': item_group_def.get('OID'),
                'Name': item_group_def.get('Name'),
                'Repeating': item_group_def.get('Repeating'),
                'SASDatasetName': item_group_def.get('SASDatasetName'),
                'Comment': item_group_def.get('Comment'),
                'Description': item_group_def.find('./odm:Description/odm:TranslatedText', ns).text if item_group_def.find('./odm:Description/odm:TranslatedText', ns) is not None else '-',
                'FormsOID': forms_oid_list[0] if forms_oid_list else '-',  # Verwenden Sie das erste Element oder '-' falls leer
                'ItemRefs': [
                    {
                        'OrderNumber': item_ref.get('OrderNumber'),
                        'Mandatory': item_ref.get('Mandatory'),
                        'ItemOID': item_ref.get('ItemOID'),
                        'MethodOID': item_ref.get('MethodOID'),
                        'CollectionExceptionConditionOID': item_ref.get('CollectionExceptionConditionOID') 
                    }
                    for item_ref in item_group_def.findall('./odm:ItemRef', ns)
                ],
                'Aliases': [{'Context': alias.get('Context'), 'Name': alias.get('Name')} 
                            for alias in item_group_def.findall('./odm:Alias', ns)]
                # Fügen Sie weitere relevante Informationen hinzu
            }

            item_group_defs.append(item_group_info)

        all_group_refs = [group_ref for form_info in forms for group_ref in form_info['ItemGroupRefs']]
        group_oid_order = [group_ref['ItemGroupOID'] for group_ref in all_group_refs]

        # Sortiere die ItemDefs basierend auf der Reihenfolge der ItemOIDs in item_oid_order
        item_group_defs = sorted(item_group_defs, key=lambda x: group_oid_order.index(x['OID']))


        # Extrahiere ItemDef
        item_defs = []
        for item_def in root.findall('.//odm:ItemDef', ns):
            item_info = {
                'OID': item_def.get('OID'),
                'Name': item_def.get('Name'),
                'DataType': item_def.get('DataType'),
                'SASFieldName': item_def.get('SASFieldName'),
                'Comment': item_def.get('Comment'),
                'Question': item_def.find('./odm:Question/odm:TranslatedText', ns).text,
                'Aliases': [{'Context': alias.get('Context'), 'Name': alias.get('Name')} for alias in item_def.findall('./odm:Alias', ns)],
                'ItemFormsOID': '-',
                'ItemGroupOID': '-',
                'ItemGroupOrderNumber': '-',
                'ItemGroupMandatory': '-',            
                'CodeListRef': '-',
                'ItemMethodOID': '-',
                'ItemConditionOID': '-'

            # Fügen Sie weitere relevante Informationen hinzu
            }

            # Extrahiere CodeListRef, wenn vorhanden
            code_list_ref = item_def.find('./odm:CodeListRef', ns)
            if code_list_ref is not None:
                item_info['CodeListRef'] = code_list_ref.get('CodeListOID', '-')

            # Extrahiere MeasurementUnitRef, wenn vorhanden
            measurement_unit_ref = item_def.find('./odm:MeasurementUnitRef', ns)
            if measurement_unit_ref is not None:
                item_info['MeasurementUnitRef'] = measurement_unit_ref.get('MeasurementUnitOID')

            # Extrahiere RangeChecks, wenn vorhanden
            range_checks = []
            for range_check in item_def.findall('./odm:RangeCheck', ns):
                check_info = {
                    'Comparator': range_check.get('Comparator'),
                    'SoftHard': range_check.get('SoftHard'),
                    'CheckValue': range_check.find('./odm:CheckValue', ns).text,
                    'ErrorMessage': range_check.find('./odm:ErrorMessage/odm:TranslatedText', ns).text if range_check.find('./odm:ErrorMessage/odm:TranslatedText', ns) is not None else '-'
                }
                range_checks.append(check_info)

            if range_checks:
                item_info['RangeChecks'] = range_checks
            
            item_defs.append(item_info)

        # Aktualisiere ItemDefs mit ItemGroup-Informationen
        for item_group_info in item_group_defs:
            for item_def in item_defs:
                for item_group_ref in item_group_info.get('ItemRefs', []):
                    if item_group_ref.get('ItemOID') == item_def.get('OID'):
                        item_def['ItemGroupOrderNumber'] = item_group_ref.get('OrderNumber', '-')
                        item_def['ItemGroupMandatory'] = item_group_ref.get('Mandatory', '-')
                        item_def['ItemFormsOID'] = item_group_info.get('FormsOID', '-')
                        item_def['ItemGroupOID'] = item_group_info.get('OID', '-')
                        item_def['ItemMethodOID'] = item_group_ref.get('MethodOID', '-')
                        item_def['ItemConditionOID'] = item_group_ref.get('CollectionExceptionConditionOID', '-')
        
        # Extrahiere alle ItemOIDs aus allen ItemRefs in allen Gruppen
        all_item_refs = [item_ref for group_info in item_group_defs for item_ref in group_info['ItemRefs']]
        item_oid_order = [item_ref['ItemOID'] for item_ref in all_item_refs]

        # Sortiere die ItemDefs basierend auf der Reihenfolge der ItemOIDs in item_oid_order
        item_defs = sorted(item_defs, key=lambda x: item_oid_order.index(x['OID']))

        # Extrahiere CodeLists
        code_lists = {}
        for code_list in root.findall('.//odm:CodeList', ns):
            code_list_info = {
                'OID': code_list.get('OID'),
                'Name': code_list.get('Name'),
                'DataType': code_list.get('DataType'),
                'SASFormatName': code_list.get('SASFormatName'),
                'CodeListItems': [
                        {
                            'CodedValue': item.get('CodedValue'),
                            'Decode': item.find('./odm:Decode/odm:TranslatedText', ns).text if item.find('./odm:Decode/odm:TranslatedText', ns) is not None else '-'
                        }
                        for item in code_list.findall('./odm:CodeListItem', ns)
                    ]
            }
            code_lists[code_list_info['OID']] = code_list_info

        # Extrahiere ConditionDefs
        condition_defs = []
        for condition_def in root.findall('.//odm:ConditionDef', ns):
            condition_info = {
                'OID': condition_def.get('OID'),
                'Name': condition_def.get('Name'),
                'Description': condition_def.find('./odm:Description/odm:TranslatedText', ns).text if condition_def.find('./odm:Description/odm:TranslatedText', ns) is not None else '-',
                'FormalExpression': condition_def.find('./odm:FormalExpression', ns).text if condition_def.find('./odm:FormalExpression', ns) is not None else '-'
                # Fügen Sie weitere relevante Informationen hinzu
            }
            condition_defs.append(condition_info)

        # Extrahiere MethodDefs
        method_defs = []
        for method_def in root.findall('.//odm:MethodDef', ns):
            method_info = {
                'OID': method_def.get('OID'),
                'Name': method_def.get('Name'),
                'Type': method_def.get('Type'),
                'Description': method_def.find('./odm:Description/odm:TranslatedText', ns).text if method_def.find('./odm:Description/odm:TranslatedText', ns) is not None else '-',
                'FormalExpression': method_def.find('./odm:FormalExpression', ns).text if method_def.find('./odm:FormalExpression', ns) is not None else '-'
                # Fügen Sie weitere relevante Informationen hinzu
            }
            method_defs.append(method_info)

        # Erstelle PrettyTable für Item Definitions mit CSS-Klasse

        # ........ Erstellen von PrettyTablen ................................... 
        
        # Erstelle PrettyTable für Item Definitions mit CSS-Klasse
        table_item_defs = create_pretty_table(
        ['OID', 'Name', 'DataType', 'SASFieldName', 'Comment', 'Question', 'MeasurementUnitRef', 'RangeChecks', 'ItemFormsOID', 'ItemGroupOID', 'ItemGroupOrderNumber', 'ItemGroupMandatory', 'CodeListRef', 'ItemMethodOID', 'ItemConditionOID'],
        'item-defs-table'
        ) 

        for item_def in item_defs:
            row = [item_def.get(field, '-') for field in table_item_defs.field_names]
            table_item_defs.add_row(row)

        # Erstelle PrettyTable für MethodDefs mit CSS-Klasse
        table_method_defs = create_pretty_table(
            ['OID', 'Name', 'Type', 'Description', 'FormalExpression'],
            'method-defs-table'
        )

        for method_def in method_defs:
            row = [method_def.get(field, '-') for field in table_method_defs.field_names]
            table_method_defs.add_row(row)

        # Erstelle PrettyTable für Study Events mit CSS-Klasse
        table_study_events = create_pretty_table(
            ['OID', 'Name', 'Repeating', 'Type', 'Forms'],
            'study-events-table'
        )

        for study_event_info in study_events:
            # Extrahiere Forms-Informationen in lesbare Zeichenfolge
            forms_str = "\n".join([f"OrderNumber: {form['OrderNumber']}, Mandatory: {form['Mandatory']}, FormOID: {form['FormOID']}" for form in study_event_info.get('Forms', [])])
            
            row = [study_event_info.get(field, '-') for field in table_study_events.field_names[:-1]] + [forms_str]
            table_study_events.add_row(row)

        # Erstelle PrettyTable für Forms mit CSS-Klasse
        table_forms = create_pretty_table(
            ['OID', 'Name', 'Repeating', 'ItemGroupRefs'],
            'forms-table'
        )

        for form_info in forms:
            # Extrahiere ItemGroupRefs-Informationen in lesbare Zeichenfolge
            item_group_refs_str = "\n".join([f"ItemGroupOID: {item_group_ref['ItemGroupOID']}, Mandatory: {item_group_ref['Mandatory']}" for item_group_ref in form_info.get('ItemGroupRefs', [])])

            row = [form_info.get(field, '-') for field in table_forms.field_names[:-1]] + [item_group_refs_str]
            table_forms.add_row(row)

        # Erstelle PrettyTable für Item Group Definitions mit CSS-Klasse
        table_item_group_defs = create_pretty_table(
            ['OID', 'Name', 'Repeating', 'SASDatasetName', 'Comment', 'Description', 'FormsOID', 'ItemRefs', 'Aliases'],
            'item-group-defs-table'
        )

        for item_group_info in item_group_defs:
            # Extrahiere ItemRefs-Informationen in lesbare Zeichenfolge
            item_refs_str = "\n".join([f"{{ItemOID: {item_ref['ItemOID']}, OrderNumber: {item_ref['OrderNumber']}, Mandatory: {item_ref['Mandatory']}, MethodOID: {item_ref['MethodOID']}, CollectionExceptionConditionOID: {item_ref['CollectionExceptionConditionOID']}}}" for item_ref in item_group_info.get('ItemRefs', [])])

            # Extrahiere Aliases-Informationen in lesbare Zeichenfolge
            aliases_str = "\n".join([f"Context: {alias['Context']}, Name: {alias['Name']}" for alias in item_group_info.get('Aliases', [])])

            row = [item_group_info.get(field, '-') for field in table_item_group_defs.field_names[:-2]] + [item_refs_str, aliases_str]
            table_item_group_defs.add_row(row)

        # Erstelle PrettyTable für Code Lists mit CSS-Klasse
        table_code_lists = create_pretty_table(
            ['OID', 'Name', 'DataType', 'SASFormatName', 'CodeListItems'],
            'code-lists-table'
        )

        for code_list in code_lists.values():
            row = [code_list.get(field, '-') for field in table_code_lists.field_names]
            table_code_lists.add_row(row)

        # Erstelle PrettyTable für Condition Definitions mit CSS-Klasse
        table_condition_defs = create_pretty_table(
            ['OID', 'Name', 'Description', 'FormalExpression'],
            'condition-defs-table'
        )

        for condition_def in condition_defs:
            row = [condition_def.get(field, '-') for field in table_condition_defs.field_names]
            table_condition_defs.add_row(row)

        # Erstelle PrettyTable für Condition Definitions mit CSS-Klasse
        table_measurementUnits = create_pretty_table(
            ['OID', 'Name', 'Symbols'],
            'measurementUnits-table'
        )

        for measurement_unit in measurement_units:
            row = [measurement_unit.get(field, '-') for field in table_measurementUnits.field_names]
            table_measurementUnits.add_row(row)

        # Kombiniere HTML-Strings der Tabellen
        html_content = f"""
            <html>
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    body {{
                        width: 100vw; /* Fixiert die Breite auf die volle Bildschirmbreite */
                        margin: 0; /* Entfernt den Seitenrand */
                        padding: 0; /* Entfernt das Padding */
                    }}

                    table {{
                        max-width: 100%;
                        border-collapse: collapse;
                        
                    }}

                    th, td {{
                        border: 1px solid #ddd;
                        padding: 8px;
                        text-align: left;
                        font-size: 1em; /* Dynamische Schriftgröße */
                    }}

                    th {{
                        font-weight: bold; /* Fettschrift für Tabellenüberschriften */
                    }}

                    tr {{
                        line-height: 1.5; /* Dynamische Zeilenhöhe */
                    }}

                    .table-title {{
                        font-size: 1.5em;
                        margin-top: 20px;
                    }}
                </style>
                <title>ODM Metadata Tables</title>
            </head>
            <body>
                <h1 class="table-title">ODM Information</h1>
                <table>
                    <tr>
                        <th>Attribute</th>
                        <th>Value</th>
                    </tr>
                    {"".join(f"<tr><td>{key}</td><td>{value}</td></tr>" for key, value in odm_info.items())}
                </table>

                <h1 class="table-title">Study Events (Ereignisse)</h1>
                {table_study_events.get_html_string()}

                <h1 class="table-title">Forms (Formulare)</h1>
                {table_forms.get_html_string()}

                <h1 class="table-title">Item Group Definitions (Itemgruppen)</h1>
                {table_item_group_defs.get_html_string()}

                <h1 class="table-title">Item Definitions (Items/Fragen)</h1>
                {table_item_defs.get_html_string()}

                <h1 class="table-title">Code Lists (Antwortmöglichkeiten)</h1>
                {table_code_lists.get_html_string()}

                <h1 class="table-title">Condition Definitions (Konditionen)</h1>
                {table_condition_defs.get_html_string()}

                <h1 class="table-title">Method Definitions (Berechnungsmethoden)</h1>
                {table_method_defs.get_html_string()}

                <h1 class="table-title">Measurement Units (Messeinheiten)</h1>
                {table_measurementUnits.get_html_string()}

            </body>
            </html>
        """

        # Speichere kombinierten HTML-String mit dynamisch generiertem Dateinamen
        MetaFilePath= rf"web_Front_end\generated_files\{ODMFileName}_metadata.html"
        with open(MetaFilePath, 'w', encoding='utf-8') as html_file:
            html_file.write(html_content)

    
        num_test_cases = num_test_cases  # Anzahl der gewünschten Testfälle
        generate_test_cases(item_defs, code_lists, method_defs, condition_defs, num_test_cases)
        #generate_test_cases(item_defs, num_test_cases)

    
        # Identifizieren Sie den Handler
        root_logger = logging.getLogger()
        file_handler = None
        for handler in root_logger.handlers:
            if isinstance(handler, logging.FileHandler):
                file_handler = handler
                break

        # Schließen Sie den Handler, wenn er vorhanden ist
        if file_handler:
            file_handler.close()
            root_logger.removeHandler(file_handler)
   
        return ODMFileName
    except Exception as e:
        # Fehlerbehandlung und Protokollierung von Fehlern
        logging.error(f"Fehler beim Ausfuehren des Programms: {e}", exc_info=True)
     
def generate_test_cases(item_defs, code_lists, method_defs, condition_defs, num_test_cases=1):
    
    try:
        test_cases = []

        for _ in range(num_test_cases):
            test_case = {
                'ItemGroupOID': [],
                'ItemOID': [],
                'QuestionText': [],
                'Answers-Text': [],
                'DataType': [],
                'CodedValue': [],
                'ItemMethodOID': [],
                'FormalExpressionOID': [],
                'ItemConditionOID': []
            }

            for item_def in item_defs:                                     
                test_case['ItemGroupOID'].append(item_def.get('ItemGroupOID', '-'))
                test_case['DataType'].append(item_def.get('DataType', '-'))
                test_case['ItemOID'].append(item_def.get('OID', '-'))
                test_case['QuestionText'].append(item_def.get('Question', '-'))
                test_case['ItemMethodOID'].append(item_def.get('ItemMethodOID', '-'))
                item_group_oid = item_def.get('ItemGroupOID', '-')
                item_oid = item_def.get('OID', '-')
                test_case['FormalExpressionOID'].append(f"{item_def.get('ItemFormsOID', '-')}-{item_group_oid}-{item_oid}")
            
                if item_def['ItemConditionOID'] is None: 
                    test_case['ItemConditionOID'].append(item_def.get('ItemConditionOID', '-'))

                    if item_def['CodeListRef'] != '-':
                        code_list_oid = item_def.get('CodeListRef')
                        if code_list_oid:
                            code_list_items = code_lists.get(code_list_oid, {}).get('CodeListItems', [])
                            if code_list_items:
                                random_answer = random.choice(code_list_items)
                            else:
                                random_answer = {'Decode': '-', 'CodedValue': '-'}
                        else:
                            random_answer = {'Decode': '-', 'CodedValue': '-'}

                        test_case['Answers-Text'].append(random_answer.get('Decode', '-'))
                        test_case['CodedValue'].append(random_answer.get('CodedValue', '-'))

                    elif item_def['CodeListRef'] == '-':
                        if item_def['ItemMethodOID'] is None :                    
                            if item_def['DataType'] == 'integer':
                                range_checks = item_def.get('RangeChecks', [])
                                random_answer = generate_random_number(item_def['DataType'],range_checks)
                            elif item_def['DataType'] == 'float':
                                range_checks = item_def.get('RangeChecks', [])
                                random_answer = generate_random_number(item_def['DataType'],range_checks)
                            elif item_def['DataType'] == 'text':
                                random_answer = ''.join(random.choice(string.ascii_letters) for _ in range(10))
                            elif item_def['DataType'] == 'date':
                                start_date = datetime.date(1900, 1, 1)
                                end_date = datetime.date.today()
                                random_answer = (start_date + datetime.timedelta(days=random.randint(0, (end_date - start_date).days))).isoformat()
                            elif item_def['DataType'] == 'boolean':
                                random_answer = random.choice([True, False])
                                # Set CodedValue and Answers-Text based on the boolean value
                                test_case['Answers-Text'].append(str(random_answer))
                                test_case['CodedValue'].append('1' if bool (random_answer) else '0')                   

                            if item_def['DataType'] != 'boolean':
                                test_case['Answers-Text'].append(random_answer)
                                test_case['CodedValue'].append(random_answer)
                        
                        elif item_def['ItemMethodOID'] is not None :
                            for method_def in method_defs:
                                if method_def ['OID'] == item_def ['ItemMethodOID'] :
                                    result = calculate_method_value(method_def, test_case)
                                    if result is not None:
                                        test_case['Answers-Text'].append(result)
                                        test_case['CodedValue'].append(result)
                                    elif result is None:
                                        test_case['Answers-Text'].append('Insufficient calculation !..Please check your definition..!')
                                        test_case['CodedValue'].append('Insufficient calculation !..Please check your definition..!')
                    
                elif item_def['ItemConditionOID'] is not None:
                    for condition_def in condition_defs:
                        if condition_def ['OID'] == item_def ['ItemConditionOID']:
                            result = calculate_method_value(condition_def, test_case)
                            # Condition is met 
                            if not result:
                                test_case['ItemConditionOID'].append(f"{item_def['ItemConditionOID']} Condition is met")
                                if item_def['CodeListRef'] != '-':
                                    code_list_oid = item_def.get('CodeListRef')
                                    if code_list_oid:
                                        code_list_items = code_lists.get(code_list_oid, {}).get('CodeListItems', [])
                                        if code_list_items:
                                            random_answer = random.choice(code_list_items)
                                        else:
                                            random_answer = {'Decode': '-', 'CodedValue': '-'}
                                    else:
                                        random_answer = {'Decode': '-', 'CodedValue': '-'}

                                    test_case['Answers-Text'].append(random_answer.get('Decode', '-'))
                                    test_case['CodedValue'].append(random_answer.get('CodedValue', '-'))

                                elif item_def['CodeListRef'] == '-':
                                    if item_def['ItemMethodOID'] is None :                    
                                        if item_def['DataType'] == 'integer':
                                            range_checks = item_def.get('RangeChecks', [])
                                            random_answer = generate_random_number(item_def['DataType'],range_checks)
                                        elif item_def['DataType'] == 'float':
                                            range_checks = item_def.get('RangeChecks', [])
                                            random_answer = generate_random_number(item_def['DataType'],range_checks)
                                        elif item_def['DataType'] == 'text':
                                            random_answer = ''.join(random.choice(string.ascii_letters) for _ in range(10))
                                        elif item_def['DataType'] == 'date':
                                            start_date = datetime.date(1900, 1, 1)
                                            end_date = datetime.date.today()
                                            random_answer = (start_date + datetime.timedelta(days=random.randint(0, (end_date - start_date).days))).isoformat()
                                        elif item_def['DataType'] == 'boolean':
                                            random_answer = random.choice([True, False])
                                            # Set CodedValue and Answers-Text based on the boolean value
                                            test_case['Answers-Text'].append(str(random_answer))
                                            test_case['CodedValue'].append('1' if bool (random_answer) else '0')                   

                                        if item_def['DataType'] != 'boolean':
                                            test_case['Answers-Text'].append(random_answer)
                                            test_case['CodedValue'].append(random_answer)
                                    
                                    elif item_def['ItemMethodOID'] is not None :
                                        for method_def in method_defs:
                                            if method_def ['OID'] == item_def ['ItemMethodOID'] :
                                                result = calculate_method_value(method_def, test_case)
                                                if result is not None:
                                                    test_case['Answers-Text'].append(result)
                                                    test_case['CodedValue'].append(result)
                                                elif result is None:
                                                    test_case['Answers-Text'].append('Insufficient calculation !..Please check your definition..!')
                                                    test_case['CodedValue'].append('Insufficient calculation !..Please check your definition..!')
                                else:
                                    test_case['Answers-Text'].append('-')
                                    test_case['CodedValue'].append('-')
                            # Condition is not met 
                            elif result:
                                test_case['ItemConditionOID'].append(f"{item_def['ItemConditionOID']} Condition is not met")
                                
                                test_case['Answers-Text'].append('-')
                                test_case['CodedValue'].append('-')
                            
                            elif result is None:
                                test_case['ItemConditionOID'].append(f"{item_def['ItemConditionOID']} Condition is calculated incorrectly !..Please check your definition..!")
                                
                                test_case['Answers-Text'].append('-')
                                test_case['CodedValue'].append('-')
    
            test_cases.append(test_case)
    
        for i, test_case in enumerate(test_cases, start=1):
            print(f"Testfall {i}:")
            print("ItemGroupOID\tItemOID\tQuestionText\tAnswers-Text\tDataType\tCodedValue\tFormalExpressionOID")
            
            for item_group_oid, item_oid, question, answers_text, coded_value, data_type, formal_Expression_OID in zip(
                test_case['ItemGroupOID'],
                test_case['ItemOID'],
                test_case['QuestionText'],
                test_case['Answers-Text'],
                test_case['CodedValue'],
                test_case['DataType'],
                test_case['FormalExpressionOID']
                
            ):
                print(f"{item_group_oid}\t{item_oid}\t{question}\t{answers_text}\t{coded_value}\t{data_type}\t{formal_Expression_OID}")

            print("\n")

        save_test_cases_to_html(test_cases)

        return test_cases
    
    except Exception as e:
        # Fehlerbehandlung und Protokollierung von Fehlern
        logging.error(f"Fehler beim Ausfuehren des Programms: {e}", exc_info=True)

def generate_random_integer(min_value, max_value):
    try:
        return random.randint(min_value, max_value)
    except Exception as e:
        # Handle exceptions here, you can print an error message or log the exception
        logging.error(f"Fehler beim Ausfuehren des Programms: {e}", exc_info=True)
        return None
    
def generate_random_float(min_value, max_value, decimal_places=2):
    try:
        return round(random.uniform(min_value, max_value), decimal_places)
    
    except Exception as e:
    # Handle exceptions here, you can print an error message or log the exception
        logging.error(f"Fehler beim Ausfuehren des Programms: {e}", exc_info=True)
        return None

def get_range_from_checks(range_checks, data_type):
    try:
        # Extract the minimum and maximum values from the range_checks function
        min_value = float('-inf')
        max_value = float('inf')

        for check in range_checks:
            comparator = check.get('Comparator', '')
            check_value = float(check.get('CheckValue', 0))

            if comparator == 'GE' and check_value > min_value:
                min_value = check_value
            elif comparator == 'LE' and check_value < max_value:
                max_value = check_value
            elif comparator == 'GT' and check_value >= min_value:
                min_value = check_value
            elif comparator == 'LT' and check_value <= max_value:
                max_value = check_value

        if data_type == 'integer':
            return int(min_value), int(max_value)
        elif data_type == 'float':
            return min_value, max_value
        else:
            raise ValueError("Unsupported data type. Please use 'integer' or 'float'.")
        
    except Exception as e:
    # Handle exceptions here, you can print an error message or log the exception
        logging.error(f"Fehler beim Ausfuehren des Programms: {e}", exc_info=True)
        return None

def generate_random_number(data_type='float', range_checks=None):
    try:
        if data_type == 'integer':
            generator_func = generate_random_integer
        elif data_type == 'float':
            generator_func = generate_random_float
        else:
            raise ValueError("Unsupported data type. Please use 'integer' or 'float'.")

        if  range_checks:
            # If range_checks is provided, use it
            min_range, max_range = get_range_from_checks(range_checks, data_type)
            random_answer = generator_func(min_range, max_range)

        else:
            # If range_checks is not provided, use the default range
            random_answer = generator_func(-1000, 1000)

        return random_answer
    except Exception as e:
    # Handle exceptions here, you can print an error message or log the exception
        logging.error(f"Fehler beim Ausfuehren des Programms: {e}", exc_info=True)
        return None
        
def calculate_method_value(Condition_method_def, test_case):
    try:
        # Here we split the FormalExpression into parts
        expression_parts = re.findall(r'[\w.]+|[ - ]|[+\-*/^()<>=:?!&|]', Condition_method_def.get('FormalExpression', ''))
        
        print (expression_parts)
        
        # Hier wird das Minuszeichen mit dem vorherigen und nachfolgenden Teil verbunden
        merged_parts = []
        current_part = ''

        for part in expression_parts:
            if part == '(' or part == ')':
                # '(' und ')' werden als separate Teile betrachtet
                if current_part is not None and current_part != '':
                    merged_parts.append(current_part) 
                    merged_parts.append(part)
                    current_part = ''
                else: 
                    merged_parts.append(part)
                    current_part = ''
            elif part == '-':
                # Minuszeichen wird dem vorherigen und nachfolgenden Teil zugefügt
                current_part += part
            elif part.isspace():
                # Wenn ein Leerzeichen gefunden wird, füge das aktuelle Teil zu den zusammengefügten Teilen hinzu und setze es zurück
                if current_part:
                    merged_parts.append(current_part)
                    current_part = ''
            else:
                # Füge den aktuellen Teil zu den zusammengefügten Teilen hinzu
                current_part += part

        # Füge das letzte aktuelle Teil hinzu
        if current_part:
            merged_parts.append(current_part)

        # Nun enthält merged_parts die Teile mit korrekter Zusammenführung
        print(merged_parts)

        # Here we set the values of the operands with the corresponding values from the test case
        operand_values = []

        for part in merged_parts:
            matching_value = part
            found = False
            if 'F.' in part or 'IG.' in part or 'I.' in part:
                # Iterate over ItemOID and CodedValue in parallel
                for item_oid, coded_value in zip(test_case.get('ItemOID', []), test_case.get('CodedValue', [])):
                    if part.endswith(item_oid):
                        matching_value = (coded_value)
                        found = True
                        break  # No need to continue searching once a match is found
            # Convert the value to float (if not already) and append to operand_values
            operand_values.append(matching_value)

        print (operand_values)
        
        expression_string = ' '.join(map(str, operand_values))
        print(expression_string)

        if ('isSet' in expression_string):
            numbers = [int(match.group(1)) for match in re.finditer(r'\b(\d+)\b', expression_string)]

            # Überprüfe, ob alle Zahlen nicht None sind
            if all(x is not None for x in numbers):
                result = False
                return result
            else:
                result = True
                return result

        #result = evaluate_expression(expression_string)
      
      
        python_expression = convert_conditional_expression(expression_string)
        result1 = eval(python_expression)


        result = int (result1) if isinstance(result1, bool) else result1 
        print(f"py_result:{result}")
        
        # Here we return the math_calc_expressionulated value
        logging.info(f"expression_result: {result}")
       
        return result
    
    except Exception as e:
    # Handle exceptions here, you can print an error message or log the exception
        logging.error(f"Fehler beim Ausfuehren des Programms: {e}", exc_info=True)
        return None

def convert_conditional_expression(expression):
    # Entfernen von Leerzeichen aus dem Ausdruck

    if ' in ' in expression or ' not in ' in expression:
        # Finden der Indizes von "in", "?", und ":"
        index_in = expression.find(" in ")
        index_not_in = expression.find(" not in ")
        index_question_mark = expression.find("?")
        index_colon = expression.find(":")

        # Festlegen des Index des Operators (in oder not in)
        if index_in != -1:
            index_operator = index_in
        else:
            index_operator = index_not_in

        # Teilstrings zwischen den gefundenen Indizes
        before_operator = expression[:index_operator].strip()
        operands_part = expression[index_operator + 3:index_question_mark].replace(" ", ", ")  # Operanden mit Kommas trennen
        true_part = expression[index_question_mark + 1:index_colon].strip()  # Wahrheitswert-Teil
        false_part = expression[index_colon + 1:].strip()  # Falscher Teil

        # Zusammenfügen der Teile
        expression = f"{before_operator} {'not ' if index_not_in != -1 else ''}in [{operands_part}] if {true_part} else {false_part}"

    if '!' in expression:
        expression = expression.replace("!", " not ")
    if '?' in expression:
        expression = expression.replace("?", " if ")
    if ':' in expression:
        expression = expression.replace(":", " else ")
    if 'AND' in expression or '&&' in expression :
        expression = expression.replace("AND", "and")
    if '&&' in expression :
        expression = expression.replace("&&", "and")
    if 'OR' in expression or '||' in expression :
        expression = expression.replace("OR", "or")
    if '||' in expression :
        expression = expression.replace("||", "or")
    if '^' in expression :
        expression = expression.replace("^", "**")

    #if  any(char.isalpha() for char in expression):
    #    expression = expression.replace("?", " if \"").replace(":", "\" else \"")
    #    expression += '"'

    #expression = expression.replace(" ", "")
    expression = check_and_quote(expression)
    return expression

def check_and_quote(expression):
    # Definiere eine reguläre Ausdrucksmuster, um Zahlen, Operatoren und Schlüsselwörter zu erkennen
    pattern = re.compile(r'\d+|[-+*/>=<()]|and|or|in|not\sin')

    # Ersetze alle Zeichen, die nicht in das Muster passen, durch doppelte Anführungszeichen
    result = pattern.sub(lambda x: x.group() if x.group().isdigit() else f'"{x.group()}"', expression)

    return result
   
def evaluate_expression(expr):
    try:
        # Basisfall: Wenn der Ausdruck nur aus Zahlen oder Buchstaben besteht, geben Sie ihn einfach zurück
        
        if expr.isdigit() or expr.isalpha():
            return expr
        
        # Finde die innersten Klammern und werte ihren Inhalt aus
        start = expr.rfind('(')  # Findet die letzte öffnende Klammer
        end = expr.find(')', start)  # Findet die schließende Klammer entsprechend zur letzten öffnenden Klammer
        
        if start != -1 and end != -1:  # Wenn Klammern gefunden wurden
            inner_expr = expr[start + 1:end]  # Extrahiere den Inhalt zwischen den Klammern
            result_inner = math_calc_expression(inner_expr)  # Rekursiver Aufruf für den inneren Ausdruck
            expr = expr[:start] + str(result_inner) + expr[end + 1:]  # Ersetze den inneren Ausdruck durch das Ergebnis

        elif start == -1 and end == -1:
            result = math_calc_expression(expr)
            print(result)
            return result

        # Rekursiver Aufruf für den restlichen Ausdruck
        return evaluate_expression(expr)
    except Exception as e:
    # Handle exceptions here, you can print an error message or log the exception
        logging.error(f"Fehler beim Ausfuehren des Programms: {e}", exc_info=True)
        return None

def math_calc_expression(expr):
    try:
        expr = re.findall(r'\S+', expr)

        operands = []
        operators = []

        for part in expr:
            if part in ['=', '!', '!=', '>=', '<=', '>', '<', '&&', '||', '+', '-', '*', '/', '**', '%', '<<', '>>', '&', '|', '^', '~', '==', '!=', '<>', '?','in', 'not in', 'is', 'is not', 'OR', 'AND']:
                operators.append(part)
            elif part not in ['(', ')', ' ']:
                if part.isdigit():
                    operands.append(float(part))
                else:
                    operands.append(part)
        
        result = operands[0]

        if not operators:
            print(f"Error: {'keine mathematische Operation'}")
            logging.info(f"Error: {'keine mathematische Operation'}")
            return None
        
        elif all(operator == 'OR' for operator in operators):
            # Verodern Sie alle Operanden mit dem OR-Operator
            bool_operands = [float(operand) != 0.0  for operand in operands]
            # Verodern Sie alle Operanden mit dem OR-Operator
            result = any(bool_operands)
            return int(result)
        
        elif all(operator == 'AND' for operator in operators):
            bool_operands = [float(operand) != 0.0  for operand in operands]
            # Verodern Sie alle Operanden mit dem OR-Operator
            result = all(bool_operands)
            return int(result)

        elif len(operands) <= 1 and len(operators) >= 2:
            result = 0

        elif any(operator in ['+', '-', '*', '/', '^'] for operator in operators):
            for operator, operand in zip(operators, operands[1:]):
                if operator == '+':
                    result = float(result) + float(operand)
                elif operator == '-':
                    result = float(result) - float(operand)
                elif operator == '*':
                    result = float(result) * float(operand)
                elif operator == '/':
                    # Handle division by zero
                    result = float(result) / float(operand) if float(operand) != 0 else float('inf')
                elif operator == '^':
                    result = float(result) ** float(operand)

        elif any(operator in ['>=', '?', ':', '==', '&&', '||', '>=', '<=', '>', '<', '!=', '!'] for operator in operators):
            if any(operator in ['>=', '==', '&&', '||', '>=', '<=', '>', '<', '!='] for operator in operators):
                check = logical_calc_expression(result, operands[1], operators[0])
                if len(operands) >= 4 and operands[2] is not None and operands[3] is not None:
                    if check:
                        result = operands[2]
                    else:
                        result = operands[3]
                else:
                    result = float(check)

            elif any(operator in ['?', ':'] for operator in operators):
                if operands[0]:
                    result = operands[1]
                else:
                    result = operands[2]

            elif len(operands) <= 1 and operators[0] == '!':
                operand_value = float(operands[0])
                if operand_value == 1:
                    result = False
                elif operand_value == 0:
                    result = True
                else:
                    # Handle other cases or raise an exception based on your requirements
                    logging.error(f"Unexpected value for negation: {operand_value}", exc_info=True)
                    raise ValueError(f"Unexpected value for negation: {operand_value}")
                    
                

        if isinstance(result, float):
            result = round(result, 2)

        return result

    except Exception as e:
        # Handle exceptions here, you can print an error message or log the exception
        logging.error(f"Fehler beim Ausfuehren des Programms: {e}", exc_info=True)
        return None

def logical_calc_expression(left_operand, right_operand, operator):
    # Attempt to convert to float, if it fails, handle as strings
    try: 
        try:
            left_operand_float = float(left_operand)
            right_operand_float = float(right_operand)
        except ValueError:
            left_operand_float = left_operand
            right_operand_float = right_operand

        stack = []
        if left_operand_float != '-' and right_operand_float != '-':
            if operator == '==':
                stack.append(left_operand_float == right_operand_float)
            elif operator == '!=':
                stack.append(left_operand_float != right_operand_float)
            elif operator == '&&' or operator == 'AND':
                stack.append(bool(left_operand_float) and bool(right_operand_float))
            elif operator == '||' or operator == 'OR':
                stack.append(bool(left_operand_float) or bool(right_operand_float))
            elif operator == '>=':
                stack.append(left_operand_float >= right_operand_float)
            elif operator == '<=':
                stack.append(left_operand_float <= right_operand_float)
            elif operator == '>':
                stack.append(left_operand_float > right_operand_float)
            elif operator == '<':
                stack.append(left_operand_float < right_operand_float)
        else:
            stack[0] = None

        return stack[0]
    
    except Exception as e:
    # Handle exceptions here, you can print an error message or log the exception
        logging.error(f"Fehler beim Ausfuehren des Programms: {e}", exc_info=True)
        return None

def save_test_cases_to_html(test_cases):
    try:
        with open(r"web_Front_end\generated_files\test_cases.html", "w", encoding='utf-8' ) as file:
            file.write("""
                <html>
                <head>
                    <style>
                        table {
                            width: 100%;
                            max-width: 100%;
                            border-collapse: collapse;
                        }

                        th, td {
                            border: 1px solid #ddd;
                            padding: 8px;
                            text-align: left;
                        }

                        .table-title {
                            font-size: 1.5em;
                            margin-top: 20px;
                        }
                    </style>
                    <title>ODM test cases</title>
                </head>
                <body>
            """)

            for i, test_case in enumerate(test_cases, start=1):
                counter = 1
                file.write(f"<h2 class='table-title'>Testfall {i}</h2>")
                file.write("<table>")
                file.write("<tr><th> </th><th>ItemGroupOID</th><th>ItemOID</th><th>QuestionText</th><th>Answers-Text</th><th>CodedValue</th><th>DataType</th><th>FormalExpressionOID</th><th>ItemConditionOID</th></tr>")

                for item_group_oid, item_oid, question, answers_text, coded_value, data_type, formal_expression_oid, item_condition_oid in zip(
                    test_case['ItemGroupOID'],
                    test_case['ItemOID'],
                    test_case['QuestionText'],
                    test_case['Answers-Text'],
                    test_case['CodedValue'],
                    test_case['DataType'],
                    test_case['FormalExpressionOID'],
                    test_case['ItemConditionOID']
                ):
                    file.write(f"<tr><td style='color: #999;'>{counter}</td><td>{item_group_oid}</td><td>{item_oid}</td><td>{question}</td><td>{answers_text}</td><td>{coded_value}</td><td>{data_type}</td><td>{formal_expression_oid}</td><td>{item_condition_oid}</td></tr>")
                    counter += 1
                file.write("</table>")
                file.write("<br>")

            file.write("""
                </body>
                </html>
            """)
    except Exception as e:
        # Fehlerbehandlung und Protokollierung von Fehlern
        logging.error(f"Fehler beim Ausfuehren des Programms: {e}", exc_info=True)



# Beispielaufruf
#xml_file_path = r"C:\Users\elyas\OneDrive - bwstaff\Apps\Downloads\20291_Admission M012 Patient Admission and Nutrition MaAN NCT02962726 .xml"
#xml_file_path = r"C:\Users\elyas\Downloads\Beispielprojekt_metadata.xml" #41590_Eligibility Subclinical Hypothyroidism NCT01853579
#xml_file_path = r"C:\Users\elyas\Downloads\Beispielprojekt_metadata (1).xml"
#xml_file_path = r"C:\Users\elyas\Downloads\Autologe_TPL_metadata_2023-02-07.xml"
#xml_file_path = r"C:\Users\elyas\Downloads\WHO-5_metadata.xml" #41590_Eligibility Subclinical Hypothyroidism NCT01853579 
#xml_file_path = r"C:\Users\Elyas Hussein\OneDrive - Universität Heidelberg\Elyas_Phd\Doku\ODM\WHO-5_metadata.xml" #Myelom_metadata_2023-01-09_cleaned
#xml_file_path = r"C:\Users\Elyas Hussein\OneDrive - Universität Heidelberg\Elyas_Phd\Doku\ODM\Myelom_metadata_2023-01-09_cleaned.xml" 
#xml_file_path = r"C:\Users\Elyas Hussein\OneDrive - Universität Heidelberg\Elyas_Phd\Doku\ODM\Psychosomatik Konsil Screener_metadata.xml" #
#xml_file_path = r"C:\Users\Elyas Hussein\Downloads\41590_Eligibility Subclinical Hypothyroidism NCT01853579.xml"
#xml_file_path = r"C:\Users\Elyas Hussein\Downloads\Psychosomatik_metadata.xml"
#xml_file_path = r"C:\Users\elyas\OneDrive - bwstaff\Apps\Downloads\Psychosomatik Konsil Screener_metadata.xml"

#PC-Links 
#xml_file_path = r"C:\Users\Elyas\OneDrive - Universität Heidelberg\Elyas_Phd\Doku\ODM\Psychosomatik Konsil Screener_metadata.xml" #

#extract_metadata(xml_file_path, 1 )
# Beispielaufru