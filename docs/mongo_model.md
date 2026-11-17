
# MongoDB Document Design — S4

**Project:** IT8417 Real Estate Listings
**Owner:** Mohammed Mahmood (S4)
**Database:** real_estate
**Platform:** MongoDB Atlas

## 1. Collection: property_interest

### Purpose
Stores property information imported from PostgreSQL, along with buyer comments and favorites.

### Step 1 — Imported Fields
- `_id`: Original PostgreSQL property_id (BIGINT).
- `address`: Property address (TEXT).
- `price`: Asking price from agency_listings.listing (NUMERIC(12,2)).

### Step 2 — MongoDB Extensions
- `buyer_comments`: Array of embedded comments.
  - `buyer`: Buyer's name.
  - `text`: Comment content.
  - `rating`: Buyer rating.
  - `created_at`: Comment timestamp.
- `favorites`: Number of times the property has been favorited.

### Example: property_interest Document

```json
{
  "_id": 1001,
  "address": "Bldg 12, Road 3801, Seef",
  "price": 85000.00,
  "buyer_comments": [
    {
      "buyer": "Ali Ahmed",
      "text": "Nice apartment with good parking.",
      "rating": 5,
      "created_at": "2026-10-30T14:00:00+03:00"
    }
  ],
  "favorites": 3
}
```

### Design Decisions

- `_id` preserves the PostgreSQL `property_id`.
- `price` comes from `agency_listings.listing.asking_price`.
- `buyer_comments` stores comments directly inside the property document.
- `favorites` tracks the number of favorites.
- Comments and favorites above are illustrative test values.
- The import must preserve existing buyer comments and favorites during updates.

## 2. Collection: inspection_reports

### Purpose
Stores property inspection reports separately from property_interest.

Each property can have multiple inspection reports.

### Fields
- `_id`: Unique inspection report ID.
- `property_id`: References property_interest._id.
- `inspection_date`: Date of inspection.
- `inspector_name`: Name of the inspector.
- `status`: Inspection status.
- `findings`: Array of inspection findings.
- `notes`: Additional inspection comments.

### Example Document

```json
{
  "_id": "INS-001",
  "property_id": 1001,
  "inspection_date": "2026-10-30",
  "inspector_name": "Ahmed Ali",
  "status": "Completed",
  "findings": [
    {
      "area": "Kitchen",
      "condition": "Good",
      "description": "No issues found."
    },
    {
      "area": "Bathroom",
      "condition": "Needs Repair",
      "description": "Minor water leakage."
    }
  ],
  "notes": "Follow-up recommended."
}
```

### Design Decisions

- Inspection reports use a separate collection.
- `property_id` references the original PostgreSQL property ID.
- One property can have multiple inspections.
- Inspection findings are embedded inside each report.
- MongoDB does not automatically enforce this reference as a foreign key.
- The inspection data above is illustrative, not imported PostgreSQL data.

## MongoDB Indexing Strategy

### Index: favorites_desc_id_asc

Collection: `property_interest`

Fields:
- `favorites`: Descending (-1)
- `_id`: Ascending (1)

Purpose:
Supports the Buyer Interest dashboard query that
displays the five most-favorited properties.

### Performance Test

| Metric | Before Index | After Index |
|---|---:|---:|
| Documents examined | 18 | 0 |
| Index keys examined | 0 | 5 |

The index allows MongoDB to return the top five
favorites using index entries rather than scanning
all property documents for this query.

These measurements were collected using explain()
on the current 18-property dataset.

### Index: property_id_1

Collection: `inspection_reports`

Field:
- `property_id`: Ascending (1)

Purpose:
Supports retrieving inspection reports for a selected
property in the Real Estate dashboard.

Example query:
`{"property_id": 1001}`

### Inspection Reports Performance Test

| Metric | Collection Scan | With Index |
|---|---:|---:|
| Documents examined | 11 | 2 |
| Index keys examined | 0 | 2 |

The collection scan examined all 11 inspection reports.

With the `property_id_1` index, MongoDB examined only
the 2 matching reports for property 1001.

The comparison was performed using explain() with
a forced collection scan and an indexed lookup.

The index already existed, so no duplicate index
was created.
