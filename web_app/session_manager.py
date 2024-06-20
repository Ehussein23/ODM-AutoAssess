from flask import Flask, session, request
import os
import shutil

app = Flask(__name__)
app.secret_key = 'supersecretkey'
UPLOAD_FOLDER = 'uploads'

@app.before_request
def make_session_folder():
    session_id = session.get('id', None)
    if session_id is None:
        session_id = str(os.urandom(16))
        session['id'] = session_id
    user_folder = os.path.join(UPLOAD_FOLDER, session_id)
    if not os.path.exists(user_folder):
        os.makedirs(user_folder)

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return 'No file part'
    file = request.files['file']
    if file.filename == '':
        return 'No selected file'
    session_id = session['id']
    user_folder = os.path.join(UPLOAD_FOLDER, session_id)
    file.save(os.path.join(user_folder, file.filename))
    return 'File uploaded successfully'

@app.route('/cleanup')
def cleanup():
    session_id = session.get('id', None)
    if session_id:
        user_folder = os.path.join(UPLOAD_FOLDER, session_id)
        if os.path.exists(user_folder):
            shutil.rmtree(user_folder)
        session.pop('id', None)
    return 'Session cleaned up'

@app.route('/logout')
def logout():
    return cleanup()

if __name__ == '__main__':
    app.run(debug=True)
