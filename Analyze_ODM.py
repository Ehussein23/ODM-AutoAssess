import xml.etree.ElementTree as ET
from prettytable import PrettyTable
import itertools
import random
import datetime
import string

import random
import datetime
import string

def generate_test_cases(item_defs, code_lists, num_test_cases=1):
    test_cases = []

    for _ in range(num_test_cases):
        # Für jeden Testfall wird eine zufällige Antwort für jede Frage ausgewählt
        test_case = {
            'ItemGroupOID': [],
            'ItemOID': [],
            'QuestionText': [],
            'Answers-Text': [],
            'DataType': [],
            'CodedValue': [],
            'FormalExpressionOID': []
        }

        for item_def in item_defs:
            test_case['ItemGroupOID'].append(item_def.get('ItemGroupOID', '-'))
            test_case['DataType'].append(item_def.get('DataType', '-'))
            test_case['ItemOID'].append(item_def.get('OID', '-'))
            test_case['QuestionText'].append(item_def.get('Question', '-'))
            
            # das muss angepasst werden, da es nicht immer die Expression OID gelich ist ..................................!!!
            item_group_oid = item_def.get('ItemGroupOID', '-')
            item_oid = item_def.get('OID', '-')
            test_case['FormalExpressionOID'].append(f"{item_def.get('ItemFormsOID', '-')}-{item_group_oid}-{item_oid}")
            #####################################################################################################################

            if item_def['CodeListRef'] == '-':
                # Ohne CodeListRef: Generiere zufällige Antwort basierend auf Datentyp und RangeChecks
                if item_def['DataType'] == 'integer':
                    random_answer = random.randint(0, 100)  # Beispiel: Zufällige Ganzzahl zwischen 0 und 100
                elif item_def['DataType'] == 'float':
                    random_answer = round(random.uniform(0, 100), 2)  # Beispiel: Zufällige Fließkommazahl zwischen 0 und 100
                elif item_def['DataType'] == 'text':
                    random_answer = ''.join(random.choice(string.ascii_letters) for _ in range(10))  # Beispiel: Zufälliger Text
                elif item_def['DataType'] == 'boolean':
                    # Beispiel: Zufällige Auswahl zwischen True und False
                    random_answer = random.choice([True, False])
                elif item_def['DataType'] == 'date':
                    # Beispiel: Zufälliges Datum zwischen 2000-01-01 und dem aktuellen Datum
                    start_date = datetime.date(1900, 1, 1)
                    end_date = datetime.date.today()
                    random_answer = (start_date + datetime.timedelta(days=random.randint(0, (end_date - start_date).days))).isoformat()

                # Nutzen Sie random_answer für die weiteren Verarbeitungen
                test_case['Answers-Text'].append(str(random_answer))
                test_case['CodedValue'].append(str(random_answer))
                
            else:
                # Mit CodeListRef: Zufällige Auswahl einer Antwort aus CodeListItems
                code_list_oid = item_def.get('CodeListRef')
                if code_list_oid:
                    code_list_items = code_lists.get(code_list_oid, {}).get('CodeListItems', [])
                    if code_list_items:
                        random_answer = random.choice(code_list_items)
                    else:
                        random_answer = {'Decode': '-', 'CodedValue': '-'}
                else:
                    random_answer = {'Decode': '-', 'CodedValue': '-'}

                # Nutzen Sie random_answer für die weiteren Verarbeitungen
                test_case['Answers-Text'].append(random_answer.get('Decode', '-'))
                test_case['CodedValue'].append(random_answer.get('CodedValue', '-'))

        test_cases.append(test_case)

    return test_cases




def extract_metadata(xml_file):
    tree = ET.parse(xml_file)
    root = tree.getroot()

    # Namespace
    ns = {'odm': 'http://www.cdisc.org/ns/odm/v1.3', 'xs': 'http://www.w3.org/2001/XMLSchema'}

    # Funktion zum Erstellen von PrettyTable mit CSS-Klasse
    def create_pretty_table(fields, class_name):
        table = PrettyTable()
        table.field_names = fields
        return table
    
    # Extrahiere information from the ODM element und GlobalVariables
    MetaData_Version = root.find('.//odm:MetaDataVersion', ns)
    odm_info = {
        'Description': root.get('Description'),
        'FileOID': root.get('FileOID'),
        'CreationDateTime': root.get('CreationDateTime'),
        'ODMVersion': root.get('ODMVersion'),
        'MetaDataVersionOID': MetaData_Version.get('OID')
    }
    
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
            <style>
                table {{
                    width: 100%;
                    border-collapse: collapse;
                }}

                th, td {{
                    border: 1px solid #ddd;
                    padding: 8px;
                    text-align: left;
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

    # Speichere kombinierten HTML-String
    with open('odm_metadata_tables.html', 'w', encoding='utf-8') as html_file:
        html_file.write(html_content)

   
    num_test_cases = 5  # Anzahl der gewünschten Testfälle
    test_cases = generate_test_cases(item_defs, code_lists, num_test_cases)     
    

    # Zeige die generierten Testfälle an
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



# Beispielaufruf
#xml_file_path = r"C:\Users\elyas\OneDrive - bwstaff\Apps\Downloads\20291_Admission M012 Patient Admission and Nutrition MaAN NCT02962726 .xml"
xml_file_path = r"C:\Users\elyas\Downloads\Beispielprojekt_metadata.xml" #41590_Eligibility Subclinical Hypothyroidism NCT01853579
#xml_file_path = r"C:\Users\elyas\Downloads\WHO-5_metadata.xml" #41590_Eligibility Subclinical Hypothyroidism NCT01853579
#xml_file_path = r"C:\Users\Elyas Hussein\Downloads\41590_Eligibility Subclinical Hypothyroidism NCT01853579.xml"
#xml_file_path = r"C:\Users\Elyas Hussein\Downloads\Psychosomatik_metadata.xml"
#xml_file_path = r"C:\Users\Elyas Hussein\Downloads\Psychosomatik Konsil Screener_metadata.xml"
extract_metadata(xml_file_path)
# Beispielaufruf