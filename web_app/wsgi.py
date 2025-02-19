import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from waitress import serve
from web_app.app import create_app

import logging
from flask.logging import default_handler

# Create the Flask app
app = create_app()

app.logger.setLevel(logging.INFO)
# Remove default Flask handler to avoid duplicate logs
app.logger.removeHandler(default_handler)


if __name__ == "__main__":
    serve(app, host="0.0.0.0", port=5000, threads=8)

