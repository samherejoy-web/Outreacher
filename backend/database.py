from motor.motor_asyncio import AsyncIOMotorClient
from config import config
import logging

logger = logging.getLogger(__name__)

class Database:
    client: AsyncIOMotorClient = None
    
    @classmethod
    async def connect_db(cls):
        try:
            # Configure connection pooling for high concurrency (10K+ users)
            cls.client = AsyncIOMotorClient(
                config.MONGO_URL,
                maxPoolSize=100,  # Maximum connections in pool
                minPoolSize=10,   # Minimum connections to maintain
                maxIdleTimeMS=30000,  # Close idle connections after 30s
                serverSelectionTimeoutMS=5000,  # 5 second timeout
                connectTimeoutMS=10000,  # 10 second connection timeout
                socketTimeoutMS=20000,  # 20 second socket timeout
            )
            # Test connection
            await cls.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB with connection pooling (maxPoolSize=100)")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    @classmethod
    async def close_db(cls):
        if cls.client:
            cls.client.close()
            logger.info("MongoDB connection closed")
    
    @classmethod
    def get_db(cls):
        return cls.client[config.DB_NAME]

db = Database()