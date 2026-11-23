# Star schema 

## Grain
One row in fact_viewing = one property viewing event:
one row per agency viewing, or one row per franchise showing.

## fact_viewing
- source_office ('agency' or 'franchise')
- source_id (the original viewing or showing ID)
- date_key (FK to dim_date)
- office_key (FK to dim_office)
- property_key (FK to dim_property)
- agent_key (FK to dim_agent)
- duration_minutes
- offer_made (BOOLEAN)
- offered_price (the buyer's offer; NULL when no offer was made, and never filled for franchise)
- price_at_viewing (the asking price at the time of the viewing; filled for both offices)
- viewing_status (Scheduled / Completed / Cancelled)
## Business rules
- offer_made is false, not NULL, for Scheduled and Cancelled viewings. Offer rate is calculated over Completed viewings only.
- The franchise data records that an offer happened but not the amount, so average offered price covers agency viewings only.

## dim_office
- office_key (PK)
- office_name ('agency' or 'franchise')
- Source: 2 fixed rows; drives the office filter

## dim_date
- date_key (PK, e.g. 20261121), full_date
- year, month, weekday_name
- Source: one row per day from the first to the last viewing date, generated with sequence and explode (93 days now)

## dim_property
- property_key (PK, surrogate key)
- canonical_property_id (business key from staging)
- address, city, property_type, bedrooms, area_sqm, asking_price, construction_year
- in_both_offices
- Source: stg_property, 30 rows

## dim_agent
- agent_key (PK, surrogate key)
- canonical_agent_id (business key from staging)
- agent_name, email, phone, office_name, license_number
- name_only, in_both_offices
- Source: stg_agent, 26 rows


dim_office: office_key, office_name. Source: 2 fixed rows.
dim_date: date_key (PK, e.g. 20261121), full_date, year, month, weekday_name. Source: one row per day from the first to the last viewing date, generated with sequence and explode (93 days now).
dim_property: property_key (PK, surrogate key), canonical_property_id (business key from staging), address, city, property_type, bedrooms, area_sqm, asking_price, construction_year, in_both_offices. Source: stg_property, 30 rows.
dim_agent: agent_key (PK, surrogate key), canonical_agent_id (business key from staging), agent_name, email, phone, office_name, license_number, name_only, in_both_offices. Source: stg_agent, 26 rows.

Surrogate keys: property_key and agent_key are the warehouse's own counters (1, 2, 3...). They are rebuilt on every full reload, which is fine because the fact table is rebuilt in the same run. The real IDs (canonical_property_id, canonical_agent_id) stay in the dimension tables, so every row can be traced back to Supabase.

## ERD
```mermaid
erDiagram
    dim_date ||--o{ fact_viewing : date_key
    dim_office ||--o{ fact_viewing : office_key
    dim_property ||--o{ fact_viewing : property_key
    dim_agent ||--o{ fact_viewing : agent_key

    fact_viewing["fact_viewing (one row per viewing/showing)"] {
        string source_office "agency or franchise"
        bigint source_id "original viewing or showing ID"
        int date_key FK
        int office_key FK
        int property_key FK
        int agent_key FK
        int duration_minutes
        boolean offer_made
        decimal offered_price "buyer offer; agency only"
        decimal price_at_viewing "asking price"
        string viewing_status
    }
    dim_property {
        int property_key PK
        bigint canonical_property_id UK
        string address
        string city
        string property_type
        int bedrooms
        decimal area_sqm
        decimal asking_price
        int construction_year
        boolean in_both_offices
    }
    dim_agent {
        int agent_key PK
        bigint canonical_agent_id UK
        string agent_name
        string email
        string phone
        string office_name
        string license_number
        boolean name_only
        boolean in_both_offices
    }
    dim_office {
        int office_key PK
        string office_name "2 rows"
    }
    dim_date {
        int date_key PK
        date full_date
        int year
        int month
        string weekday_name
       }
```
