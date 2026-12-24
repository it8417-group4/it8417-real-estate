"""Shared pieces of the "Lights on" design for the Streamlit pages (docs/design.md).

.streamlit/config.toml holds the two themes (dark is the main look) and the two fonts: Reem Kufi
for headings and large figures, Readex Pro for the rest. This module adds what the config cannot
do. Colours that differ between the themes are written as CSS light-dark(), so the browser picks
the right one without a rerun. Chart colours come from the theme's chartCategoricalColors (see
SERIES_ROLES), so charts follow Light and Dark as well.

    from ui import apply_theme, card, insight, page_header, stat_strip

    apply_theme()
    page_header("For office managers", "How are viewings going?")
    with card("Are viewings picking up?"):   # a section: question, answer, chart, source
        st.altair_chart(chart_layout(chart))
        insight("**Slowing down** since October.")
    next_page("pages/4_Buyer_Interest.py", "Buyer Interest", "What buyers say about it")
"""

import datetime as dt
import json
import re
import threading
import time
from html import escape

import streamlit as st

# The one home that the pages follow: property 1006 at the agency, unit 2006 at the franchise.
STORY_HOME, STORY_UNIT = 1006, 2006

# --- Palette ---------------------------------------------------------------------------
# Amber is the lit window: it goes only on the one item to look at, the main button and the
# selected page. Agency and franchise keep their own colour on every page. Errors have their own red.
AMBER = "#F2B33D"
TEXT_ON_AMBER = "#1B1405"

DARK = {  # evening: the main look
    "background": "#0B1A20", "surface": "#12262D", "raised": "#1A333C", "text": "#F2EFE6",
    "muted": "#9FB3B5", "line": "#27434D", "accent": AMBER, "accent_text": "#F6C566",
    "agency": "#E0708A", "franchise": "#3E9BD1", "other": "#64828A", "ok": "#5CC493", "failed": "#FF9AA2",
}
LIGHT = {  # daylight
    "background": "#F1F4F2", "surface": "#FFFFFF", "raised": "#E6ECEA", "text": "#10262D",
    "muted": "#4C6167", "line": "#CDD8D6", "accent": "#A86200", "accent_text": "#8F5300",
    "agency": "#9C2F4F", "franchise": "#1877A0", "other": "#7B9197", "ok": "#18794E", "failed": "#A61B29",
}
SIDEBAR_TEXT = DARK["text"]    # the sidebar is dark in both themes
SIDEBAR_MUTED = DARK["muted"]
# Order of chartCategoricalColors in config.toml. A chart that colours a field with
# alt.Scale(domain=list(SERIES_ROLES)) gets the active theme's colour for each role, so it follows
# Light and Dark in the browser without a rerun. The first two are the offices: agency, franchise.
SERIES_ROLES = ("main series", "second series", "other bars", "text", "accent", "land", "muted", "on accent")

HEADING_FONT = "'Reem Kufi', 'Segoe UI', sans-serif"
BODY_FONT = "'Readex Pro', 'Segoe UI', sans-serif"


def _both(name):
    # One CSS value for both themes; the browser picks the light or dark colour.
    return f"light-dark({LIGHT[name]}, {DARK[name]})"


def icon_url(paths, fill=False):
    """A 24 x 24 line icon as a CSS url(), for mask-image. paths is the inside of the SVG with
    single quotes. (st.html removes inline SVG, so icons are drawn as masks.)"""
    style = "fill='%23000'" if fill else ("fill='none' stroke='%23000' stroke-width='1.8' "
                                          "stroke-linecap='round' stroke-linejoin='round'")
    body = paths.replace("<", "%3C").replace(">", "%3E")
    return (f"url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' {style}%3E"
            f"{body}%3C/svg%3E\")")


# The mark of the app: a window with one of its four panes lit.
_WINDOW = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E"
           "%3Cg fill='%2364828A'%3E%3Cpath d='M3 3h8v8H3zM3 13h8v8H3zM13 13h8v8h-8z'/%3E%3C/g%3E"
           "%3Cpath fill='%23F2B33D' d='M13 3h8v8h-8z'/%3E%3C/svg%3E\")")

# The database behind each page, shown in brackets after its name in the sidebar.
NAV_DATABASES = {
    "Home": "All four",
    "Operational": "Supabase PostgreSQL",
    "Data Quality": "Databricks",
    "Warehouse": "Databricks",
    "Buyer Interest": "MongoDB",
    "Semantic Search": "pgvector",
}
_NAV_DATABASES = "\n".join(
    '[data-testid="stSidebarNavLink"] span[label="' + page + '"] p::after { content: " (' + db + ')"; }'
    for page, db in NAV_DATABASES.items())

