# CRUD on the extended documents (S4): adds a test comment ($push), changes its rating ($set), raises
# favorites ($inc), reads the document, then undoes every change.
from datetime import datetime, timezone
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

    property_doc = collection.find_one({"_id": 1001})

    if property_doc:
        print("Property ID:", property_doc["_id"])
        print("Address:", property_doc["address"])
        print("Price:", property_doc["price"])
        print("Comments:", len(property_doc.get("buyer_comments", [])))
        print("Favorites:", property_doc.get("favorites", 0))
    else:
        print("Property not found.")

    # CREATE: Add a test buyer comment
    result = collection.update_one(
        {
            "_id": 1001,
            "buyer_comments.comment_id": {"$ne": "S4-CRUD-TEST"}
        },
        {
            "$push": {
                "buyer_comments": {
                    "comment_id": "S4-CRUD-TEST",
                    "buyer": "S4 CRUD Tester",
                    "text": "Great property for testing!",
                    "rating": 5,
                    "created_at": datetime.now(timezone.utc)
                }
            }
        }
    )

    # UPDATE: Change test comment rating and increase favorites
    update_result = collection.update_one(
        {
            "_id": 1001,
            "buyer_comments": {
                "$elemMatch": {
                    "comment_id": "S4-CRUD-TEST",
                    "rating": 5
                }
            }
        },
        {
            "$set": {"buyer_comments.$.rating": 4},
            "$inc": {"favorites": 1}
        }
    )

    # DELETE: Remove only our temporary CRUD test comment
    delete_result = collection.update_one(
        {"_id": 1001},
        {
            "$pull": {
                "buyer_comments": {
                    "comment_id": "S4-CRUD-TEST"
                }
            }
        }
    )

    # Restore favorites after the CRUD test
    if update_result.modified_count == 1:
        collection.update_one(
            {"_id": 1001},
            {"$inc": {"favorites": -1}}
        )
        print("Test favorite increment restored")

    print("DELETE - Test comment removed:", delete_result.modified_count == 1)

    print("UPDATE - Rating changed:", update_result.modified_count == 1)

    print("CREATE - Comment added:", result.modified_count == 1)

finally:
    client.close()
