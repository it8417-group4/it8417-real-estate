# Design system: Ink and Vermilion

Ahmed (S2), 30 Nov 2026, Week 4 Task 1. Replaces Fresh Palm. Chart plan status: **draft**. Each page owner replies OK or a correction for their page by Tue 1 Dec 2026.

The app gets one look, and its charts answer questions a website user would ask (tutor feedback: charts must help website users). Ink and Vermilion has a more neutral base, so the one accent stands out under the 60-30-10 rule. Light is the main mode; dark is optional. This file sets the palette, type, page layout and chart rules, and lists every planned chart with the owner who must OK its query.

- **Theme:** `.streamlit/config.toml`, with a `[theme.light]` and a `[theme.dark]` section. Every page gets it without code. Run the app from the repository root (`streamlit run app/Home.py`) so Streamlit finds the file.
- **Helpers:** `app/ui.py`. Every page calls `apply_theme()`; the other helpers are optional and come with the Task 3 restyle.
- **Charts:** Altair through `st.altair_chart`, styled with `ui.chart_layout()`. Altair ships with Streamlit, so there is no new dependency. `st.bar_chart` follows the palette through `chartCategoricalColors` in the config.

Owners: Ammar (S1), Ahmed (S2), Sama (S3), Mahmood (S4), Sami (S5).

## Light and dark mode

- Streamlit first opens the app in the visitor's system setting: light on a computer in light mode, dark on one in dark mode.
- The **Light / Dark** button at the top of the sidebar (added by `apply_theme()`) switches the mode on every page and keeps the choice after a reload. The app menu (top right) can switch too.
- The button picks Light or Dark through Streamlit's own theme items in the ⋮ app menu, so the theme changes in place with **no reload** and the page keeps its layout and state. The choice is saved once for the whole app (`ui-theme` in the browser), also when it is made in the app menu, so every page opens in the same mode.
- It relies on the menu's internal names in Streamlit 1.66, so **re-check the button after any Streamlit upgrade**. If it cannot find the theme items, the button hides itself and the app menu still works.
- **All report screenshots use the same mode (light by default), so the figures look consistent.** Pick Light with the button before capturing.

## Palette

60-30-10: background 60%, structure 30%, accent 10%. The ratios are WCAG contrast, checked with a script. Targets: body text 7:1, other text 4.5:1, bars and borders 3:1.

### Light (default)

| Hex | Role | Where it is used | Contrast |
|---|---|---|---|
| `#EFF1F4` | Background (60%) | Page background | Body text on it 15.6:1 |
| `#FFFFFF` | Cards | KPI cards, chart and table cards, inputs | Body text on it 17.7:1 |
| `#2B333E` | Structure (30%) | Sidebar, highlighted KPI card, main chart series | White text on it 12.8:1 |
| `#131922` | Body text; text on the accent | Text, headings, main button text, selected page | 15.6:1 on background, 4.9:1 on the accent |
| `#616770` | Muted text | Line above the title, notes, chart axes and legends | 5.0:1 on background, 5.7:1 on white |
| `#DC6045` | Accent (10%) | Selected page, main buttons, the top item in a chart | Bar on white 3.6:1. Never text (3.2:1 on the background) |
| `#E3806A` | Main button hover | A lighter accent, so the text stays readable | Body text on it 6.4:1 |
| `#FFFFFF` | Text on structure | Sidebar, highlighted KPI card | 12.8:1 on `#2B333E` |
| `#D2D4D9` | Borders | Card borders | Decorative (1.3:1) |
| `#E3E6EA` | Chart grid | Grid lines | Decorative |
| `#797E85` | Other bars | Every bar except the highlighted one | 4.1:1 on white |
| `#B1B5BA` | Second series | Franchise next to agency (`#2B333E`) | 2.1:1 on white, so values are labelled |
| `#18794E` | Status OK | Tick in `status_dot(True)` | 4.8:1 on background |
| `#A61B29` | Errors | `st.error` text and the cross in `status_dot(False)` | 5.8:1 on the error tint, 6.6:1 on background |

### Dark (optional)

| Hex | Role | Where it is used | Contrast |
|---|---|---|---|
| `#171C23` | Background | Page background | Body text on it 13.8:1 |
| `#2B333E` | Cards and sidebar | KPI, chart and table cards, inputs, sidebar | Body text on it 10.3:1 |
| `#E3E7ED` | Body text; main chart series | Text, headings, main series | 13.8:1 on background, 10.3:1 on cards |
| `#FFFFFF` | White text | Sidebar, KPI numbers | 12.8:1 on `#2B333E` |
| `#9DA3AA` | Muted text | Line above the title, notes, chart axes and legends | 5.0:1 on cards, 6.7:1 on background |
| `#DC6045` | Accent | Selected page, main buttons, top chart item, 2px border of the highlighted KPI card | 3.5:1 on cards, 4.7:1 on background |
| `#131922` | Text on the accent | Main button text, selected page | 4.9:1 on the accent, 6.4:1 on the hover `#E3806A` |
| `#616872` | Borders | Card borders | 3.0:1 on background |
| `#3D4652` | Chart grid | Grid lines | Decorative |
| `#7C8795` | Other bars | Every bar except the highlighted one | 3.5:1 on cards |
| `#AEB6C0` | Second series | Franchise next to agency (`#E3E7ED`) | 6.2:1 on cards |
| `#5BC88F` | Status OK | Tick in `status_dot(True)` | 6.1:1 on cards |
| `#FF9AA2` | Errors | `st.error` text and the cross in `status_dot(False)` | 6.3:1 on the error tint and on cards |

