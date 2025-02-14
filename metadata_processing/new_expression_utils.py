import re
from metadata_processing.logging_utils import logging
from metadata_processing.evaluation_utils import evaluate_expression



def recalculate_method_value(Condition_method_def, test_case):
    try:
        # Here we split the FormalExpression into parts
        expression_parts = Condition_method_def.get('FormalExpression', '')
        
        if not expression_parts:
            print(f"Error: {'keine mathematische Operation vorhanden'}")
            logging.info(f"Error: {'Leerer Berechnugsausdruck!!'}")
            return None
        print (expression_parts)
        
        expression_OID = Condition_method_def.get('OID')

        # Nun enthaelt merged_parts die Teile mit korrekter Zusammenfuehrung
        print(expression_parts)
        logging.info(f"{expression_OID}_expression: {expression_parts}")

        item_values = extract_item_values(test_case)
        expression_string = replace_items(expression_parts, item_values)

        expression_string = convert_conditional_expression(expression_string)
        
        local_namespace = {}
        # Führe den Code aus
        exec(expression_string, {}, local_namespace)
        # Jetzt kannst du auf den Wert von 'result' zugreifen
        result = local_namespace.get('result') 
        
        # Überprüfen, ob das Ergebnis ein float oder ein int ist und entsprechend formatieren
        if isinstance(result, float):
            result = round(result, 2)  # Rundet auf 2 Dezimalstellen
      
        return result
        
    except Exception as e:
        # Handle exceptions here, you can print an error message or log the exception
        logging.error(
            f"{expression_OID}_expression: {expression_parts},\n"
            f"operand_values: {expression_string}\n"
            f"Error in calculating the method or conditional value: {e}",
            exc_info=True
        )
        # with open('error_log.txt', 'a') as log_file:
        #     log_file.write(
        #     f"{expression_OID}_expression: {expression_parts},\n"
        #     f"operand_values: {expression_string}\n"
        #     f"Error in calculating the method or conditional value: {e}\n"
        #     )
        return None



def convert_conditional_expression(expression):
    # Entfernen von Leerzeichen aus dem Ausdruck
    try:

        if 'isItemSet' in expression:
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
    
    return re.sub(r'isItemSet\s*\((.*?)\)', replaceAllItems, expression)

def extract_item_values(test_case):
    item_values = {}
    
    for item in test_case:
        Item = item.get('Item')
        value = item.get('CodedValue', None)

        if value is None:
            # Wenn der Wert None ist, speichere ihn einfach als None ab
            item_values[Item] = None
        else:
            try:
                # Versuche den Wert als Zahl zu behandeln (falls als String übergeben)
                num_value = float(value)
                item_values[Item] = num_value  # Zahl bleibt unverändert
            except ValueError:
                # Wenn die Umwandlung fehlschlägt, bleibt der Wert eine Zeichenkette
                item_values[Item] = value  # Zeichenkette bleibt String
    
    return item_values


def replace_items(expression, item_values):
    """
    Ersetzt die Items (z.B. Item1, Item2) durch numerische Werte oder Strings.
    :param expression: Der zu ersetzende Ausdruck (als String)
    :param item_values: Ein Dictionary mit den Werten für die Items, z.B. {'Item1': 5, 'Item2': "hello"}
    :return: Ausdruck mit ersetzten Werten
    """
    for item, value in item_values.items():
        # Überprüfen, ob der Wert eine Zahl ist (int oder float)
        if isinstance(value, (int, float)):
            expression = expression.replace(item, str(value))  # Zahl bleibt unverändert
        elif isinstance(value, str):
            # Zeichenkette wird als String (mit Anführungszeichen) ersetzt
            expression = expression.replace(item, f'"{value}"')
        else:
            raise ValueError(f"Unsupported data type for item {item}: {type(value)}")
    
    return expression