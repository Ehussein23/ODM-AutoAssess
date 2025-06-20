import sys
import os

from sympy import false
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
import logging
from flask.logging import default_handler
import time
from flask import request


app , celery = create_app()
#app = create_app()
#print(type(app), app)

app.logger.setLevel(logging.INFO)
app.logger.removeHandler(default_handler)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)