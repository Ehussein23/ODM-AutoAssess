import re
import statistics
from metadata_processing.logging_utils import logging
from metadata_processing.evaluation_utils import evaluate_expression

def recalculate_method_value(Condition_method_def, test_case):
    expression_string = ""  # Initialize here to avoid UnboundLocalError
    try:
        # Here we split the FormalExpression into parts
        expression_parts = Condition_method_def.get('FormalExpression', '')
        
        if not expression_parts:
            logging.info(f"Error: {'Empty calculation expression!!'}")
            return None
        
        expression_OID = Condition_method_def.get('OID')
        logging.info(f"{expression_OID}_expression: {expression_parts}")

        item_values = extract_item_values(test_case)
        expression_string = replace_items(expression_parts, item_values)

        # Convert conditional expressions
        expression_string = convert_conditional_expression(expression_string)
        
        # Prepare for Python execution
        if "statistics." in expression_string:
            # Ensure values in lists are numeric
            expression_string = convert_to_numeric_lists(expression_string)
            # Create expression with result assignment
            expression_string = f"result = {expression_string}"
        else:
            # For non-statistics operations, keep existing logic
            if "result =" not in expression_string:
                expression_string = f"result = {expression_string}"
        
        local_namespace = {
            'statistics': statistics  # Make statistics module available
        }
        
        # Execute the code
        logging.info(f"Executing the expression: {expression_string}")
        exec(expression_string, {'statistics': statistics}, local_namespace)
        
        # Now you can access the value of 'result'
        result = local_namespace.get('result')
        logging.info(f"Result of the expression: {result}")
        
        # Check if the result is a float or an int and format accordingly
        if isinstance(result, float):
            result = round(result, 2)  # Round to 2 decimal places
      
        return result
        
    except Exception as e:
        # Handle exceptions here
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
        if expression is None:
            return None
        
        # WICHTIG: Zuerst ternäre Operatoren konvertieren, BEVOR isSet ausgewertet wird
        # Dies verhindert Syntaxfehler bei verschachtelten Ausdrücken
        expression = convert_ternary_operator(expression)
            
        if 'isItemSet' in expression:
            expression = allItemsSet(expression)

        if 'isSet' in expression:            
            def evaluate_isSet(match):
                try:
                    # Extract the value from the parentheses
                    content = match.group(1).strip()
                    # Check if content is a number or variable
                    try:
                        # If it's a number, check if it's not None
                        value = float(content)
                        return '1'  # True if we have a numeric value
                    except ValueError:
                        # If it's not a number, assume it's set (for variables)
                        return '1'
                except Exception:
                    return '0'  # False on any error

            # Replace isSet expressions with True or False depending on the value in the parentheses
            expression = re.sub(r'isSet\s*\((.*?)\)', evaluate_isSet, expression)

        # Replace logical operators
        if 'AND' in expression:
            expression = expression.replace("AND", "and")
        if '&&' in expression:
            expression = expression.replace("&&", "and")
        if 'OR' in expression:
            expression = expression.replace("OR", "or")
        if '||' in expression:
            expression = expression.replace("||", "or")
        if '^' in expression:
            expression = expression.replace("^", "**")
        if '!' in expression:
            expression = expression.replace("!", "not ")

        # Vereinfache konstante ternäre Ausdrücke
        # z.B. (1 if 1 else 0) -> 1
        expression = simplify_constant_ternary(expression)
        
        return expression
    except Exception as e:
        logging.error(f"Error in converting the calculation expression: {e}")
        return None

def simplify_constant_ternary(expression):
    """
    Vereinfacht konstante ternäre Ausdrücke wie (1 if 1 else 0) zu 1
    """
    import re
    
    # Pattern für einfache konstante ternäre Ausdrücke
    pattern = r'\((\d+(?:\.\d+)?)\s+if\s+(\d+(?:\.\d+)?)\s+else\s+(\d+(?:\.\d+)?)\)'
    
    def replace_constant_ternary(match):
        true_val = match.group(1)
        condition = float(match.group(2))
        false_val = match.group(3)
        
        # In Python ist jede Zahl != 0 True
        if condition != 0:
            return true_val
        else:
            return false_val
    
    # Wiederholt anwenden, bis keine Änderungen mehr
    prev_expression = None
    while prev_expression != expression:
        prev_expression = expression
        expression = re.sub(pattern, replace_constant_ternary, expression)
    
    return expression

