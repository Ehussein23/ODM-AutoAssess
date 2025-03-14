'''
import os
from metadata_processing.logging_utils import logging

def delete_all_files_in_folder(folder_path):
    # Loesche alle vorhandenen Dateien im Ordner
    for file in os.listdir(folder_path):
        file_path = os.path.join(folder_path, file)
        if os.path.isfile(file_path):
            os.remove(file_path)

'''

'''
import os
from metadata_processing.logging_utils import logging

def delete_all_files_in_folder(folder_path):
    """Löscht alle Dateien im angegebenen Ordner. Überspringt Dateien, die nicht gelöscht werden können."""
    if not os.path.exists(folder_path):
        return
        
    for file in os.listdir(folder_path):
        file_path = os.path.join(folder_path, file)
        try:
            if os.path.isfile(file_path):
                os.remove(file_path)
        except Exception as e:
            # Bei Fehlern einfach weitermachen und Fehler loggen
            logging.warning(f"Konnte {file_path} nicht löschen: {e}")
            continue
            
'''

import os
import shutil
from metadata_processing.logging_utils import logging

def delete_all_files_in_folder(folder_path):
    """Löscht alle Dateien in einem Ordner, schließt Logfile-Handler und behandelt blockierte Dateien."""
    if not os.path.exists(folder_path):
        os.makedirs(folder_path, exist_ok=True)
        return
    
    # Schließe alle Logger-Handler, die möglicherweise Dateien im Zielordner geöffnet haben
    for handler in logging.getLogger().handlers:
        if isinstance(handler, logging.FileHandler):
            log_path = os.path.abspath(handler.baseFilename)
            if os.path.dirname(log_path) == os.path.abspath(folder_path):
                logging.info(f"Schließe Handler für: {log_path}")
                handler.close()
                logging.getLogger().removeHandler(handler)
    
    # Jetzt alle Dateien löschen
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        try:
            if os.path.isfile(file_path):
                try:
                    os.unlink(file_path)
                except PermissionError:
                    # Wenn die Datei noch blockiert ist, versuche es mit force=True bei Windows
                    logging.warning(f"Erste Löschversuch für {file_path} fehlgeschlagen, versuche alternative Methode...")
                    try:
                        # Alternative Methode für Windows
                        import win32file
                        import win32con
                        
                        # Setze Datei auf "delete on close"
                        win32file.MoveFileEx(
                            file_path, 
                            None, 
                            win32con.MOVEFILE_DELAY_UNTIL_REBOOT
                        )
                        logging.info(f"Datei {file_path} für Löschen beim Neustart markiert.")
                    except ImportError:
                        logging.warning("win32file nicht verfügbar, Datei kann nicht gelöscht werden.")
                    except Exception as e:
                        logging.warning(f"Alternative Löschmethode für {file_path} fehlgeschlagen: {e}")
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path, ignore_errors=True)
        except Exception as e:
            # Bei Fehlern beim Löschen einfach weitermachen
            logging.warning(f"Konnte {file_path} nicht löschen: {e}")
            continue
