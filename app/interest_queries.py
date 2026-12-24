# The two MongoDB queries of the Buyer Interest page that rely on an index. They live in one file so
# that mongodb/06_indexes.py can run explain() on exactly the queries that the dashboard runs.
from pymongo import ASCENDING, DESCENDING


def most_favourited(property_interest, limit=5):
    """The homes with the most favourites, sorted by MongoDB: favourites from high to low, then the
    property ID. Index favorites_desc_id_asc holds both fields, so MongoDB reads no documents."""
    return (property_interest
            .find({"favorites": {"$gt": 0}}, {"_id": 1, "favorites": 1})
            .sort([("favorites", DESCENDING), ("_id", ASCENDING)])
            .limit(limit))


def inspection_reports(reports, property_id):
    """All inspection reports of one home. Index property_id_1 finds them without a collection scan."""
    return reports.find({"property_id": property_id})