The main series in dark mode is `#E3E7ED`, not `#7C8795`: it reads better (10.3:1 against 3.5:1 on the cards) and stays clearly apart from the other bars.

Rules:

- Three colours on 60-30-10: background, structure, accent.
- The accent goes only on the most important element: the selected page, the main button, the top item in a chart.
- The accent is never text, and text on the accent is `#131922`. The main button gets lighter on hover, because a darker accent would drop below 4.5:1.
- Never the accent for errors. Errors keep their own red (light `#A61B29`, dark `#FF9AA2`) and always come with text or an icon, never colour alone.
- Series greys differ by lightness (18 OKLab units apart in light, 15.4 in dark), and charts add a legend and value labels, so colour never works alone.

## Typography

- **Fraunces** (weight 600, fallback serif): page titles, card headings and big numbers such as KPI values.
- **IBM Plex Sans** (400, 500 and 600, fallback sans-serif): body text, labels, tables and chart text.

Both load from Google Fonts through `theme.font` and `theme.headingFont` in `config.toml`, so pages need no font code.

## Page layout

All pages use `layout="wide"` (`st.set_page_config(..., layout="wide")` at the top of each page, before `apply_theme()`), so the content width never depends on which page you came from.

1. Sidebar in the structure colour with the page list and the Light / Dark button at the top. No sidebar groups and no `st.navigation`: `Home.py` stays the entry page and the sidebar lists `app/pages/` in file order. Data Quality comes last in the menu with an admin title, for example `page_header("Admin", "Data quality")`. Today its file is `2_Data_Quality.py`, so it moves to the end only when the file gets the highest number.
2. A question as the title, with a small muted line above it: `page_header("Warehouse", "Are viewings growing each month?")`.
3. A row of 3–4 KPI cards: `kpi_card(label, value, note)` in `st.columns`. `dark=True` gives the highlighted card: filled `#2B333E` in light mode, a 2px accent border in dark mode, the same size either way.
4. Charts in two-column cards: `st.columns(2)`, one `card(question)` per chart.
5. Tables in cards: `card(question)` around `st.dataframe`.

## Chart rules

1. The card title states the question the chart answers, for example "Which agents convert best?". The chart itself has no title.
2. Both axes are labelled, with units: "Viewings (count)", "Offer rate (%)", "Price per m² (BHD)".
3. One highlighted item in the accent (the top or most important one); the other bars in the mode's grey. Agency against franchise uses the main and second series.
4. Values appear as labels or in a table next to the chart: the light second series is only 2.1:1 on white, so colour never carries a number alone.
5. No ETL statistics on user pages. They go to Data quality.
6. Charts follow the active mode: series colours come from `config.toml`, chart text and grid from `apply_theme()`. Never write a colour into a chart except through `highlight()`.
7. Every section backed by gold is cached (`st.cache_data`) and shows its own error message if its query fails, so the rest of the page still loads while the warehouse starts.

## Using app/ui.py

```python
import altair as alt
import streamlit as st
from ui import apply_theme, card, chart_layout, highlight, kpi_card, page_header

apply_theme()  # already at the top of every page
page_header("Warehouse", "How are viewings going?")

col1, col2, col3 = st.columns(3)
with col1:
    kpi_card("Viewings", total_viewings, "all offices")

left, right = st.columns(2)
with left:
    with card("Which agents convert best?"):
        bars = alt.Chart(agents).mark_bar().encode(
            x=alt.X("offer_rate:Q", title="Offer rate (%)"),
            y=alt.Y("agent:N", title="Agent", sort="-x"),
        )
        st.altair_chart(chart_layout(highlight(bars, "agent", best_agent)))
```

- `apply_theme()` adds the CSS the config cannot express and the Light / Dark button, once per run: the selected page in the accent with dark text, `#131922` on main buttons with a lighter hover, body-text tab labels and slider values, card colours, muted chart text and bar value labels in the body text colour.
- `highlight(chart, field, value)` puts one bar in the accent and the rest in the mode's grey. Use it on the bars before adding a text layer.
- `value_labels(bars, **mark)` gives the text layer for bar values, coloured from the theme's series colours, so labels follow Light and Dark in place (dark `#E3E7ED`). `short_home()` and `count_label()` keep property names and counts short and correctly singular or plural.
- `status_dot(ok)` returns HTML for a green tick or a red cross, so the state never depends on colour alone.
- The colours are `ui.ACCENT`, `ui.STRUCTURE` and the `ui.LIGHT` / `ui.DARK` dictionaries (`text`, `muted`, `main_series` and so on). In CSS and inline styles, write a colour that differs by mode as `light-dark(<light>, <dark>)`.

