# Aggregation pipelines (S4): comment count and average rating per property, then the five most
# favourited properties. Read only.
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

    pipeline = [
        {"$unwind": "$buyer_comments"},
        {"$match": {
            "buyer_comments.rating": {"$gte": 1, "$lte": 5}
        }},
        {"$group": {
            "_id": "$_id",
            "address": {"$first": "$address"},
            "comment_count": {"$sum": 1},
            "average_rating": {"$avg": "$buyer_comments.rating"}
        }},
        {"$sort": {"average_rating": -1}}
    ]

    results = list(collection.aggregate(pipeline))

    print("COMMENTS AND AVERAGE RATING PER PROPERTY")

    for property_doc in results:
        print(f"Property ID: {property_doc['_id']} | comments: {property_doc['comment_count']} | "
              f"average rating: {round(property_doc['average_rating'], 2)}")

    # Aggregation 2: Most favorited properties
    favorites_pipeline = [
        {"$project": {
            "address": 1,
            "favorites": {"$ifNull": ["$favorites", 0]}
        }},
        {"$sort": {"favorites": -1, "_id": 1}},
        {"$limit": 5}
    ]

    print("\nTOP 5 MOST FAVORITED PROPERTIES")

    for doc in collection.aggregate(favorites_pipeline):
        print(f"Property ID: {doc['_id']} | favorites: {doc['favorites']}")

finally:
    client.close()
