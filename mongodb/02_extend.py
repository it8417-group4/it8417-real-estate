# Flow 3, step 2 of the MongoDB load (S4): adds buyer_comments and favorites to the documents that
# 01_import.py created in real_estate.property_interest. Safe to re-run: existing comments stay, and a
# property that already has a comment gets no sample comment.
import os
from datetime import datetime, timezone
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

    # Add one sample comment to each of the first 12 properties that has no comment yet
    property_ids = [
        doc["_id"]
        for doc in collection.find({}, {"_id": 1})
        .sort("_id", 1).limit(12)
    ]

    added = 0

    for i, property_id in enumerate(property_ids):
        buyer_name = f"S4 Demo Buyer {property_id}"

        result = collection.update_one(
            {
                "_id": property_id,
                "buyer_comments": {"$size": 0}
            },
            {
                "$push": {
                    "buyer_comments": {
                        "buyer": buyer_name,
                        "text": "Sample buyer feedback for Week 2 testing.",
                        "rating": (i % 5) + 1,
                        "created_at": datetime.now(timezone.utc)
                    }
                }
            }
        )

        added += result.modified_count

    print("Sample comments added:", added)

    print("Comments initialized:", comments.modified_count)
    print("Favorites initialized:", favorites.modified_count)
    print("Total properties:", collection.count_documents({}))

finally:
    client.close()
