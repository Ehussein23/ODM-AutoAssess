import re
from metadata_processing.logging_utils import logging
from metadata_processing.evaluation_utils import evaluate_expression
from metadata_processing.globals import keywords_and_operators

def calculate_method_value(Condition_method_def, test_case):
    global keywords_and_operators
    try:
        # Here we split the FormalExpression into parts
        expression_parts = re.findall(r'[\w.]+|[ - ]|[+\-*/^()<>=:?!&|]', Condition_method_def.get('FormalExpression', ''))
        
        if not expression_parts:
            #print(f"Error: {'no mathematical operation present'}")
            logging.info(f"Error: {'Empty calculation expression!!'}")
            return None
        #print(expression_parts)
        
        expression_OID = Condition_method_def.get('OID')
        # Here the minus sign is connected with the previous and subsequent part
        merged_parts = []
        current_part = ''

        for part in expression_parts:
            if part == '(' or part == ')':
                # '(' and ')' are considered as separate parts
                if current_part is not None and current_part != '':
                    merged_parts.append(current_part) 
                    merged_parts.append(part)
                    current_part = ''
                else: 
                    merged_parts.append(part)
                    current_part = ''
            elif part == '-':
                # Minus sign is added to the previous and subsequent part
                current_part += part
            elif part.isspace():
                # If a space is found, add the current part to the merged parts and reset it
                if current_part:
                    merged_parts.append(current_part)
                    current_part = ''
            else:
                # Add the current part to the merged parts
                current_part += part

        # Add the last current part
        if current_part:
            merged_parts.append(current_part)

        # Now merged_parts contains the parts with correct merging
        #print(merged_parts)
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
            # Prüfe ob es eine Zahl ist (auch negative Zahlen und Dezimalzahlen)
            is_number = False
            try:
                float(matching_value)
                is_number = True
            except ValueError:
                is_number = False
            
            if expression_Error and len(matching_value) > 2 and matching_value not in keywords_and_operators and not is_number:
                false_IDs.append(matching_value)                      
            # Convert the value to float (if not already) and append to operand_values
            operand_values.append(matching_value)

        #print(operand_values)
        if "Condition is not met" in operand_values or "Insufficient calculation !..Please check your definition..!" in operand_values:
            logging.info(f"invalid operand values: {operand_values}")
            logging.error(f"Error! Unanswered question due to an unmet condition used {e}", exc_info=True)
            return None
        
        if expression_Error and false_IDs:
            false_IDs_str = ', '.join(false_IDs)  # Convert the list to a comma-separated string
            logging.error(f"expression_Error: Wrong expression definition [{false_IDs_str}] {'is' if len(false_IDs) == 1 else 'are'} not valid ID{'s' if len(false_IDs) != 1 else ''}")

        expression_string = ' '.join(map(str, operand_values))
        #print(expression_string)
        logging.info(f"expression_Value: {expression_string}")
  
        expression_string = convert_conditional_expression(expression_string)
        result = evaluate_expression(expression_string)
      
        return result
    
    except Exception as e:
        # Handle exceptions here, you can #print an error message or log the exception
        logging.error(
            f"{expression_OID}_expression: {merged_parts},\n"
            f"operand_values: {expression_string}\n"
            f"Error in calculating the method or conditional value: {e}",
            exc_info=True
        )
        return None

def convert_conditional_expression(expression):
    # Remove spaces from the expression
    try:
        if 'allItemsSet' in expression:
            expression = allItemsSet(expression)

        if 'isSet' in expression:            
            def evaluate_isSet(match):
                value = int(match.group(1))  # Extract the value from the parentheses
                return str(int(value is not None))  # Convert to True or False

            # Replace isSet expressions with True or False depending on the value in the parentheses
            expression = re.sub(r'isSet\s*\((.*?)\)', lambda match: evaluate_isSet(match), expression)

        if '! (' in expression or '!(' in expression:
            # Replace '!' within parentheses with 'not'
            expression = expression.replace('! (', 'not (') 
        if 'AND' in expression or '&&' in expression:
            expression = expression.replace("AND", "and")
        if '&&' in expression:
            expression = expression.replace("&&", "and")
        if 'OR' in expression or '||' in expression:
            expression = expression.replace("OR", "or")
        if '||' in expression:
            expression = expression.replace("||", "or")
        if '^' in expression:
            expression = expression.replace("^", "**")

        return expression
    except Exception as e:
        # Error handling and logging of errors
        logging.error(f"Error in converting the calculation expression: {e}", exc_info=True)

def allItemsSet(expression):
    def allItems(items):
        return '0' if 'None' in items or 'undefined' in items else '1'
    
    def replaceAllItems(match):
        items = match.group(1).split()
        return allItems(items)
    
    return re.sub(r'allItemsSet\s*\((.*?)\)', replaceAllItems, expression)
