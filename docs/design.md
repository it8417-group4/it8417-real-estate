# Design system: Fresh Palm

Ahmed (S2), 30 Nov 2026, Week 4 Task 1. Chart plan status: **draft**. Each page owner replies OK or a correction for their page by Tue 1 Dec 2026.

The app gets one look, and its charts answer questions a website user would ask (tutor feedback: charts must help website users). This file sets the palette, type, page layout and chart rules, and lists every planned chart with the owner who must OK its query.

- **Theme:** `.streamlit/config.toml`. Every page gets it without code. Run the app from the repository root (`streamlit run app/Home.py`) so Streamlit finds the file.
- **Helpers:** `app/ui.py`. Optional; pages adopt them in the Task 3 restyle.
- **Charts:** Altair through `st.altair_chart`, styled with `ui.chart_layout()`. Altair ships with Streamlit, so there is no new dependency. `st.bar_chart` also follows the palette through `chartCategoricalColors` in the config.

Owners: Ammar (S1), Ahmed (S2), Sama (S3), Mahmood (S4), Sami (S5).

## Palette

Three colours on 60-30-10: background 60%, structure 30%, accent 10%. Contrast is the WCAG ratio: body text needs 4.5:1, large text and graphics 3:1.

| Hex | Role | Where it is used | Contrast |
|---|---|---|---|
| `#FFF8EF` | Background (60%) | Page background | Body text `#1E6B5C` on it: 6.0:1 |
| `#FFFFFF` | Cards | KPI cards, chart and table cards, inputs | `#1E6B5C` on it: 6.3:1 |
| `#1E6B5C` | Structure (30%) and body text | Sidebar, body text, dark KPI card, main chart series | `#FFF8EF` on it: 6.0:1 |
| `#FF9B71` | Accent (10%) | Selected menu item, main buttons, the top item in a chart | `#13302A` on it: 6.9:1. White on it: 2.1:1, so never white text |
| `#13302A` | Text on peach | Selected menu item, main buttons | 6.9:1 on `#FF9B71` |
| `#FFF8EF` | Text on green | Sidebar, dark KPI card | 6.0:1 on `#1E6B5C` |
| `#3F6B61` | Muted text | Line above the page title, notes, axis labels | 5.7:1 on `#FFF8EF`, 6.0:1 on white |
| `#EFE3D3` | Borders | Card borders | Decorative, no text on it |
| `#F7EEE2` | Chart grid | Grid lines | Decorative |
| `#FF9B71` | Chart highlight | The one top or most important item | 2.1:1 on white, so the value is also shown as text |
| `#A8CBC2` | Other bars | Every bar except the highlighted one | 1.8:1 on white, so the value is also shown as text |
| `#6FA89A` | Second series | Franchise office next to agency (`#1E6B5C`) | 2.7:1 on white, so the value is also shown as text |
| `#1E8A4C` | Health check OK | `status_dot(True)` on Home | 4.4:1 on white, 4.2:1 on `#FFF8EF` |
| `#BD4043` | Errors | `status_dot(False)`; `st.error` keeps Streamlit's own red | 5.3:1 on white, 5.0:1 on `#FFF8EF` |

Rules:

- Three colours on 60-30-10: cream background, green structure, peach accent.
- The accent goes only on the most important element: the selected menu item, the main button, the top item in a chart.
- Never peach for errors. Errors use Streamlit's red.
- Peach is a fill, never text. Text on peach is `#13302A`.

## Typography

- **Fraunces** (weight 600, fallback serif): page titles, card headings and big numbers such as KPI values.
- **IBM Plex Sans** (400, 500 and 600, fallback sans-serif): body text, labels, tables and chart text.

Both load from Google Fonts through `theme.font` and `theme.headingFont` in `config.toml`, so pages need no font code.

## Page layout

1. Green sidebar with the page list. User pages first, then an **Admin** section with Data quality. Sidebar sections need `st.navigation`, so they come with the Task 3 restyle; today the sidebar lists `app/pages/` in file order.
2. A question as the title, with a small muted line above it: `page_header("Warehouse", "Are viewings growing each month?")`.
3. A row of 3–4 KPI cards: `kpi_card(label, value, note)` in `st.columns`. `dark=True` gives the dark green card.
4. Charts in two-column cards: `st.columns(2)`, one `card(question)` per chart.
5. Tables in cards: `card(question)` around `st.dataframe`.

## Chart rules

1. The card title states the question the chart answers, for example "Which agents convert best?". The chart itself has no title.
2. Both axes are labelled, with units: "Viewings (count)", "Offer rate (%)", "Price per m² (BHD)".
3. One highlighted item in peach (the top or most important one); the rest neutral `#A8CBC2`. Agency against franchise uses `#1E6B5C` and `#6FA89A`.
4. Values appear as labels or in a table next to the chart: the pale fills are under 3:1 on white, so colour never carries a number alone.
5. No ETL statistics on user pages. They go to Data quality.

## Using app/ui.py

