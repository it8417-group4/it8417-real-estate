# Flow 3 (S4): upserts the sample inspection reports in their own collection,
# real_estate.inspection_reports; each report references its property through property_id.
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
    db = client["real_estate"]
    inspections = db["inspection_reports"]

    report = {
        "property_id": 1001,
        "inspection_date": datetime.now(timezone.utc),
        "inspector_name": "S4 Test Inspector",
        "status": "Completed",
        "findings": [
            {
                "area": "Kitchen",
                "condition": "Good",
                "description": "Sample inspection finding"
            }
        ],
        "notes": "Test data only - not a real inspection."
    }

    result = inspections.update_one(
        {"_id": "INS-1001-001"},
        {"$setOnInsert": report},
        upsert=True
    )

    inspections.create_index("property_id")

    # Create 10 sample inspection reports
    properties = list(
        db["property_interest"]
        .find({}, {"_id": 1})
        .sort("_id", 1)
        .limit(10)
    )

    added = 0

    for property_doc in properties:
        property_id = property_doc["_id"]

        result = inspections.update_one(
            {"_id": f"INS-W2-{property_id}"},
            {
                "$setOnInsert": {
                    "property_id": property_id,
                    "inspector": "S4 Demo Inspector",
                    "inspected_at": datetime.now(timezone.utc),
                    "overall_condition": "Good",
                    "findings": [
                        {
                            "area": "Kitchen",
                            "severity": "Low",
                            "note": "Sample inspection for testing"
                        }
                    ],
                    "notes": "Demo data only"
                }
            },
            upsert=True
        )

        if result.upserted_id is not None:
            added += 1

    print("Sample inspection reports added:", added)

    print("Inspection inserted:", result.upserted_id is not None)
    print("Total inspections:", inspections.count_documents({}))

finally:
    client.close()
