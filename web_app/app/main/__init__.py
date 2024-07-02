from flask import Blueprint

# Create a Blueprint object
main = Blueprint('main', __name__, static_folder='static', template_folder='templates')

# Import routes and handlers
from . import routes
