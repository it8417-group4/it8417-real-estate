# Flow 3 (S4): adds one favourite to a property from the command line, like the button on Buyer Interest.
import os
from dotenv import load_dotenv
from pymongo import MongoClient, ReturnDocument

load_dotenv()

client = MongoClient(
    os.environ["MONGODB_URI"],
    serverSelectionTimeoutMS=10000
)

try:
    collection = client["real_estate"]["property_interest"]

    property_id = 1001

    result = collection.find_one_and_update(
        {"_id": property_id},
        {"$inc": {"favorites": 1}},
        return_document=ReturnDocument.AFTER
    )

    if result:
        print("Property ID:", property_id)
        print("Favorites:", result["favorites"])
        print("Favorite added successfully!")
    else:
        print("Property not found.")

finally:
    client.close()
