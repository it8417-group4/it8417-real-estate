"""Corona design system: shared helpers for the Streamlit pages.

.streamlit/config.toml gives every page the two themes: dark (the main look, dark
magenta, also used for report screenshots) and light (derived from it), and the two Google
fonts (Fraunces for headings and big numbers, IBM Plex Sans for body text). This
module adds what the config cannot do. Every helper is optional: a page that does
not call them keeps working as before.

Colours that differ between light and dark are written as CSS light-dark(), so
the browser picks the right one for the active theme without a rerun. Chart
colours come from the theme's chartCategoricalColors (see SERIES_ROLES), so charts
follow the active theme as well. Palette, contrast checks and page structure:
docs/design.md.

    from ui import apply_theme, page_header, kpi_card

    apply_theme()
    page_header("For office managers · Warehouse", "How are the offices doing?")
"""

import json
import re
from html import escape

import streamlit as st

# --- Palette "Corona" ------------------------------------------------------------------
# Dark is the main look; light is derived from it. The accent (magenta) goes only on
# the most important element: the main button, the selected page, the one highlighted
# item in a chart. Text on the accent is white. Errors keep their own red, never magenta.
TEXT_ON_ACCENT = "#FFFFFF"
SIDEBAR = "#191C24"          # the sidebar is dark in both themes
SIDEBAR_TEXT = "#E8EAF0"
STATUS_OK = "#198754"        # status only (the tick in status_dot)

DARK = {  # the main look
    "background": "#0F1015", "card": "#191C24", "feature": "#262A3B", "text": "#E8EAF0",
    "muted": "#8F94A3", "border": "#2C2F3E", "track": "#24273A",
    "accent": "#D92674", "accent_hover": "#B51E5F", "accent_text": "#F06AA6", "accent_tint": "#3A1830",
    "grid_line": "#24273A", "other_bars": "#6C7183", "second_series": "#0DCAF0", "main_series": "#B5B9C6",
    "ok": STATUS_OK, "failed": "#FF9AA2",
}
LIGHT = {  # derived from dark
    "background": "#F4F5F8", "card": "#FFFFFF", "feature": "#ECEEF4", "text": "#191C24",
    "muted": "#5C6070", "border": "#E1E3EA", "track": "#EEF0F4",
    "accent": "#AF1763", "accent_hover": "#8F1252", "accent_text": "#AF1763", "accent_tint": "#FBE3EE",
    "grid_line": "#EEF0F4", "other_bars": "#84899A", "second_series": "#0A8FB0", "main_series": "#191C24",
    "ok": STATUS_OK, "failed": "#A61B29",
}
# Order of chartCategoricalColors in config.toml. A chart that colours a field with
# alt.Scale(domain=list(SERIES_ROLES)) gets the active theme's colour for each role,
# so it follows Light and Dark in the browser without a rerun.
SERIES_ROLES = ("main series", "second series", "other bars", "text", "accent")

HEADING_FONT = "Fraunces, serif"
BODY_FONT = "IBM Plex Sans, sans-serif"

_HOUSE = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' "
          "fill='none' stroke='%23E8EAF0' stroke-width='2' stroke-linejoin='round'%3E%3Cpath "
          "d='M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z'/%3E%3C/svg%3E\")")


def _both(name):
    # One CSS value for both themes; the browser picks the light or dark colour.
    return f"light-dark({LIGHT[name]}, {DARK[name]})"


SIDEBAR_MUTED = DARK["muted"]  # the sidebar is dark in both themes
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
/* Sidebar (dark in both themes): a small house icon and the app name above the page
   links; the selected page is a magenta pill with white text. */
