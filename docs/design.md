# Design system: Corona

Ahmed (S2), 3 Dec 2026, Week 4 Task 3. Replaces Ink and Vermilion (30 Nov). Every chart is on main. Most use the queries the page owners OK'd on 2 Dec (Week 4 Task 2); four use two new read-only gold queries, A and B (see the chart plan).

Corona is the final look of the app for the live demo: a near-black base, cards one step lighter and one magenta accent on the item that matters (60-30-10). Dark is the main look. Light is derived from it and is the mode for all report screenshots. This file sets the palette, the contrast checks, type, the page structure and the chart rules, and lists every chart with its data and status.

- **Theme:** `.streamlit/config.toml`, with a `[theme.dark]` and a `[theme.light]` section and a sidebar section for each. Every page gets it without code. Run the app from the repository root (`streamlit run app/Home.py`) so Streamlit finds the file.
- **Helpers:** `app/ui.py`. Every page calls `apply_theme()` and builds its cards, KPIs and charts with the helpers below.
- **Charts:** Altair through `st.altair_chart`, styled with `ui.chart_layout()`. Altair ships with Streamlit, so there is no new dependency.

Owners: Ammar (S1), Ahmed (S2), Sama (S3), Mahmood (S4), Sami (S5).

## Light and dark mode

- Streamlit first opens the app in the visitor's system setting: dark on a computer in dark mode, light on one in light mode.
- The **Light / Dark** button at the top of the sidebar (added by `apply_theme()`) switches the mode on every page and keeps the choice after a reload. The app menu (top right) can switch too.
- The button picks Light or Dark through Streamlit's own theme items in the ⋮ app menu, so the theme changes in place with **no reload** and the page keeps its layout and state. The choice is saved once for the whole app (`ui-theme` in the browser), also when it is made in the app menu, so every page opens in the same mode.
- It relies on the menu's internal names in Streamlit 1.66, so **re-check the button after any Streamlit upgrade**. If it cannot find the theme items, the button hides itself and the app menu still works.
- **All report screenshots are taken in Light, so the figures look the same.** Pick Light with the button before capturing.

## Palette

60-30-10: background 60%, cards 30%, accent 10%. The sidebar is dark in both modes. The ratios are WCAG contrast, checked with a script (see Contrast checks). Targets: body text 7:1, other text 4.5:1, bars, borders and icons 3:1.

### Dark (main look)

| Hex | Role | Where it is used | Contrast |
|---|---|---|---|
| `#0F1015` | Background (60%) | Page background | Body text on it 15.8:1 |
| `#191C24` | Cards (30%) and sidebar | Cards, inputs, the sidebar | Body text on it 14.2:1 |
| `#262A3B` | Feature cards | The filled KPI card, the search panel, the managers' card on Home | Body text on it 11.8:1 |
| `#E8EAF0` | Body text | Text, headings, KPI values, chart value labels, sidebar text | 15.8:1 on background, 14.2:1 on cards |
| `#8F94A3` | Muted text | Notes, insight and source lines, chart axes and legends | 5.6:1 on cards, 4.7:1 on feature cards |
| `#D92674` | Accent (10%) | Main buttons, selected page, selected option, the one highlighted item in a chart, accent card borders | White text on it 4.7:1; as a mark 3.6:1 on cards, 3.0:1 on feature cards |
| `#B51E5F` | Main button hover | A darker accent, so white text gets more contrast | White text on it 6.3:1 |
| `#F06AA6` | Accent as text | Line above the title, rank of the top item | 5.9:1 on cards, 5.4:1 on the accent tint |
| `#3A1830` | Accent tint | Rows that need attention (homes to follow up) | Body text on it 12.9:1 |
| `#2C2F3E` | Borders | Card borders | Decorative |
| `#24273A` | Track and grid | Inline bar tracks, chart grid lines | Decorative |
| `#6C7183` | Other bars | Every bar, dot and sparkline bar except the highlighted one | 3.5:1 on cards, 3.0:1 on the track |
| `#B5B9C6` | Main series | Agency, median lines and ticks | 8.7:1 on cards |
| `#0DCAF0` | Second series (cyan) | Franchise next to agency | 8.7:1 on cards |
| `#198754` | Status OK | Tick in `status_dot(True)` | 3.8:1 on cards |
| `#FF9AA2` | Errors | `st.error` text, the cross in `status_dot(False)` | 8.4:1 on cards, 6.2:1 in its box |
| `#5BC88F`, `#4FA6F4` | Success and info text | `st.success`, `st.info` (the blue is also the link colour) | 5.4:1 and 4.8:1 in their boxes |

