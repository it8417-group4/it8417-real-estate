
import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

client = MongoClient(
    os.environ["MONGODB_URI"],
    serverSelectionTimeoutMS=10000
)

try:
    collection = client["real_estate"]["property_interest"]

    comments = collection.update_many(
        {"buyer_comments": {"$exists": False}},
        {"$set": {"buyer_comments": []}}
    )

    favorites = collection.update_many(
        {"favorites": {"$exists": False}},
        {"$set": {"favorites": 0}}
    )

    print("Comments initialized:", comments.modified_count)
    print("Favorites initialized:", favorites.modified_count)
    print("Total properties:", collection.count_documents({}))

finally:
    client.close()
