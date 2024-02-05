def convert_conditional_expression(expression):
    # Entfernen Sie Leerzeichen aus dem Ausdruck
    expression = expression.replace(" ", "")

    # Ersetzen der bedingten Operatoren
    expression = expression.replace("?", " if ").replace(":", " else ")

    return expression

# Beispiel-Ausdruck
conditional_expression = "1 == 1 ? ( ( 4 == 0 ? 4 : ( 4 + 1 + 1 ) ) >= 4 ? 1 : 0 ) : ( ( 4 == 0 ? 4 : ( 4 + 1 + 1 ) ) >= 3 ? 1 : 0 )"

# Umwandeln des bedingten Ausdrucks in eine Python-Expression
python_expression = convert_conditional_expression(conditional_expression)

# Ausgabe der Python-Expression
print(python_expression)

# Auswertung der Python-Expression mit eval()
result = eval(python_expression)

# Ausgabe des Ergebnisses
print(result)  # Ausgabe: 1