
import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()
client = MongoClient(os.getenv("MONGODB_URI"))

db = client["real_estate"]
collection = db["property_test"]

collection.update_one(
    {"_id": 1},
    {"$set": {
        "address": "Manama, Bahrain",
        "price": 85000
    }},
    upsert=True
)

print(collection.find_one({"_id": 1}, {"_id": 0}))
client.close()
