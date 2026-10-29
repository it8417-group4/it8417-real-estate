
# IT8417 — Operational Database Schema Design
**Scenario:** Appendix H — Real Estate Listings  
**Owner:** Ammar (S1)

## 1. Schema: agency_listings
A normalized relational schema for managing property listings, agents, and buyer viewings.

### Table 1: agent

**Purpose:** Stores information about real estate agents.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| agent_id | BIGINT | Primary Key (PK) |
| full_name | TEXT | NOT NULL |
| email | TEXT | UNIQUE |
| phone | TEXT | Agent contact number |
| office_code | TEXT | Agent's office identifier |
| license_number | TEXT | Agent licence |
| internal_notes | TEXT | DROP in ETL |
| desk_extension | TEXT | DROP in ETL |

**Relationships:** One agent can manage many listings (1:N).

**ETL exclusions:**
- `internal_notes`: Internal staff information, unnecessary for analytics.
- `desk_extension`: Office contact detail, unnecessary for analytics.


### Table 2: property

**Purpose:** Stores property information and descriptions.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| property_id | BIGINT | Primary Key (PK) |
| address | TEXT | NOT NULL |
| city | TEXT | NOT NULL |
| property_type | TEXT | Apartment, villa, etc. |
| bedrooms | INTEGER | Number of bedrooms |
| area_sqm | NUMERIC(10,2) | Property area |
| description | TEXT | NOT NULL; 2–4 sentences per sample |
| construction_year | INTEGER | Year built |
| maintenance_notes | TEXT | DROP in ETL |
| internal_reference | TEXT | DROP in ETL |

**Relationships:**
One property can have multiple listings (1:N).
property_id will be preserved for MongoDB and pgvector integration.

**ETL exclusions:**
- `maintenance_notes`: Internal maintenance details.
- `internal_reference`: Internal tracking code.


### Table 3: listing

**Purpose:** Connects properties to agents and stores listing details.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| listing_id | BIGINT | Primary Key (PK) |
| property_id | BIGINT | FK → property.property_id, NOT NULL |
| agent_id | BIGINT | FK → agent.agent_id, NOT NULL |
| asking_price | NUMERIC(12,2) | NOT NULL; property asking price |
| listed_at | DATE | Listing creation date |
| status | TEXT | Active, Sold, Withdrawn |
| commission_rate | NUMERIC(5,2) | DROP in ETL |
| marketing_notes | TEXT | DROP in ETL |

**Relationships:**
- One property can have multiple listings (1:N).
- One agent can manage multiple listings (1:N).
- Each listing belongs to one property and one agent.

**ETL exclusions:**
- `commission_rate`: Internal commission information not needed for viewing analytics.
- `marketing_notes`: Marketing instructions not needed in the warehouse.

  
### Table 4: viewing

**Purpose:** Records property viewing appointments and outcomes.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| viewing_id | BIGINT | Primary Key (PK) |
| listing_id | BIGINT | FK → listing.listing_id, NOT NULL |
| buyer_name | TEXT | NOT NULL |
| viewing_date | TIMESTAMP | NOT NULL |
| duration_minutes | INTEGER | Viewing duration |
| offer_made | BOOLEAN | Whether the buyer made an offer |
| offered_price | NUMERIC(12,2) | Nullable; buyer's offer amount |
| viewing_status | TEXT | Scheduled, Completed, Cancelled |
| staff_comment | TEXT | DROP in ETL |
| internal_followup_code | TEXT | DROP in ETL |

**Relationships:**
- One listing can have multiple viewings (1:N).
- Each viewing belongs to one listing.
- Each viewing represents one event for the warehouse fact table.

**ETL exclusions:**
- `staff_comment`: Internal comments not needed for analytics.
- `internal_followup_code`: Internal tracking information not needed for analytics.

**Fact measures:**
- `duration_minutes`: Measures viewing duration.
- `offer_made`: Indicates whether an offer occurred.
- `offered_price`: Records the offered amount, when available.


## 2. Schema: franchise_office

A deliberately different, less normalized schema for a franchise real estate office.

### Table 5: realtor

**Purpose:** Stores franchise real estate agent information.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| realtor_id | BIGINT | Primary Key (PK) |
| realtor_name | TEXT | NOT NULL |
| work_email | TEXT | UNIQUE |
| mobile | TEXT | Contact number |
| branch_name | TEXT | Franchise branch |
| license_id | TEXT | Realtor licence number |
| private_memo | TEXT | DROP in ETL |
| desk_location | TEXT | DROP in ETL |

**Relationships:**
- Realtor information is stored separately.
- The unit table will store agent_name as plain TEXT without a foreign key to realtor.
- Realtor names will later be reconciled with agents from agency_listings during ETL.

**ETL exclusions:**
- `private_memo`: Internal staff notes.
- `desk_location`: Office seating information not needed for analytics.