## Chart plan

"Query OK by" is the owner of the data who must OK the query before it goes into a page. Every Home, Warehouse and Buyer Interest query **needs owner OK**.

| Page (owner) | Chart or element | Question in the card title | Data source | Query OK by | Status |
|---|---|---|---|---|---|
| Home (Sami) | KPI cards: "Properties: 30 · both offices (gold)", viewings, offer rate (Completed only), median price per m² with the note "25 of 30 properties have price and area" | — | gold `dim_property`, `fact_viewing` | Sama | needs owner OK (median price per m² needs Sama's OK) |
| Home (Sami) | Viewings by weekday, Completed viewings only, weekdays in calendar order | When do buyers come to view? | gold `fact_viewing` + `dim_date` (`weekday_name`); the live page includes test viewings, while the report counts stay on the 23 Nov reference run | Sama | needs owner OK |
| Home (Sami) | Top 5 properties by favourites + comments, only properties with at least 1 | Which properties are buyers watching? | MongoDB `property_interest` (`favorites`, `buyer_comments`) | Mahmood | needs Mahmood's decision |
| Home (Sami) | The four health checks stay, small, at the bottom (Figure 28); the Supabase check is labelled "agency_listings · 18 rows" | — | Supabase, Databricks, MongoDB, pgvector (as now) | Sami | needs owner OK |
| Operational (Ammar) | Schema toggle, two tables, add-a-viewing form | — | Supabase (as now) | Ammar | restyle only, no data change |
| Warehouse (Sama) | Sync now, last run and layer counts stay (Figures 32–33) | — | Databricks job and layer counts (as now) | Sama | needs owner OK |
| Warehouse (Sama) | Office filter (Figure 34) | — | gold `dim_office` | Sama | needs owner OK |
| Warehouse (Sama) | Completed viewings per month by office; the latest month is partial and its label comes from the data (the last viewing date, e.g. "Nov, to 26 Nov" in live gold) | Are viewings growing each month? | gold `fact_viewing` + `dim_date` (`year`, `month`) + `dim_office` | Sama | needs owner OK |
| Warehouse (Sama) | Offer rate by month, Completed viewings only | How many viewings end in an offer? | gold `fact_viewing` (`viewing_status`, `offer_made`) + `dim_date` | Sama | needs owner OK |
| Warehouse (Sama) | Agent table: viewings and offer rate | Which agents convert best? | gold `fact_viewing` + `dim_agent` | Sama | needs owner OK |
| Warehouse (Sama) | Homes with 2 or more Completed viewings and no offer | Which homes get viewed but no offer? | gold `fact_viewing` + `dim_property` | Sama | needs owner OK |
| Warehouse (Sama) | Offered ÷ asking price (%) by property type, agency only | How close do offers get to the asking price? | gold `fact_viewing` (`offered_price`, `price_at_viewing`) + `dim_property`; agency only, because `offered_price` is agency-only | Sama | needs owner OK |
| Warehouse (Sama) | Median price per m² by property type | What does a m² cost? | gold `dim_property` (`asking_price`, `area_sqm`, `property_type`) | Sama | needs Sama's OK |
| Buyer Interest (Mahmood) | Favourites and comments per property | Which homes are most loved? | MongoDB `property_interest` (`favorites`, `buyer_comments`) | Mahmood | needs owner OK |
| Buyer Interest (Mahmood) | Average rating per property | Which homes do buyers rate highest? | MongoDB `property_interest` (`buyer_comments.rating`) | Mahmood | needs owner OK |
| Buyer Interest (Mahmood) | Property panel: PostgreSQL fields next to MongoDB fields (Figure 35) | — | Supabase `agency_listings` + MongoDB `property_interest` (as now) | Mahmood | needs owner OK |
| Buyer Interest (Mahmood) | Comment form and favourite button stay (Figure 36) | — | MongoDB `property_interest` (as now) | Mahmood | needs owner OK |
| Semantic Search (Sami) | Big search box, example queries, result cards with score, address, price and agent (Figure 37) | — | pgvector + `agency_listings` | Sami | data change (MiniLM, by Tue 1 Dec 20:00), then restyle |
| Data Quality (Ahmed, admin) | Before/after counts per step, excluded columns and `dq_checks` results as tables; the ETL charts move here (Figure 31) | — | Databricks `staging.etl_step_log`, `staging.excluded_columns`, `staging.dq_checks`, `bronze.etl_load_log` | Ahmed | own page |
