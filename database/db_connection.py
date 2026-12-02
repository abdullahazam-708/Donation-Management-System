import pymysql
from pymysql.cursors import DictCursor
from config import Config

def get_db_connection(use_database=True):
    """
    Establishes and returns a connection to MySQL server.
    If use_database is True, connects directly to DB_NAME.
    If False, connects without database specified (used during DB creation).
    """
    connection_params = {
        'host': Config.DB_HOST,
        'port': Config.DB_PORT,
        'user': Config.DB_USER,
        'password': Config.DB_PASSWORD,
        'charset': 'utf8mb4',
        'cursorclass': DictCursor,
        'autocommit': False
    }
    
    if use_database:
        connection_params['database'] = Config.DB_NAME
        
    return pymysql.connect(**connection_params)

def test_connection():
    """
    Tests MySQL server and database connectivity.
    Returns (success: bool, message: str)
    """
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("SELECT DATABASE() AS current_db, VERSION() AS version;")
            row = cursor.fetchone()
        conn.close()
        return True, f"Connected to MySQL {row['version']} - Database: {row['current_db']}"
    except Exception as e:
        return False, str(e)
