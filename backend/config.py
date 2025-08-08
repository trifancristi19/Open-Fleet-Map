import os
from dotenv import load_dotenv

load_dotenv()

# Database Configuration
DB_CONFIG = {
    'dbname': os.getenv('DB_NAME', 'ais_data'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD'),
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5432')
}

# API Configuration
API_CONFIG = {
    'api_key': os.getenv('AISHUB_API_KEY')
}