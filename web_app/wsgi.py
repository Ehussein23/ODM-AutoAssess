import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from web_app.app import create_app
import logging
from flask.logging import default_handler

# Create the Flask app
app = create_app()

app.logger.setLevel(logging.INFO)
# Remove default Flask handler to avoid duplicate logs
app.logger.removeHandler(default_handler)


# Different WSGI servers for Windows and Linux/Docker
if __name__ == "__main__":
    if os.name == "nt":  # Windows uses Waitress
        from waitress import serve
        print("Running with Waitress (Windows)")
        serve(app, host="0.0.0.0", port=5000, threads=8)
    else:  # Linux/Docker uses Gunicorn
        print("Running with Gunicorn (Linux)")
        from gunicorn.app.wsgiapp import run
        sys.argv = ["gunicorn", "-k", "gevent", "-w", "8", "-b", "0.0.0.0:5000", "wsgi:app"]
        run()