_CSS = f"""
<style>
:root {{
    --bg: {_both("background")}; --surface: {_both("surface")}; --raised: {_both("raised")};
    --text: {_both("text")}; --muted: {_both("muted")}; --line: {_both("line")};
    --accent: {_both("accent")}; --accent-text: {_both("accent_text")}; --amber: {AMBER};
    --agency: {_both("agency")}; --franchise: {_both("franchise")}; --other: {_both("other")};
    --head: {HEADING_FONT}; --body: {BODY_FONT};
}}
[data-testid="stMainBlockContainer"] {{ padding-top: 4.25rem; padding-bottom: 4rem; }}
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3 {{ word-spacing: .08em; }}

/* Sidebar (dark in both themes): the window mark and the app name above the page links. The
   selected page has an amber edge, like light under a door. */
[data-testid="stSidebarNav"]::before {{
    content: "Real Estate Dashboard"; display: block; margin: .25rem 1rem 1rem;
    padding-left: 1.75rem; background: {_WINDOW} no-repeat left center / 1.15rem;
    color: {SIDEBAR_TEXT}; font: 600 1.02rem/1.6 {HEADING_FONT}; white-space: nowrap;
}}
[data-testid="stSidebarNavLink"] * {{ color: {SIDEBAR_TEXT} !important; }}
[data-testid="stSidebarNavLink"] {{ border-radius: 4px !important; border-left: 3px solid transparent;
    height: auto !important; min-height: 2.2rem; padding-top: .35rem; padding-bottom: .35rem;
    transition: background .15s, border-color .15s; }}
[data-testid="stSidebarNavLink"]:hover {{ background: {DARK["raised"]} !important; }}
[data-testid="stSidebarNavLink"][aria-current="page"],
[data-testid="stSidebarNavLink"][aria-current="page"]:hover {{ background: {DARK["raised"]} !important;
    border-left-color: {AMBER}; }}
[data-testid="stSidebarNavLink"][aria-current="page"] p {{ font-weight: 600; }}
/* Each page's database after its name, smaller and muted (a label only: file names and
   URLs stay the same). Streamlit puts the page name in the span's label attribute. A long
   name wraps to a second line instead of being cut off. */
[data-testid="stSidebarNavLink"] .stMarkdownEllipsis,
[data-testid="stSidebarNavLink"] .stMarkdownEllipsis p {{ white-space: normal !important; overflow: visible !important;
    text-overflow: clip !important; line-height: 1.35; }}
{_NAV_DATABASES}
[data-testid="stSidebarNavLink"] p::after {{ font-size: .84em; font-weight: 400; color: {SIDEBAR_MUTED} !important; }}

/* The Story mode switch, apart from the database status under it. */
.st-key-ui_story {{ margin-bottom: .6rem; }}
/* Database status under the page links: one line per database, always an icon and a word. */
.ui-dbs {{ margin: 0; color: {SIDEBAR_TEXT}; font: 400 .88rem/1.35 {BODY_FONT}; }}
.ui-dbs p {{ margin: 0 0 .45rem; font: 600 .98rem/1.4 {HEADING_FONT}; word-spacing: .08em; }}
.ui-dbs ul {{ list-style: none; margin: 0 !important; padding: 0 !important; }}
.ui-dbs li {{ display: flex; justify-content: space-between; gap: .5rem; margin: 0 !important; padding: .22rem 0 !important; font-size: .88rem; }}
.ui-dbs li span:last-child {{ white-space: nowrap; }}
.ui-dbs .ui-awake {{ color: {DARK["ok"]}; }} .ui-dbs .ui-asleep, .ui-dbs .ui-wait {{ color: {SIDEBAR_MUTED}; }} .ui-dbs .ui-error {{ color: {DARK["failed"]}; }}
.ui-dbs .ui-when {{ margin: .3rem 0 0; color: {SIDEBAR_MUTED}; font: 400 .78rem/1.4 {BODY_FONT}; word-spacing: 0; }}
.st-key-ui-dbs {{ gap: .15rem !important; }}
.st-key-ui-dbs button {{ min-height: 0; padding: .15rem 0; color: {SIDEBAR_TEXT}; }}
.st-key-ui-dbs button p {{ font-size: .82rem; }}

/* Buttons: amber with dark text in both themes; the others are outlined. */
button[data-testid^="stBaseButton-primary"] {{ background: {AMBER} !important; border-color: {AMBER} !important;
    transition: background .15s, transform .15s; }}
button[data-testid^="stBaseButton-primary"], button[data-testid^="stBaseButton-primary"] * {{
    color: {TEXT_ON_AMBER} !important; font-weight: 600; }}
button[data-testid^="stBaseButton-primary"]:hover {{ background: #FFC960 !important; border-color: #FFC960 !important; }}
button[data-testid^="stBaseButton-primary"]:disabled {{ opacity: .55; }}
/* The chosen option of a segmented control: inverted, so amber stays free for the data. */
button[data-variant="segmented_control"][aria-checked="true"],
button[data-variant="segmented_control"][aria-checked="true"]:hover {{
    background: var(--text) !important; border-color: var(--text) !important; }}
button[data-variant="segmented_control"][aria-checked="true"],
button[data-variant="segmented_control"][aria-checked="true"] * {{ color: var(--bg) !important; }}
button[data-testid^="stBaseButton-secondary"] {{ background: transparent !important; transition: border-color .15s; }}
button[data-testid^="stBaseButton-secondary"]:hover {{ border-color: var(--accent) !important; }}
button[data-testid^="stBaseButton-secondary"]:hover,
button[data-testid^="stBaseButton-secondary"]:hover *,
[data-testid="stTab"][aria-selected="true"],
[data-testid="stTab"][aria-selected="true"] *,
[data-testid="stSliderThumbValue"] {{ color: var(--text) !important; }}

/* Chart text (Altair and st.bar_chart) in the muted tone, and a quiet grid. Value labels
   take their colour in the chart itself (value_labels), so they need no CSS. */
.vega-embed .role-axis-label text, .vega-embed .role-axis-title text,
.vega-embed .role-legend-label text, .vega-embed .role-legend-title text {{ fill: var(--muted) !important; }}
.vega-embed .role-axis-grid path, .vega-embed .role-axis-grid line {{ stroke: var(--line) !important; }}
/* Legend symbols with no colour of their own (a shape legend; Vega draws them black). */
.vega-embed .role-legend-symbol path[fill="black"] {{ fill: var(--other) !important; }}

/* Sections: card() draws an open section under a hairline. feature=True fills the one panel of the
   page; accent=True gives it an amber edge. */
[class*="st-key-ui-card-"] {{ border: none !important; border-top: 1px solid var(--line) !important;
    border-radius: 0 !important; padding: 1.1rem 0 .75rem !important; background: transparent; }}
[class*="st-key-ui-card-feature-"], [class*="st-key-ui-card-accent-"] {{ background: var(--surface);
    border: 1px solid var(--line) !important; border-radius: 4px !important; padding: 1.35rem 1.5rem !important; }}
[class*="st-key-ui-card-accent-"] {{ border-top: 3px solid var(--accent) !important; }}
[class*="st-key-ui-card-"] h3 {{ font-size: 1.45rem; line-height: 1.2; padding: 0 0 .35rem; }}
[data-testid="stForm"] {{ border-color: var(--line) !important; border-radius: 4px !important; background: var(--surface); }}

/* Page links: plain text with an amber icon, underlined on hover. */
[data-testid="stPageLink-NavLink"] {{ padding: .35rem 0 !important; background: transparent !important; }}
[data-testid="stPageLink-NavLink"] .stMarkdownEllipsis, [data-testid="stPageLink-NavLink"] .stMarkdownEllipsis p {{
    white-space: normal !important; overflow: visible !important; }}
[data-testid="stPageLink-NavLink"] p {{ font-size: 1rem; border-bottom: 1px solid transparent; transition: border-color .15s; }}
[data-testid="stPageLink-NavLink"]:hover p {{ border-bottom-color: var(--accent); }}
[data-testid="stPageLink-NavLink"] [data-testid="stIconMaterial"] {{ color: var(--accent) !important; }}

/* Small HTML pieces used by the pages. */
.ui-head {{ max-width: 62rem; }}
.ui-head .ui-for {{ margin: 0 0 .55rem; color: var(--muted); font: 400 .95rem/1.4 var(--body); }}
.ui-head h1 {{ margin: 0; padding: 0; color: var(--text); font: 600 clamp(1.9rem, 1.1rem + 1.8vw, 2.9rem)/1.14 var(--head);
    word-spacing: .08em; text-wrap: balance; }}
.ui-head .ui-sub {{ margin: .8rem 0 0; max-width: 68ch; color: var(--muted); font: 400 1rem/1.6 var(--body); }}
/* The story: one line under the page title, and the link to the next page at the bottom. */
.ui-story {{ margin: 0; max-width: 78ch; color: var(--text); font: 400 1.05rem/1.55 var(--body); }}
.ui-story b {{ margin-right: .7rem; color: var(--accent-text); font: 600 1.05rem/1.4 var(--head); word-spacing: .08em; white-space: nowrap; }}
.st-key-ui-next {{ margin-top: 1rem; padding-top: 1rem; border-top: 1px solid var(--line); }}
[data-testid="stMain"] [data-testid="stPageLink"] a, [data-testid="stMain"] [data-testid="stPageLink"] a * {{ height: auto; overflow: visible; white-space: normal; text-overflow: clip; }}
.ui-stop {{ margin: 0; color: var(--muted); font: 400 .88rem/1.5 var(--body); }}
.ui-tag {{ display: inline-block; margin-left: .2rem; padding: .1rem .5rem; border: 1px solid var(--accent); border-radius: 4px;
    color: var(--accent-text); font: 500 .8rem/1.4 var(--body); vertical-align: middle; word-spacing: 0; }}
.ui-insight {{ margin: 0; max-width: 72ch; color: var(--text); font: 400 1rem/1.55 var(--body); }}
.ui-insight strong {{ font-weight: 600; }}
.ui-source {{ overflow-wrap: anywhere; margin: .4rem 0 0; color: var(--muted); font: 400 .8rem/1.5 var(--body); max-width: 95ch; }}
.ui-label {{ margin: 0 0 .5rem; color: var(--text); font: 600 1.1rem/1.4 var(--head); word-spacing: .08em; }}
.ui-chip {{ display: inline-block; padding: .3rem 0; color: var(--muted); font: 400 .9rem/1.3 var(--body); }}
.ui-accent-text {{ color: var(--accent-text); }}
/* Figures in one strip with thin dividers (stat_strip). */
.ui-stats {{ display: flex; flex-wrap: wrap; row-gap: 1.1rem; margin: 0 !important; padding: .5rem 0 !important; font-family: var(--body); }}
.ui-stats > div {{ flex: 1 1 7.5rem; min-width: 7.5rem; padding: .1rem 1.4rem; border-left: 1px solid var(--line); }}
.ui-stats > div:first-child {{ padding-left: 0 !important; border-left: none; }}
.ui-stats dt {{ color: var(--muted); font-size: .9rem; line-height: 1.4; }}
.ui-stats dd {{ margin: 0; }}
.ui-stats .ui-value {{ display: flex; align-items: flex-end; gap: .8rem; color: var(--text);
    font: 600 2.1rem/1.25 var(--head); word-spacing: .08em; font-variant-numeric: tabular-nums; }}
.ui-stats .ui-hot .ui-value {{ color: var(--accent-text); }}
.ui-stats .ui-note {{ color: var(--muted); font-size: .82rem; line-height: 1.45; }}
.ui-spark {{ display: flex; align-items: flex-end; gap: 2px; width: 6.5rem; height: 2rem; margin-bottom: .35rem; }}
.ui-spark span {{ flex: 1; min-height: 1px; background: var(--other); }}
.ui-spark span.ui-peak {{ background: var(--accent); }}
/* Ranked lists: rank, name and detail on one line, a bar under it. The first row is the lit one. */
.ui-list {{ list-style: none; margin: 0 !important; padding: 0 !important; font-family: var(--body); }}
.ui-list li {{ margin: 0; padding: .6rem 0; border-bottom: 1px solid var(--line); }}
.ui-list li:last-child {{ border-bottom: none; }}
.ui-list .ui-line {{ display: flex; flex-wrap: wrap; justify-content: space-between; column-gap: .75rem;
    row-gap: .1rem; align-items: baseline; }}
.ui-list .ui-rank {{ display: inline-block; min-width: 1.6rem; color: var(--muted); font: 600 1rem/1.3 var(--head); }}
.ui-list .ui-detail {{ margin-left: auto; color: var(--muted); font-size: .88rem; text-align: right; white-space: nowrap; }}
.ui-list .ui-top .ui-rank {{ color: var(--accent-text); }}
.ui-list .ui-top .ui-track > span {{ background: var(--accent); }}
.ui-list li.ui-row-hl {{ border-left: 3px solid var(--accent); padding: .35rem 0 .35rem 1rem; margin-bottom: .9rem; border-bottom: none; }}
.ui-list li.ui-row-hl strong {{ font: 600 1.15rem/1.3 var(--head); word-spacing: .08em; }}
.ui-list li.ui-row-hl .ui-detail {{ display: block; margin-top: .15rem; text-align: left; white-space: normal; }}
.ui-track {{ height: 5px; background: var(--raised); overflow: hidden; margin: .45rem 0 0; }}
.ui-track > span {{ display: block; height: 100%; background: var(--other); transform-origin: left; }}
/* Search results (result_cards): one home per row, the best match with an amber edge and bar. */
.ui-results {{ list-style: none; margin: 0 !important; padding: 0 !important; font-family: var(--body); }}
.ui-result {{ display: grid; grid-template-columns: 3.4rem 1fr minmax(9rem, 17rem); gap: .2rem 1.25rem; align-items: center;
    margin: 0; padding: 1rem 0; border-bottom: 1px solid var(--line); }}
.ui-result .ui-type {{ width: 2.6rem; height: 2.6rem; background: var(--other); -webkit-mask: var(--icon) center / contain no-repeat;
    mask: var(--icon) center / contain no-repeat; }}
.ui-result.ui-best .ui-type {{ background: var(--accent); }}
.ui-result h4 {{ margin: 0; padding: 0; color: var(--text); font: 600 1.25rem/1.25 var(--head); word-spacing: .08em; }}
.ui-result.ui-best h4 {{ font-size: 1.6rem; }}
.ui-result .ui-detail {{ margin: .15rem 0 0; color: var(--muted); font-size: .92rem; line-height: 1.5; }}
.ui-score {{ color: var(--text); font-size: .9rem; font-weight: 500; text-align: right; }}
.ui-best .ui-track > span {{ background: var(--accent); }}
/* The search box in a filled panel (Semantic Search). */
[class*="st-key-ui-card-feature-"] [data-testid="stTextInput"] input {{ font-size: 1.15rem; padding: .8rem 1rem; }}
@media (max-width: 760px) {{ .ui-result {{ grid-template-columns: 2.6rem 1fr; }} .ui-score {{ grid-column: 1 / -1; text-align: left; }}
    .ui-stats {{ column-gap: 1rem; }} .ui-stats > div {{ flex-basis: 40%; border-left: none; padding: 0; }} }}
/* Before labels start to touch, two charts side by side go under each other, and the links go under the title (Home). */
@media (max-width: 1100px) {{ .st-key-ui-hero [data-testid="stHorizontalBlock"], [class*="st-key-ui-pair-"] [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap; }}
    .st-key-ui-stops [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap; }} .st-key-ui-stops [data-testid="stColumn"] {{ flex: 1 1 30%; min-width: 13rem; }}
    .st-key-ui-hero [data-testid="stColumn"] {{ flex: 1 1 40%; min-width: 11rem; }} .st-key-ui-hero [data-testid="stColumn"]:first-child {{ flex-basis: 100%; }}
    [class*="st-key-ui-pair-"] [data-testid="stColumn"] {{ flex: 1 1 100%; min-width: 100%; }} }}

/* A chart drawn before the web font arrives measures its labels too short; let them reach into the
   margin instead of cutting their first letters. */
[data-testid="stVegaLiteChart"] svg {{ overflow: visible; }}

/* Motion: once per load, under 600 ms, and none with prefers-reduced-motion. */
@media (prefers-reduced-motion: no-preference) {{
    @keyframes ui-in {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
    @keyframes ui-grow {{ from {{ transform: scaleX(0); }} to {{ transform: none; }} }}
    @keyframes ui-open {{ from {{ clip-path: inset(0 100% 0 0); }} to {{ clip-path: inset(0 0 0 0); }} }}
    .ui-head, .ui-stats, [class*="st-key-ui-card-"] {{ animation: ui-in .4s ease-out backwards; }}
    .ui-track > span {{ animation: ui-grow .5s ease-out backwards; }}
    [data-testid="stVegaLiteChart"] {{ animation: ui-open .55s ease-out; }}
}}

/* Light/Dark toggle at the top left of the sidebar (in the header row, beside the
   collapse arrow). Without :has() it stays under the menu. */
[data-testid="stElementContainer"]:has(#ui-theme-toggle) {{ position: static; }}
.ui-theme-toggle {{
    position: absolute; top: 16px; left: 20px; z-index: 1;
    display: inline-flex; align-items: center; gap: .4rem; padding: .3rem .8rem;
    border: 1px solid {DARK["other"]}; border-radius: 4px; background: transparent;
    color: {SIDEBAR_TEXT}; font: 500 .85rem/1.2 {BODY_FONT}; cursor: pointer; transition: background .15s;
}}
.ui-theme-toggle:hover {{ background: {DARK["raised"]}; }}
.ui-theme-toggle:focus-visible {{ outline: 2px solid {AMBER}; outline-offset: 2px; }}
.ui-theme-toggle[hidden] {{ display: none; }}
.ui-theme-toggle svg {{ width: 1rem; height: 1rem; }}
/* The toggle opens the app menu for a moment to pick the theme; keep it out of sight. */
.ui-theme-switching [data-testid="stMainMenuPopover"] {{ visibility: hidden; }}
</style>
"""

