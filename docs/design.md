# Dashboard design: "Lights on"

One page of direction for the Streamlit app. The code is in `app/ui.py` (shared pieces), `app/visuals.py`
(the street, the map and the other drawings) and `.streamlit/config.toml` (the two themes).
The earlier design, Corona, is kept under the git tag `design-corona`.

## The idea

At dusk in Bahrain you can tell from the road which homes have somebody in them: the windows are lit. The app
uses that. The background is the evening over the Gulf, and **amber light marks the one thing to look at**. On Home
the whole stock is drawn as a street: one building per home, taller when the price is higher, with the **lights on
when the home has had an offer**. A home without an offer has dark windows, an outline and a ring over its roof, so it
is easy to find in Light and Dark and never depends on colour alone; the legend and the tooltip say it in words. Every
other page has one drawing of its own, made from its own data.

## The story

The six pages follow one home of our sample data, **1006 at the agency and 2006 at the franchise** (a flat in Amwaj). It
was chosen because it has data in every place: both offices, a duplicate viewing to clean, offers, comments and a
description to search. Each page opens with one story line and ends with a link to the next page.

| Part | Page | What happens to the home |
|---|---|---|
| 1 | Home | It stands on the street with every other home |
| 2 | Operational | Two offices write it down in two ways |
| 3 | Data Quality | The messy record is cleaned: Bronze, Staging, Gold |
| 4 | Warehouse | The manager sees what its viewings mean |
| 5 | Buyer Interest | Buyers say what they think of it |
| 6 | Semantic Search | A new buyer finds it by describing it |

The facts in the story lines are read live. If the home is missing from a layer or a page, the page says so.

**Story mode.** A switch in the sidebar turns the story on and off. It is on when the app opens, for a presentation or a
first visit, and one choice counts for all pages until the browser tab is closed or reloaded. Off hides the story lines,
the name over home 1006 on the street, the stops on Home, the tag in the search results and the links to the next page.
The charts, the forms and the example home on Operational and Data Quality stay, because they show the data itself.

| Page | The one strong idea |
|---|---|
| Home | A street of every home we have: height = asking price, width = area, lit = has had an offer |
| Operational | Two offices, one business: the same home written down in two different ways, side by side |
| Data Quality | One home followed through Bronze, Staging and Gold; under it the channel from source to star schema, like Bahrain's old water channels |
| Warehouse | From viewing to offer, the two offices back to back |
| Buyer Interest | What buyers say, as large quotes with the form beside them, under the facts of the home |
| Semantic Search | The search box first; the results as homes with a match bar |

## Colour

The surfaces are the evening sky and water (dark) or white gypsum walls in daylight (light). Two offices keep the
same colour on every page: **agency = bougainvillea pink**, **franchise = Gulf blue**. Amber is the only accent and goes
on one item per chart, on the main button and on the selected page.

| Token | Dark | Light | Used for |
|---|---|---|---|
| Page | `#0B1A20` | `#F1F4F2` | background |
| Surface | `#12262D` | `#FFFFFF` | the one panel of a page, inputs |
| Raised | `#1A333C` | `#E6ECEA` | hover, tracks |
| Text | `#F2EFE6` | `#10262D` | all text |
| Muted | `#9FB3B5` | `#4C6167` | notes, axes, sources |
| Line | `#27434D` | `#CDD8D6` | hairlines, grid |
| Amber (accent) | `#F2B33D` | `#A86200` | the one item to look at |
| Amber button | `#F2B33D` | `#F2B33D` | with dark text `#1B1405` in both themes |
| Agency | `#E0708A` | `#9C2F4F` | agency marks |
| Franchise | `#3E9BD1` | `#1877A0` | franchise marks |
| Other marks | `#64828A` | `#7B9197` | everything that is not the point |

Contrast (WCAG 2.1): body text is at least 11.5:1, muted text at least 5.4:1, amber text at least 5.1:1 and button text
9.8:1 on every surface it is used on. Agency and franchise stay apart for the three common types of colour blindness
(OKLab ΔE ≥ 10), and each chart also names them in words. Errors keep their own red with a cross and a message.

## Type

Two families that were drawn for Arabic and Latin together, as Bahrain's signs are. **Reem Kufi** (from Kufic lettering)
for headings and large figures, **Readex Pro** for everything else. Both come from Google Fonts with system fallbacks.

## Layout

- The full width is used, with open sections divided by a hairline. Only one panel per page has a filled surface.
- A page reads in this order: the story line, the main answer, the supporting charts, then details and tables. Forms
  and filters stand next to what they change.
- A section reads in this order: the question (heading), the answer in one line, the chart, the source.
- Figures sit in one strip with thin dividers, not in a grid of boxes. Corners are nearly square (4 px), like the
  flat roofs and parapets of the houses.
- Charts that stand side by side share one height, and the rows of a page share one column split, so their edges line up.
- The sidebar shows the page links and, under them, one line per database (Awake, Asleep or Error, with an icon). The
  checks run in the background with short timeouts and are kept for five minutes. For Databricks only the state of the
  SQL warehouse is read, which does not wake it.

## Charts

- The title is a question, the line under it is the answer, axes carry a name and a unit, tooltips give the exact values.
- One amber mark per chart. Agency and franchise only appear in their own colours. No 3D, no pie, no second y-axis.
- Partial months and weeks are hollow or light, and the source line says so.
- The map is a schematic: one point per area, placed by hand, never a home's real position. The chart says so.
- Live numbers include test viewings; the report's counts use the reference run of 23 November 2026.

| Question | Form | Page |
|---|---|---|
| Which homes have an offer? | street (HTML) | Home |
| Where does a square metre cost least? | schematic map | Home |
| Which homes give the most space? | price against area scatter with the median line | Home |
| What happens to home 1006 on its way to the warehouse? | the same five values in three layers, with a layer switch | Data Quality |
| Which homes are buyers talking about? | ranked list | Buyer Interest |
| Which homes have the most favourites? | ranked list, sorted by MongoDB | Buyer Interest |
| What do the inspection reports say? | small table for the chosen home | Buyer Interest |
| Where does the pipeline take rows out? | channel drawing | Data Quality |
| Which office turns more viewings into offers? | back-to-back funnel | Warehouse |
| Are viewings picking up or slowing down? | weekly line with the office filter | Warehouse |
| On which days are viewings held? | weekday by month heatmap | Warehouse |
| How many viewings end in an offer? | bars by month | Warehouse |
| How close do offers get to the asking price? | one dot per offer on a % scale | Warehouse |
| What does a m² cost by type? | one dot per home with the median | Warehouse |

## Motion

Buildings and bars rise once when the page loads and sections fade in; every movement ends within 600 ms, and hover states take
150 ms. Choosing a layer on Data Quality fades its values in. It is CSS only. With `prefers-reduced-motion` nothing moves, and the page is complete without the animation.

## Rules that stay

Page file names and URLs, the database in brackets after each page name in the sidebar, Light and Dark, the wide layout,
the cached queries and one error message per section do not change with the design.
