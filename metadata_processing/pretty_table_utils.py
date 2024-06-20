from prettytable import PrettyTable

def create_pretty_table(fields, class_name):
    table = PrettyTable()
    table.field_names = [''] + fields
    table.max_table_width = 100  # Setzen Sie die maximale Breite auf 100
    return table

# Funktion zum Hinzufuegen von Daten zu einer PrettyTable
def add_data_to_table(table, fields, data):
    for idx, row_data in enumerate(data, start=1):
        row = [idx] + [row_data.get(field, '-') for field in fields]
        table.add_row(row)