_SUN = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/>'
        '<path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2'
        'M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>')
_MOON = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
         'stroke-width="2" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3'
         'a7 7 0 0 0 9.8 9.8z"/></svg>')
# The script text must not contain "<" before a letter or "/", or Streamlit's HTML
# sanitiser drops the whole script, so the icons go in with "<" written as <.
_SUN_JS, _MOON_JS = (icon.replace("<", "\\u003c") for icon in (_SUN, _MOON))

# The button picks Light or Dark in Streamlit's own app menu (top right), so the
# theme changes in place with no reload. A reload would drop the settings Streamlit
# keeps only in memory, such as "Wide mode". The button stays hidden unless it finds
# the menu, and hides itself if a switch fails; the app menu still works either way.
# One choice for the whole app: Streamlit saves the theme under the path of the page
# that was loaded first (stActiveTheme-<path>-v2), so each page could open in another
# mode. The script also keeps its own app-wide key (ui-theme). When a page opens in
# the other mode, it switches that page to the saved mode; a change made in the app
# menu is saved for the whole app too.
# The script uses no "<" at all (see above), so comparisons are written with ">".
_TOGGLE = f"""
<button type="button" class="ui-theme-toggle" id="ui-theme-toggle" hidden></button>
<script>
(() => {{
  const button = document.getElementById("ui-theme-toggle");
  if (!button) return;
  const root = document.documentElement;
  const app = document.querySelector('[data-testid="stApp"]');
  // Streamlit 1.66 names. Re-check these after a Streamlit upgrade.
  const menuButton = () => document.querySelector('[data-testid="stMainMenuButton"]');
  const menuOpen = () => document.querySelector('[data-testid="stMainMenuPopover"]');
  const menuItem = (name) => document.querySelector('[data-testid="stMainMenuItem-theme-' + name + '"]');
  const APP_KEY = "ui-theme";
  const mode = () => (getComputedStyle(app).colorScheme === "dark" ? "Dark" : "Light");
  const waitFor = async (check) => {{
    const end = Date.now() + 2000;
    while (end > Date.now()) {{
      if (check()) return true;
      await new Promise((done) => setTimeout(done, 25));
    }}
    return false;
  }};
  const save = (target) => {{
    try {{
      // The app-wide choice, plus Streamlit's own key for every page path, so a
      // reload anywhere opens in this mode without a switch.
      localStorage.setItem(APP_KEY, target);
      const paths = new Set([window.location.pathname]);
      document.querySelectorAll('[data-testid="stSidebarNavLink"]').forEach((link) => {{
        paths.add(new URL(link.href).pathname);
      }});
      for (let i = localStorage.length - 1; i >= 0; i -= 1) {{
        const name = localStorage.key(i) || "";
        const match = name.match(/^stActiveTheme-(.*)-v2$/);
        if (match) paths.add(match[1]);
      }}
      paths.forEach((path) => localStorage.setItem("stActiveTheme-" + path + "-v2", JSON.stringify(target)));
    }} catch (error) {{}}
  }};
  const saved = () => {{
    try {{ return localStorage.getItem(APP_KEY); }} catch (error) {{ return null; }}
  }};
  const show = () => {{
    const target = mode() === "Dark" ? "Light" : "Dark";
    const icon = target === "Light" ? `{_SUN_JS}` : `{_MOON_JS}`;
    button.innerHTML = icon + "\\u003cspan>" + target + "\\u003c/span>";
    button.setAttribute("aria-label", "Switch to " + target.toLowerCase() + " mode");
    button.title = button.getAttribute("aria-label");
    return target;
  }};
  const state = window.__uiTheme || (window.__uiTheme = {{ busy: false, started: false }});
  const switchTo = async (target) => {{
    // Pick the theme in the app menu, kept out of sight. Returns true on success.
    if (state.busy) return false;
    state.busy = true;
    root.classList.add("ui-theme-switching");
    try {{
      if (!menuItem(target)) menuButton().click();
      if (!(await waitFor(() => menuItem(target)))) throw new Error("theme item not found");
      menuItem(target).click();
      if (!(await waitFor(() => mode() === target))) throw new Error("theme did not change");
      save(target);
      return true;
    }} catch (error) {{
      return false;
    }} finally {{
      if (menuOpen() && menuButton()) menuButton().click();
      await waitFor(() => !menuOpen());  // keep it hidden until it has fully closed
      root.classList.remove("ui-theme-switching");
      state.busy = false;
    }}
  }};
  button.onclick = async () => {{
    const ok = await switchTo(mode() === "Dark" ? "Light" : "Dark");
    if (!ok) {{ button.hidden = true; return; }}
    show();
    button.focus();
  }};
  try {{
    if (!app || !menuButton()) return;
    show();
    button.hidden = false;
  }} catch (error) {{
    button.hidden = true;
    return;
  }}
  if (state.started) return;  // once per browser tab: the script can run again on a rerun
  state.started = true;
  (async () => {{
    const want = saved();
    if ((want === "Light" || want === "Dark") && want !== mode()) await switchTo(want);
    else save(mode());
    if (!button.hidden) show();  // the button offers the other mode after a switch
    // Keep the app-wide choice in step with the app menu (and the toggle on any page).
    let last = mode();
    setInterval(() => {{
      if (state.busy) return;
      const now = mode();
      if (now === last) return;
      last = now;
      save(now);
      const current = document.getElementById("ui-theme-toggle");
      if (current && !current.hidden) {{
        const target = now === "Dark" ? "Light" : "Dark";
        current.innerHTML = (target === "Light" ? `{_SUN_JS}` : `{_MOON_JS}`) + "\\u003cspan>" + target + "\\u003c/span>";
        current.setAttribute("aria-label", "Switch to " + target.toLowerCase() + " mode");
        current.title = current.getAttribute("aria-label");
      }}
    }}, 1000);
  }})();
  show();
}})();
</script>
"""


