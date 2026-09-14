import os
import shutil
from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv

# Load .env from the project root (one level up from this file's folder)
basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '..', '.env'))

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'polar-secret-key-2026')

# Handle SQLite DB resolution & serverless /tmp copying for Vercel
bundled_db = os.path.abspath(os.path.join(basedir, '..', 'instance', 'voyage.db'))
tmp_db = '/tmp/voyage.db'

if os.environ.get('VERCEL') or not os.access(os.path.dirname(bundled_db) or '.', os.W_OK):
    if os.path.exists(bundled_db) and not os.path.exists(tmp_db):
        try:
            shutil.copy2(bundled_db, tmp_db)
        except Exception:
            pass
    active_db = tmp_db if os.path.exists(tmp_db) else bundled_db
else:
    active_db = bundled_db

app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', f'sqlite:///{active_db}')
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'connect_args': {
        'timeout': 30,
        'check_same_thread': False
    }
}

db = SQLAlchemy(app)

from sqlalchemy import event
from sqlalchemy.engine import Engine

@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=DELETE;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.close()
    except Exception:
        pass

bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
try:
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
except OSError:
    app.config['UPLOAD_FOLDER'] = '/tmp'

ALLOWED_EXTENSIONS = {
    'report': {'pdf', 'docx'},
    'publication': {'pdf', 'docx'},
    'dataset': {'csv', 'xlsx', 'xls', 'json'},
    'photo': {'jpg', 'jpeg', 'png', 'webp'},
    'video': {'mp4', 'mov', 'webm'},
}


def allowed_file(filename, asset_type):
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS.get(asset_type, set())


from project.models import Admin
from project import routes

with app.app_context():
    try:
        db.create_all()
    except Exception:
        pass
