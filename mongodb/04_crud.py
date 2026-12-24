# CRUD on the extended documents (S4): adds a test comment ($push), reads it back, changes its rating
# ($set) and raises favorites ($inc), then removes the comment ($pull) and restores favorites. Every step
# prints what MongoDB holds after it. Only property 1001 is used, and the last line checks that the
# document is the same as before the test.
from datetime import datetime, timezone
import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

PROPERTY_ID = 1001
TEST_ID = "S4-CRUD-TEST"

client = MongoClient(
    os.environ["MONGODB_URI"],
    serverSelectionTimeoutMS=10000
)

try:
    collection = client["real_estate"]["property_interest"]

    def show(step):
        # READ: the number of comments, the favourites and the rating of the test comment
        doc = collection.find_one({"_id": PROPERTY_ID})
        test = [c for c in doc.get("buyer_comments", []) if c.get("comment_id") == TEST_ID]
        rating = test[0]["rating"] if test else "no test comment"
        print(f"{step}: comments {len(doc.get('buyer_comments', []))}, "
              f"favorites {doc.get('favorites', 0)}, test rating {rating}")
        return doc

    before = collection.find_one({"_id": PROPERTY_ID})
    if before is None:
        raise SystemExit("Property not found.")
    print("Property", before["_id"], "-", before["address"])
    show("BEFORE")

    try:
        # CREATE: add a test buyer comment, unless one is already there
        created = collection.update_one(
            {"_id": PROPERTY_ID, "buyer_comments.comment_id": {"$ne": TEST_ID}},
            {"$push": {"buyer_comments": {
                "comment_id": TEST_ID,
                "buyer": "S4 CRUD Tester",
                "text": "Great property for testing!",
                "rating": 5,
                "created_at": datetime.now(timezone.utc)
            }}}
        )
        print("CREATE  modified", created.modified_count)
        show("READ after CREATE")

        # UPDATE: change the rating of the test comment and raise favorites by one
        updated = collection.update_one(
            {"_id": PROPERTY_ID,
             "buyer_comments": {"$elemMatch": {"comment_id": TEST_ID, "rating": 5}}},
            {"$set": {"buyer_comments.$.rating": 4}, "$inc": {"favorites": 1}}
        )
        print("UPDATE  modified", updated.modified_count)
        show("READ after UPDATE")
        if updated.modified_count == 1:
            collection.update_one({"_id": PROPERTY_ID}, {"$inc": {"favorites": -1}})
    finally:
        # DELETE: remove only the test comment, also when a step above failed
        deleted = collection.update_one(
            {"_id": PROPERTY_ID},
            {"$pull": {"buyer_comments": {"comment_id": TEST_ID}}}
        )
        print("DELETE  modified", deleted.modified_count)

    after = show("READ after DELETE")
    print("Document same as before:", after == before)

finally:
    client.close()
