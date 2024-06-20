import os
from metadata_processing.logging_utils import logging

def delete_all_files_in_folder(folder_path):
    # Loesche alle vorhandenen Dateien im Ordner
    for file in os.listdir(folder_path):
        file_path = os.path.join(folder_path, file)
        if os.path.isfile(file_path):
            os.remove(file_path)