import sys
import os
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from flask import Flask
from app.main import main  # Import the 'main' Blueprint

def create_app():
    app = Flask(
        __name__,
        static_folder=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static')),
        template_folder=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'templates'))
    )

    # Konfiguration laden
    from app.config import Config
    app.config.from_object(Config)

    # Blueprint registrieren
    app.register_blueprint(main)

    return app
