import os
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

class Config:
    # MongoDB
    MONGO_URL = os.environ['MONGO_URL']
    DB_NAME = os.environ['DB_NAME']
    
    # Groq
    GROQ_API_KEY = os.environ['GROQ_API_KEY']
    GROQ_MODEL = "llama-3.3-70b-versatile"
    
    # BrightData
    BRIGHTDATA_API_KEY = os.environ['BRIGHTDATA_API_KEY']
    BRIGHTDATA_DATASET_ID = os.environ['BRIGHTDATA_DATASET_ID']
    BRIGHTDATA_API_URL = "https://api.brightdata.com/datasets/v3/trigger"
    
    # JWT
    JWT_SECRET = os.environ['JWT_SECRET']
    JWT_ALGORITHM = os.environ['JWT_ALGORITHM']
    JWT_EXPIRATION_HOURS = int(os.environ['JWT_EXPIRATION_HOURS'])
    
    # Redis
    REDIS_HOST = os.environ.get('REDIS_HOST', 'localhost')
    REDIS_PORT = int(os.environ.get('REDIS_PORT', 6379))
    REDIS_DB = int(os.environ.get('REDIS_DB', 0))
    REDIS_URL = f"redis://{os.environ.get('REDIS_HOST', 'localhost')}:{os.environ.get('REDIS_PORT', 6379)}/{os.environ.get('REDIS_DB', 0)}"
    REDIS_MAX_CONNECTIONS = int(os.environ.get('REDIS_MAX_CONNECTIONS', 50))  # Pool size for 10K users
    
    # PayPal
    PAYPAL_MODE = os.environ.get('PAYPAL_MODE', 'sandbox')
    PAYPAL_CLIENT_ID = os.environ.get('PAYPAL_CLIENT_ID', '')
    PAYPAL_CLIENT_SECRET = os.environ.get('PAYPAL_CLIENT_SECRET', '')
    
    # Admin
    ADMIN_EMAIL = os.environ['ADMIN_EMAIL']
    ADMIN_PASSWORD = os.environ['ADMIN_PASSWORD']
    
    # Credits & Plans
    FREE_CREDITS = 20
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*').split(',') 

config = Config()