def convert_ternary_operator(expression):
    """
    Convert JavaScript-style ternary operator (condition ? true : false)
    to Python-style (true if condition else false)
    """
    if expression is None or '?' not in expression or ':' not in expression:
        return expression
    
    # Wiederholt anwenden, bis keine ternären Operatoren mehr vorhanden sind
    max_iterations = 100  # Schutz vor Endlosschleifen
    iteration = 0
    
    while '?' in expression and ':' in expression and iteration < max_iterations:
        iteration += 1
        
        # Finde den ersten ? von links
        question_pos = expression.find('?')
        if question_pos == -1:
            break
            
        # Finde das zugehörige : (beachte verschachtelte Strukturen)
        colon_pos = -1
        depth = 0
        for i in range(question_pos + 1, len(expression)):
            if expression[i] == '?':
                depth += 1
            elif expression[i] == ':':
                if depth == 0:
                    colon_pos = i
                    break
                else:
                    depth -= 1
        
        if colon_pos == -1:
            break
        
        # Finde den Anfang der Bedingung
        # Gehe rückwärts bis zum Anfang eines logischen Ausdrucks
        condition_start = question_pos - 1
        paren_depth = 0
        
        while condition_start >= 0:
            char = expression[condition_start]
            if char == ')':
                paren_depth += 1
            elif char == '(':
                paren_depth -= 1
                if paren_depth < 0:
                    condition_start += 1
                    break
            elif paren_depth == 0 and condition_start > 0:
                # Prüfe auf Operator-Grenzen
                prev_char = expression[condition_start - 1] if condition_start > 0 else ''
                if prev_char in ['=', '>', '<', '!', '&', '|', '+', '-', '*', '/', ',', ';', '(', '[', '{']:
                    break
            condition_start -= 1
        
        condition_start = max(0, condition_start)
        
        # Finde das Ende des false-Wertes
        false_end = colon_pos + 1
        paren_depth = 0
        brace_depth = 0
        bracket_depth = 0
        
        while false_end < len(expression):
            char = expression[false_end]
            if char == '(':
                paren_depth += 1
            elif char == ')':
                paren_depth -= 1
            elif char == '[':
                bracket_depth += 1
            elif char == ']':
                bracket_depth -= 1
            elif char == '{':
                brace_depth += 1
            elif char == '}':
                brace_depth -= 1
            
            # Beende bei geschlossener Klammer oder Operator auf gleicher Ebene
            if paren_depth < 0 or bracket_depth < 0 or brace_depth < 0:
                break
            elif paren_depth == 0 and bracket_depth == 0 and brace_depth == 0:
                if char in [',', ';', ')', ']', '}'] or (false_end < len(expression) - 1 and expression[false_end:false_end+2] in ['&&', '||', '>=', '<=', '==', '!=']):
                    break
                elif char in ['>', '<', '+', '-', '*', '/'] and false_end > colon_pos + 1:
                    # Prüfe, ob es Teil eines Operators ist
                    next_char = expression[false_end + 1] if false_end < len(expression) - 1 else ''
                    if char + next_char not in ['>=', '<=', '==', '!=', '&&', '||']:
                        break
            
            false_end += 1
        
        # Extrahiere die Teile
        condition = expression[condition_start:question_pos].strip()
        true_value = expression[question_pos + 1:colon_pos].strip()
        false_value = expression[colon_pos + 1:false_end].strip()
        
        # Ersetze 'undefined' mit None
        if false_value == 'undefined':
            false_value = 'None'
        if true_value == 'undefined':
            true_value = 'None'
        
        # Erstelle Python-Syntax
        # Klammern um die gesamte Konstruktion für Sicherheit
        python_expr = f"({true_value} if {condition} else {false_value})"
        
        # Ersetze im Original-Ausdruck
        expression = expression[:condition_start] + python_expr + expression[false_end:]
    
    return expression