def apply_theme():
    """Add the CSS that config.toml cannot express and the Light/Dark toggle at
    the top of the sidebar. Call it at the top of a page, after
    st.set_page_config. Both go in once per run, so a second call in the same
    run does nothing."""
    ctx = _run_context()
    run = getattr(ctx, "cursors", None)  # Streamlit makes a new one for every run
    if run is not None and getattr(ctx, "_ui_theme_run", None) is run:
        return
    try:
        ctx._ui_theme_run = run
    except AttributeError:  # no run context: just add the CSS
        pass
    st.html(_CSS)
    try:
        st.sidebar.html(_TOGGLE, unsafe_allow_javascript=True)
    except Exception:  # a Streamlit without this option: no toggle, the app menu still works
        pass
    with st.sidebar:
        _story_switch()
        _database_status()


# --- Are the four databases awake? (sidebar, every page) -------------------------------------
# The checks run in background threads, so a page never waits for them: it shows the last result at
# once and end_page() fills in the new one when the page itself is ready. The result is shared by all
# visitors for STATUS_TTL seconds. Databricks is asked only for the state of its SQL warehouse (a REST
# call), which neither wakes the warehouse nor uses its quota.

STATUS_TTL = 300        # seconds between two checks
STATUS_TTL_ASLEEP = 45  # sooner when something was not awake, because the page may just have woken it
STATUS_LIMIT = 15       # a check that has not answered after this many seconds counts as an error
DATABASES = ("PostgreSQL", "Databricks", "MongoDB", "pgvector")
BAHRAIN = dt.timezone(dt.timedelta(hours=3))  # UTC+3 all year


