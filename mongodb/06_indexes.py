# Indexes (S4): creates favorites_desc_id_asc and the inspection_reports property_id index if they are
# missing, and prints explain() results with and without them. Both queries are imported from
# app/interest_queries.py, so explain() checks exactly what the Buyer Interest page runs.
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from interest_queries import inspection_reports, most_favourited  # noqa: E402

load_dotenv()


def index_used(explained):
    # The name of the index in the winning plan, or the plan stage when no index was used
    plan = explained["queryPlanner"]["winningPlan"]
    plan = plan.get("queryPlan", plan)
    while "inputStage" in plan and "indexName" not in plan:
        plan = plan["inputStage"]
    return plan.get("indexName", plan["stage"])


client = MongoClient(
    os.environ["MONGODB_URI"],
    serverSelectionTimeoutMS=10000
)

try:
    collection = client["real_estate"]["property_interest"]

    # Dashboard query 1: the most favourited homes
    def favorite_query():
        return most_favourited(collection)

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
    print("\nFAVOURITES - DASHBOARD QUERY")
    print("Index used:", index_used(after))
    print("Documents examined:",
          after["executionStats"]["totalDocsExamined"])
    print("Keys examined:",
          after["executionStats"]["totalKeysExamined"])

    print("\nIndexes:")
    for index in collection.list_indexes():
        print(index["name"])

    # Index 2: Find inspection reports by property ID
    reports = client["real_estate"]["inspection_reports"]

    # Dashboard query 2: the inspection reports of one home
    def report_query():
        return inspection_reports(reports, 1001)

    # Test a collection scan without using an index
    before_reports = report_query().hint(
        {"$natural": 1}
    ).explain()

    # Create the property_id index, unless the same index already exists under any name
    if not any(list(idx["key"].items()) == [("property_id", 1)] for idx in reports.list_indexes()):
        reports.create_index([("property_id", ASCENDING)], name="property_id_1")

    # Explain the dashboard query as it is: MongoDB chooses the index itself, without a hint
    after_reports = report_query().explain()

    print("\nINSPECTION REPORTS - COLLECTION SCAN")
    print("Documents examined:",
          before_reports["executionStats"]["totalDocsExamined"])
    print("Keys examined:",
          before_reports["executionStats"]["totalKeysExamined"])

    print("\nINSPECTION REPORTS - DASHBOARD QUERY")
    print("Index used:", index_used(after_reports))
    print("Documents examined:",
          after_reports["executionStats"]["totalDocsExamined"])
    print("Keys examined:",
          after_reports["executionStats"]["totalKeysExamined"])


finally:
    client.close()
