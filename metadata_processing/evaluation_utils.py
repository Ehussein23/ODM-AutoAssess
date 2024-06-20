from metadata_processing.logging_utils import logging
from metadata_processing.globals import keywords_and_operators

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