```python
import altair as alt
import streamlit as st
from ui import apply_theme, card, chart_layout, highlight, kpi_card, page_header

apply_theme()
page_header("Warehouse", "How are viewings going?")

col1, col2, col3 = st.columns(3)
with col1:
    kpi_card("Viewings", total_viewings, "all offices")

left, right = st.columns(2)
with left:
    with card("Which agents convert best?"):
        chart = alt.Chart(agents).mark_bar().encode(
            x=alt.X("offer_rate:Q", title="Offer rate (%)"),
            y=alt.Y("agent:N", title="Agent", sort="-x"),
            color=highlight("agent", best_agent),
        )
        st.altair_chart(chart_layout(chart))
```

- `apply_theme()` adds the CSS the config cannot express: the selected sidebar item in peach, `#13302A` text on main buttons, a green label on the selected tab, and white 12px cards. Until a page calls it, Streamlit draws white text on peach buttons (2.1:1) and a peach label on the selected tab (2.0:1).
- `status_dot(ok)` returns HTML for a health check: `st.html(status_dot(res["ok"]) + " Supabase PostgreSQL")`.
- The colours are constants: `ui.PEACH`, `ui.GREEN`, `ui.MAIN_SERIES`, `ui.SECOND_SERIES`, `ui.OTHER_BARS`, `ui.MUTED`.

## Chart plan

"Query OK by" is the owner of the data who must OK the query before it goes into a page. Every Home, Warehouse and Buyer Interest query **needs owner OK**.

| Page (owner) | Chart or element | Question in the card title | Data source | Query OK by | Status |
|---|---|---|---|---|---|
| Home (Sami) | KPI cards: properties, viewings, offer rate (Completed only), average price per m² | — | gold `dim_property`, `fact_viewing` | Sama | needs owner OK |
| Home (Sami) | Viewings by weekday | When do buyers come to view? | gold `fact_viewing` + `dim_date` (`weekday_name`) | Sama | needs owner OK |
| Home (Sami) | Top 5 properties by favourites | Which properties are buyers watching? | MongoDB `property_interest` (`favorites`) | Mahmood | needs owner OK |
| Home (Sami) | The four health checks stay, small, at the bottom (Figure 28) | — | Supabase, Databricks, MongoDB, pgvector (as now) | Sami | needs owner OK |
| Operational (Ammar) | Schema toggle, two tables, add-a-viewing form | — | Supabase (as now) | Ammar | restyle only, no data change |
| Warehouse (Sama) | Sync now, last run and layer counts stay (Figures 32–33) | — | Databricks job and layer counts (as now) | Sama | needs owner OK |
| Warehouse (Sama) | Office filter (Figure 34) | — | gold `dim_office` | Sama | needs owner OK |
| Warehouse (Sama) | Viewings per month by office | Are viewings growing each month? | gold `fact_viewing` + `dim_date` (`year`, `month`) + `dim_office` | Sama | needs owner OK |
| Warehouse (Sama) | Offer rate by month, Completed viewings only | How many viewings end in an offer? | gold `fact_viewing` (`viewing_status`, `offer_made`) + `dim_date` | Sama | needs owner OK |
| Warehouse (Sama) | Agent table: viewings and offer rate | Which agents convert best? | gold `fact_viewing` + `dim_agent` | Sama | needs owner OK |
| Warehouse (Sama) | Homes with 3 or more Completed viewings and no offer | Which homes get viewed but no offer? | gold `fact_viewing` + `dim_property` | Sama | needs owner OK |
| Warehouse (Sama) | Offered ÷ asking price (%) by property type, agency only | How close do offers get to the asking price? | gold `fact_viewing` (`offered_price`, `price_at_viewing`) + `dim_property`; agency only, because `offered_price` is agency-only | Sama | needs owner OK |
| Warehouse (Sama) | Average price per m² by property type or city | What does a m² cost? | gold `dim_property` (`asking_price`, `area_sqm`, `property_type`, `city`) | Sama | needs owner OK; only if Sama confirms the columns (`star_schema.md` lists them) |
| Buyer Interest (Mahmood) | Favourites and comments per property | Which homes are most loved? | MongoDB `property_interest` (`favorites`, `buyer_comments`) | Mahmood | needs owner OK |
| Buyer Interest (Mahmood) | Average rating per property | Which homes do buyers rate highest? | MongoDB `property_interest` (`buyer_comments.rating`) | Mahmood | needs owner OK |
| Buyer Interest (Mahmood) | Property panel: PostgreSQL fields next to MongoDB fields (Figure 35) | — | Supabase `agency_listings` + MongoDB `property_interest` (as now) | Mahmood | needs owner OK |
| Buyer Interest (Mahmood) | Comment form and favourite button stay (Figure 36) | — | MongoDB `property_interest` (as now) | Mahmood | needs owner OK |
| Semantic Search (Sami) | Restyle only, after the MiniLM change: big search box, example queries, result cards with score, address, price and agent (Figure 37) | — | pgvector + `agency_listings` (as now) | Sami | restyle only, no data change |
| Data Quality (Ahmed, admin) | Before/after counts per step, excluded columns and `dq_checks` results as tables; the ETL charts move here (Figure 31) | — | Databricks `staging.etl_step_log`, `staging.excluded_columns`, `staging.dq_checks`, `bronze.etl_load_log` | Ahmed | own page |