### Light (report screenshots)

| Hex | Role | Where it is used | Contrast |
|---|---|---|---|
| `#F4F5F8` | Background (60%) | Page background | Body text on it 15.6:1 |
| `#FFFFFF` | Cards (30%) | Cards and inputs | Body text on it 17.0:1 |
| `#ECEEF4` | Feature cards | The filled KPI card, the search panel, the managers' card on Home | Body text on it 14.7:1 |
| `#191C24` | Body text, main series, sidebar | Text, headings, KPI values, value labels, agency, median lines and ticks; the sidebar stays dark with `#E8EAF0` text | 15.6:1 on background, 17.0:1 on cards; sidebar text 14.2:1 |
| `#5C6070` | Muted text | Notes, insight and source lines, chart axes and legends | 5.7:1 on background, 5.4:1 on feature cards |
| `#AF1763` | Accent (10%), also as text | Main buttons, selected page, selected option, the one highlighted item, accent borders, line above the title, top rank | White text on it 6.7:1; as text 6.2:1 on background; as a mark 6.7:1 on cards |
| `#8F1252` | Main button hover | A darker accent | White text on it 8.8:1 |
| `#FBE3EE` | Accent tint | Rows that need attention | Body text on it 14.1:1, accent text 5.5:1 |
| `#E1E3EA` | Borders | Card borders | Decorative |
| `#EEF0F4` | Track and grid | Inline bar tracks, chart grid lines | Decorative |
| `#84899A` | Other bars | Every bar, dot and sparkline bar except the highlighted one | 3.5:1 on cards, 3.05:1 on the track |
| `#0A8FB0` | Second series (cyan) | Franchise next to agency | 3.8:1 on cards |
| `#198754` | Status OK | Tick in `status_dot(True)` | 4.5:1 on cards |
| `#A61B29` | Errors | `st.error` text, the cross in `status_dot(False)` | 7.5:1 on cards, 6.0:1 in its box |
| `#18794E`, `#8C6805` | Success and warning text | `st.success`, `st.warning` | 4.6:1 and 4.7:1 in their boxes |

Rules:

- One accent on 60-30-10. It goes only on the most important element: the main button, the selected page or option, the one highlighted item in a chart, the best search match and the panel that matters most.
- Text on the accent is white. The main button gets darker on hover, so the text gets more contrast.
- The accent as small text has its own tone in dark mode (`#F06AA6`), because `#D92674` is too dark for text on the dark cards.
- Never magenta for errors. Errors keep their own red (dark `#FF9AA2`, light `#A61B29`) and always come with text or an icon, never colour alone.
- Charts read without colour: values are labelled, and the insight line names the highlighted item.

### Contrast checks

Every colour pair that shows text, a mark or an icon, checked with a script in both modes (WCAG 2 contrast). The script reads the colours from `app/ui.py`. Re-run on 3 Dec with the four charts from queries A and B: they add no new colour pair. The message boxes are Streamlit's own tints over the page or a card, measured in the browser (Streamlit 1.66.1), with the text colours from `config.toml`. **All 70 checks pass.**

Four colours were changed to pass:

