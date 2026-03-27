import os

# Base directory of this file
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    # -------------------------------------------------------
    # SQLite (default - works without any DB installation!)
    # To switch to MySQL, set USE_MYSQL=true in environment
    # -------------------------------------------------------
    USE_MYSQL = os.environ.get('USE_MYSQL', 'false').lower() == 'true'

    if USE_MYSQL:
        MYSQL_HOST     = os.environ.get('MYSQL_HOST', 'localhost')
        MYSQL_PORT     = int(os.environ.get('MYSQL_PORT', 3306))
        MYSQL_USER     = os.environ.get('MYSQL_USER', 'root')
        MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
        MYSQL_DB       = os.environ.get('MYSQL_DB', 'smart_timetable')
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}"
            f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
        )
    else:
        # Vercel has read-only filesystem except /tmp
        # Use /tmp on Vercel, local path otherwise
        IS_VERCEL = os.environ.get('VERCEL', False)
        if IS_VERCEL:
            db_path = '/tmp/timetable.db'
        else:
            db_path = os.path.join(BASE_DIR, 'timetable.db')
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_path}"


    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ.get('SECRET_KEY', 'smart-timetable-secret-2026')

    # Days of week for timetable
    DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']

