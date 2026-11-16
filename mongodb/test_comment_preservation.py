
import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

client = MongoClient(os.environ["MONGODB_URI"])
collection = client["real_estate"]["property_interest"]

result = collection.update_one(
    {"_id": 1001, "buyer_comments.text": {"$ne": "S4 preservation test"}},
    {"$push": {"buyer_comments": {
        "buyer": "S4 Test",
        "text": "S4 preservation test",
        "rating": 5,
        "created_at": datetime.now(timezone.utc)
    }}}
)

print("Test comment added:", result.modified_count == 1)
client.close()
