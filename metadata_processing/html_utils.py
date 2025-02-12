import os
from metadata_processing.logging_utils import logging
from metadata_processing.pretty_table_utils import create_pretty_table, add_data_to_table

def save_test_cases_to_html(file_name, test_cases, user_folder):
    fields_test_case = ['FormalExpressionOID', 'QuestionText', 'Answers-Text', 'DataType', 'CodedValue', 'CodeList', 'MethodOID', 'ConditionOID', 'GroupConditionOID', 'FormConditionOID' ]
    try:
        testCasesFilePath = os.path.join(user_folder, file_name)
        with open(testCasesFilePath, 'w', encoding='utf-8') as file:
            file.write("""
                <html>
                <head>
                    <style>
                        table {
                            width: 100%;
                            max-width: 100%;                     
                            font-size: small;
                            border-radius: 10px; /* Added border-radius for the table */
                            overflow: hidden;
                            box-shadow: 0 0 10px rgba(0, 0, 0, 0.15);
                            background: #fff;
                        }

                        th, td {
                            padding: 5px;
                            text-align: left;
                            border-radius: 0px; /* Added border-radius for table cells */
                        }

                        .table-title {
                            font-size: medium;
                            margin-top: 20px;
                            text-align: left;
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
                table_test_case.field_names[table_test_case.field_names.index('GroupConditionOID')] = 'Group Condition OID'
                table_test_case.field_names[table_test_case.field_names.index('FormConditionOID')] = 'Form Condition OID'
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
