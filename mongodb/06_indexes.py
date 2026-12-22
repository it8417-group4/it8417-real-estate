# Indexes (S4): creates favorites_desc_id_asc and the inspection_reports property_id index if they are
# missing, and prints explain() counts with and without them.
import os
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING

load_dotenv()

client = MongoClient(
    os.environ["MONGODB_URI"],
    serverSelectionTimeoutMS=10000
)

try:
    collection = client["real_estate"]["property_interest"]

    # Query used to show most-favorited properties
    def favorite_query():
        return collection.find(
            {},
            {"_id": 1, "favorites": 1}
        ).sort([
            ("favorites", DESCENDING),
            ("_id", ASCENDING)
        ]).limit(5)

    # The same query without an index: $natural forces a collection scan, so the comparison also
    # works on a re-run, when the index already exists
    before = favorite_query().hint({"$natural": 1}).explain()
    print("FAVOURITES - COLLECTION SCAN")
    print("Documents examined:",
          before["executionStats"]["totalDocsExamined"])
    print("Keys examined:",
          before["executionStats"]["totalKeysExamined"])

    # Create index for the most-favorited properties query
    collection.create_index(
        [("favorites", DESCENDING), ("_id", ASCENDING)],
        name="favorites_desc_id_asc"
    )

    # Explain query performance with the index
    after = favorite_query().explain()
    print("\nFAVOURITES - WITH INDEX")
    print("Documents examined:",
          after["executionStats"]["totalDocsExamined"])
    print("Keys examined:",
          after["executionStats"]["totalKeysExamined"])

    print("\nIndexes:")
    for index in collection.list_indexes():
        print(index["name"])

    # Index 2: Find inspection reports by property ID
    reports = client["real_estate"]["inspection_reports"]

    query = {"property_id": 1001}

    # Test a collection scan without using an index
    before_reports = reports.find(query).hint(
        {"$natural": 1}
    ).explain()

    # Reuse an existing property_id index, or create one
    report_index = next(
        (
            idx["name"]
            for idx in reports.list_indexes()
            if list(idx["key"].items()) == [("property_id", 1)]
        ),
        None
    )

    if report_index is None:
        report_index = reports.create_index(
            [("property_id", ASCENDING)],
            name="property_id_1"
        )

    # Test the query using the property_id index
    after_reports = reports.find(query).hint(
        report_index
    ).explain()

    print("\nINSPECTION REPORTS - COLLECTION SCAN")
    print("Documents examined:",
          before_reports["executionStats"]["totalDocsExamined"])
    print("Keys examined:",
          before_reports["executionStats"]["totalKeysExamined"])

    print("\nINSPECTION REPORTS - WITH INDEX")
    print("Documents examined:",
          after_reports["executionStats"]["totalDocsExamined"])
    print("Keys examined:",
          after_reports["executionStats"]["totalKeysExamined"])

    print("Inspection index:", report_index)

finally:
    client.close()
