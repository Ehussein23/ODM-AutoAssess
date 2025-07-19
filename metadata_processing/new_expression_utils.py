import re
import math
import statistics  # Neue Import-Zeile
from metadata_processing.logging_utils import logging
from metadata_processing.evaluation_utils import evaluate_expression

def recalculate_method_value(Condition_method_def, test_case):
    try:
        # Here we split the FormalExpression into parts
        expression_parts = Condition_method_def.get('FormalExpression', '')
        
        if not expression_parts:
            #print(f"Error: {'no mathematical operation present'}")
            logging.info(f"Error: {'Empty calculation expression!!'}")
            return None
        #print(expression_parts)
        
        expression_OID = Condition_method_def.get('OID')

        # Now merged_parts contains the parts with correct merging
        #print(expression_parts)
        logging.info(f"{expression_OID}_expression: {expression_parts}")

        item_values = extract_item_values(test_case)
        expression_string = replace_items(expression_parts, item_values)

        expression_string = convert_conditional_expression(expression_string)
        
        local_namespace = {
            'math': math,
            'statistics': statistics,  # Statistics-Modul hinzufügen
            'result': None  # Placeholder für das Ergebnis
        }
        
        # Execute the code - füge das result= prefix hinzu wenn es fehlt
        if not expression_string.strip().startswith('result'):
            expression_string = f"result = {expression_string}"
            
        logging.info(f"Executing the expression: {expression_string}")
        exec(expression_string, local_namespace, local_namespace)
        # Now you can access the value of 'result'
        result = local_namespace.get('result')
        logging.info(f"Result of the expression: {result}")
        
        # Check if the result is a float or an int and format accordingly
        if isinstance(result, float):
            result = round(result, 2)  # Round to 2 decimal places
      
        return result
        
    except Exception as e:
        # Handle exceptions here, you can #print an error message or log the exception
        logging.error(
            f"{expression_OID}_expression: {expression_parts},\n"
            f"operand_values: {expression_string}\n"
            f"Error in calculating the method or conditional value: {e}",
            exc_info=False
        )
        return None

def convert_conditional_expression(expression):
    # Remove spaces from the expression
    try:
        if 'isItemSet' in expression:
            expression = allItemsSet(expression)

        if ('isSet' in expression):            
            def evaluate_isSet(match):
                    value = int(match.group(1))  # Extract the value from the parentheses
                    return str(int(value is not None))  # Convert to True or False

            # Replace isSet expressions with True or False depending on the value in the parentheses
            expression = re.sub(r'isSet\s*\((.*?)\)', lambda match: evaluate_isSet(match), expression)

        if '! (' in expression or '!(' in expression:
            # Search for '!' within parentheses and replace it with 'not'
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

        # Konvertiere statistics.function([items]) Syntax wenn nötig
        # z.B. "statistics.median([I.1, I.2, I.3])" bleibt unverändert
        
        # Stelle sicher dass Listen-Syntax korrekt ist
        if 'statistics.median' in expression or 'statistics.stdev' in expression:
            # Die Syntax sollte bereits korrekt sein vom Frontend
            pass
            
        return expression
    except Exception as e:
        # Error handling and logging of errors
        logging.error("Error in converting the calculation expression")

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
            # If the value is None, simply store it as None
            item_values[Item] = None
        else:
            try:
                # Try to treat the value as a number (if passed as a string)
                num_value = float(value)
                item_values[Item] = num_value  # Number remains unchanged
            except ValueError:
                # If the conversion fails, the value remains a string
                item_values[Item] = value  # String remains a string
    
    return item_values

def replace_items(expression, item_values):
    """
    Replaces the items (e.g. Item1, Item2) with numeric values or strings.
    :param expression: The expression to be replaced (as a string)
    :param item_values: A dictionary with the values for the items, e.g. {'Item1': 5, 'Item2': "hello"}
    :return: Expression with replaced values
    """
    for item, value in item_values.items():
        # Check if the value is a number (int or float)
        if isinstance(value, (int, float)):
            expression = expression.replace(item, str(value))  # Number remains unchanged
        elif isinstance(value, str):
            # String is replaced as a string (with quotes)
            expression = expression.replace(item, f'"{value}"')
        else:
            raise ValueError(f"Unsupported data type for item {item}: {type(value)}")
            logging.error(f"Unsupported data type for item {item}: {type(value)}")
    
    return expression