[data-testid="stSidebarNav"]::before {{
    content: "Real Estate Dashboard"; display: block; margin: .25rem 1rem .75rem;
    padding-left: 1.6rem; background: {_HOUSE} no-repeat left center / 1.1rem;
    color: {SIDEBAR_TEXT}; font: 600 1rem/1.6 {HEADING_FONT};
}}
[data-testid="stSidebarNavLink"] * {{ color: {SIDEBAR_TEXT} !important; }}
[data-testid="stSidebarNavLink"] {{ border-radius: 999px !important; }}
[data-testid="stSidebarNavLink"][aria-current="page"],
[data-testid="stSidebarNavLink"][aria-current="page"]:hover {{ background: {_both("accent")} !important; }}
[data-testid="stSidebarNavLink"][aria-current="page"] * {{ color: {TEXT_ON_ACCENT} !important; }}
/* Each page's database after its name, smaller and muted (a label only: file names and
   URLs stay the same). Streamlit puts the page name in the span's label attribute. A long
   name wraps to a second line instead of being cut off. */
[data-testid="stSidebarNavLink"] {{ height: auto !important; min-height: 2rem; padding-top: .3rem; padding-bottom: .3rem; }}
[data-testid="stSidebarNavLink"] .stMarkdownEllipsis,
[data-testid="stSidebarNavLink"] .stMarkdownEllipsis p {{ white-space: normal !important; overflow: visible !important;
    text-overflow: clip !important; line-height: 1.3; }}
{_NAV_DATABASES}
[data-testid="stSidebarNavLink"] p::after {{ font-size: .85em; color: {SIDEBAR_MUTED} !important; }}
[data-testid="stSidebarNavLink"][aria-current="page"] p::after {{ color: {TEXT_ON_ACCENT} !important; }}

/* Main buttons: white text on the accent, a darker accent on hover (more contrast). */
button[data-testid^="stBaseButton-primary"],
button[data-testid^="stBaseButton-primary"] * {{ color: {TEXT_ON_ACCENT} !important; }}
button[data-testid^="stBaseButton-primary"]:hover,
button[data-testid^="stBaseButton-primary"]:active {{
    background: {_both("accent_hover")} !important;
    border-color: {_both("accent_hover")} !important;
}}
/* The selected option of a segmented control: a magenta pill with white text. */
button[data-variant="segmented_control"][aria-checked="true"],
button[data-variant="segmented_control"][aria-checked="true"]:hover {{
    background: {_both("accent")} !important; border-color: {_both("accent")} !important;
}}
button[data-variant="segmented_control"][aria-checked="true"],
button[data-variant="segmented_control"][aria-checked="true"] * {{ color: {TEXT_ON_ACCENT} !important; }}

/* The accent as text needs its own tone (dark #F06AA6): other buttons keep their text
   colour on hover, and the selected tab and slider values use the body text colour.
   The accent line under the selected tab stays. */
button[data-testid^="stBaseButton-secondary"]:hover,
button[data-testid^="stBaseButton-secondary"]:hover *,
[data-testid="stTab"][aria-selected="true"],
[data-testid="stTab"][aria-selected="true"] *,
[data-testid="stSliderThumbValue"] {{ color: {_both("text")} !important; }}
[data-testid="stPageLink-NavLink"] {{ border: 1px solid {_both("border")}; border-radius: 10px; }}

/* Chart text (Altair and st.bar_chart) in the muted grey, and a quiet grid. Value labels
   take their colour in the chart itself (value_labels), so they need no CSS. */
.vega-embed .role-axis-label text, .vega-embed .role-axis-title text,
.vega-embed .role-legend-label text, .vega-embed .role-legend-title text {{
    fill: {_both("muted")} !important;
}}
.vega-embed .role-axis-grid path, .vega-embed .role-axis-grid line {{ stroke: {_both("grid_line")} !important; }}
/* Legend symbols with no colour of their own (a shape legend; Vega draws them black) take the
   grey of the other marks, so they show in both themes. */
.vega-embed .role-legend-symbol path[fill="black"] {{ fill: {_both("other_bars")} !important; }}

/* Cards: card() containers, 14px corners. Feature cards are a step lighter (dark) or
   darker (light); accent cards have a 2px magenta border. Forms get the same corners. */
