"""Ink and Vermilion design system: shared helpers for the Streamlit pages.

.streamlit/config.toml gives every page the light theme (the default), the
optional dark theme and the two Google fonts (Fraunces for headings, IBM Plex
Sans for body text). This module adds what the config cannot do. Every helper
is optional: a page that does not call them keeps working as before.

Colours that differ between light and dark are written as CSS light-dark(), so
the browser picks the right one for the active theme without a rerun. Chart
colours come from the active theme as well. Palette, contrast checks and chart
plan: docs/design.md.

    from ui import apply_theme, page_header, kpi_card

    apply_theme()
    page_header("Warehouse", "Are viewings growing each month?")
"""

import re
from html import escape

import streamlit as st

# --- Palette (60-30-10: background, structure, accent) ---------------------------
ACCENT = "#DC6045"          # only on the most important element, in both themes
ACCENT_HOVER = "#E3806A"    # lighter on hover: a darker hover would drop below 4.5:1
TEXT_ON_ACCENT = "#131922"
STRUCTURE = "#2B333E"       # sidebar and the dark KPI card, in both themes
TEXT_ON_STRUCTURE = "#FFFFFF"
HIGHLIGHT = ACCENT          # chart: only the top or most important item

LIGHT = {  # the default theme
    "background": "#EFF1F4", "card": "#FFFFFF", "text": "#131922", "muted": "#616770",
    "border": "#D2D4D9", "grid": "#E3E6EA", "main_series": "#2B333E", "second_series": "#B1B5BA",
    "other_bars": "#797E85", "ok": "#18794E", "failed": "#A61B29",
}
DARK = {
    "background": "#171C23", "card": "#2B333E", "text": "#E3E7ED", "muted": "#9DA3AA",
    "border": "#616872", "grid": "#3D4652", "main_series": "#E3E7ED", "second_series": "#AEB6C0",
    "other_bars": "#7C8795", "ok": "#5BC88F", "failed": "#FF9AA2",
}
# Order of chartCategoricalColors in config.toml (the same in both themes).
SERIES_ROLES = ("main series", "second series", "other bars")

HEADING_FONT = "Fraunces, serif"
BODY_FONT = "IBM Plex Sans, sans-serif"


def _both(name):
    # One CSS value for both themes; the browser picks the light or dark colour.
    return f"light-dark({LIGHT[name]}, {DARK[name]})"


