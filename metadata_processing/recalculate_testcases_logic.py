import logging
import json
import sys
import os
from bs4 import BeautifulSoup
from sympy import N
# Füge das Verzeichnis zu `PYTHONPATH` hinzu
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from metadata_processing.new_expression_utils import recalculate_method_value
from metadata_processing.html_utils import save_test_cases_to_html

#import logging
#from metadata_processing.expression_utils import recalculate_method_value

def recalculate_test_cases_logic(method_defs, condition_defs, item_defs, user_folder):
    try:
        item_defs = parse_html_to_item_defs (item_defs)
        new_test_cases = []

        for item_def in item_defs:

            remove_strings = [
                " (Item is not visibel)",
                " (Form is not visible)",
                " (Form Condition can not be calculated !)",
                " (Item group is not visible)",
                " (Group Condition can not be calculated !)",
                " Condition can not be calculated (!..Please check your definition..!)",
                " Condition is not met",
                " Condition is met"
            ]
            # Überprüfen und Entfernen der unerwünschten Strings
            for string_to_remove in remove_strings:
                for item in item_def:
                    if item.get('Answers Text') is not None:
                        item['Answers Text'] = item['Answers Text'].replace(string_to_remove, '')
                    if item.get('Coded Value') is not None:
                        item['Coded Value'] = item['Coded Value'].replace(string_to_remove, '')
                    if item.get('Item Condition OID') is not None:
                        item['Item Condition OID'] = item['Item Condition OID'].replace(string_to_remove, '')

            test_case = []
            item_oid_order = [item.get('Item Root OID') for item in item_def]
            items_with_method_oid = [item for item in item_def if item.get('Method OID') != 'None']
            items_with_form_group_item_condition_oid = [item for item in item_def if  item.get('Form Condition OID') != 'None'
                                                    or item.get('Group Condition OID') != 'None'
                                                    or item.get('Item Condition OID') != 'None']
            for item in item_def:
                test_item = {
                    'Item': f"Item{item.get('')}",
                    'FormalExpressionOID': item.get('Item Root OID'),
                    'QuestionText': item.get('Question Text', '-'),
                    'Answers-Text': item.get('Answers Text', '-'),
                    'DataType': item.get('Data Type', '-'),
                    'CodedValue': item.get('Coded Value', '-'),
                    'CodeList': item.get('Code List', '-'),
                    'MethodOID': item.get('Method OID', '-'),
                    'ConditionOID': item.get('Item Condition OID', '-'),
                    'GroupConditionOID': item.get('Group Condition OID', '-'),
                    'FormConditionOID': item.get('Form Condition OID', '-'),
                }
 
                if item in items_with_method_oid and item.get('Method OID') != 'None':
                    for method_def in method_defs:
                        if method_def['OID'] == item['Method OID']:
                            result = recalculate_method_value(method_def, test_case)
                            if result is not None:
                                test_item['Answers-Text'] = str (result)
                                test_item['CodedValue'] = result
                            else:
                                test_item['Answers-Text'] = 'Insufficient calculation! Please check your definition.'
                                test_item['CodedValue'] = 'Insufficient calculation! Please check your definition.'
                test_case.append(test_item)

            for item in items_with_form_group_item_condition_oid:
                test_items = [test_item for test_item in test_case if test_item.get('FormalExpressionOID') == item.get('Item Root OID')]
                for test_item in test_items:
                    if item.get('Item Condition OID') != 'None' and test_item.get('ConditionOID') == item.get('Item Condition OID'):
                        for condition_def in condition_defs:
                            if condition_def['OID'] == item['Item Condition OID']:
                                result = recalculate_method_value(condition_def, test_case)
                                if (result == 1 or result == "True" or result == "true" ) and result is not None:
                                    test_item['ConditionOID'] += " (Item Condition is met)"
                                elif (result == 0  or result == "False" or result == "false" ) and result is not None:
                                    test_item['ConditionOID'] += " (Item Condition is not met)"
                                    test_item['Answers-Text'] += " (Item is not visible)"
                                    test_item['CodedValue'] = None
                                else:
                                    test_item['ConditionOID'] += " (Item Condition cannot be calculated!)"
                    elif item.get('Form Condition OID') != 'None' and test_item.get('FormConditionOID') == item.get('Form Condition OID'):
                        for condition_def in condition_defs:
                            if condition_def['OID'] == item['Form Condition OID']:
                                result = recalculate_method_value(condition_def, test_case)
                                if (result == 0 or result == "False" or result == "false" ) and result is not None:
                                    test_item['Answers-Text'] += " (Form is not visible)"
                                else:
                                    test_item['FormConditionOID'] += " (Form Condition cannot be calculated!)"
                    elif item.get('Group Condition OID') != 'None' and test_item.get('GroupConditionOID') == item.get('Group Condition OID'):
                        for condition_def in condition_defs:
                            if condition_def['OID'] == item['Group Condition OID']:
                                result = recalculate_method_value(condition_def, test_case)
                                if (result == 0 or result == "False" or result == "false" ) and result is not None:
                                    test_item['Answers-Text'] += " (Item group is not visible)"
                                else:
                                    test_item['GroupConditionOID'] += " (Group Condition cannot be calculated!)"
                    test_case[test_case.index(test_item)] = test_item

            test_case = sorted(test_case, key=lambda x: item_oid_order.index(x['FormalExpressionOID']))
            
            new_test_cases.append(test_case)
        
        file_name = "new_test_cases.html"
        save_test_cases_to_html(file_name, new_test_cases, user_folder)
        return new_test_cases

    except Exception as e:
        logging.error(f"Fehler beim Ausführen des Programms: {e}", exc_info=True)
        return None


def parse_html_to_item_defs(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')
    tables = soup.find_all('table')

    test_cases = []

    for table in tables:
        headers = [th.text.strip() for th in table.find('thead').find_all('th')]
        rows = table.find('tbody').find_all('tr')

        test_case = []

        for row in rows:
            cells = row.find_all('td')
            item_def = {headers[i]: cells[i].text.strip() for i in range(len(cells))}
            test_case.append(item_def)

        test_cases.append(test_case)

    return test_cases



# # Öffne die JSON-Datei im Lesemodus ('r')
# with open(r'C:\VSC_Workspace\DQM\data\0c0015b7-11ab-4b7c-a443-8a8d16db36cf\NewMethods&coditions\condition_table.json', 'r') as file:
#     coditions = json.load(file)

# with open(r'C:\VSC_Workspace\DQM\data\0c0015b7-11ab-4b7c-a443-8a8d16db36cf\NewMethods&coditions\method_table.json', 'r') as file:
#     method = json.load(file)

# with open(r'C:\VSC_Workspace\DQM\data\0c0015b7-11ab-4b7c-a443-8a8d16db36cf\test_cases.html', 'r', encoding='utf-8') as file:
#     # Lese den Inhalt der Datei
#     html_content = file.read()

# new = recalculate_test_cases_logic (method, coditions, html_content, "C:\VSC_Workspace\DQM\data\0c0015b7-11ab-4b7c-a443-8a8d16db36cf")

# print(new)