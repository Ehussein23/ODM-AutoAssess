import re

def evaluate_expression(expr):
    # Basisfall: Wenn der Ausdruck nur aus Zahlen oder Buchstaben besteht, geben Sie ihn einfach zurück
    
    if expr.isdigit() or expr.isalpha():
        return expr
    
    # Finde die innersten Klammern und werte ihren Inhalt aus
    start = expr.rfind('(')  # Findet die letzte öffnende Klammer
    end = expr.find(')', start)  # Findet die schließende Klammer entsprechend zur letzten öffnenden Klammer
    
    if start != -1 and end != -1:  # Wenn Klammern gefunden wurden
        inner_expr = expr[start + 1:end]  # Extrahiere den Inhalt zwischen den Klammern
        result_inner = calc(inner_expr)  # Rekursiver Aufruf für den inneren Ausdruck
        expr = expr[:start] + str(result_inner) + expr[end + 1:]  # Ersetze den inneren Ausdruck durch das Ergebnis

    elif start == -1 and end == -1:
        return calc(expr)

    # Rekursiver Aufruf für den restlichen Ausdruck
    return evaluate_expression(expr)


def calc(expr):

    expr = re.findall(r'\S+', expr)

    operands = []
    operators = []
    # Iterate over the parts of the FormalExpression
    for part in expr:
        if part in ['==', '&&', '||', '?', '>=', '<=', '>', '<', '!=', '+', '-', '*', '/', '^',':', '!']:
            operators.append(part)
        elif part not in ['(', ')', ' ']:
            if part.isdigit():
                operands.append(float(part))
            else:
                operands.append(part)
    
    result = operands[0]

    if any(operator in ['+', '-', '*', '/', '^'] for operator in operators):

        for operator, operands in zip(operators, operands[1:]):
            if operator == '+':
                result += operands
            elif operator == '-':
                result -= operands
            elif operator == '*':
                result *= float(operands)  # Convert operand_value to float before multiplication
            elif operator == '/':
                result /= float(operands)  # Convert operand_value to float before division
            elif operator == '^':
                result = result ** float(operands)  # Convert operand_value to float before exponentiation
    
    elif any (operator in  ['>=', '?', ':','==', '&&', '||', '?', '>=', '<=', '>', '<', '!='] for operator in operators):
        check = evaluate_expr(float(result), float(operands[1]), operators[0])
        if check:
            result = operands[2]
        else:
            result = operands [3]

    return result

def evaluate_expr(left_operand, right_operand, token):
    stack = []
    if token == '==':
        stack.append(left_operand == right_operand)
    elif token == '!=':
        stack.append(left_operand != right_operand)
    elif token == '&&':
        stack.append(left_operand and right_operand)
    elif token == '||':
        stack.append(left_operand or right_operand)
    elif token == '>=':
        stack.append(left_operand >= right_operand)
    elif token == '<=':
        stack.append(left_operand <= right_operand)
    elif token == '>':
        stack.append(left_operand > right_operand)
    elif token == '<':
        stack.append(left_operand < right_operand)

    return stack[0]

# Beispielverwendung
expression = '((1 + 8) >= 3 ? 1 : 0) >= 1 ? "Jßßßßß" : "Nein"'
result = evaluate_expression(expression)
print(result)