### Table 6: unit

**Purpose:** Stores franchise properties, prices, and agent names in a less normalized structure.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| unit_id | BIGINT | Primary Key (PK) |
| street_address | TEXT | NOT NULL |
| city | TEXT | NOT NULL |
| property_type | TEXT | Apartment, Villa, etc. |
| bedrooms | INTEGER | Number of bedrooms |
| area_sqm | NUMERIC(10,2) | Property area |
| asking_price | NUMERIC(12,2) | NOT NULL; stored directly in unit |
| agent_name | TEXT | NOT NULL; no FK to realtor |
| description | TEXT | NOT NULL; 2–4 descriptive sentences per sample |
| unit_status | TEXT | Available, Sold, Withdrawn |
| mls_internal_code | TEXT | DROP in ETL |
| owner_private_notes | TEXT | DROP in ETL |

**Relationships:**
- One unit can have multiple showings (1:N).
- agent_name is stored directly as TEXT without a foreign key to realtor.
- The same real-world property may appear in agency_listings.property under a different ID or address format.

**ETL exclusions:**
- `mls_internal_code`: Internal listing code.
- `owner_private_notes`: Confidential owner notes not needed for analytics.


### Table 7: showing

**Purpose:** Records property showings at the franchise office.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| showing_id | BIGINT | Primary Key (PK) |
| unit_id | BIGINT | FK → unit.unit_id, NOT NULL |
| prospect_id | BIGINT | FK → prospect.prospect_id |
| shown_at | TIMESTAMP | NOT NULL |
| duration_minutes | INTEGER | Showing duration |
| offer_made | BOOLEAN | Whether an offer was made |
| price_at_viewing | NUMERIC(12,2) | Property price at showing time |
| showing_status | TEXT | Scheduled, Completed, Cancelled |
| internal_route_code | TEXT | DROP in ETL |
| staff_private_notes | TEXT | DROP in ETL |

**Relationships:**
- One unit can have multiple showings (1:N).
- One prospect can attend multiple showings (1:N).
- Showing links directly to unit, without a listing table.

**ETL exclusions:**
- `internal_route_code`: Internal scheduling code.
- `staff_private_notes`: Private staff comments.

**Fact measures:**
- `duration_minutes`: Measures showing duration.
- `offer_made`: Indicates whether an offer occurred.
- `price_at_viewing`: Records the property's price at the time of showing.


### Table 8: prospect

**Purpose:** Stores information about potential property buyers.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| prospect_id | BIGINT | Primary Key (PK) |
| prospect_name | TEXT | NOT NULL |
| email | TEXT | Contact email |
| phone | TEXT | Contact number |
| preferred_area | TEXT | Preferred property location |
| max_budget | NUMERIC(12,2) | Maximum buying budget |
| lead_status | TEXT | New, Interested, Inactive |
| staff_private_memo | TEXT | DROP in ETL |
| desk_callback_note | TEXT | DROP in ETL |

**Relationships:**
- One prospect can attend multiple showings (1:N).
- showing.prospect_id references prospect.prospect_id.
- A showing belongs to one prospect when the prospect is known.

**ETL exclusions:**
- `staff_private_memo`: Internal staff information.
- `desk_callback_note`: Internal callback instructions not needed for analytics.

- 
## 3. Cross-Schema Integration and Data Quality Plan

### Duplicate Property Records
The same physical property may exist in both schemas with different IDs and address formats.

Example:
- agency_listings.property: "Flat 12, Building 3, Road 101, Manama"
- franchise_office.unit: "Apt 12, Bldg 3, Rd 101, Manama"

These records should be identified and reconciled during ETL.

### Duplicate Agent Records
The same agent may appear in both systems:
- agency_listings.agent: "Fatima Ali"
- franchise_office.realtor: "F. Ali"

Names alone are insufficient to confirm a match. Licence details should be checked.

### Planned Dirty Data
Test data will intentionally include:
1. Inconsistent address abbreviations.
2. Missing optional phone numbers.
3. Different property type formats (Villa / villa).
4. Duplicate properties across schemas.
5. Missing optional bedroom counts.

### Warehouse Integration
Both operational schemas will feed into Databricks.

The ETL will:
- Standardize names, addresses, and data types.
- Identify and remove confirmed duplicates.
- Exclude two designated source columns per table.
- Reconcile property and agent records.
- Support fact_viewing and the shared dimensions.

### Integration IDs
- agency_listings.property_id uses BIGINT.
- franchise_office.unit_id uses BIGINT.
- Original source IDs must be preserved.
- The canonical property ID and MongoDB _id mapping must be agreed with S4 before importing data.

### Sample Data Requirements
- Each table will receive at least 5 sample rows.
- Property descriptions will contain 2–4 descriptive sentences.
- Both viewing and showing contain measurable data for analytics.

