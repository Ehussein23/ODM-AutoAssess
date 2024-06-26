# web_app/app/__init__.py

from flask import Flask
from .main import main  # Import the 'main' Blueprint

def create_app():
    app = Flask(__name__)
    
    # Register 'main' Blueprint with the Flask app
    app.register_blueprint(main)
    
    return app