@st.cache_resource(show_spinner=False)
def _status_store():
    # One dict for the whole app: name -> (state, note), when the checks started and when they ended.
    return {"lock": threading.Lock(), "states": {}, "started": 0.0, "checked": 0.0, "waiting": set()}


def _setting(*path):
    # A secret, or None if it is missing or still a "<placeholder>". Values are never shown.
    try:
        value = st.secrets
        for key in path:
            value = value[key]
    except Exception:
        return None
    return None if not value or str(value).startswith("<") else str(value)


def _check_supabase(url, answer):
    # PostgreSQL and pgvector live in the same Supabase database: one connection, one small read each.
    import psycopg2
    names = {"PostgreSQL": "agency_listings.property", "pgvector": "vector_store.property_embeddings"}
    try:
        conn = psycopg2.connect(url, sslmode="require", connect_timeout=6)
    except Exception as e:
        # The pooler does not know a paused project any more; every other failure is an error.
        paused = "not found" in str(e).lower()
        for name in names:
            answer(name, "Asleep" if paused else "Error", type(e).__name__)
        return
    try:
        conn.set_session(readonly=True, autocommit=True)
        for name, table in names.items():
            try:
                with conn.cursor() as cur:
                    cur.execute("SET statement_timeout = 6000")
                    cur.execute(f"SELECT 1 FROM {table} LIMIT 1")
                    cur.fetchone()
                answer(name, "Awake")
            except Exception as e:
                answer(name, "Error", type(e).__name__)
    finally:
        conn.close()


