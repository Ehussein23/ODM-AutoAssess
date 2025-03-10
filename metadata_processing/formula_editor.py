import re

def tokenize(input_text):
    # Tokenisierung mit regulären Ausdrücken
    tokens = re.findall(r"[A-Za-z0-9']+|[-+*/()]", input_text)
    return tokens

def evaluate(tokens):
    # Implementiere hier deine Logik zur Auswertung der Tokens
    # Zum Beispiel: Iterative Berechnung unter Beachtung der Operatorpräzedenz und Klammerung
    pass

# Beispielaufruf
input_text = "x+'abc'*(3-y)"
input_text2 = "item1+'abc'*(3-65)"
tokens = tokenize(input_text2)
result = evaluate(tokens)
#print(tokens)
#print(f"Ergebnis der Berechnung: {result}")
