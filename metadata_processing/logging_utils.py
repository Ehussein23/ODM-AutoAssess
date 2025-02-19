# import os
# import logging
# from metadata_processing.file_utils import delete_all_files_in_folder

# def initialize_logging( user_folder,FileName="default"):
#     if user_folder is None:
#         raise ValueError("user_folder must be specified")

#     # Definiere den Dateipfad zum Ordner, in dem das Protokoll gespeichert werden soll
#     log_folder = os.path.join(user_folder, "logs")

#     # Erstelle den Ordner, wenn er nicht existiert
#     os.makedirs(log_folder, exist_ok=True)

#     # Loesche alle vorhandenen Logdateien im Ordner
#     delete_all_files_in_folder(log_folder)

#     # Generiere einen eindeutigen Dateinamen fuer das Protokoll basierend auf dem aktuellen Zeitstempel
#     logfile = os.path.join(log_folder, f"{FileName}.log")

#     # Ueberpruefe, ob bereits ein Handler fuer das Root-Logger-Objekt vorhanden ist
#     if not any(isinstance(handler, logging.FileHandler) for handler in logging.getLogger().handlers):
#         # Konfiguriere das Logging mit dem neuen Dateinamen
#         logging.basicConfig(filename=logfile, level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
#         print(logfile)  


import os
import logging
from metadata_processing.file_utils import delete_all_files_in_folder

def initialize_logging(log_folder, FileName="log_file"):
    if log_folder is None:
        raise ValueError("log_folder must be specified")

    os.makedirs(log_folder, exist_ok=True)

    #delete_all_files_in_folder(log_folder)

    logfile = os.path.join(log_folder, f"{FileName}.log")

    # Root-Logger abrufen
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Bestehende FileHandler entfernen, um doppelte Logs zu vermeiden
    for handler in logger.handlers[:]:
        if isinstance(handler, logging.FileHandler):
            logger.removeHandler(handler)

    # FileHandler für das Logging setzen
    file_handler = logging.FileHandler(logfile, mode="a", encoding="utf-8")
    file_handler.setLevel(logging.INFO)

    # StreamHandler für Konsolenausgabe hinzufügen (optional)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    # Log-Format definieren
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    # Handler zum Logger hinzufügen
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    print(f"Logging wird gespeichert in: {logfile}")  # Debugging-Ausgabe