def _check_databricks(host, warehouse_id, token, answer):
    import requests
    try:
        reply = requests.get(f"https://{host.removeprefix('https://').removeprefix('http://').rstrip('/')}"
                             f"/api/2.0/sql/warehouses/{warehouse_id}",
                             headers={"Authorization": f"Bearer {token}"}, timeout=10)
        reply.raise_for_status()
        state = reply.json().get("state", "")
        if state == "RUNNING":
            answer("Databricks", "Awake")
        elif state in ("STOPPED", "STOPPING", "STARTING"):
            answer("Databricks", "Asleep", "the SQL warehouse starts by itself when a page needs it")
        else:
            answer("Databricks", "Error", "unexpected state")
    except Exception as e:
        answer("Databricks", "Error", type(e).__name__)


def _check_mongodb(uri, answer):
    from pymongo import MongoClient
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=6000, connectTimeoutMS=6000, socketTimeoutMS=6000)
        try:
            client["real_estate"]["property_interest"].find_one({}, {"_id": 1})
            answer("MongoDB", "Awake")
        finally:
            client.close()
    except Exception as e:
        answer("MongoDB", "Error", type(e).__name__)


def _start_checks(force=False):
    """Start the checks in the background if the last result is too old. Returns at once."""
    store, now = _status_store(), time.time()
    with store["lock"]:
        if store["waiting"] and now - store["started"] < STATUS_LIMIT:
            return  # still running
        fine = all(store["states"].get(name, ("",))[0] == "Awake" for name in DATABASES)
        if not force and store["checked"] and now - store["checked"] < (STATUS_TTL if fine else STATUS_TTL_ASLEEP):
            return
        store["started"], store["waiting"] = now, set(DATABASES)
        run = now  # an answer of an older, slower check is ignored

    def answer(name, state, note=""):
        with store["lock"]:
            if store["started"] != run:
                return
            store["states"][name] = (state, note)
            store["waiting"].discard(name)
            if not store["waiting"]:
                store["checked"] = time.time()

    url, uri = _setting("SUPABASE_POOLER_URL"), _setting("MONGODB_URI")
    host, warehouse_id, token = (_setting("databricks", key) for key in ("host", "warehouse_id", "token"))
    jobs = [(_check_supabase, (url,), ("PostgreSQL", "pgvector")), (_check_mongodb, (uri,), ("MongoDB",)),
            (_check_databricks, (host, warehouse_id, token), ("Databricks",))]
    for check, values, names in jobs:
        if all(values):
            threading.Thread(target=check, args=(*values, answer), daemon=True).start()
        else:
            for name in names:
                answer(name, "Error", "not configured")


def _wait_for_checks(seconds):
    # Wait until every database has answered, but no longer than this many seconds.
    store, end = _status_store(), time.time() + seconds
    while store["waiting"] and time.time() < end:
        time.sleep(0.1)
    with store["lock"]:
        if store["waiting"] and time.time() - store["started"] >= STATUS_LIMIT:
            for name in store["waiting"]:
                store["states"][name] = ("Error", "no answer in time")
            store["waiting"], store["checked"] = set(), time.time()


def _status_html():
    store = _status_store()
    with store["lock"]:
        states, checked = dict(store["states"]), store["checked"]
    looks = {"Awake": ("ui-awake", "&#10003;"), "Asleep": ("ui-asleep", "&#9790;"), "Error": ("ui-error", "&#10005;")}
    rows = []
    for name in DATABASES:
        state, note = states.get(name, ("Checking", ""))
        css, icon = looks.get(state, ("ui-wait", "&#8230;"))
        title = f' title="{escape(note)}"' if note else ""
        rows.append(f'<li{title}><span>{name}</span><span class="{css}"><span aria-hidden="true">{icon}</span> {state}</span></li>')
    when = f"Last checked {dt.datetime.fromtimestamp(checked, BAHRAIN):%H:%M}" if checked else "First check is running"
    return (f'<div class="ui-dbs"><p>Are the databases awake?</p><ul>{"".join(rows)}</ul>'
            f'<div class="ui-when">{when}</div></div>')


@st.fragment
def _database_status():
    # A fragment: "Check again" refreshes these lines only and leaves the page as it is.
    with st.container(key="ui-dbs"):
        place = st.empty()
        again = st.button("Check again", icon=":material/refresh:", type="tertiary", key="ui_check_databases",
                          help="Checks the four databases now. Otherwise they are checked every few minutes.")
        _start_checks(force=again)
        place.html(_status_html())
        if again:
            _wait_for_checks(12)
            place.html(_status_html())
    ctx = _run_context()
    if ctx is not None:
        ctx._ui_status = place


def _look_again_at_databricks():
    # The page itself may have woken the warehouse after the check, so ask for its state once more.
    store = _status_store()
    values = [_setting("databricks", key) for key in ("host", "warehouse_id", "token")]
    if store["states"].get("Databricks", ("",))[0] != "Asleep" or not all(values):
        return False

    def answer(name, state, note=""):
        with store["lock"]:
            store["states"][name] = (state, note)

    _check_databricks(*values, answer)
    return True


def end_page():
    """Show the finished database checks in the sidebar. next_page() calls it, so a page needs it only
    before st.stop(). It runs after the content, so the content never waits for a check."""
    place = getattr(_run_context(), "_ui_status", None)
    if place is None:
        return
    waited = bool(_status_store()["waiting"])
    if waited:
        _wait_for_checks(12)
    if _look_again_at_databricks() or waited:
        place.html(_status_html())


