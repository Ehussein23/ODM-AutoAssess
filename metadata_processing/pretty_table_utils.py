from prettytable import PrettyTable

def create_pretty_table(fields, class_name):
    table = PrettyTable()
    table.field_names = [''] + fields
<<<<<<< HEAD
    table.max_table_width = 100  # Set the maximum width to 100
=======
    table.max_table_width = 100  
>>>>>>> remotes/origin/Beshrkaadan_Masterarbeit_Neu
    return table

# Function to add data to a PrettyTable
def add_data_to_table(table, fields, data):
    for idx, row_data in enumerate(data, start=1):
        row = [idx] + [row_data.get(field, '-') for field in fields]
        table.add_row(row)