[class*="st-key-ui-card-"] {{ background: {_both("card")}; }}
[class*="st-key-ui-card-feature-"] {{ background: {_both("feature")}; }}
[class*="st-key-ui-card-"],
[data-testid="stForm"] {{
    border-color: {_both("border")} !important;
    border-radius: 14px !important;
}}
[class*="st-key-ui-card-accent-"] {{ border: 2px solid {_both("accent")} !important; }}

/* Small HTML pieces used by the pages. */
.ui-muted {{ color: {_both("muted")}; }}
.ui-insight {{ margin: .25rem 0 0; color: {_both("muted")}; font: 400 .9rem/1.45 {BODY_FONT}; }}
.ui-insight strong {{ color: {_both("text")}; font-weight: 600; }}
.ui-source {{ margin: .35rem 0 0; color: {_both("muted")}; font: 400 .78rem/1.4 {BODY_FONT}; }}
.ui-label {{ margin: 0 0 .5rem; color: {_both("muted")}; font: 600 .78rem/1.4 {BODY_FONT};
    letter-spacing: .08em; text-transform: uppercase; }}
.ui-chip {{ display: inline-block; padding: .3rem .75rem; border: 1px solid {_both("border")};
    border-radius: 999px; background: {_both("card")}; color: {_both("muted")};
    font: 500 .85rem/1.3 {BODY_FONT}; }}
/* Ranked lists (ranked_list): rank, name and detail on one line, an inline bar under it.
   The first row is the one highlighted item: magenta rank and bar. */
.ui-list {{ list-style: none; margin: 0 !important; padding: 0 !important; font-family: {BODY_FONT}; }}
.ui-list li {{ padding: .5rem .25rem; border-bottom: 1px solid {_both("border")}; }}
.ui-list li:last-child {{ border-bottom: none; }}
.ui-list .ui-line {{ display: flex; flex-wrap: wrap; justify-content: space-between; column-gap: .75rem;
    row-gap: .1rem; align-items: baseline; }}
.ui-list .ui-rank {{ color: {_both("muted")}; font-weight: 600; margin-right: .5rem; }}
.ui-list .ui-detail {{ margin-left: auto; color: {_both("muted")}; font-size: .88rem; text-align: right;
    white-space: nowrap; }}
.ui-list .ui-top .ui-rank, .ui-accent-text {{ color: {_both("accent_text")}; }}
.ui-list .ui-top .ui-track > span {{ background: {_both("accent")}; }}
/* Highlighted rows (rows_highlighted): accent tint with a magenta edge, the detail under
   the title. */
.ui-list li.ui-row-hl {{ background: {_both("accent_tint")}; border-left: 3px solid {_both("accent")};
    border-bottom: none; border-radius: 8px; margin-bottom: .4rem; padding: .6rem .75rem; }}
.ui-list li.ui-row-hl .ui-detail {{ display: block; margin-top: .15rem; color: {_both("text")}; text-align: left; }}
/* Search results (result_cards): one card per match with a score bar; the best match has a
   2px magenta border and a magenta bar. */
.ui-results {{ list-style: none; margin: 0 !important; padding: 0 !important; font-family: {BODY_FONT}; }}
.ui-result {{ padding: .9rem 1rem; margin-bottom: .75rem; border: 1px solid {_both("border")};
    border-radius: 14px; background: {_both("card")}; font-family: {BODY_FONT}; }}
.ui-result.ui-best {{ border: 2px solid {_both("accent")}; padding: calc(.9rem - 1px) calc(1rem - 1px); }}
.ui-result h4 {{ margin: 0 0 .25rem; padding: 0; font: 600 1.05rem/1.3 {HEADING_FONT}; }}
.ui-result .ui-rank {{ color: {_both("muted")}; margin-right: .5rem; }}
.ui-result.ui-best .ui-rank {{ color: {_both("accent_text")}; }}
.ui-result .ui-detail {{ margin: 0; color: {_both("muted")}; font-size: .9rem; }}
.ui-score {{ display: flex; align-items: center; gap: .75rem; margin-top: .5rem;
    color: {_both("text")}; font-size: .85rem; font-weight: 500; white-space: nowrap; }}
