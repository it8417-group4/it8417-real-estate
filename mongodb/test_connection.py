
import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

uri = os.getenv("MONGODB_URI")

if not uri:
    raise ValueError("MONGODB_URI not found in .env")

client = MongoClient(uri, serverSelectionTimeoutMS=10000)
client.admin.command("ping")

print("Successfully connected to MongoDB Atlas!")
client.close()