| Mode | Colour | Was | Now | Why |
|---|---|---|---|---|
| Dark | Accent | `#D0246F` | `#D92674` | As a mark it was 2.8:1 on feature cards and 2.9:1 on the bar track |
| Light | Other bars | `#8A8FA0` | `#84899A` | 2.8:1 on the bar track |
| Dark | Info text (`blueTextColor`) | `#3D9DF3` (Streamlit's default) | `#4FA6F4` | 4.3:1 in its box on a card |
| Light | Warning text (`yellowTextColor`) | `#926C05` (Streamlit's default) | `#8C6805` | 4.4:1 in its box on the page |

#### Dark

| Pair | Colours | Ratio | Target | Result |
|---|---|---|---|---|
| Body text | `#E8EAF0` on background `#0F1015` | 15.80:1 | 7:1 | pass |
| Body text | `#E8EAF0` on card `#191C24` | 14.16:1 | 7:1 | pass |
| Body text | `#E8EAF0` on feature `#262A3B` | 11.82:1 | 7:1 | pass |
| Body text | `#E8EAF0` on accent tint `#3A1830` | 12.90:1 | 7:1 | pass |
| Muted text (notes, insight, source) | `#8F94A3` on background `#0F1015` | 6.27:1 | 4.5:1 | pass |
| Muted text (notes, insight, source) | `#8F94A3` on card `#191C24` | 5.62:1 | 4.5:1 | pass |
| Muted text (notes, insight, source) | `#8F94A3` on feature `#262A3B` | 4.69:1 | 4.5:1 | pass |
| Accent text (eyebrow, rank) | `#F06AA6` on background `#0F1015` | 6.62:1 | 4.5:1 | pass |
| Accent text (eyebrow, rank) | `#F06AA6` on card `#191C24` | 5.93:1 | 4.5:1 | pass |
| Accent text (eyebrow, rank) | `#F06AA6` on feature `#262A3B` | 4.95:1 | 4.5:1 | pass |
| Accent text (eyebrow, rank) | `#F06AA6` on accent tint `#3A1830` | 5.41:1 | 4.5:1 | pass |
| White on accent (button, page pill) | `#FFFFFF` on accent `#D92674` | 4.69:1 | 4.5:1 | pass |
| White on accent (button, page pill) | `#FFFFFF` on hover `#B51E5F` | 6.33:1 | 4.5:1 | pass |
| Error text | `#FF9AA2` on background `#0F1015` | 9.41:1 | 4.5:1 | pass |
| Error text | `#FF9AA2` on card `#191C24` | 8.43:1 | 4.5:1 | pass |
| Accent mark (highlight, border, peak line, sparkline peak) | `#D92674` on card `#191C24` | 3.63:1 | 3:1 | pass |
| Accent mark (highlight, border, peak line, sparkline peak) | `#D92674` on feature `#262A3B` | 3.03:1 | 3:1 | pass |
| Other bars, dots and sparkline bars | `#6C7183` on card `#191C24` | 3.51:1 | 3:1 | pass |
| Main series (agency, median line and ticks) | `#B5B9C6` on card `#191C24` | 8.69:1 | 3:1 | pass |
| Main series (agency, median line and ticks) | `#B5B9C6` on feature `#262A3B` | 7.26:1 | 3:1 | pass |
| Second series (franchise) | `#0DCAF0` on card `#191C24` | 8.70:1 | 3:1 | pass |
| Status OK tick | `#198754` on background `#0F1015` | 4.19:1 | 3:1 | pass |
| Status OK tick | `#198754` on card `#191C24` | 3.76:1 | 3:1 | pass |
| Inline bar on its track (lists, scores) | `#6C7183` on track `#24273A` | 3.03:1 | 3:1 | pass |
| Highlighted inline bar on its track | `#D92674` on track `#24273A` | 3.14:1 | 3:1 | pass |
| Error text in its box | `#FF9AA2` on `#3F2226` (tint over background) | 7.08:1 | 4.5:1 | pass |
| Error text in its box | `#FF9AA2` on `#472C32` (tint over card) | 6.21:1 | 4.5:1 | pass |
| Success text in its box | `#5BC88F` on `#183727` (tint over background) | 6.26:1 | 4.5:1 | pass |
| Success text in its box | `#5BC88F` on `#204133` (tint over card) | 5.42:1 | 4.5:1 | pass |
| Info text in its box | `#4FA6F4` on `#182C41` (tint over background) | 5.49:1 | 4.5:1 | pass |
| Info text in its box | `#4FA6F4` on `#20364D` (tint over card) | 4.77:1 | 4.5:1 | pass |
| Warning text in its box | `#FFFFC2` on `#3F4014` (tint over background) | 10.40:1 | 4.5:1 | pass |
| Warning text in its box | `#FFFFC2` on `#474920` (tint over card) | 9.07:1 | 4.5:1 | pass |
| Sidebar text (same in both modes) | `#E8EAF0` on `#191C24` | 14.16:1 | 7:1 | pass |
| Light / Dark button border (same in both modes) | `#8F94A3` on `#191C24` | 5.62:1 | 3:1 | pass |

#### Light

| Pair | Colours | Ratio | Target | Result |
|---|---|---|---|---|
| Body text | `#191C24` on background `#F4F5F8` | 15.62:1 | 7:1 | pass |
| Body text | `#191C24` on card `#FFFFFF` | 17.03:1 | 7:1 | pass |
| Body text | `#191C24` on feature `#ECEEF4` | 14.68:1 | 7:1 | pass |
| Body text | `#191C24` on accent tint `#FBE3EE` | 14.05:1 | 7:1 | pass |
| Muted text (notes, insight, source) | `#5C6070` on background `#F4F5F8` | 5.73:1 | 4.5:1 | pass |
| Muted text (notes, insight, source) | `#5C6070` on card `#FFFFFF` | 6.25:1 | 4.5:1 | pass |
| Muted text (notes, insight, source) | `#5C6070` on feature `#ECEEF4` | 5.38:1 | 4.5:1 | pass |
| Accent text (eyebrow, rank) | `#AF1763` on background `#F4F5F8` | 6.16:1 | 4.5:1 | pass |
| Accent text (eyebrow, rank) | `#AF1763` on card `#FFFFFF` | 6.72:1 | 4.5:1 | pass |
| Accent text (eyebrow, rank) | `#AF1763` on feature `#ECEEF4` | 5.79:1 | 4.5:1 | pass |
| Accent text (eyebrow, rank) | `#AF1763` on accent tint `#FBE3EE` | 5.54:1 | 4.5:1 | pass |
| White on accent (button, page pill) | `#FFFFFF` on accent `#AF1763` | 6.72:1 | 4.5:1 | pass |
| White on accent (button, page pill) | `#FFFFFF` on hover `#8F1252` | 8.84:1 | 4.5:1 | pass |
| Error text | `#A61B29` on background `#F4F5F8` | 6.85:1 | 4.5:1 | pass |
| Error text | `#A61B29` on card `#FFFFFF` | 7.47:1 | 4.5:1 | pass |
| Accent mark (highlight, border, peak line, sparkline peak) | `#AF1763` on card `#FFFFFF` | 6.72:1 | 3:1 | pass |
| Accent mark (highlight, border, peak line, sparkline peak) | `#AF1763` on feature `#ECEEF4` | 5.79:1 | 3:1 | pass |
| Other bars, dots and sparkline bars | `#84899A` on card `#FFFFFF` | 3.48:1 | 3:1 | pass |
| Main series (agency, median line and ticks) | `#191C24` on card `#FFFFFF` | 17.03:1 | 3:1 | pass |
| Main series (agency, median line and ticks) | `#191C24` on feature `#ECEEF4` | 14.68:1 | 3:1 | pass |
| Second series (franchise) | `#0A8FB0` on card `#FFFFFF` | 3.77:1 | 3:1 | pass |
| Status OK tick | `#198754` on background `#F4F5F8` | 4.16:1 | 3:1 | pass |
| Status OK tick | `#198754` on card `#FFFFFF` | 4.53:1 | 3:1 | pass |
| Inline bar on its track (lists, scores) | `#84899A` on track `#EEF0F4` | 3.05:1 | 3:1 | pass |
| Highlighted inline bar on its track | `#AF1763` on track `#EEF0F4` | 5.89:1 | 3:1 | pass |
| Error text in its box | `#A61B29` on `#F5E1E4` (tint over background) | 5.97:1 | 4.5:1 | pass |
| Error text in its box | `#A61B29` on `#FFEAEA` (tint over card) | 6.48:1 | 4.5:1 | pass |
| Success text in its box | `#18794E` on `#DFF0E8` (tint over background) | 4.57:1 | 4.5:1 | pass |
| Success text in its box | `#18794E` on `#E9F9EE` (tint over card) | 4.96:1 | 4.5:1 | pass |
| Info text in its box | `#0054A3` on `#DEEAF9` (tint over background) | 6.16:1 | 4.5:1 | pass |
| Info text in its box | `#0054A3` on `#E8F3FF` (tint over card) | 6.68:1 | 4.5:1 | pass |
| Warning text in its box | `#8C6805` on `#F5F6E1` (tint over background) | 4.67:1 | 4.5:1 | pass |
| Warning text in its box | `#8C6805` on `#FFFFE7` (tint over card) | 5.05:1 | 4.5:1 | pass |
| Sidebar text (same in both modes) | `#E8EAF0` on `#191C24` | 14.16:1 | 7:1 | pass |
| Light / Dark button border (same in both modes) | `#8F94A3` on `#191C24` | 5.62:1 | 3:1 | pass |

## Typography

- **Fraunces** (weight 600, fallback serif): page titles, card headings, KPI values and big numbers.
- **IBM Plex Sans** (400, 500 and 600, fallback sans-serif): body text, labels, tables and chart text.
- Sizes: page title 1.75–2.5rem (it grows with the window), KPI value 2rem, big number 2.6rem, the line above the title 0.78rem in capitals.

Both load from Google Fonts through `theme.font` and `theme.headingFont` in `config.toml`, so pages need no font code.

## Page layout

All pages use `layout="wide"` (`st.set_page_config(..., layout="wide")` at the top of each page, before `apply_theme()`).

1. **Sidebar**, dark in both modes: a house icon and "Real Estate Dashboard" above the page list, the selected page as a magenta pill with white text, and the Light / Dark button at the top. `Home.py` stays the entry page and the sidebar lists `app/pages/` in file order.
2. **Header:** `page_header(eyebrow, title, subtitle)`. The small line above the title says who the page is for ("For buyers · …", "For office managers · …", "Admin · …"); the title asks the page's question.
3. **KPI row:** three or four `kpi_card`s in `st.columns`. At most one feature card (filled) and one accent card (magenta border) per row.
4. **Cards:** one `card(question)` per chart, list or table, with 14px corners, mostly two per row. Each card ends with an insight line and a source line.
5. **Tables** sit in cards. Wide admin tables get the full width.

## Page structure

Top to bottom, as on main. "Unchanged" means the owner's logic is kept exactly; only the layout around it changed.

| Page (owner) | For | Title | Top to bottom |
|---|---|---|---|
| Home (Sami) | Buyers and office managers | Find the right home. Run the offices with confidence. | "For buyers" and "For office managers" link cards · KPI row, with weekly bars in the Completed viewings card · Which homes give the most space for the money? (full width) · When do buyers come to view? and Which homes are buyers watching? · System checks |
| Operational (Ammar) | Office managers | What do the two offices have on record? | Refresh and schema toggle (unchanged) · How many rows does each schema hold? · Which tables hold the same business data? · Which listings get the most viewings? · Add a viewing (form unchanged) |
| Warehouse (Sama) | Office managers | How are viewings going? | Sync now and last run (unchanged) · KPI row · Are viewings picking up or slowing down? (full width, with the office filter and each office's totals) · offer rate and homes to follow up · agents and price per m² by type · offers against the asking price and pipeline counts |
| Buyer Interest (Mahmood) | Buyers | Which homes do buyers love? | KPI row · Which homes are buyers talking about? · Look up one home: the PostgreSQL card next to the MongoDB card (magenta border), with the favourite button and the comment form unchanged |
| Semantic Search (Sami) | Buyers | Which homes match what you are looking for? | Search panel (feature card) with three example queries · result cards, then the results table (search logic unchanged) |
| Data Quality (Ahmed) | Admin | Can we trust the numbers? | Refresh · KPI row · Where does the pipeline remove rows? · step counts · excluded columns · data quality tests · bronze against Supabase |

## Chart rules

1. The card title asks the question the chart answers, for example "Which agents convert best?". The chart itself has no title.
2. Both axes are labelled, with units: "Viewings (count)", "Offer rate (%)", "Price per m² (BHD)".
3. One highlighted item in magenta (the top, latest or most important one); the rest in the neutral grey. Agency against franchise uses the main series and the cyan second series.
4. Values appear as labels, in the list text or in a table next to the chart, so colour never carries a number alone.
5. Every card has a one-line insight under the chart, with the key part in bold, and a source line that names the table.
6. A partial month is faded and its label says how far it goes, for example "Nov, to 26 Nov". A partial week is a hollow dot, and the source line gives its last date.
7. No ETL statistics on user pages. They go to Data quality.
8. Charts follow the active mode: series colours come from `config.toml`, chart text and grid from `apply_theme()`. Never write a colour into a chart; use `highlight()`, `series()` and `value_labels()`.
9. Every section that reads a database is cached (`st.cache_data` with a ttl) and shows its own error message if its query fails, so the rest of the page still loads while the warehouse starts or Atlas wakes up.

## Using app/ui.py

```python
import altair as alt
import streamlit as st
from ui import apply_theme, card, chart_layout, highlight, insight, kpi_card, page_header, source, value_labels

st.set_page_config(page_title="Warehouse", layout="wide")
apply_theme()
page_header("For office managers · Warehouse", "How are viewings going?")

columns = st.columns(4)
with columns[0]:
    kpi_card("Completed viewings", "56", "both offices")

with card("Which agents convert best?"):
    bars = alt.Chart(agents).mark_bar().encode(
        x=alt.X("completed:Q", title="Completed viewings (count)"),
        y=alt.Y("agent:N", title="Agent", sort="-x"),
    )
    labels = value_labels(bars, align="left", dx=4).encode(text="completed:Q")
    st.altair_chart(chart_layout(highlight(bars, "agent", top_agent) + labels))
    insight(f"**{top_agent}** has the most Completed viewings.")
    source("gold.fact_viewing and gold.dim_agent (Databricks).")
```

- `apply_theme()` adds the CSS the config cannot express and the Light / Dark button, once per run.
- `page_header(eyebrow, title, subtitle="")`: the small line above the title, the question as the title and an optional subtitle.
- `card(question, feature=False, accent=False)`: a card with the question as its heading. `feature=True` fills it with the feature colour; `accent=True` gives a 2px magenta border. Use each question once per page.
- `kpi_card(label, value, note="", feature=False, accent=False, spark=None, spark_label="")`: one KPI. `spark` (numbers, oldest first) adds small bars beside the value, the peak in the accent; `spark_label` describes them for screen readers.
- `insight(text)` (with `**bold**`), `source(text)`, `label(text)`, `chip(text)` and `big_number(value, note)`: the small text pieces of a card.
- `ranked_list(rows, name)`: a ranked list with an inline bar per row, the first row in magenta. `rows_highlighted(rows, name)`: rows that need attention, on the accent tint. `result_cards(rows, name)`: search results with a score bar, the best match with a magenta border.
- `chart_layout(chart)` styles an Altair chart; call it last. `highlight(chart, field, value)` puts one mark in the accent and the rest in grey. `series(chart, role)` gives every mark one theme colour by role (for lines, rules and dots). `value_labels(chart, **mark)` gives value labels in the body text colour.
- `short_home()` and `count_label()` keep property names and counts short and correctly singular or plural. `status_dot(ok)` returns a green tick or a red cross, so the state never depends on colour alone.
- The colours are in `ui.DARK` and `ui.LIGHT`; `ui.SERIES_ROLES` is the order of `chartCategoricalColors`. In CSS, write a colour that differs by mode as `light-dark(<light>, <dark>)`.

## Chart plan

Every chart below is on main. Most use queries the owners OK'd on 2 Dec or re-arrange the same numbers. Four use two new read-only gold queries, on main since 3 Dec:

- **Query A:** one row per home from `gold.dim_property` with an asking price and an area (25 of 30 homes): id, address, city, type, bedrooms, area and asking price.
- **Query B:** Completed viewings and offers per week (weeks start on Monday) and office, from `gold.fact_viewing` with `dim_date` and `dim_office`; a week with no viewings shows 0.

| Page (owner) | Card question | Chart | Data | Status |
|---|---|---|---|---|
| Home (Sami) | — | KPI row: Properties 30, Completed viewings, Offer rate (accent card), Median price per m² | gold `dim_property`, `fact_viewing` | On main |
| Home (Sami) | When do buyers come to view? | Completed viewings by weekday, Monday first, busiest day in magenta | gold `fact_viewing` + `dim_date` | On main |
| Home (Sami) | Which homes are buyers watching? | Ranked list, top 4 by favourites plus comments | MongoDB `property_interest` | On main |
| Home (Sami) | — | System checks: four databases, each with a tick or a cross (Figure 28) | Supabase, Databricks, MongoDB, pgvector | On main |
| Home (Sami) | — | Small bars of Completed viewings per week in the Completed viewings card, the peak week in magenta | Query B | On main since 3 Dec |
| Home (Sami) | Which homes give the most space for the money? | Area against asking price, one dot per home (shape by type), best value per m² in magenta, a dashed line at the median price per m²; full width | Query A | On main since 3 Dec; replaced "What does a m² cost?" (median bars) |
| Operational (Ammar) | How many rows does each schema hold? | KPI cards per entity | Supabase row counts | On main (layout only) |
| Operational (Ammar) | Which tables hold the same business data? | The two schemas' tables side by side | Supabase | On main (layout only) |
| Operational (Ammar) | Which listings get the most viewings? | The view's table with inline bars for viewings and offers | Supabase `agency_listings.v_listing_activity` | On main (layout only) |
| Operational (Ammar) | Did a viewing just take place? Add it here | Add-a-viewing form | Supabase | On main (logic unchanged) |
| Warehouse (Sama) | — | Sync now, last run and live-data note (Figures 32–33) | Databricks job | On main (logic unchanged) |
| Warehouse (Sama) | — | KPI row: Completed viewings, Offers, Offer rate (accent card), Homes to follow up | gold `fact_viewing` | On main |
| Warehouse (Sama) | What is in the pipeline now? | Bronze, staging and gold row counts | Databricks layer counts | On main |
| Warehouse (Sama) | How many viewings end in an offer? | Offer rate by month, the latest month in magenta, labels such as "87.5% · 7 of 8" | gold `fact_viewing` + `dim_date` | On main |
| Warehouse (Sama) | Which homes need a follow-up? | Highlighted rows: 2 or more Completed viewings and no offer | gold `fact_viewing` + `dim_property` | On main |
| Warehouse (Sama) | Which agents convert best? | Table sorted by Completed viewings, with an inline offer-rate bar | gold `fact_viewing` + `dim_agent` | On main |
| Warehouse (Sama) | How close do offers get to the asking price? | One big number (offered ÷ asking, agency only) with each type and its count underneath | gold `fact_viewing` + `dim_property` | On main |
| Warehouse (Sama) | Are viewings picking up or slowing down? | Completed viewings per week, one line per office, the peak week in magenta, the partial last week as a hollow dot; the office filter (a segmented control) stays; each office's totals in a table under the chart | Query B | On main since 3 Dec; replaced the office bars and the monthly bars |
| Warehouse (Sama) | What does a m² cost by type? | One dot per home, a median tick and the count per type, the cheapest home in magenta | Query A | On main since 3 Dec; replaced the median bars |
| Buyer Interest (Mahmood) | — | KPI row: Favourites, Comments, Average rating, Top rated (feature card) | MongoDB `property_interest`, one read | On main |
| Buyer Interest (Mahmood) | Which homes are buyers talking about? | Ranked list by favourites plus comments, each rating with its count | MongoDB `property_interest`, the same read | On main |
| Buyer Interest (Mahmood) | What does PostgreSQL hold for this home? / What have buyers added in MongoDB? | Property panel, the favourite button and the comment form (Figures 35–36) | Supabase `agency_listings` + MongoDB `property_interest` | On main (logic unchanged) |
| Semantic Search (Sami) | What are you looking for? | Big search box, magenta Search button, three example queries, the model line (Figure 37) | — | On main (search logic unchanged) |
| Semantic Search (Sami) | Which homes match your search best? | Result cards with a score bar, address, price and agent, the best match with a magenta border; the results table below | pgvector + `agency_listings` | On main |
| Data Quality (Ahmed, admin) | — | KPI row: Last run, Tests passed, Bronze matches Supabase, Rows removed | Databricks `staging` and `bronze` logs | On main |
| Data Quality (Ahmed, admin) | Where does the pipeline remove rows? | Rows in and out per table at the dedup step (dumbbell) | `staging.etl_step_log` | On main |
| Data Quality (Ahmed, admin) | Step counts, excluded columns, tests, bronze log | Tables in cards | `staging.etl_step_log`, `staging.excluded_columns`, `staging.dq_checks`, `bronze.etl_load_log` | On main |
