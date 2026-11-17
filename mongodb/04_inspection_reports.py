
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

    print("Inspection inserted:", result.upserted_id is not None)
    print("Total inspections:", inspections.count_documents({}))

finally:
    client.close()
