"""Fresh Palm design system: shared helpers for the Streamlit pages.

.streamlit/config.toml already gives every page the colours, the green sidebar
and the two Google fonts (Fraunces for headings, IBM Plex Sans for body text).
This module adds what the config cannot do. Every helper is optional: a page
that does not call them keeps working as before. Palette, rules and chart plan:
docs/design.md.

    from ui import apply_theme, page_header, kpi_card

    apply_theme()
    page_header("Warehouse", "Are viewings growing each month?")
"""

import re
from html import escape

import streamlit as st

# --- Palette (60-30-10) --------------------------------------------------------
BACKGROUND = "#FFF8EF"     # 60%: page background
GREEN = "#1E6B5C"          # 30%: sidebar, body text, dark KPI card
PEACH = "#FF9B71"          # 10%: accent, only on the most important element
CARD = "#FFFFFF"           # cards
TEXT_ON_PEACH = "#13302A"
TEXT_ON_GREEN = "#FFF8EF"
MUTED = "#3F6B61"          # eyebrow lines, notes, axis labels
BORDER = "#EFE3D3"
GRID = "#F7EEE2"
STATUS_OK = "#1E8A4C"
STATUS_FAILED = "#BD4043"  # Streamlit's own red (as in st.error): never peach for errors

# --- Chart colours -------------------------------------------------------------
HIGHLIGHT = PEACH          # only the top or most important item
MAIN_SERIES = GREEN
OTHER_BARS = "#A8CBC2"
SECOND_SERIES = "#6FA89A"  # franchise office

HEADING_FONT = "Fraunces, serif"
BODY_FONT = "IBM Plex Sans, sans-serif"

_CSS = f"""
<style>
/* Sidebar: the selected page in peach with dark text. The other pages in full
   cream, because Streamlit dims them to 75% (only 4.2:1 on the green). */
[data-testid="stSidebarNavLink"] * {{ color: {TEXT_ON_GREEN} !important; }}
[data-testid="stSidebarNavLink"][aria-current="page"],
[data-testid="stSidebarNavLink"][aria-current="page"]:hover {{ background: {PEACH} !important; }}
[data-testid="stSidebarNavLink"][aria-current="page"] * {{ color: {TEXT_ON_PEACH} !important; }}

/* Main buttons: dark text on peach (white on peach is only 2.1:1). */
button[data-testid^="stBaseButton-primary"],
button[data-testid^="stBaseButton-primary"] * {{ color: {TEXT_ON_PEACH} !important; }}

/* Selected tab: green label (peach text on the background is only 2.0:1). */
[data-testid="stTab"][aria-selected="true"],
[data-testid="stTab"][aria-selected="true"] * {{ color: {GREEN} !important; }}

/* Cards: card() containers and forms are white with 12px corners. */
[class*="st-key-fp-card-"],
[data-testid="stForm"] {{
    background: {CARD};
    border-color: {BORDER} !important;
    border-radius: 12px !important;
}}
</style>
"""


def apply_theme():
    """Add the Fresh Palm CSS that config.toml cannot express. Call it at the
    top of a page, after st.set_page_config. The CSS goes in once per run, so a
    second call in the same run does nothing. The fonts and the sidebar colour
    come from config.toml, which this Streamlit version supports."""
    ctx = _run_context()
    run = getattr(ctx, "cursors", None)  # Streamlit makes a new one for every run
    if run is not None and getattr(ctx, "_fresh_palm_run", None) is run:
        return
    try:
        ctx._fresh_palm_run = run
    except AttributeError:  # no run context: just add the CSS
        pass
    st.html(_CSS)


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
        f'<p style="margin:0 0 .25rem; color:{MUTED}; font-family:{BODY_FONT}; '
        f'font-size:.8rem; font-weight:600; letter-spacing:.06em; text-transform:uppercase;">'
        f"{escape(str(eyebrow))}</p>"
        f'<h1 style="margin:0; padding:0; color:{GREEN}; font-family:{HEADING_FONT}; '
        f'font-size:clamp(1.75rem, 1.2rem + 2vw, 2.5rem); font-weight:600; line-height:1.15;">'
        f"{escape(str(title))}</h1>"
    )


def card(question):
    """A white card with 12px corners for one chart or table. Its heading states
    the question the content answers. Use it as a with block:

        with card("Which agents convert best?"):
            st.altair_chart(chart_layout(chart))

    The question also names the card, so use each question once per page."""
    key = "fp-card-" + re.sub(r"[^a-z0-9]+", "-", str(question).lower()).strip("-")
    box = st.container(border=True, key=key)
    box.subheader(question, anchor=False)
    return box


def kpi_card(label, value, note="", dark=False):
    """One KPI as a card: white, or dark green with light text when dark=True.
    Put three or four in a row with st.columns."""
    if dark:
        background, border, value_colour, small_colour = GREEN, GREEN, TEXT_ON_GREEN, TEXT_ON_GREEN
    else:
        background, border, value_colour, small_colour = CARD, BORDER, GREEN, MUTED
    small = f"margin:.25rem 0 0; color:{small_colour}; font-family:{BODY_FONT}; font-size:.85rem;"
    note_html = f'<p style="{small}">{escape(str(note))}</p>' if note else ""
    st.html(
        f'<div style="background:{background}; border:1px solid {border}; border-radius:12px; '
        f'padding:1rem 1.25rem;">'
        f'<p style="{small} margin-top:0; font-weight:500;">{escape(str(label))}</p>'
        f'<p style="margin:.25rem 0 0; color:{value_colour}; font-family:{HEADING_FONT}; '
        f'font-size:2rem; font-weight:600; line-height:1.2;">{escape(str(value))}</p>'
        f"{note_html}</div>"
    )


def chart_layout(chart):
    """Return an Altair chart in the Fresh Palm style: transparent background,
    IBM Plex Sans, axes in #3F6B61, a light grid, the legend at the bottom and
    no title inside the chart (the card heading asks the question).

    Call it last: st.altair_chart(chart_layout(chart)). Altair cannot layer or
    concatenate a chart after this step."""
    untitled = chart.copy(deep=False)
    untitled.title = _altair().Undefined
    guide = {"labelColor": MUTED, "titleColor": MUTED, "labelFont": BODY_FONT,
             "titleFont": BODY_FONT, "titleFontWeight": 500}
    return (
        untitled.configure(background="transparent", font=BODY_FONT)
        .configure_axis(domainColor=MUTED, tickColor=MUTED, gridColor=GRID, **guide)
        .configure_legend(orient="bottom", **guide)
        .configure_view(stroke=None)
    )


def highlight(field, value):
    """Altair colour for a bar chart: peach for the one item where field equals
    value, pale green for the rest. Example:
    alt.Chart(df).mark_bar().encode(x="agent:N", y="offer_rate:Q", color=highlight("agent", best))"""
    alt = _altair()
    return alt.when(alt.datum[field] == value).then(alt.value(HIGHLIGHT)).otherwise(alt.value(OTHER_BARS))


def status_dot(ok):
    """HTML for a small round dot in front of a health check: green when ok,
    red when not. Use it inside st.html or st.markdown(..., unsafe_allow_html=True)."""
    colour, state = (STATUS_OK, "OK") if ok else (STATUS_FAILED, "Failed")
    return (
        f'<span role="img" aria-label="{state}" title="{state}" style="display:inline-block; '
        f"width:.625rem; height:.625rem; border-radius:50%; background:{colour}; "
        f'vertical-align:middle; margin-right:.375rem;"></span>'
    )


def _altair():
    # Altair ships with Streamlit; importing it here keeps this module quick to load.
    import altair as alt
    return alt
