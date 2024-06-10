import datetime
import logging
import os
import random
import re
import string
import xml.etree.ElementTree as ET
from ast import Not
from asyncio.windows_events import NULL
from functools import reduce
#from msilib import Table
#from uu import Error

from colorama import Fore, Style
from numpy import number
from prettytable import PrettyTable
from sympy import exp

# Global definierte Variable
keywords_and_operators = {"undefined", "isSet", "itemSet", "allItemsSet","countItemsSet", "meanOfItemsSet", "calcOfItemsSet","if", "else", "or",
                            '!', '!=', '>=', '<=', '>', '<', '&&', '||', '+', '-', '*', '/', '**',  "OR", "AND", "not", "not in", "in", 
                            '%', '<<', '>>', '&', '|', '^', '~', '==', '!=', '<>', '?','in', 'not in', "and", '(', ')', '=', 'is', 'is not'}


def initialize_logging(FileName):
    # Definiere den Dateipfad zum Ordner, in dem das Protokoll gespeichert werden soll
    log_folder = os.path.join("web_Front_end", "logs")

    # Erstelle den Ordner, wenn er nicht existiert
    os.makedirs(log_folder, exist_ok=True)

    # Loesche alle vorhandenen Logdateien im Ordner
    delete_all_files_in_folder(log_folder)

    # Generiere einen eindeutigen Dateinamen fuer das Protokoll basierend auf dem aktuellen Zeitstempel
    logfile = os.path.join(log_folder, f"{FileName}.log")

    # Ueberpruefe, ob bereits ein Handler fuer das Root-Logger-Objekt vorhanden ist
    if not any(isinstance(handler, logging.FileHandler) for handler in logging.getLogger().handlers):
        # Konfiguriere das Logging mit dem neuen Dateinamen
        logging.basicConfig(filename=logfile, level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        print(logfile) 
 
# Funktion zum Erstellen einer PrettyTable
def create_pretty_table(fields, class_name):
    table = PrettyTable()
    table.field_names = [''] + fields
    table.max_table_width = 100  # Setzen Sie die maximale Breite auf 100
    return table

# Funktion zum Hinzufuegen von Daten zu einer PrettyTable
def add_data_to_table(table, fields, data):
    for idx, row_data in enumerate(data, start=1):
        row = [idx] + [row_data.get(field, '-') for field in fields]
        table.add_row(row)

def delete_all_files_in_folder(folder_path):
    # Loesche alle vorhandenen Dateien im Ordner
    for file in os.listdir(folder_path):
        file_path = os.path.join(folder_path, file)
        if os.path.isfile(file_path):
            os.remove(file_path)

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
                # Fuegen Sie weitere relevante Informationen hinzu
            }
            measurement_units.append(measurement_info)
        
        protocol_info = []
        for protocol in root.findall('.//odm:Protocol', ns):
            study_event_ref_info = []
            for study_event_ref in protocol.findall('./odm:StudyEventRef', ns):
                study_event_ref_info.append({
                    'StudyEventOID': study_event_ref.get('StudyEventOID'),
                    'Mandatory': study_event_ref.get('Mandatory')
                })
            protocol_info.append({'study_event_ref_info': study_event_ref_info})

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
                        'FormOID': form_ref.get('FormOID'),
                        'OrderNumber': form_ref.get('OrderNumber'),
                        'Mandatory': form_ref.get('Mandatory'),
                        'CollectionExceptionConditionOID' : form_ref.get('CollectionExceptionConditionOID')
                        
                    }
                    for form_ref in study_event_def.findall('./odm:FormRef', ns)
                ]
            }
            study_events.append(study_event_info)

        # Extrahiere alle StudyEventOIDs aus protocol_info
        protocol_study_oid_order = [study_event['StudyEventOID'] for study_event_info in protocol_info 
                                    for study_event in study_event_info['study_event_ref_info']]

        # Sortiere study_events basierend auf der Reihenfolge der StudyEventOIDs in protocol_study_oid_order
        study_events = sorted(study_events, key=lambda x: protocol_study_oid_order.index(x['OID']))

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
                        'OrderNumber': item_group_ref.get('OrderNumber'),
                        'Mandatory': item_group_ref.get('Mandatory'),
                        'CollectionExceptionConditionOID': item_group_ref.get('CollectionExceptionConditionOID')
                    }
                    for item_group_ref in form_def.findall('./odm:ItemGroupRef', ns)
                ]
            }
            forms.append(form_info)
        
        all_form_refs = [form_ref for study_event_info in study_events for form_ref in study_event_info['Forms']]
        Forms_oid_order = [form_ref['FormOID'] for form_ref in all_form_refs]

        # Sortiere die FormsDefs basierend auf der Reihenfolge der ItemOIDs in item_oid_order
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
                # Fuegen Sie weitere relevante Informationen hinzu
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
                #'SASFieldName': item_def.get('SASFieldName'),
                'Comment': item_def.get('Comment'),
                'Question': item_def.find('./odm:Question/odm:TranslatedText', ns).text,
                'Aliases': [{'Context': alias.get('Context'), 'Name': alias.get('Name')} for alias in item_def.findall('./odm:Alias', ns)],
                'StudyEventOID': '-',
                'FormsOID': '-',
                'GroupOID': '-',
                'GroupOrderNumber': '-',
                'Mandatory': '-',            
                'CodeListRef': None,
                'MethodOID': '-',
                'ConditionOID': '-',
                'GroupConditionOID': None,
                'FormConditionOID': None

            # Fuegen Sie weitere relevante Informationen hinzu
            }

            # Extrahiere CodeListRef, wenn vorhanden
            code_list_ref = item_def.find('./odm:CodeListRef', ns)
            if code_list_ref is not None :
                item_info['CodeListRef'] = code_list_ref.get('CodeListOID')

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
                        item_def['GroupOrderNumber'] = item_group_ref.get('OrderNumber', '-')
                        item_def['Mandatory'] = item_group_ref.get('Mandatory', '-')
                        item_def['FormsOID'] = item_group_info.get('FormsOID', '-')
                        item_def['GroupOID'] = item_group_info.get('OID', '-')
                        item_def['MethodOID'] = item_group_ref.get('MethodOID', '-')
                        item_def['ConditionOID'] = item_group_ref.get('CollectionExceptionConditionOID', '-')
        
        # StudyEventOID zu den Igems hinzufuegen
        for study_event_info in study_events:
             for item_def in item_defs:
                 for form_ref in study_event_info.get('Forms', []):
                    if form_ref.get('FormOID') == item_def.get('FormsOID'):
                        item_def['StudyEventOID'] = study_event_info.get('OID')
        
        # Codition von Form-ebene auf Item-uebertragen 
        for study_event_info in study_events:
            for item_def in item_defs:
                for forms_ref in study_event_info.get('Forms', []):
                    if forms_ref.get('FormOID') == item_def.get('FormsOID') and forms_ref.get('CollectionExceptionConditionOID') is not None:
                        item_def['FormConditionOID'] = forms_ref.get('CollectionExceptionConditionOID')
        
        # Codition von Group-ebene auf Item-uebertragen 
        for form in forms:
            for item_def in item_defs:
                for group_ref in form.get('ItemGroupRefs', []):
                    if group_ref.get('ItemGroupOID') == item_def.get('GroupOID') and group_ref.get('CollectionExceptionConditionOID') is not None:
                        item_def['GroupConditionOID'] = group_ref.get('CollectionExceptionConditionOID')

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
                    ],
                'InUseStatus': '-'
            }
            code_lists[code_list_info['OID']] = code_list_info
        
        item_code_list_oids = []
        for item_def in item_defs:
            code_list_ref = item_def.get('CodeListRef')
            if code_list_ref is not None:
                item_code_list_oids.append(code_list_ref)

        for oid, code_list_info in code_lists.items():
            if oid in item_code_list_oids:
                code_list_info['InUseStatus'] = 'Used'
            else:
                code_list_info['InUseStatus'] = 'Unused.!!'

        # Extrahiere ConditionDefs
        condition_defs = []
        for condition_def in root.findall('.//odm:ConditionDef', ns):
            condition_info = {
                'OID': condition_def.get('OID'),
                'Name': condition_def.get('Name'),
                'Description': condition_def.find('./odm:Description/odm:TranslatedText', ns).text if condition_def.find('./odm:Description/odm:TranslatedText', ns) is not None else '-',
                'FormalExpression': condition_def.find('./odm:FormalExpression', ns).text if condition_def.find('./odm:FormalExpression', ns) is not None else '-',
                # Fuegen Sie weitere relevante Informationen hinzu
                'InUseStatus': '-'
            }
            condition_defs.append(condition_info)

        condition_oids = []
        for item_def in item_defs:
            condition_oids.append(item_def.get('ConditionOID'))
            condition_oids.append(item_def.get('FormConditionOID'))
            condition_oids.append(item_def.get('GroupConditionOID'))

        for condition_info in condition_defs:
            if condition_info['OID'] in condition_oids:
                condition_info['InUseStatus'] = 'Used'
            elif condition_info['OID'] not in condition_oids:
                condition_info['InUseStatus'] = 'Unused.!!'

        # Entfernen Sie moegliche Duplikate und leere Eintraege
        condition_oids = list(filter(None, set(condition_oids)))

        # Extrahiere MethodDefs
        method_defs = []
        for method_def in root.findall('.//odm:MethodDef', ns):
            method_info = {
                'OID': method_def.get('OID'),
                'Name': method_def.get('Name'),
                'Type': method_def.get('Type'),
                'Description': method_def.find('./odm:Description/odm:TranslatedText', ns).text if method_def.find('./odm:Description/odm:TranslatedText', ns) is not None else '-',
                'FormalExpression': method_def.find('./odm:FormalExpression', ns).text if method_def.find('./odm:FormalExpression', ns) is not None else '-',
                'InUseStatus': '-'
                # Fuegen Sie weitere relevante Informationen hinzu
            }
            method_defs.append(method_info)

        method_oids = []
        for item_def in item_defs:
            method_oids.append(item_def.get('MethodOID'))

        for method_info in method_defs:
            if method_info['OID'] in method_oids:
                method_info['InUseStatus'] = 'Used'
            elif method_info['OID'] not in method_oids:
                method_info['InUseStatus'] = 'Unused.!!'

        # ........ Erstellen von PrettyTablen ................................... 
        
        # Erstellen Sie PrettyTables fuer jede Datenkategorie
        fields_item_defs = ['OID', 'Name', 'DataType', 'Question', 'MeasurementUnitRef', 'RangeChecks', 'FormsOID', 'GroupOID', 'Mandatory', 'CodeListRef', 'MethodOID', 'ConditionOID', 'GroupConditionOID','FormConditionOID']
        table_item_defs = create_pretty_table(fields_item_defs, 'item-defs-table')
        table_item_defs.field_names[table_item_defs.field_names.index('MeasurementUnitRef')] = 'Measurement Unit Ref'     
        table_item_defs.field_names[table_item_defs.field_names.index('RangeChecks')] = 'Range Checks'     
        table_item_defs.field_names[table_item_defs.field_names.index('FormsOID')] = 'Forms OID'     
        table_item_defs.field_names[table_item_defs.field_names.index('GroupOID')] = 'Group OID'     
        table_item_defs.field_names[table_item_defs.field_names.index('CodeListRef')] = 'Code List Ref'     
        table_item_defs.field_names[table_item_defs.field_names.index('MethodOID')] = 'Method OID'     
        table_item_defs.field_names[table_item_defs.field_names.index('GroupConditionOID')] = 'Group Condition OID'     
        table_item_defs.field_names[table_item_defs.field_names.index('FormConditionOID')] = 'Form Condition OID'     
        table_item_defs.field_names[table_item_defs.field_names.index('ConditionOID')] = 'Item Condition OID'      
        add_data_to_table(table_item_defs, fields_item_defs, item_defs)

        fields_method_defs = ['OID', 'Name', 'Type', 'Description', 'FormalExpression', 'InUseStatus']
        table_method_defs = create_pretty_table(fields_method_defs, 'method-defs-table')
        table_method_defs.field_names[table_method_defs.field_names.index('FormalExpression')] = 'Formal Expression'     
        table_method_defs.field_names[table_method_defs.field_names.index('InUseStatus')] = 'In Use Status'     
        add_data_to_table(table_method_defs, fields_method_defs, method_defs)

        fields_study_events = ['OID', 'Name', 'Repeating', 'Type', 'Forms']
        table_study_events = create_pretty_table(fields_study_events, 'study-events-table')
        add_data_to_table(table_study_events, fields_study_events, study_events)

        fields_forms = ['OID', 'Name', 'Repeating', 'ItemGroupRefs']
        table_forms = create_pretty_table(fields_forms, 'forms-table')
        table_forms.field_names[table_forms.field_names.index('ItemGroupRefs')] = 'Item Group Refs'     
        add_data_to_table(table_forms, fields_forms, forms)

        fields_item_group_defs = ['OID', 'Name', 'Repeating', 'Comment', 'Description', 'FormsOID', 'ItemRefs', 'Aliases']
        table_item_group_defs = create_pretty_table(fields_item_group_defs, 'item-group-defs-table')
        table_item_group_defs.field_names[table_item_group_defs.field_names.index('FormsOID')] = 'Forms OID'     
        table_item_group_defs.field_names[table_item_group_defs.field_names.index('ItemRefs')] = 'Item Refs'     
        add_data_to_table(table_item_group_defs, fields_item_group_defs, item_group_defs)

        fields_code_lists = ['OID', 'Name', 'DataType', 'CodeListItems', 'InUseStatus']
        table_code_lists = create_pretty_table(fields_code_lists, 'code-lists-table')
        table_code_lists.field_names[table_code_lists.field_names.index('InUseStatus')] = 'In Use Status'
        table_code_lists.field_names[table_code_lists.field_names.index('CodeListItems')] = 'Code List Items'
        add_data_to_table(table_code_lists, fields_code_lists, code_lists.values())

        fields_condition_defs = ['OID', 'Name', 'Description', 'FormalExpression', 'InUseStatus']
        table_condition_defs = create_pretty_table(fields_condition_defs, 'condition-defs-table')
        table_condition_defs.field_names[table_condition_defs.field_names.index('FormalExpression')] = 'Formal Expression'     
        table_condition_defs.field_names[table_condition_defs.field_names.index('InUseStatus')] = 'In Use Status'
        add_data_to_table(table_condition_defs, fields_condition_defs, condition_defs)

        fields_measurement_units = ['OID', 'Name', 'Symbols']
        table_measurement_units = create_pretty_table(fields_measurement_units, 'measurement-units-table')
        add_data_to_table(table_measurement_units, fields_measurement_units, measurement_units)

        # Kombinieren Sie HTML-Strings der Tabellen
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
                        font-size: 1em; /* Dynamische Schriftgroeße */
                    }}

                    th {{
                        font-weight: bold; /* Fettschrift fuer Tabellenueberschriften */
                    }}

                    tr {{
                        line-height: 1.5; /* Dynamische Zeilenhoehe */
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

                <h1 class="table-title">Code Lists (Antwortmoeglichkeiten)</h1>
                {table_code_lists.get_html_string()}

                <h1 class="table-title">Condition Definitions (Konditionen)</h1>
                {table_condition_defs.get_html_string()}

                <h1 class="table-title">Method Definitions (Berechnungsmethoden)</h1>
                {table_method_defs.get_html_string()}

                <h1 class="table-title">Measurement Units (Messeinheiten)</h1>
                {table_measurement_units.get_html_string()}

            </body>
            </html>
        """

        # All FIles loeschen
        #folder_path = os.path.join("web_Front_end", "generated_files")
        #delete_all_files_in_folder(folder_path)

        # Speichere kombinierten HTML-String mit dynamisch generiertem Dateinamen
        MetaFilePath= rf"web_Front_end\generated_files\{ODMFileName}_metadata.html"
        with open(MetaFilePath, 'w', encoding='utf-8') as html_file:
            html_file.write(html_content)

    
        num_test_cases = num_test_cases  # Anzahl der gewuenschten Testfaelle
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

        for i in range(1, num_test_cases + 1):
            test_case = []
            logging.info(f"......................... Testcase {i} ...............................")

            # Initialisiere eine leere Liste fuer die Reihenfolge der Item-Definitionen
            item_oid_order = []
            # Liste fuer Items, bei denen ConditionOID None ist
            items_with_none_condition_oid = []
            # Liste fuer Items, bei denen ConditionOID nicht None ist
            items_with_condition_oid = []
            # Liste fuer Items, bei denen Goup oder Form ConditionOID nicht None ist
            items_with_group_form_condition_oid = []

            for item_def in item_defs:
                # Kopiere die urspruengliche Reihenfolge der Item-Definitionen
                item_oid_order.append(item_def.get('OID'))

                if item_def.get('ConditionOID') is None and item_def.get('MethodOID') is None:
                    items_with_none_condition_oid.append(item_def)
                else:
                    items_with_condition_oid.append(item_def)
            
            for item_def in item_defs:
                if item_def.get('GroupConditionOID') is not None:
                    items_with_group_form_condition_oid.append(item_def)
                elif item_def.get('FormConditionOID') is not None:
                    items_with_group_form_condition_oid.append(item_def)

            for item_def in items_with_none_condition_oid:                                     
                test_item = {
                    'CodeList' : item_def.get('CodeListRef', None),
                    'GroupOID': item_def.get('GroupOID', '-'),    
                    'ItemOID': item_def.get('OID', '-'),        
                    'QuestionText': item_def.get('Question', '-'),
                    'Answers-Text': '',
                    'CodedValue': '',
                    'DataType': item_def.get('DataType', '-'),  
                    'MethodOID': item_def.get('MethodOID', '-'),    
                    'FormalExpressionOID': f"{item_def.get('StudyEventOID', '-')}-{item_def.get('FormsOID', '-')}-{item_def.get('GroupOID', '-')}-{item_def.get('OID', '-')}",
                    'ConditionOID': item_def.get('ConditionOID', '-'),
                    'GroupConditionOID': item_def.get('GroupConditionOID', '-'),
                    'FormConditionOID': item_def.get('FormConditionOID', '-')
                }

                if item_def['CodeListRef'] is not None:
                    code_list_oid = item_def.get('CodeListRef')
                    if code_list_oid:
                        code_list_items = code_lists.get(code_list_oid, {}).get('CodeListItems', [])
                        if code_list_items:
                            random_answer = random.choice(code_list_items)
                        else:
                            random_answer = {'Decode': '-', 'CodedValue': '-'}
                    else:
                        random_answer = {'Decode': '-', 'CodedValue': '-'}

                    test_item['Answers-Text'] = (random_answer.get('Decode', '-'))
                    test_item['CodedValue'] = (random_answer.get('CodedValue', '-'))

                elif item_def['CodeListRef'] is None:
                    if item_def.get('MethodOID') is None :
                        random_answer = None                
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
                            test_item['Answers-Text'] = (str(random_answer))
                            test_item['CodedValue'] = ('1' if bool (random_answer) else '0')                   

                        if item_def['DataType'] != 'boolean':
                            test_item['Answers-Text'] = (random_answer)
                            test_item['CodedValue'] = (random_answer)
                         
                test_case.append(test_item)
            
            for item_def in items_with_condition_oid:                                     
                test_item = {
                    'CodeList' : item_def.get('CodeListRef', None),
                    'GroupOID': item_def.get('GroupOID', '-'),    
                    'ItemOID': item_def.get('OID', '-'),        
                    'QuestionText': item_def.get('Question', '-'),
                    'Answers-Text': '',
                    'CodedValue': '',
                    'DataType': item_def.get('DataType', '-'),  
                    'MethodOID': item_def.get('MethodOID', '-'),    
                    'FormalExpressionOID': f"{item_def.get('StudyEventOID', '-')}-{item_def.get('FormsOID', '-')}-{item_def.get('GroupOID', '-')}-{item_def.get('OID', '-')}",
                    'ConditionOID': item_def.get('ConditionOID', '-'),
                    'GroupConditionOID': item_def.get('GroupConditionOID', '-'),
                    'FormConditionOID': item_def.get('FormConditionOID', '-')
                }

                if item_def.get('ConditionOID') is None and item_def['MethodOID'] is not None :
                            for method_def in method_defs:
                                if method_def ['OID'] == item_def ['MethodOID'] :
                                    result = calculate_method_value(method_def, test_case)
                                    if result is not None:
                                        test_item['Answers-Text'] = (result)
                                        test_item['CodedValue'] = (result)
                                    elif result is None:
                                        test_item['Answers-Text'] = ('Insufficient calculation !..Please check your definition..!')
                                        test_item['CodedValue'] = ('Insufficient calculation !..Please check your definition..!')
            
                elif item_def.get('ConditionOID') is not None:
                    for condition_def in condition_defs:
                        if condition_def ['OID'] == item_def ['ConditionOID']:
                            result = calculate_method_value(condition_def, test_case)
                            # Condition is met 
                            if not result and result is not None:
                                test_item['ConditionOID'] = (f"{item_def['ConditionOID']} Condition is met")
                                if item_def['CodeListRef'] is not None:
                                    code_list_oid = item_def.get('CodeListRef')
                                    if code_list_oid:
                                        code_list_items = code_lists.get(code_list_oid, {}).get('CodeListItems', [])
                                        if code_list_items:
                                            random_answer = random.choice(code_list_items)
                                        else:
                                            random_answer = {'Decode': '-', 'CodedValue': '-'}
                                    else:
                                        random_answer = {'Decode': '-', 'CodedValue': '-'}

                                    test_item['Answers-Text'] = (random_answer.get('Decode', '-'))
                                    test_item['CodedValue'] = (random_answer.get('CodedValue', '-'))

                                elif item_def['CodeListRef'] is None:
                                    if item_def.get('MethodOID') is None :                    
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
                                            test_item['Answers-Text'] = (str(random_answer))
                                            test_item['CodedValue'] = ('1' if bool (random_answer) else '0')                   

                                        if item_def['DataType'] != 'boolean':
                                            test_item['Answers-Text'] = (random_answer)
                                            test_item['CodedValue'] = (random_answer)
                                    
                                    elif item_def.get('MethodOID') is not None :
                                        for method_def in method_defs:
                                            if method_def ['OID'] == item_def ['MethodOID'] :
                                                result = calculate_method_value(method_def, test_case)
                                                if result is not None:
                                                    test_item['Answers-Text'] = (result)
                                                    test_item['CodedValue'] = (result)
                                                elif result is None:
                                                    test_item['Answers-Text'] = ('Insufficient calculation !..Please check your definition..!')
                                                    test_item['CodedValue'] = ('Insufficient calculation !..Please check your definition..!')
                                else:
                                    test_item['Answers-Text'] = ('-')
                                    test_item['CodedValue'] = ('-')
                            # Condition is not met 
                            elif result and result is not None:
                                test_item['ConditionOID'] = (f"{item_def['ConditionOID']} Condition is not met")
                                test_item['Answers-Text'] = ("(Item is not visibel)")
                                test_item['CodedValue'] = None
                            
                            elif result is None:
                                test_item['ConditionOID'] = (f"{item_def['ConditionOID']} Condition can not be calculated (!..Please check your definition..!)")
                                
                                test_item['Answers-Text'] = ('Condition can not be calculated !')
                                test_item['CodedValue'] = (result)
                
                test_case.append(test_item)
            '''
            test_items_with_form_condition_oid = []
            # Iteriere ueber items_with_group_form_condition_oid, um passende Testelemente zu finden
            for item_def in items_with_group_form_condition_oid:
                if item_def.get('FormConditionOID') is not None:
                    for test_item in test_case:
                        if test_item.get('ItemOID') == item_def.get('OID') and test_item.get('FormConditionOID') is not None and test_item.get('FormConditionOID') == item_def.get('FormConditionOID'):
                            test_items_with_form_condition_oid.append(test_item)

            test_items_with_group_condition_oid = []
            # Iteriere ueber items_with_group_form_condition_oid, um passende Testelemente zu finden
            for item_def in items_with_group_form_condition_oid:
                if item_def.get('GroupConditionOID') is not None:
                    for test_item in test_case:
                        if test_item.get('ItemOID') == item_def.get('OID') and test_item.get('GroupConditionOID') is not None and test_item.get('GroupConditionOID') == item_def.get('GroupConditionOID'):
                            test_items_with_group_condition_oid.append(test_item)
            
            # Iteriere ueber die gefundenen Testelemente und aktualisiere sie entsprechend
            for test_item in test_items_with_form_condition_oid:
                for condition_def in condition_defs:
                    if condition_def['OID'] == test_item['FormConditionOID']:  # Verwende test_item anstatt item_def
                        result = calculate_method_value(condition_def, test_case)
                        if result and result is not None:
                            test_item['Answers-Text'] += " (Form is not visible)"  # Erweitere den Text entsprechend
                        elif result is None:
                            test_item['Answers-Text'] += " (Form Condition can not be calculated !)"  # Erweitere den Text entsprechend
                # Ersetze das aktuelle test_item in test_case
                test_case[test_case.index(test_item)] = test_item

            # Iteriere ueber die gefundenen Testelemente und aktualisiere sie entsprechend
            for test_item in test_items_with_group_condition_oid:
                for condition_def in condition_defs:
                    if condition_def['OID'] == test_item['GroupConditionOID']:  # Verwende test_item anstatt item_def
                        result = calculate_method_value(condition_def, test_case)
                        if result and result is not None:
                            test_item['Answers-Text'] += " (Item group is not visible)"  # Erweitere den Text entsprechend
                        elif result is None:
                            test_item['Answers-Text'] += " (Group Condition can not be calculated !)"  # Erweitere den Text entsprechend
                # Ersetze das aktuelle test_item in test_case
                test_case[test_case.index(test_item)] = test_item
            '''

            # Iteriere ueber items_with_group_form_condition_oid, um passende Testelemente zu finden und sie entsprechend zu aktualisieren
            for item_def in items_with_group_form_condition_oid:
                test_items = [test_item for test_item in test_case if test_item.get('ItemOID') == item_def.get('OID')]
                for test_item in test_items:
                    if item_def.get('FormConditionOID') is not None and test_item.get('FormConditionOID') == item_def.get('FormConditionOID'):
                        for condition_def in condition_defs:
                            if condition_def['OID'] == item_def['FormConditionOID']:
                                result = calculate_method_value(condition_def, test_case)
                                if result and result is not None:
                                    test_item['Answers-Text'] += " (Form is not visible)"  # Erweitere den Text entsprechend
                                elif result is None:
                                    test_item['Answers-Text'] += " (Form Condition can not be calculated !)"  # Erweitere den Text entsprechend
                    elif item_def.get('GroupConditionOID') is not None and test_item.get('GroupConditionOID') == item_def.get('GroupConditionOID'):
                        for condition_def in condition_defs:
                            if condition_def['OID'] == item_def['GroupConditionOID']:
                                result = calculate_method_value(condition_def, test_case)
                                if result and result is not None:
                                    test_item['Answers-Text'] += " (Item group is not visible)"  # Erweitere den Text entsprechend
                                elif result is None:
                                    test_item['Answers-Text'] += " (Group Condition can not be calculated !)"  # Erweitere den Text entsprechend
                    # Ersetze das aktuelle test_item in test_case
                    test_case[test_case.index(test_item)] = test_item


            # Sortiere test_cases entsprechend der originalen Reihenfolge der Item-Definitionen
            test_case = sorted(test_case, key=lambda x: item_oid_order.index(x['ItemOID']))
            
            test_cases.append(test_case)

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
    global keywords_and_operators
    try:
        # Here we split the FormalExpression into parts
        expression_parts = re.findall(r'[\w.]+|[ - ]|[+\-*/^()<>=:?!&|]', Condition_method_def.get('FormalExpression', ''))
        
        if not expression_parts:
            print(f"Error: {'keine mathematische Operation'}")
            logging.info(f"Error: {'Leerer Berechnugsausdruck!!'}")
            return None
        print (expression_parts)
        
        expression_OID = Condition_method_def.get('OID')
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
                # Minuszeichen wird dem vorherigen und nachfolgenden Teil zugefuegt
                current_part += part
            elif part.isspace():
                # Wenn ein Leerzeichen gefunden wird, fuege das aktuelle Teil zu den zusammengefuegten Teilen hinzu und setze es zurueck
                if current_part:
                    merged_parts.append(current_part)
                    current_part = ''
            else:
                # Fuege den aktuellen Teil zu den zusammengefuegten Teilen hinzu
                current_part += part

        # Fuege das letzte aktuelle Teil hinzu
        if current_part:
            merged_parts.append(current_part)

        # Nun enthaelt merged_parts die Teile mit korrekter Zusammenfuehrung
        print(merged_parts)
        logging.info(f"{expression_OID}_expression: {merged_parts}")

        # Here we set the values of the operands with the corresponding values from the test case
        operand_values = []
        false_IDs = []
        
        expression_Error = True 
        for part in merged_parts:
            matching_value = part
            expression_Error = True 
            found = False
            # Iterate over ItemOID and CodedValue in parallel
            for item in test_case:
                item_oid = item.get('ItemOID', [])
                coded_value = item.get('CodedValue', [])
                if isinstance(item_oid, str) and part.endswith(item_oid):
                    matching_value = coded_value
                    found = True
                    expression_Error = False
                    break  # No need to continue searching once a match is found 
            if expression_Error and len(matching_value) > 2 and matching_value not in keywords_and_operators:
                false_IDs.append(matching_value)                      
            # Convert the value to float (if not already) and append to operand_values
            operand_values.append(matching_value)


        print (operand_values)
        if "Condition is not met" in operand_values or "Insufficient calculation !..Please check your definition..!" in operand_values:
            logging.info(f"ungueltige operand values: {operand_values}")
            logging.error(f"Fehler! Unbeantwortete Frage aufgrund einer nicht erfuellten Bedingung verwendet {e}", exc_info=True)
            return None
        
        if expression_Error and false_IDs:
            false_IDs_str = ', '.join(false_IDs)  # Wandelt die Liste in eine durch Kommas getrennte Zeichenkette um
            logging.error(f"expression_Error: Wrong expression definition [{false_IDs_str}] {'is' if len(false_IDs) == 1 else 'are'} not valid ID{'s' if len(false_IDs) != 1 else ''}")

        expression_string = ' '.join(map(str, operand_values))
        print(expression_string)
        logging.info(f"expression_Value: {expression_string}")
  
        expression_string = convert_conditional_expression(expression_string)
        result = evaluate_expression(expression_string)
      
        return result
    
    except Exception as e:
        # Handle exceptions here, you can print an error message or log the exception
        logging.error(
            f"{expression_OID}_expression: {merged_parts},\n"
            f"operand_values: {expression_string}\n"
            f"Fehler bei der Berechnung des Methoden- oder Konditionalwerts: {e}",
            exc_info=True
        )
        return None

def convert_conditional_expression(expression):
    # Entfernen von Leerzeichen aus dem Ausdruck
    try:

        if 'allItemsSet' in expression:
            expression = allItemsSet(expression)

        if ('isSet' in expression):            
            def evaluate_isSet(match):
                    value = int(match.group(1))  # Extrahiere den Wert aus der Klammer
                    return str(int(value is not None))  # Wandele in True oder False um

            # Ersetze isSet-Ausdruecke durch True oder False abhaengig vom Wert in den Klammern
            expression = re.sub(r'isSet\s*\((.*?)\)', lambda match: evaluate_isSet(match), expression)

        if '! (' in expression or '!(' in expression:
            # Suche nach '!' innerhalb von Klammern und ersetze es durch 'not'
            expression = expression.replace('! (', 'not (') 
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

        return expression
    except Exception as e:
            # Fehlerbehandlung und Protokollierung von Fehlern
            logging.error(f"Fehler bei der Konvertierung des Berechnungsausdrucks: {e}", exc_info=True)

def allItemsSet(expression):
    def allItems(items):
        return '0' if 'None' in items or 'undefined' in items else '1'
    
    def replaceAllItems(match):
        items = match.group(1).split()
        return allItems(items)
    
    return re.sub(r'allItemsSet\s*\((.*?)\)', replaceAllItems, expression)

def modify_in_operands(expression):

    # Finden der Indizes von "in", "?", und ":"
    index_in = expression.find(' in ')
    index_not_in = expression.find(' not in ')

    if index_in != -1:
        index_operator = index_in + 1
        operator = 'in'
    elif index_not_in != -1:
        index_operator = index_not_in + 1 
        operator = 'not in'
    else:
        return None, None

    index_question_mark = expression.find('?')
    index_colon = expression.find(':')

    before_operator = expression[:index_operator].strip()
    operands_part = expression[index_operator + len(operator):index_question_mark].strip()
    operands_list= [operand.strip() for operand in operands_part if operand.strip()]
    converted_operands = []
    for operand in operands_list:
        try:
            converted_operands.append(int(operand))
        except ValueError:
            try:
                converted_operands.append(float(operand))
            except ValueError:
                converted_operands.append(operand)
    true_part = expression[index_question_mark + 1:index_colon].strip()
    false_part = expression[index_colon + 1:].strip()

    expression =f"{before_operator} in {converted_operands} ? {true_part} : {false_part}" 

    return expression

def evaluate_expression(expr):
    try:
        print (expr)
        logging.info(f"evaluate expression: {expr}")

        if expr.isdigit() or expr.isalpha():
            return expr
        
        # Finde die innersten Klammern und werte ihren Inhalt aus
        start = expr.rfind('(')  # Findet die letzte oeffnende Klammer
        end = expr.find(')', start)  # Findet die schließende Klammer entsprechend zur letzten oeffnenden Klammer
        
        if start != -1 and end != -1:  # Wenn Klammern gefunden wurden
            inner_expr = expr[start + 1:end]  # Extrahiere den Inhalt zwischen den Klammern
            result_inner = math_eval(inner_expr)  # Rekursiver Aufruf fuer den inneren Ausdruck
            expr = expr[:start] + str(result_inner) + expr[end + 1:]  # Ersetze den inneren Ausdruck durch das Ergebnis

        elif start == -1 and end == -1:
            result = math_eval(expr)

            print(result)
            logging.info(f"expression_result: {result}")
            return result

        # Rekursiver Aufruf fuer den restlichen Ausdruck
        return evaluate_expression(expr)
    except Exception as e:
    # Handle exceptions here, you can print an error message or log the exception
        logging.error(f"Fehler beim Auswerten von Berechnungsausdruecken. Formelschreibweise ueberpruefen! {e}", exc_info=True)
        return None
    
def math_eval (expr):
    global keywords_and_operators
    try:
        if ' in ' in expr or ' not in ' in expr:
            expr = modify_in_operands(expr)

        # Überpruefen, ob der Ausdruck Zahlen enthaelt
        contains_numbers = any(char.isdigit() for char in expr)

        if not contains_numbers:
            # Wenn der Ausdruck keine Zahlen enthaelt, behandeln Sie die Operanden als Zeichenketten
            operands = expr.split("==")
            operands = [operand.strip() for operand in operands]
            operands = [f"'{operand}'" if operand.strip() != "and" else operand.strip() for operand in operands]
            expr = " == ".join(operands)
        
        answer1 = None
        answer2 = None
        if_condition = False
        

        if '?' in expr and ':' in expr:
            if_condition = True
            index_if = expr.find('?')
            index_else = expr.find(':')

            if index_if == -1 or index_else == -1:
                return None, None

            answer1 = expr[index_if + 1:index_else].strip()
            answer2 = expr[index_else + 1:].strip()
            expr = expr[:index_if].strip()

            if answer1.isalpha() and answer1 not in keywords_and_operators:
                answer1 = f'"{answer1}"'
            if answer2.isalpha() and answer2 not in keywords_and_operators:
                answer2 = f'"{answer2}"'

        result = eval(expr)  

        if if_condition:
            if result is True or bool(result) is True:
                result = answer1
            elif result is False or bool(result) is False:
                result = answer2
        
        result = int(result) if isinstance(result, bool) else (round(result, 2) if isinstance(result, float) else result)

        if '?' in str(result) and ':' in str(result):
            return math_eval (result)
        
        else:
            return result

    except Exception as e:
        # Handle exceptions here, you can print an error message or log the exception
            logging.error(f"Fehler bei der Berechnung, Formelschreibweise ueberpruefen!: {e}", exc_info=True)
            return None

def save_test_cases_to_html(test_cases):
    fields_test_case = ['FormalExpressionOID', 'QuestionText', 'Answers-Text', 'DataType', 'CodedValue', 'CodeList', 'MethodOID', 'ConditionOID']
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
            
            # Schreiben Sie den HTML-Code fuer jede Tabelle
            for i, test_case in enumerate(test_cases, start=1):
                table_name = f'Test Case {i}'
                table_test_case = create_pretty_table(fields_test_case, table_name)
                table_test_case.field_names[table_test_case.field_names.index('FormalExpressionOID')] = 'Item Root OID'
                table_test_case.field_names[table_test_case.field_names.index('QuestionText')] = 'Question Text'
                table_test_case.field_names[table_test_case.field_names.index('MethodOID')] = 'Method OID'
                table_test_case.field_names[table_test_case.field_names.index('ConditionOID')] = 'Item Condition OID'
                table_test_case.field_names[table_test_case.field_names.index('Answers-Text')] = 'Answers Text'
                table_test_case.field_names[table_test_case.field_names.index('DataType')] = 'Data Type'
                table_test_case.field_names[table_test_case.field_names.index('CodedValue')] = 'Coded Value'
                table_test_case.field_names[table_test_case.field_names.index('CodeList')] = 'Code List'
                add_data_to_table(table_test_case, fields_test_case, test_case)

                file.write(f"<h2 class='table-title'>{table_name}</h2>")
                file.write(table_test_case.get_html_string())
                file.write("<br>")

            file.write("""
                </body>
                </html>
            """)
    except Exception as e:
        # Fehlerbehandlung und Protokollierung von Fehlern
        logging.error(f"Fehler beim Speichern der Testfalltabellen: {e}", exc_info=True)


# Beispielaufruf
#xml_file_path = r"C:\Users\elyas\OneDrive - bwstaff\Apps\Downloads\20291_Admission M012 Patient Admission and Nutrition MaAN NCT02962726 .xml"
#xml_file_path = r"C:\Users\elyas\Downloads\Beispielprojekt_metadata.xml" #41590_Eligibility Subclinical Hypothyroidism NCT01853579
#xml_file_path = r"C:\Users\elyas\Downloads\Beispielprojekt_metadata (1).xml"
#xml_file_path = r"C:\Users\elyas\Downloads\Autologe_TPL_metadata_2023-02-07.xml"
#xml_file_path = r"C:\Users\elyas\Downloads\WHO-5_metadata.xml" #41590_Eligibility Subclinical Hypothyroidism NCT01853579 
#xml_file_path = r"C:\Users\Elyas Hussein\OneDrive - Universitaet Heidelberg\Elyas_Phd\Doku\ODM\WHO-5_metadata.xml" #Myelom_metadata_2023-01-09_cleaned
#xml_file_path = r"C:\Users\Elyas Hussein\OneDrive - Universitaet Heidelberg\Elyas_Phd\Doku\ODM\Myelom_metadata_2023-01-09_cleaned.xml" 
#xml_file_path = r"C:\Users\Elyas Hussein\OneDrive - Universitaet Heidelberg\Elyas_Phd\Doku\ODM\Psychosomatik Konsil Screener_metadata.xml" #
#xml_file_path = r"C:\Users\Elyas Hussein\Downloads\41590_Eligibility Subclinical Hypothyroidism NCT01853579.xml"
#xml_file_path = r"C:\Users\Elyas Hussein\Downloads\Psychosomatik_metadata.xml"
#xml_file_path = r"C:\Users\elyas\OneDrive - bwstaff\Apps\Downloads\Psychosomatik Konsil Screener_metadata.xml"

#PC-Links 
#xml_file_path = r"C:\Users\Elyas\OneDrive - Universitaet Heidelberg\Elyas_Phd\Doku\ODM\Psychosomatik Konsil Screener_metadata.xml" #

#extract_metadata(xml_file_path, 1 )
# Beispielaufru