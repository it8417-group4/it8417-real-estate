# Star schema v0

## Grain
One row in fact_viewing = one property viewing event:
one row per agency viewing, or one row per franchise showing.

## fact_viewing
- viewing_key (surrogate key)
- source_system ('agency' or 'franchise')
- source_event_id (viewing_id or showing_id)
- property_key (FK to dim_property)
- agent_key (FK to dim_agent)
- date_key (FK to dim_date)
- office_key (FK to dim_office)
- duration_minutes
- offer_made (BOOLEAN)
- offered_price (agency only; NULL for franchise)
- price_at_viewing (franchise only; NULL for agency)
- viewing_status (Scheduled / Completed / Cancelled)
## Business rules
- offer_made is set to NULL when the event status is not Completed (Scheduled or Cancelled events have no outcome yet)
- Agency advertised price comes from listing.asking_price


## dim_property
- property_key (surrogate key)
- source_system, source_property_id (property_id or unit_id)
- address (cleaned), city, property_type
- bedrooms, area_sqm
- construction_year (agency only)

## dim_agent
- agent_key (surrogate key)
- agent_name (trimmed, normalised case)
- license_number
- source_agent_id, source_realtor_id (kept for traceability)

## dim_date
- date_key (YYYYMMDD), full_date
- day, month, month_name, quarter, year
- day_of_week, is_weekend

## dim_office
- office_key (surrogate key)
- office_type ('agency' or 'franchise')
- office_name (agent.office_code or realtor.branch_name)