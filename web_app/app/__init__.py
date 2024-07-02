from flask import Flask
from app.main import main  # Import the 'main' Blueprint
from web_app.config import Config

def create_app():
    app = Flask(__name__)
    
    # Apply the configuration
    app.config.from_object(Config)
    
    # Register 'main' Blueprint with the Flask app
    app.register_blueprint(main)
    
    return app