_CSS = f"""
<style>
/* Sidebar (the same in both themes): the selected page in the accent with dark
   text. The other pages in full white, because Streamlit dims them to 75%. */
[data-testid="stSidebarNavLink"] * {{ color: {TEXT_ON_STRUCTURE} !important; }}
[data-testid="stSidebarNavLink"][aria-current="page"],
[data-testid="stSidebarNavLink"][aria-current="page"]:hover {{ background: {ACCENT} !important; }}
[data-testid="stSidebarNavLink"][aria-current="page"] * {{ color: {TEXT_ON_ACCENT} !important; }}

/* Main buttons: dark text on the accent, and a lighter accent on hover. */
button[data-testid^="stBaseButton-primary"],
button[data-testid^="stBaseButton-primary"] * {{ color: {TEXT_ON_ACCENT} !important; }}
button[data-testid^="stBaseButton-primary"]:hover,
button[data-testid^="stBaseButton-primary"]:active {{
    background: {ACCENT_HOVER} !important;
    border-color: {ACCENT_HOVER} !important;
}}

/* The accent is never text (only 3.2:1 on the light background): other buttons
   keep their text colour on hover, and the selected tab and slider values use
   the body text colour. The accent line under the selected tab stays. */
button[data-testid^="stBaseButton-secondary"]:hover,
button[data-testid^="stBaseButton-secondary"]:hover *,
[data-testid="stTab"][aria-selected="true"],
[data-testid="stTab"][aria-selected="true"] *,
[data-testid="stSliderThumbValue"] {{ color: {_both("text")} !important; }}

/* Chart text (every Altair and st.bar_chart chart) in the muted grey, because
   Streamlit's axis grey is only 3.7:1 on white; a quiet grid. */
.vega-embed .role-axis-label text, .vega-embed .role-axis-title text,
.vega-embed .role-legend-label text, .vega-embed .role-legend-title text {{
    fill: {_both("muted")} !important;
}}
.vega-embed .role-axis-grid path, .vega-embed .role-axis-grid line {{ stroke: {_both("grid")} !important; }}
/* Value labels on bars (Altair text marks) in the body text colour, so they read in both themes. */
.vega-embed .mark-text.role-mark text {{ fill: {_both("text")} !important; }}

/* Cards: card() containers have the card colour and 12px corners. Forms get the
   same border and corners but keep their background, so inputs stay visible. */
[class*="st-key-ui-card-"] {{ background: {_both("card")}; }}
[class*="st-key-ui-card-"],
[data-testid="stForm"] {{
    border-color: {_both("border")} !important;
    border-radius: 12px !important;
}}

/* Light/Dark toggle in structure colours, at the top left of the sidebar (in the
   header row, beside the collapse arrow). Without :has() it stays under the menu. */
[data-testid="stElementContainer"]:has(#ui-theme-toggle) {{ position: static; }}
.ui-theme-toggle {{
    position: absolute; top: 16px; left: 20px; z-index: 1;
    display: inline-flex; align-items: center; gap: .4rem; padding: .3rem .8rem;
    border: 1px solid {DARK["muted"]}; border-radius: 999px; background: transparent;
    color: {TEXT_ON_STRUCTURE}; font: 500 .85rem/1.2 {BODY_FONT}; cursor: pointer;
}}
.ui-theme-toggle:hover {{ background: rgba(255, 255, 255, .12); }}
.ui-theme-toggle:focus-visible {{ outline: 2px solid {TEXT_ON_STRUCTURE}; outline-offset: 2px; }}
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


def page_header(eyebrow, title):
    """A small muted line above a big Fraunces title that asks a question,
    for example page_header("Warehouse", "Are viewings growing each month?")."""
    st.html(
        f'<p style="margin:0 0 .25rem; color:{_both("muted")}; font-family:{BODY_FONT}; '
        f'font-size:.8rem; font-weight:600; letter-spacing:.06em; text-transform:uppercase;">'
        f"{escape(str(eyebrow))}</p>"
        f'<h1 style="margin:0; padding:0; color:inherit; font-family:{HEADING_FONT}; '
        f'font-size:clamp(1.75rem, 1.2rem + 2vw, 2.5rem); font-weight:600; line-height:1.15;">'
        f"{escape(str(title))}</h1>"
    )


def card(question):
    """A card with 12px corners for one chart or table. Its heading states the
    question the content answers. Use it as a with block:

        with card("Which agents convert best?"):
            st.altair_chart(chart_layout(chart))

    The question also names the card, so use each question once per page."""
    key = "ui-card-" + re.sub(r"[^a-z0-9]+", "-", str(question).lower()).strip("-")
    box = st.container(border=True, key=key)
    box.subheader(question, anchor=False)
    return box


def kpi_card(label, value, note="", dark=False):
    """One KPI as a card. dark=True is the highlighted card: filled #2B333E with
    white text in light mode, and a 2px accent border in dark mode. Put three or
    four in a row with st.columns; both kinds have the same outer size."""
    if dark:
        box = f"background:{STRUCTURE}; border:2px solid light-dark({STRUCTURE}, {ACCENT}); padding:1rem 1.25rem;"
        value_colour = small_colour = TEXT_ON_STRUCTURE
    else:
        box = (f"background:{_both('card')}; border:1px solid {_both('border')}; "
               "padding:calc(1rem + 1px) calc(1.25rem + 1px);")
        value_colour = f"light-dark({LIGHT['text']}, {TEXT_ON_STRUCTURE})"
        small_colour = _both("muted")
    small = f"margin:.25rem 0 0; color:{small_colour}; font-family:{BODY_FONT}; font-size:.85rem;"
    note_html = f'<p style="{small}">{escape(str(note))}</p>' if note else ""
    st.html(
        f'<div style="{box} border-radius:12px;">'
        f'<p style="{small} margin-top:0; font-weight:500;">{escape(str(label))}</p>'
        f'<p style="margin:.25rem 0 0; color:{value_colour}; font-family:{HEADING_FONT}; '
        f'font-size:2rem; font-weight:600; line-height:1.2;">{escape(str(value))}</p>'
        f"{note_html}</div>"
    )


def chart_layout(chart):
    """Return an Altair chart in the Ink and Vermilion style: transparent
    background, IBM Plex Sans, the legend at the bottom and no title inside the
    chart (the card heading asks the question). Axis, grid and series colours
    come from the active theme, so the chart follows light and dark.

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


def highlight(chart, field, value):
    """Return a bar chart with the one bar where field equals value in the
    accent, and the other bars in the active theme's grey (light #797E85,
    dark #7C8795). Use it on the bars before adding a text layer, for example
    st.altair_chart(chart_layout(highlight(bars, "agent", best_agent)))."""
    alt = _altair()
    others = alt.Color("_bar_role:N", scale=alt.Scale(domain=list(SERIES_ROLES)), legend=None)
    return chart.transform_calculate(_bar_role="'other bars'").encode(
        color=alt.when(alt.datum[field] == value).then(alt.value(HIGHLIGHT)).otherwise(others)
    )


def value_labels(chart, **mark):
    """Return text labels for a bar chart, coloured from the active theme like the
    series: light #2B333E (#131922 through the CSS in apply_theme), dark #E3E7ED.
    The colour comes from the theme's series colours in the browser, so it follows
    Light and Dark at once, with no rerun. Pass the mark settings and encode the
    text, for example value_labels(bars, align="left", dx=4).encode(text="label:N").
    If the bars have their own colour scale (agency against franchise), layer with
    .resolve_scale(color="independent")."""
    alt = _altair()
    role = alt.Color("_label_role:N", scale=alt.Scale(domain=list(SERIES_ROLES)), legend=None)
    return chart.mark_text(**mark).transform_calculate(_label_role="'main series'").encode(color=role)


def short_home(property_id, address):
    """A short property name for chart axes: the id, the first part of the address
    and the area, for example "1001 · Bldg 12, Seef"."""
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
