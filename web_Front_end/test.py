def parse_expression(expression):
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
    operands_list= [f'{operand.strip()}' for operand in operands_part if operand.strip()]
    true_part = expression[index_question_mark + 1:index_colon].strip()
    false_part = expression[index_colon + 1:].strip()

    expression =f"{before_operator} in {operands_list} if {true_part} else {false_part}"

    return expression


# Beispielaufruf
expression = '1 not in 1 1 1 1 1 10 0 ? 1 : 0'
expression = parse_expression(expression)

print('Ex:', expression)