.ui-score .ui-track {{ flex: 1; margin: 0; }}
/* The big search box in a feature panel (Semantic Search). */
[class*="st-key-ui-card-feature-"] [data-testid="stTextInput"] input {{ font-size: 1.1rem; padding: .7rem .9rem; }}
.ui-track {{ height: 6px; border-radius: 999px; background: {_both("track")}; overflow: hidden; margin: .35rem 0 0; }}
.ui-track > span {{ display: block; height: 100%; border-radius: 999px; background: {_both("other_bars")}; }}
.ui-best .ui-track > span {{ background: {_both("accent")}; }}
/* KPI sparkline (kpi_card spark=...): one small bar per value in grey, the peak in the accent.
   Plain HTML, because st.html removes inline SVG. */
.ui-spark {{ display: flex; align-items: flex-end; gap: 2px; width: 46%; height: 2.4rem; }}
.ui-spark span {{ flex: 1; min-height: 1px; border-radius: 2px 2px 0 0; background: {_both("other_bars")}; }}
.ui-spark span.ui-peak {{ background: {_both("accent")}; }}

/* Light/Dark toggle at the top left of the sidebar (in the header row, beside the
   collapse arrow). Without :has() it stays under the menu. */
[data-testid="stElementContainer"]:has(#ui-theme-toggle) {{ position: static; }}
.ui-theme-toggle {{
    position: absolute; top: 16px; left: 20px; z-index: 1;
    display: inline-flex; align-items: center; gap: .4rem; padding: .3rem .8rem;
    border: 1px solid {DARK["muted"]}; border-radius: 999px; background: transparent;
    color: {SIDEBAR_TEXT}; font: 500 .85rem/1.2 {BODY_FONT}; cursor: pointer;
}}
.ui-theme-toggle:hover {{ background: rgba(255, 255, 255, .12); }}
.ui-theme-toggle:focus-visible {{ outline: 2px solid {SIDEBAR_TEXT}; outline-offset: 2px; }}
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


def _run_context():
    # Streamlit's context for the current run, or None if this Streamlit version
    # keeps it elsewhere (apply_theme then adds the CSS on every call).
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx(suppress_warning=True)
    except Exception:
        return None


def page_header(eyebrow, title, subtitle=""):
    """A small uppercase eyebrow ("For buyers · Buyer interest") above a big Fraunces
    title that asks a question, with an optional one-line subtitle."""
    sub = (f'<p style="margin:.4rem 0 0; color:{_both("muted")}; font:400 1rem/1.5 {BODY_FONT};">'
           f"{escape(str(subtitle))}</p>") if subtitle else ""
    st.html(
        f'<p style="margin:0 0 .3rem; color:{_both("accent_text")}; font-family:{BODY_FONT}; '
        f'font-size:.78rem; font-weight:600; letter-spacing:.08em; text-transform:uppercase;">'
        f"{escape(str(eyebrow))}</p>"
        f'<h1 style="margin:0; padding:0; color:inherit; font-family:{HEADING_FONT}; '
        f'font-size:clamp(1.75rem, 1.2rem + 2vw, 2.5rem); font-weight:600; line-height:1.15;">'
        f"{escape(str(title))}</h1>{sub}"
    )


def card(question, feature=False, accent=False):
    """A card with 14px corners for one chart, table or panel. Its heading states the
    question the content answers. feature=True gives the feature card colour (dark
    #262A3B); accent=True a 2px magenta border. Use it as a with block:

        with card("Which agents convert best?"):
            st.altair_chart(chart_layout(chart))

    The question also names the card, so use each question once per page."""
    kind = "feature-" if feature else "accent-" if accent else ""
    key = "ui-card-" + kind + re.sub(r"[^a-z0-9]+", "-", str(question).lower()).strip("-")
    box = st.container(border=True, key=key)
    box.subheader(question, anchor=False)
    return box


def insight(text):
    """One short line under a chart that says what it shows. **bold** marks the key part."""
    html = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(str(text)))
    st.html(f'<p class="ui-insight">{html}</p>')


