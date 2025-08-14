import re
import math
import statistics  # Neue Import-Zeile
from metadata_processing.logging_utils import logging
from metadata_processing.evaluation_utils import evaluate_expression

def recalculate_method_value(Condition_method_def, test_case):
    results = {}
    try:
        expression_parts = Condition_method_def.get('FormalExpression', '')
        if not expression_parts:
            logging.info(f"Error: {'Empty calculation expression!!'}")
            return None

        expression_OID = Condition_method_def.get('OID')
        logging.info(f"{expression_OID}_expression: {expression_parts}")

        item_values = extract_item_values(test_case)
        expression_string = replace_items(expression_parts, item_values)
        expression_string = convert_conditional_expression(expression_string)
<<<<<<< HEAD

        # If there are multiple items to calculate, split and process each
        # Assuming multiple expressions are separated by ';'
        expressions = [expr.strip() for expr in expression_string.split(';') if expr.strip()]
        for idx, expr in enumerate(expressions):
            local_namespace = {}
            try:
                logging.info(f"Executing the expression: {expr}")
                exec(expr, {}, local_namespace)
                result = local_namespace.get('result')
                logging.info(f"Result of the expression: {result}")
                if isinstance(result, float):
                    result = round(result, 2)
                results[f"result_{idx+1}"] = result
            except Exception as e:
                logging.error(
                    f"{expression_OID}_expression: {expr},\n"
                    f"operand_values: {item_values}\n"
                    f"Error in calculating the method or conditional value: {e}",
                    exc_info=False
                )
                results[f"result_{idx+1}"] = None

        # If only one expression, return the single result for compatibility
        if len(results) == 1:
            return list(results.values())[0]
        return results

=======
        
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
        
>>>>>>> remotes/origin/Beshrkaadan_Masterarbeit_Neu
    except Exception as e:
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
        #print(f"Processing item: {Item}")
        value = item.get('CodedValue', None)
        #print(f"Extracted value for {Item}: {value}")

        if value is None:
            # If the value is None, simply store it as None
            item_values[Item] = None
        else:
            try:
                # Try to treat the value as an int or float (if passed as a string)
                if isinstance(value, str):
                    # Remove leading zeros for valid numeric conversion
                    value_stripped = value.lstrip('0') or '0'
                    # Check if the string represents an integer
                    if value_stripped.isdigit():
                        num_value = int(value_stripped)
                    else:
                        # Check if the string represents a float (but not an int)
                        if '.' in value_stripped and value_stripped.replace('.', '', 1).isdigit():
                            num_value = float(value_stripped)
                        else:
                            raise ValueError
                else:
                    num_value = value
                item_values[Item] = num_value  # Number remains unchanged
                #print(f"Converted value for {Item}: {num_value}")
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
        # Use regex to replace only whole words (to avoid partial replacements)
        pattern = r'\b{}\b'.format(re.escape(item))
        if isinstance(value, int):
            # Remove leading zeros from integers
            value_str = str(int(value))
            expression = re.sub(pattern, value_str, expression)
        elif isinstance(value, float):
            # Remove leading zeros from float integer part
            value_str = str(float(value))
            expression = re.sub(pattern, value_str, expression)
        elif isinstance(value, str):
            # String is replaced as a string (with quotes)
            expression = re.sub(pattern, f'"{value}"', expression)
        else:
            logging.error(f"Unsupported data type for item {item}: {type(value)}")
            raise ValueError(f"Unsupported data type for item {item}: {type(value)}")
    
    return expression
