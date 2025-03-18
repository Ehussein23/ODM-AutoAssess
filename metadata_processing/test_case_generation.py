import random
import string
import datetime
import os
import logging
from metadata_processing.logging_utils import initialize_logging
from metadata_processing.html_utils import save_test_cases_to_html
from metadata_processing.random_utils import generate_random_number
from metadata_processing.expression_utils import calculate_method_value

def generate_test_cases(item_defs, code_lists, method_defs, condition_defs, user_folder, num_test_cases=1):
    
    try:
        log_folder = os.path.join(user_folder, 'logs')
        logging = initialize_logging(log_folder)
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
                                                    test_item['Answers-Text'] = ("Insufficient calculation !..Please check your definition..!")
                                                    test_item['CodedValue'] = ("Insufficient calculation !..Please check your definition..!")
                                else:
                                    test_item['Answers-Text'] = ('-')
                                    test_item['CodedValue'] = ('-')
                            # Condition is not met 
                            elif result and result is not None:
                                test_item['ConditionOID'] = (f"{item_def['ConditionOID']} Condition is not met")
                                test_item['Answers-Text'] += (f" {result} (Item is not visibel)")
                                if isinstance(result, (int, float)):  # Überprüfen, ob result eine Zahl ist
                                    test_item['CodedValue'] = result
                                else:
                                    test_item['CodedValue'] = None  # Setze auf None, wenn result keine Zahl ist
                                
                            elif result is None:
                                test_item['ConditionOID'] = (f"{item_def['ConditionOID']} Condition can not be calculated (!..Please check your definition..!)")
                                test_item['Answers-Text'] = ("Condition can not be calculated !")
                                if isinstance(result, (int, float)):  # Überprüfen, ob result eine Zahl ist
                                    test_item['CodedValue'] = result
                                else:
                                    test_item['CodedValue'] = None  # Setze auf None, wenn result keine Zahl ist
                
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

        file_name = "test_cases.html"
        file_path = os.path.join(user_folder, file_name)
        
        # Debugging-Ausgabe hinzufügen
        print(f"Speichere Testfälle in: {file_path}")
        
        save_test_cases_to_html(file_name, test_cases, user_folder)
        
        # Speichern der Testfälle nur als JSON für strukturierte Daten
        json_file_name = "test_cases.json"
        json_file_path = os.path.join(user_folder, json_file_name)
        save_test_cases_to_json(json_file_name, test_cases, user_folder, code_lists)

        # Neuer Rückgabewert: Statt der vollständigen Testfälle nur die Dateipfade zurückgeben
        return {
            'html_path': file_path,
            'json_path': json_file_path
        }
    
    except Exception as e:
        # Error handling and logging of errors
        logging.error(f"Error executing the program: {e}", exc_info=True)


def save_test_cases_to_json(file_name, test_cases, user_folder, code_lists):
    """
    Speichert die Testfälle als JSON-Datei für bessere strukturierte Daten.
    """
    import json
    
    file_path = os.path.join(user_folder, file_name)
    logging.info(f"Speichere JSON in: {file_path}")
    
    try:
        structured_data = []
        
        for test_idx, test_case in enumerate(test_cases):
            test_data = {"test_case_id": test_idx + 1, "items": []}
            
            for item in test_case:
                item_data = item.copy()
                
                # Füge alle möglichen Antworten hinzu
                if item.get('CodeList') is not None:
                    code_list_items = code_lists.get(item['CodeList'], {}).get('CodeListItems', [])
                    item_data['available_answers'] = [
                        {"coded_value": ci.get('CodedValue', '-'), 
                         "decode": ci.get('Decode', '-'),
                         "selected": (ci.get('CodedValue', '-') == item.get('CodedValue', '-'))}
                        for ci in code_list_items
                    ]
                
                test_data["items"].append(item_data)
            
            structured_data.append(test_data)
        
        with open(file_path, 'w', encoding='utf-8') as jsonfile:
            json.dump(structured_data, jsonfile, indent=2, ensure_ascii=False)
        
        logging.info(f"JSON-Datei wurde erfolgreich erstellt: {file_path}")
        return file_path
    except Exception as e:
        logging.error(f"Fehler beim Speichern der JSON-Datei: {e}", exc_info=True)
        return None