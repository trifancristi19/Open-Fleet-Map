import psycopg2
from config import DB_CONFIG

def create_test_database():
    # Connect to default database
    conn = psycopg2.connect(
        dbname='postgres',
        user=DB_CONFIG['user'],
        password=DB_CONFIG['password'],
        host=DB_CONFIG['host'],
        port=DB_CONFIG['port']
    )
    conn.autocommit = True
    cur = conn.cursor()
    
    try:
        # Create test database if it doesn't exist
        cur.execute("SELECT 1 FROM pg_database WHERE datname = 'test_db'")
        if not cur.fetchone():
            cur.execute("CREATE DATABASE test_db")
            print("Test database created successfully")
        else:
            print("Test database already exists")
    except Exception as e:
        print(f"Error creating test database: {e}")
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    create_test_database() 