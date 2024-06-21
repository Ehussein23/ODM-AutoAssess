import os
import logging
from metadata_processing.file_utils import delete_all_files_in_folder

def initialize_logging(FileName, user_folder):
    # Definiere den Dateipfad zum Ordner, in dem das Protokoll gespeichert werden soll
    log_folder = os.path.join(user_folder, "logs")

    # Erstelle den Ordner, wenn er nicht existiert
    os.makedirs(log_folder, exist_ok=True)

    # Loesche alle vorhandenen Logdateien im Ordner
    delete_all_files_in_folder(log_folder)

    # Generiere einen eindeutigen Dateinamen fuer das Protokoll basierend auf dem aktuellen Zeitstempel
    logfile = os.path.join(log_folder, f"{FileName}.log")

    # Ueberpruefe, ob bereits ein Handler fuer das Root-Logger-Objekt vorhanden ist
    if not any(isinstance(handler, logging.FileHandler) for handler in logging.getLogger().handlers):
        # Konfiguriere das Logging mit dem neuen Dateinamen
        logging.basicConfig(filename=logfile, level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        print(logfile)  
    