def stop_page():
    """st.stop() that still shows the database status, for a page that cannot go on."""
    end_page()
    st.stop()


# --- The story ------------------------------------------------------------------------------

STORY_PAGES = 6


def story_on():
    """Is Story mode on? It is on when the app opens, and one choice counts for all pages of the visit."""
    return st.session_state.get("story_on", True)


def _keep_story_choice():
    st.session_state.story_on = st.session_state.ui_story


def _story_switch():
    # The Story mode switch in the sidebar. Streamlit forgets a widget when the page changes, so the
    # choice is kept in story_on. It is locked while Sync now runs: a click would restart that page.
    st.session_state.ui_story = story_on()
    st.toggle("Story mode", key="ui_story", on_change=_keep_story_choice, disabled=st.session_state.get("running", False),
              help=f"On: the pages follow home {STORY_HOME} from one database to the next, for a presentation. "
                   "Off: the same pages without the story lines and the links between them.")


def story(part, text, place=None):
    """The story line of a page: which part of the story of home 1006 this is, and one short sentence.
    Returns its place, so a page can add a live fact later: story(4, "...", place). Shows nothing when
    Story mode is off."""
    place = place or st.empty()
    if story_on():
        place.html(f'<p class="ui-story"><b>Home {STORY_HOME}, part {part} of {STORY_PAGES}</b>{escape(str(text))}</p>')
    return place


def next_page(path, name, text, lead="Next:"):
    """The link at the bottom of a page that carries the story on (Story mode), then the database status."""
    if story_on():
        with st.container(key="ui-next"):
            st.page_link(path, label=f"{lead} **{name}**. {text}", icon=":material/arrow_forward:")
    end_page()


def _run_context():
    # Streamlit's context for the current run, or None if this Streamlit version
    # keeps it elsewhere (apply_theme then adds the CSS on every call).
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx(suppress_warning=True)
    except Exception:
        return None


def page_header(audience, title, subtitle=""):
    """The page's question in large type, with who it is for above it and one line under it."""
    sub = f'<p class="ui-sub">{escape(str(subtitle))}</p>' if subtitle else ""
    st.html(f'<div class="ui-head"><p class="ui-for">{escape(str(audience))}</p>'
            f"<h1>{escape(str(title))}</h1>{sub}</div>")


def card(question, feature=False, accent=False):
    """A section for one chart, table or panel. Its heading states the question, and the first
    insight() inside it is shown right under the heading, so the answer comes before the chart.
    feature=True fills the panel (one per page); accent=True adds an amber edge. Use it as a with block:

        with card("Which agents convert best?"):
            st.altair_chart(chart_layout(chart))
            insight("**Ahmed Jameel** leads.")

    The question also names the section, so use each question once per page."""
    kind = "feature-" if feature else "accent-" if accent else ""
    key = "ui-card-" + kind + re.sub(r"[^a-z0-9]+", "-", str(question).lower()).strip("-")
    box = st.container(border=True, key=key)
    box.subheader(question, anchor=False)
    ctx = _run_context()
    if ctx is not None:  # the place for the answer, filled by the first insight() in this section
        ctx._ui_answer = box.empty()
    return box


def insight(text):
    """One short line that answers the section's question. **bold** marks the key part."""
    html = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(str(text)))
    ctx = _run_context()
    place = getattr(ctx, "_ui_answer", None) or st
    if ctx is not None:
        ctx._ui_answer = None
    place.html(f'<p class="ui-insight">{html}</p>')


def chip(text):
    """A short muted note beside a button, for example "Last run 30 Nov 22:04 UTC"."""
    st.html(f'<span class="ui-chip">{escape(str(text))}</span>', width="content")


def source(text):
    """The data source of a section in small muted text, for example
    source("gold.fact_viewing and gold.dim_date (Databricks)")."""
    st.html(f'<p class="ui-source">Source: {escape(str(text))}</p>')


def label(text):
    """A small heading above a group of items, for example "System checks"."""
    st.html(f'<p class="ui-label">{escape(str(text))}</p>')


def ranked_list(rows, name):
    """A ranked list with a bar under each row. rows are (title, detail, value) tuples, best first;
    each bar is value ÷ the largest value. The first row is the lit one, the others are grey. name
    labels the list for screen readers. The detail text carries the numbers, so the list reads
    without colour."""
    rows = list(rows)
    top = max([float(value) for _, _, value in rows] + [0]) or 1
    items = "".join(
        f'<li class="{"ui-top" if rank == 1 else ""}"><div class="ui-line">'
        f'<span><span class="ui-rank">{rank}</span>{escape(str(title))}</span>'
        f'<span class="ui-detail">{escape(str(detail))}</span></div>'
        f'<div class="ui-track" aria-hidden="true"><span style="width:{100 * float(value) / top:.1f}%">'
        f"</span></div></li>"
        for rank, (title, detail, value) in enumerate(rows, start=1)
    )
    st.html(f'<ol class="ui-list" aria-label="{escape(str(name))}">{items}</ol>')


def rows_highlighted(rows, name):
    """Rows that need attention, each with an amber edge, for example homes to follow up.
    rows are (title, detail) tuples."""
    items = "".join(
        f'<li class="ui-row-hl"><strong>{escape(str(title))}</strong>'
        f'<span class="ui-detail">{escape(str(detail))}</span></li>'
        for title, detail in rows
    )
    st.html(f'<ul class="ui-list" aria-label="{escape(str(name))}">{items}</ul>')


# One line icon per property type (the search results and the property panel).
TYPE_ICONS = {
    "Apartment": icon_url("<path d='M5 21V4h14v17M2 21h20M9 8h2M13 8h2M9 12h2M13 12h2M10.5 21v-4h3v4'/>"),
    "Villa": icon_url("<path d='M3 21V9h11V5h7v16M2 21h20M7 21v-4a2 2 0 0 1 4 0v4M6 12.5h2M10 12.5h2M16.5 9h2M16.5 13h2'/>"),
    "Townhouse": icon_url("<path d='M4 21V8h8v13M12 21V8h8v13M2 21h20M7 21v-4h2v4M15 21v-4h2v4M7 12h2M15 12h2'/>"),
    "Penthouse": icon_url("<path d='M5 21V10h14v11M2 21h20M8 10V4h8v6M10 7h4M9 14h2M13 14h2M10.5 21v-3h3v3'/>"),
}