def chip(text):
    """A small rounded label, for example "Last run 30 Nov 22:04 UTC"."""
    st.html(f'<span class="ui-chip">{escape(str(text))}</span>', width="content")


def source(text):
    """The data source of a card in small muted text, under the insight, for example
    source("gold.fact_viewing and gold.dim_date (Databricks)")."""
    st.html(f'<p class="ui-source">Source: {escape(str(text))}</p>')


def label(text):
    """A small uppercase label above a group of items, for example "System checks"."""
    st.html(f'<p class="ui-label">{escape(str(text))}</p>')


def big_number(value, note=""):
    """One big Fraunces number inside a card, with a short muted note under it: for a
    card whose answer is a single number rather than a chart."""
    note_html = f'<p class="ui-insight">{escape(str(note))}</p>' if note else ""
    st.html(f'<p style="margin:.25rem 0 0; color:{_both("text")}; font-family:{HEADING_FONT}; '
            f'font-size:2.6rem; font-weight:600; line-height:1.1;">{escape(str(value))}</p>{note_html}')


def ranked_list(rows, name):
    """A ranked list with an inline bar under each row. rows are (title, detail, value)
    tuples, best first; each bar is value ÷ the largest value. The first row is the one
    highlighted item (magenta rank and bar), the others are grey. name labels the list
    for screen readers. The detail text carries the numbers, so the list reads without
    colour."""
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
    """Rows that need attention, each on an accent tint with a magenta edge, for example
    homes to follow up. rows are (title, detail) tuples."""
    items = "".join(
        f'<li class="ui-row-hl"><strong>{escape(str(title))}</strong>'
        f'<span class="ui-detail">{escape(str(detail))}</span></li>'
        for title, detail in rows
    )
    st.html(f'<ul class="ui-list" aria-label="{escape(str(name))}">{items}</ul>')


def result_cards(rows, name):
    """Search results as cards, best first. rows are (title, detail, score) tuples with the
    score from 0 to 1; each card shows it as a bar and as a percentage, so it reads
    without colour. The best match has a magenta border and bar. name labels the list
    for screen readers."""
    items = "".join(
        f'<li class="ui-result{" ui-best" if rank == 1 else ""}">'
        f'<h4><span class="ui-rank">{rank}</span>{escape(str(title))}</h4>'
        f'<p class="ui-detail">{escape(str(detail))}</p>'
        f'<div class="ui-score"><div class="ui-track" aria-hidden="true">'
        f'<span style="width:{max(0.0, min(1.0, float(score))) * 100:.1f}%"></span></div>'
        f"<span>Match {float(score):.0%}</span></div></li>"
        for rank, (title, detail, score) in enumerate(rows, start=1)
    )
    st.html(f'<ol class="ui-results" aria-label="{escape(str(name))}">{items}</ol>')


def _sparkline(values, description):
    # Small bars from 0 up to the largest value, one per value, with the (first) peak in the accent.
    values = [float(v) for v in values]
    top = max(values + [1.0])
    peak = values.index(max(values))
    peak_class = ' class="ui-peak"'
    bars = "".join(f'<span{peak_class if i == peak else ""} style="height:{100 * v / top:.1f}%"></span>'
                   for i, v in enumerate(values))
    return f'<div class="ui-spark" role="img" aria-label="{escape(str(description))}">{bars}</div>'