def allItemsSet(expression):
    def allItems(items):
        return '0' if 'None' in items or 'undefined' in items else '1'
    
    def replaceAllItems(match):
        items = match.group(1).split()
        return allItems(items)
    
    if expression is None:
        return None
        
    return re.sub(r'isItemSet\s*\((.*?)\)', replaceAllItems, expression)

def extract_item_values(test_case):
    """
    Extract item values from test case data.
    Creates a mapping for both short (I.1) and full (F.1-IG.1-I.1) references.
    """
    item_values = {}
    
    for item in test_case:
        # Get both ItemOID and FormalExpressionOID
        item_oid = item.get('ItemOID')
        formal_expression_oid = item.get('FormalExpressionOID')
        value = item.get('CodedValue', None)

        # Store value with both keys if available
        if item_oid:
            item_values[item_oid] = value
        
        if formal_expression_oid:
            item_values[formal_expression_oid] = value
            
        # Also try to extract parts of the formal expression OID
        # e.g., from "S.1-F.1-IG.1-I.1" extract "F.1-IG.1-I.1"
        if formal_expression_oid and '-' in formal_expression_oid:
            parts = formal_expression_oid.split('-')
            if len(parts) >= 3:
                # Try different combinations
                # F.1-IG.1-I.1
                partial_ref = '-'.join(parts[1:])
                item_values[partial_ref] = value
                
                # IG.1-I.1
                partial_ref2 = '-'.join(parts[2:])
                item_values[partial_ref2] = value
    
    return item_values

def replace_items(expression, item_values):
    """
    Replaces the items (e.g. F.1-IG.1-I.1) with numeric values or strings.
    :param expression: The expression to be replaced (as a string)
    :param item_values: A dictionary with the values for the items
    :return: Expression with replaced values
    """
    # Sort items by length (descending) to avoid partial replacements
    sorted_items = sorted(item_values.items(), key=lambda x: len(x[0]) if x[0] else 0, reverse=True)
    
    for item, value in sorted_items:
        if item is None:
            continue
            
        # Check if the value is a number (int or float)
        if value is None:
            expression = expression.replace(item, 'None')
        elif isinstance(value, (int, float)):
            expression = expression.replace(item, str(value))  # Number remains unchanged
        elif isinstance(value, str):
            # Special handling for non-numeric strings
            try:
                # Try to convert to float
                float_value = float(value)
                expression = expression.replace(item, str(float_value))
            except (ValueError, TypeError):
                # If it's truly a string, replace with quoted string
                expression = expression.replace(item, f'"{value}"')
        else:
            logging.error(f"Unsupported data type for item {item}: {type(value)}")
    
    return expression

def convert_to_numeric_lists(expression):
    """
    Convert string representations of lists to numeric lists for statistics functions
    """
    # Pattern to find lists in statistics functions
    pattern = r'statistics\.(median|stdev|mean|variance|pstdev|pvariance)\(\[(.*?)\]\)'
    
    def replace_list(match):
        func_name = match.group(1)
        list_content = match.group(2)
        
        # Split the items and convert to numeric where possible
        items = [item.strip() for item in list_content.split(',')]
        numeric_items = []
        
        for item in items:
            try:
                # Try to convert to float
                if item != 'None' and item != 'undefined' and item != '':
                    # Remove quotes if present
                    item = item.strip('"').strip("'")
                    numeric_items.append(str(float(item)))
            except:
                # Skip non-numeric values
                pass
        
        if numeric_items:
            return f'statistics.{func_name}([{", ".join(numeric_items)}])'
        else:
            return f'None'  # Return None if no valid numeric values
    
    return re.sub(pattern, replace_list, expression)