def result_cards(rows, name, marked=None):
    """Search results, best first. rows are (title, detail, score, property type) tuples with the
    score from 0 to 1; each row shows it as a bar and as a percentage, so it reads without colour.
    name labels the list for screen readers; marked is the rank of the home of the story, if it is there."""
    tag = "<span class='ui-tag'>the home in our story</span>"
    items = "".join(
        f'<li class="ui-result{" ui-best" if rank == 1 else ""}">'
        f'<span class="ui-type" aria-hidden="true" style="--icon:{escape(TYPE_ICONS.get(kind, TYPE_ICONS["Villa"]))}"></span>'
        f'<div><h4>{escape(str(title))}{" " + tag if rank == marked else ""}</h4><p class="ui-detail">{escape(str(detail))}</p></div>'
        f'<div class="ui-score">Match {float(score):.0%}<div class="ui-track" aria-hidden="true">'
        f'<span style="width:{max(0.0, min(1.0, float(score))) * 100:.1f}%"></span></div></div></li>'
        for rank, (title, detail, score, kind) in enumerate(rows, start=1)
    )
    st.html(f'<ol class="ui-results" aria-label="{escape(str(name))}">{items}</ol>')


def _sparkline(values, description):
    # Small bars from 0 up to the largest value, one per value, with the (first) peak in amber.
    values = [float(v) for v in values]
    top = max(values + [1.0])
    peak = values.index(max(values))
    peak_class = ' class="ui-peak"'
    bars = "".join(f'<span{peak_class if i == peak else ""} style="height:{100 * v / top:.1f}%"></span>'
                   for i, v in enumerate(values))
    return f'<span class="ui-spark" role="img" aria-label="{escape(str(description))}">{bars}</span>'


def stat_strip(items):
    """Key figures in one strip with thin dividers. Each item is a dict with label, value and note;
    hot=True lights the one figure that matters most, and spark (a list of numbers, oldest first)
    with spark_label adds small bars beside the value."""
    cells = "".join(
        f'<div class="{"ui-hot" if i.get("hot") else ""}"><dt>{escape(str(i["label"]))}</dt>'
        f'<dd class="ui-value"><span>{escape(str(i["value"]))}</span>'
        f'{_sparkline(i["spark"], i.get("spark_label", "")) if i.get("spark") else ""}</dd>'
        f'<dd class="ui-note">{escape(str(i.get("note", "")))}</dd></div>'
        for i in items)
    st.html(f'<dl class="ui-stats">{cells}</dl>')


def chart_layout(chart):
    """Return an Altair chart in the app's style: transparent background, Readex Pro, the legend at
    the bottom and no title inside the chart (the section heading asks the question). Axis, grid
    and series colours come from the active theme, so the chart follows light and dark.

    Call it last: st.altair_chart(chart_layout(chart)). Altair cannot layer or
    concatenate a chart after this step."""
    untitled = chart.copy(deep=False)
    untitled.title = _altair().Undefined
    guide = {"labelFont": "Readex Pro", "titleFont": "Readex Pro", "titleFontWeight": 400,
             "labelFontSize": 12, "titleFontSize": 12}
    return (
        untitled.configure(background="transparent", font="Readex Pro")
        .configure_axis(domain=False, ticks=False, labelPadding=6, **guide)
        .configure_legend(orient="bottom", **guide)
        .configure_view(stroke=None)
        .configure_text(fontSize=12)
    )


def _role_colour(role_field):
    alt = _altair()
    return alt.Color(f"{role_field}:N", scale=alt.Scale(domain=list(SERIES_ROLES)), legend=None)


def _js(value):
    # A Python value as a Vega expression literal (numpy numbers included).
    value = value.item() if hasattr(value, "item") else value
    return json.dumps(value)


def highlight(chart, field, value, others="other bars"):
    """Return a bar (or dot) chart with the one mark where field equals value in the
    accent and the others in the theme's grey. Both colours come from the active theme in the browser.
    Use it on the bars before adding a text layer, for example
    st.altair_chart(chart_layout(highlight(bars, "agent", best_agent) + labels))."""
    test = f"datum[{_js(field)}] === {_js(value)}"
    return chart.transform_calculate(
        _bar_role=f"{test} ? 'accent' : {_js(others)}"
    ).encode(color=_role_colour("_bar_role"))


def series(chart, role):
    """Return a chart with every mark in one theme colour, named by its role:
    "main series" (agency), "second series" (franchise), "other bars", "text", "accent", "land",
    "muted" or "on accent" (see SERIES_ROLES).
    Use it for lines, rules and dots that need a fixed role, for example a median line."""
    if role not in SERIES_ROLES:
        raise ValueError(f"role must be one of {SERIES_ROLES}")
    return chart.transform_calculate(_series_role=_js(role)).encode(color=_role_colour("_series_role"))


def value_labels(chart, **mark):
    """Return text labels for a chart in the active theme's body text colour,
    set in the chart itself, so they follow Light and Dark at once with no rerun and no CSS. Pass the mark settings and encode the text, for
    example value_labels(bars, align="left", dx=4).encode(text="label:N").
    If the bars have their own colour scale (agency against franchise), layer with
    .resolve_scale(color="independent")."""
    return chart.mark_text(**mark).transform_calculate(_label_role="'text'").encode(
        color=_role_colour("_label_role"))


def short_home(property_id, address):
    """A short property name for chart axes and lists: the id, the first part of the
    address and the area, for example "1001 · Bldg 12, Seef"."""
    parts = [part.strip() for part in str(address or "").split(",") if part.strip()]
    if len(parts) > 2:
        parts = [parts[0], parts[-1]]
    return f"{property_id} · {', '.join(parts)}" if parts else str(property_id)


def count_label(n, word):
    """"1 comment", "0 comments", "2 ratings": singular only for exactly one."""
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _altair():
    # Altair ships with Streamlit; importing it here keeps this module quick to load.
    import altair as alt
    return alt