def kpi_card(label, value, note="", feature=False, accent=False, dark=False, spark=None, spark_label=""):
    """One KPI as a card. feature=True (or the older dark=True) is the feature card
    (dark #262A3B, light #ECEEF4); accent=True gives a 2px magenta border, for the one
    KPI that matters most. spark (a list of numbers, oldest first) adds small bars
    beside the value, the peak in the accent; spark_label describes them for screen
    readers. Put three or four in a row with st.columns; every kind has the same outer
    size."""
    feature = feature or dark
    background = _both("feature") if feature else _both("card")
    if accent:
        box = f"background:{background}; border:2px solid {_both('accent')}; padding:1rem 1.25rem;"
    else:
        box = (f"background:{background}; border:1px solid {_both('border')}; "
               "padding:calc(1rem + 1px) calc(1.25rem + 1px);")
    small = f"margin:.25rem 0 0; color:{_both('muted')}; font-family:{BODY_FONT}; font-size:.85rem;"
    note_html = f'<p style="{small}">{escape(str(note))}</p>' if note else ""
    spark_html = _sparkline(spark, spark_label) if spark else ""
    st.html(
        f'<div style="{box} border-radius:14px;">'
        f'<p style="{small} margin-top:0; font-weight:500;">{escape(str(label))}</p>'
        f'<div style="display:flex; align-items:flex-end; justify-content:space-between; gap:.75rem;">'
        f'<p style="margin:.25rem 0 0; color:{_both("text")}; font-family:{HEADING_FONT}; '
        f'font-size:2rem; font-weight:600; line-height:1.2;">{escape(str(value))}</p>{spark_html}</div>'
        f"{note_html}</div>"
    )


def chart_layout(chart):
    """Return an Altair chart in the Corona style: transparent background, IBM Plex
    Sans, the legend at the bottom and no title inside the chart (the card heading
    asks the question). Axis, grid and series colours come from the active theme, so
    the chart follows light and dark.

    Call it last: st.altair_chart(chart_layout(chart)). Altair cannot layer or
    concatenate a chart after this step."""
    untitled = chart.copy(deep=False)
    untitled.title = _altair().Undefined
    guide = {"labelFont": BODY_FONT, "titleFont": BODY_FONT, "titleFontWeight": 500}
    return (
        untitled.configure(background="transparent", font=BODY_FONT)
        .configure_axis(**guide)
        .configure_legend(orient="bottom", **guide)
        .configure_view(stroke=None)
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
    accent (light #AF1763, dark #D92674) and the others in the theme's grey (light
    #84899A, dark #6C7183). Both colours come from the active theme in the browser.
    Use it on the bars before adding a text layer, for example
    st.altair_chart(chart_layout(highlight(bars, "agent", best_agent) + labels))."""
    test = f"datum[{_js(field)}] === {_js(value)}"
    return chart.transform_calculate(
        _bar_role=f"{test} ? 'accent' : {_js(others)}"
    ).encode(color=_role_colour("_bar_role"))


def series(chart, role):
    """Return a chart with every mark in one theme colour, named by its role:
    "main series", "second series", "other bars", "text" or "accent" (see SERIES_ROLES).
    Use it for lines, rules and dots that need a fixed role, for example a median line."""
    if role not in SERIES_ROLES:
        raise ValueError(f"role must be one of {SERIES_ROLES}")
    return chart.transform_calculate(_series_role=_js(role)).encode(color=_role_colour("_series_role"))


def value_labels(chart, **mark):
    """Return text labels for a chart in the active theme's body text colour (light
    #191C24, dark #E8EAF0), set in the chart itself, so they follow Light and Dark at
    once with no rerun and no CSS. Pass the mark settings and encode the text, for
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


def status_dot(ok):
    """HTML for a health check's status: a green tick when ok and a red cross
    when not, so the state never depends on colour alone. Use it inside st.html
    or st.markdown(..., unsafe_allow_html=True)."""
    colour, symbol, state = (_both("ok"), "&#10003;", "OK") if ok else (_both("failed"), "&#10005;", "Failed")
    return (
        f'<span role="img" aria-label="{state}" title="{state}" style="display:inline-block; '
        f"min-width:1em; margin-right:.375rem; color:{colour}; font-weight:700; "
        f'text-align:center;">{symbol}</span>'
    )


def _altair():
    # Altair ships with Streamlit; importing it here keeps this module quick to load.
    import altair as alt
    return alt
