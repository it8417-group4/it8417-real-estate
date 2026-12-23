"""Drawings of the "Lights on" design that belong to one page (docs/design.md): the street and the area
map (Home), the same home in two schemas (Operational), one home through the three layers and the pipeline
channel (Data Quality), the counts before and after a sync and the office funnel (Warehouse), and the
buyers' quotes (Buyer Interest). Every number comes from the caller's query."""

import math
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

from ui import count_label, highlight, series, value_labels

# --- The street of homes (Home) -----------------------------------------------------------

STREET_TYPES = ("Apartment", "Townhouse", "Villa", "Penthouse")  # left to right along the street
STREET_HEIGHT = 260     # px for the top of the price scale

_STREET_CSS = """
<style>
.st-wrap { container-type: inline-size; position: relative; margin: .5rem 0 0; padding-left: 3.1rem; font-family: var(--body); }
.st-sky { position: absolute; left: 3.1rem; right: 0; top: 1.5rem; pointer-events: none; }
.st-sky span { position: absolute; left: 0; right: 0; border-top: 1px dashed var(--line); }
.st-sky i { position: absolute; left: -3.1rem; width: 2.7rem; transform: translateY(-50%); font-style: normal;
    font-size: .78rem; color: var(--muted); text-align: right; }
.st-row { position: relative; display: flex; align-items: flex-end; gap: 2.2%; padding-top: 1.5rem; border-bottom: 3px solid var(--other); }
.st-block { display: flex; align-items: flex-end; gap: 5px; min-width: 0; }
.st-home { position: relative; flex: 1 1 0; min-width: 12px; height: var(--h); outline: none; }
/* The house: a wall with a flat roof and parapet, and a grid of windows in one colour. */
.st-home b { position: absolute; inset: 0; background: #2E525E; border-top: 4px solid #41707F; transform-origin: bottom; transition: background .15s; }
.st-home b::after { content: ""; position: absolute; inset: 7px 5px 4px; background: #54808D;
    -webkit-mask: repeating-linear-gradient(90deg, #000 0 6px, transparent 6px 12px), repeating-linear-gradient(180deg, #000 0 8px, transparent 8px 17px);
    -webkit-mask-composite: source-in;
    mask: repeating-linear-gradient(90deg, #000 0 6px, transparent 6px 12px), repeating-linear-gradient(180deg, #000 0 8px, transparent 8px 17px);
    mask-composite: intersect; }
.st-home.lit b::after { background: #F2B33D; }
.st-home.lit b { background: #24434D; }
/* Lights off (no offer yet): an outlined house with dark windows and a small ring over the roof, so it
   is easy to find in Light and Dark and does not depend on the colour of the windows. */
.st-home.off b { background: var(--raised); border: 2px solid var(--text); }
.st-home.off b::after { background: light-dark(#4C6167, #050F13); inset: 6px 3px 2px; }
.st-home.off::before { content: ""; position: absolute; left: 50%; bottom: calc(100% + 5px); width: 9px; height: 9px; box-sizing: border-box;
    transform: translateX(-50%); border: 2px solid var(--text); border-radius: 50%; }
.st-mark { position: absolute; left: 50%; bottom: calc(100% + 4px); transform: translateX(-50%); white-space: nowrap;
    color: var(--text); font: 600 .84rem/1.2 var(--head); word-spacing: .08em; }
.st-mark::after { content: ""; display: block; width: 2px; height: 7px; margin: 2px auto 0; background: var(--text); }
/* Villas and townhouses have larger windows; a penthouse steps back at the top. */
.st-Villa b::after, .st-Townhouse b::after { inset: 9px 6px 5px;
    -webkit-mask: repeating-linear-gradient(90deg, #000 0 9px, transparent 9px 16px), repeating-linear-gradient(180deg, #000 0 13px, transparent 13px 24px);
    -webkit-mask-composite: source-in;
    mask: repeating-linear-gradient(90deg, #000 0 9px, transparent 9px 16px), repeating-linear-gradient(180deg, #000 0 13px, transparent 13px 24px);
    mask-composite: intersect; }
.st-Penthouse b { clip-path: polygon(22% 0, 78% 0, 78% 14%, 100% 14%, 100% 100%, 0 100%, 0 14%, 22% 14%); }
.st-home.noprice b { background: transparent; border: 1px dashed var(--other); }
.st-home.noprice.off b { border: 2px dashed var(--text); }
.st-home.noprice b::after { inset: 6px 3px 3px; }
.st-home:hover b, .st-home:focus-visible b { background: #41707F; }
.st-home:hover .st-mark { visibility: hidden; }
.st-home:focus-visible { box-shadow: 0 0 0 2px var(--accent); }
.st-tip { position: absolute; bottom: calc(100% + 8px); left: 50%; z-index: 5; width: max-content; max-width: 15rem; transform: translateX(-50%);
    padding: .55rem .75rem; border-radius: 4px; background: var(--text); color: var(--bg); font-size: .82rem; line-height: 1.45;
    opacity: 0; visibility: hidden; transition: opacity .15s; pointer-events: none; }
.st-block:last-child .st-tip { left: auto; right: 0; transform: none; }
.st-home:hover .st-tip, .st-home:focus-visible .st-tip { opacity: 1; visibility: visible; }
.st-names { display: flex; gap: 2.2%; padding: .55rem 0 0; }
.st-names div { min-width: 0; white-space: nowrap; color: var(--muted); font-size: .84rem; line-height: 1.4; }
.st-names div:last-child { display: flex; flex-direction: column; align-items: flex-end; }
.st-names strong { display: block; color: var(--text); font: 600 1.05rem/1.3 var(--head); }
/* Narrow screens: slimmer houses with plain window bands, and the four labels in two columns below. */
@container (max-width: 740px) {
    .st-row { gap: 6px; }
    .st-block { gap: 2px; }
    .st-home { min-width: 3px; }
    .st-home.off b { border-width: 1px; }
    .st-home.off::before { width: 6px; height: 6px; border-width: 1px; }
    .st-home b::after, .st-Villa b::after, .st-Townhouse b::after { inset: 5px 2px 4px;
        -webkit-mask: repeating-linear-gradient(180deg, #000 0 8px, transparent 8px 14px); mask: repeating-linear-gradient(180deg, #000 0 8px, transparent 8px 14px); }
    .st-block:nth-last-child(2) .st-tip { left: auto; right: 0; transform: none; }
    .st-block:first-child .st-tip { left: 0; transform: none; }
    .st-tip { max-width: 11rem; }
    .st-names { display: grid; grid-template-columns: 1fr 1fr; gap: .6rem 1rem; }
    .st-names div { white-space: normal; }
    .st-names div:last-child { align-items: flex-start; }
}
.st-key { display: flex; flex-wrap: wrap; gap: .3rem 1.6rem; margin: 0 0 .2rem; color: var(--muted); font: 400 .88rem/1.4 var(--body); }
.st-key span::before { content: ""; display: inline-block; box-sizing: border-box; width: 11px; height: 14px; margin-right: .5rem; vertical-align: -2px; background: var(--c); border: var(--b, none); }
.st-key .st-ring::before { width: 10px; height: 10px; border-radius: 50%; vertical-align: 0; }
@media (prefers-reduced-motion: no-preference) {
    @keyframes st-rise { from { transform: scaleY(0); } to { transform: none; } }
    .st-home b { animation: st-rise .38s cubic-bezier(.2, .7, .3, 1) backwards; animation-delay: calc(var(--i) * 7ms); }
}
</style>
"""


def _bhd(value):
    return f"BHD {float(value):,.0f}"


def street(homes, story_home=None):
    """Every home as a building: height = asking price, width = area, windows lit when the home has had an
    offer; a home without one has dark windows, an outline and a ring over its roof. homes has the columns
    id, address, city, type, area, price, completed, offers. story_home is the id of the home to name."""
    top = max(50000.0, float(homes["price"].max()))
    step = 50000
    ticks = [t for t in range(step, int(top) + 1, step)]
    blocks, names, index = [], [], 0
    for kind in STREET_TYPES:
        group = homes[homes["type"] == kind].sort_values(["price", "id"], na_position="last")
        if group.empty:
            continue
        usual = float(group["area"].median()) if group["area"].notna().any() else 100.0
        buildings = []
        width = 0.0
        for h in group.itertuples():
            area = float(h.area) if pd.notna(h.area) else usual
            width += area
            priced = pd.notna(h.price)
            lit = int(h.offers) > 0
            height = STREET_HEIGHT * float(h.price) / top if priced else 42
            facts = [f"{kind} {int(h.id)}, {h.city}", _bhd(h.price) if priced else "No asking price yet",
                     f"{area:,.0f} m²" if pd.notna(h.area) else "Area not recorded",
                     count_label(int(h.completed), "completed viewing"),
                     f"Lights on: {count_label(int(h.offers), 'offer')}" if lit else "Lights off: no offer yet"]
            classes = f"st-home st-{kind}{' lit' if lit else ' off'}{'' if priced else ' noprice'}"
            mark = f'<span class="st-mark">Home {int(h.id)}</span>' if h.id == story_home else ""
            buildings.append(
                f'<div class="{classes}" tabindex="0" style="--h:{height:.0f}px; --i:{index}; flex-grow:{area:.0f};" '
                f'aria-label="{escape(". ".join(facts))}"><b></b>{mark}'
                f'<span class="st-tip"><strong>{escape(facts[0])}</strong><br>{"<br>".join(map(escape, facts[1:]))}</span></div>')
            index += 1
        prices = group["price"].dropna()
        span = (_bhd(prices.min()) if prices.nunique() == 1 else f"{_bhd(prices.min())} to {float(prices.max()):,.0f}") if len(prices) else "no prices yet"
        blocks.append(f'<div class="st-block" style="flex:{width:.0f} 1 0;">{"".join(buildings)}</div>')
        plural = kind if len(group) == 1 else kind + "s"
        names.append(f'<div style="flex:{width:.0f} 1 0;"><strong>{len(group)} {plural.lower()}</strong>{span}</div>')
    lines = "".join(f'<span style="top:{STREET_HEIGHT * (1 - t / top):.0f}px"><i>{t // 1000}k</i></span>' for t in ticks)
    st.html(
        f'{_STREET_CSS}<p class="st-key"><span style="--c:#F2B33D">Lights on: has had an offer</span>'
        f'<span class="st-ring" style="--c:transparent; --b:2px solid var(--text)">Lights off, outline and ring: no offer yet</span>'
        f'<span style="--c:transparent; --b:1px dashed var(--other)">Dashed: no asking price yet</span>'
        f'<em style="font-style:normal">Taller = higher asking price (BHD) · wider = larger area</em></p>'
        f'<div class="st-wrap" role="group" aria-label="One building per home, by type and asking price">'
        f'<div class="st-sky" style="height:{STREET_HEIGHT}px" aria-hidden="true">{lines}</div>'
        f'<div class="st-row">{"".join(blocks)}</div><div class="st-names">{"".join(names)}</div></div>')


# --- The area map (Home) ------------------------------------------------------------------
# A schematic: straight-edged outlines of the northern half of Bahrain and one point per area, placed by
# hand from general knowledge of the islands. No home's real position is stored or shown.

_LAND = [
    [(50.440, 26.095), (50.452, 26.150), (50.444, 26.200), (50.468, 26.235), (50.520, 26.247), (50.578, 26.245),
     (50.606, 26.236), (50.620, 26.216), (50.612, 26.198), (50.570, 26.202), (50.556, 26.188), (50.566, 26.170),
     (50.592, 26.165), (50.606, 26.142), (50.618, 26.095)],
    [(50.606, 26.180), (50.634, 26.184), (50.648, 26.152), (50.632, 26.124), (50.618, 26.134), (50.610, 26.156)],
    [(50.592, 26.272), (50.602, 26.250), (50.640, 26.236), (50.652, 26.206), (50.674, 26.206), (50.668, 26.246),
     (50.654, 26.274), (50.628, 26.286), (50.602, 26.284)],
    [(50.608, 26.298), (50.648, 26.300), (50.644, 26.326), (50.614, 26.324)],
    [(50.658, 26.284), (50.680, 26.286), (50.684, 26.306), (50.662, 26.306)],
]
# area: (longitude, latitude, label side)
_AREAS = {
    "Seef": (50.528, 26.234, "left"), "Manama": (50.578, 26.230, "above"), "Juffair": (50.603, 26.213, "below"),
    "Saar": (50.490, 26.202, "right"), "Janabiyah": (50.466, 26.180, "right"), "Isa Town": (50.540, 26.160, "right"),
    "Sanad": (50.590, 26.146, "right"), "Riffa": (50.553, 26.120, "right"), "Busaiteen": (50.610, 26.270, "left"),
    "Muharraq": (50.632, 26.254, "right"), "Hidd": (50.660, 26.222, "right"),
    "Diyar Al Muharraq": (50.630, 26.313, "left"), "Amwaj Islands": (50.671, 26.296, "below"),
}
_FLAT = math.cos(math.radians(26.2))  # one degree of longitude is this much of a degree of latitude here


def area_map(areas, height=390):
    """The schematic map: a circle per area, its size the median asking price per m², the cheapest area
    lit. areas has the columns city, homes, median_m2. Returns (chart, areas without a place on the map)."""
    known = areas[areas["city"].isin(_AREAS)].copy()
    known["x"] = [_AREAS[c][0] * _FLAT for c in known["city"]]
    known["y"] = [_AREAS[c][1] for c in known["city"]]
    known["side"] = [_AREAS[c][2] for c in known["city"]]
    known["text"] = [f"{c}  {m:,.0f}" for c, m in zip(known["city"], known["median_m2"])]
    cheapest = known.loc[known["median_m2"].idxmin(), "city"]
    land = alt.Data(values=[{"type": "Feature", "properties": {}, "geometry": {
        "type": "Polygon", "coordinates": [[[x * _FLAT, y] for x, y in ring + ring[:1]]]}} for ring in _LAND])
    ground = series(alt.Chart(land).mark_geoshape(stroke=None), "land")
    # An invisible point east of the islands keeps room for the labels on the right-hand side.
    room = alt.Chart(pd.DataFrame({"x": [50.76 * _FLAT], "y": [26.23]})).mark_circle(opacity=0).encode(longitude="x:Q", latitude="y:Q")
    size = alt.Size("median_m2:Q", legend=None, scale=alt.Scale(type="linear", range=[60, 900]))
    dots = alt.Chart(known).mark_circle(opacity=1).encode(
        longitude="x:Q", latitude="y:Q", size=size,
        tooltip=[alt.Tooltip("city:N", title="Area"), alt.Tooltip("median_m2:Q", title="Median BHD per m²", format=",.0f"),
                 alt.Tooltip("homes:Q", title="Homes with price and area")])
    layers = [ground, room, highlight(dots, "city", cheapest)]
    for side, align, dx in (("left", "right", -1), ("right", "left", 1), ("above", "center", 0), ("below", "center", 0)):
        part = known[known["side"] == side]
        # The label starts just outside the circle: its radius grows with the square root of the size.
        low, high = float(known["median_m2"].min()), float(known["median_m2"].max())
        for row in part.itertuples():
            share = (row.median_m2 - low) / (high - low) if high > low else 0.5
            radius = math.sqrt((60 + 840 * share) / math.pi)
            layers.append(value_labels(alt.Chart(part[part["city"] == row.city]), align=align,
                                       baseline="middle" if dx else {"above": "bottom", "below": "top"}[side], dx=dx * (radius + 7),
                                       dy=0 if dx else (radius + 4) * (-1 if side == "above" else 1), fontWeight=600 if row.city == cheapest else 400).encode(
                longitude="x:Q", latitude="y:Q", text="text:N"))
    chart = alt.layer(*layers).project(type="identity", reflectY=True).properties(height=height)
    return chart, sorted(set(areas["city"]) - set(_AREAS))


# --- The same home in two schemas (Operational) ---------------------------------------------

_PAIR_CSS = """
<style>
.st-pair { display: grid; grid-template-columns: 7.5rem 1fr 1fr; margin: .4rem 0 0; font-family: var(--body); }
.st-pair > div { padding: .7rem 1.25rem .7rem 0; border-bottom: 1px solid var(--line); min-width: 0; }
.st-pair .st-office { padding-top: 0; border-bottom: 3px solid var(--c); color: var(--text); font: 600 1.15rem/1.3 var(--head); word-spacing: .08em; }
.st-pair .st-office small { display: block; color: var(--muted); font: 400 .84rem/1.4 var(--body); word-spacing: 0; }
.st-pair .st-what { color: var(--muted); font-size: .92rem; }
.st-pair .st-value { color: var(--text); font-size: 1.12rem; line-height: 1.35; overflow-wrap: anywhere; }
.st-pair .st-col { color: var(--muted); font-size: .8rem; line-height: 1.4; }
.st-pair .st-gap { margin-left: 1.25rem; }
@media (max-width: 640px) { .st-pair { grid-template-columns: 4.5rem 1fr 1fr; } .st-pair > div { padding-right: .6rem; }
    .st-pair .st-gap { margin-left: 0; } .st-pair .st-value { font-size: 1rem; } .st-pair .st-col, .st-pair small { overflow-wrap: anywhere; }
    .st-pair .st-office { overflow-wrap: anywhere; } }
</style>
"""


def record_pair(left, right, rows):
    """One home as two offices store it. left and right are (name, note); rows are (what, left value,
    left column, right value, right column)."""
    def office(item, colour, gap=""):
        return (f'<div class="st-office{gap}" style="--c:var({colour})">{escape(item[0])}<small>{escape(item[1])}</small></div>')

    cells = ['<div class="st-office" style="--c:transparent"></div>', office(left, "--agency"),
             office(right, "--franchise", " st-gap")]
    for what, a, a_column, b, b_column in rows:
        cells.append(f'<div class="st-what">{escape(what)}</div>')
        for value, column, gap in ((a, a_column, ""), (b, b_column, ' class="st-gap"')):
            cells.append(f'<div{gap}><div class="st-value">{escape(str(value))}</div><div class="st-col">{escape(column)}</div></div>')
    st.html(f'{_PAIR_CSS}<div class="st-pair">{"".join(cells)}</div>')


# --- One home through Bronze, Staging and Gold (Data Quality) --------------------------------

_LAYER_CSS = """
<style>
.st-layers { display: grid; grid-template-columns: 8.5rem 1fr 1fr 1fr; margin: .6rem 0 0; font-family: var(--body); }
.st-layers > div { min-width: 0; padding: .6rem 1rem; border-bottom: 1px solid var(--line); }
.st-layers .st-what { padding-left: 0; color: var(--muted); font-size: .92rem; }
.st-layers .st-lname { border-top: 3px solid transparent; color: var(--muted); font: 600 1.1rem/1.3 var(--head); word-spacing: .08em; }
.st-layers .st-lname small { display: block; font: 400 .8rem/1.4 var(--body); word-spacing: 0; }
.st-layers .st-value { color: var(--muted); font-size: 1rem; line-height: 1.35; overflow-wrap: anywhere; white-space: pre-wrap; }
.st-layers .st-col { color: var(--muted); font-size: .78rem; line-height: 1.4; overflow-wrap: anywhere; }
.st-layers .on { background: var(--raised); }
.st-layers .on.st-lname { border-top-color: var(--accent); color: var(--text); }
.st-layers .on .st-value { color: var(--text); font-weight: 500; }
.st-layers .on .st-new { color: var(--accent-text); }
.st-layers .st-none { font-style: italic; }
@media (max-width: 760px) { .st-layers { grid-template-columns: 1fr; } .st-layers > div { padding-left: .6rem; }
    .st-layers .st-corner, .st-layers .off { display: none; } .st-layers .st-what { padding: .8rem 0 0; border-bottom: none; } }
@media (prefers-reduced-motion: no-preference) {
    @keyframes st-layer { from { opacity: .2; transform: translateX(-10px); } to { opacity: 1; transform: none; } }
    .st-layers .on .st-value, .st-layers .on .st-col { animation: st-layer .32s ease-out backwards; animation-delay: calc(var(--i) * 25ms); }
}
</style>
"""


def layer_track(layers, rows, chosen):
    """One home in the three layers of the warehouse, side by side, with the chosen layer in full colour.
    layers are (key, name, note); rows are (what, {key: (value, where)}). A value that differs from the
    layer before is marked; a missing value is shown as missing, never filled in."""
    keys = [key for key, _, _ in layers]
    cells = ['<div class="st-lname st-corner"></div>']
    cells += [f'<div class="st-lname {"on" if key == chosen else "off"}">{escape(name)}<small>{escape(note)}</small></div>'
              for key, name, note in layers]
    for i, (what, values) in enumerate(rows):
        cells.append(f'<div class="st-what">{escape(what)}</div>')
        for at, key in enumerate(keys):
            value, where = values.get(key, (None, ""))
            before = values.get(keys[at - 1], (None, ""))[0] if at else value
            css = "st-value st-none" if value is None else "st-value st-new" if value != before else "st-value"
            shown = "not in this layer" if value is None else value
            cells.append(f'<div class="{"on" if key == chosen else "off"}" style="--i:{i}"><div class="{css}">{escape(str(shown))}</div>'
                         f'<div class="st-col">{escape(where)}</div></div>')
    st.html(f'{_LAYER_CSS}<div class="st-layers">{"".join(cells)}</div>')


# --- The pipeline channel (Data Quality) ----------------------------------------------------

CHANNEL_STEPS = {"bronze_load": "Loaded", "typing": "Typed", "cleansing": "Cleaned",
                 "dedup": "Duplicates out", "reconciliation": "Matched"}
_LANES = {"Homes": ("property", "unit"), "Agents": ("agent", "realtor"), "Viewings": ("viewing", "showing")}


def channel(log, height=300):
    """Rows flowing through the ETL steps as three bands; a band gets narrower where a step takes rows out,
    and the largest cut is lit. log has the columns step, table_name, rows_in, rows_out. Returns
    (chart, cuts) with one cut per band and step that removes rows."""
    points, cuts = [], []
    for lane, (name, words) in enumerate(_LANES.items()):
        mine = log[[t.rsplit("__", 1)[-1].rsplit(".", 1)[-1].removeprefix("stg_") in words for t in log["table_name"]]]
        level = None
        for x, step in enumerate(CHANNEL_STEPS):
            rows = mine[mine["step"] == step]
            if rows.empty:
                continue
            before, after = int(rows["rows_in"].sum()), int(rows["rows_out"].sum())
            if level is None:
                points.append({"name": name, "lane": lane, "x": 0, "rows": before})
            points.append({"name": name, "lane": lane, "x": x + 1, "rows": after})
            if after < before:
                cuts.append({"name": name, "lane": lane, "x": x, "step": step, "before": before, "after": after})
            level = after
    df = pd.DataFrame(points)
    most = df["rows"].max()
    shape = lambda d: d.assign(low=-d["lane"] - 0.40 * d["rows"] / most, high=-d["lane"] + 0.40 * d["rows"] / most)  # noqa: E731
    df = shape(df)
    names = list(CHANNEL_STEPS.values())
    x = alt.X("x:Q", title=None, scale=alt.Scale(domain=[-0.75, len(names) + 0.45], nice=False),
              axis=alt.Axis(values=[i + 0.5 for i in range(len(names))], grid=False, orient="top", labelPadding=10,
                            labelExpr=f"{names}[floor(datum.value)]"))
    y = alt.Y("low:Q", title=None, axis=None, scale=alt.Scale(domain=[-2.5, 0.5], nice=False))
    tips = [alt.Tooltip("name:N", title="Rows of"), alt.Tooltip("rows:Q", title="Rows")]
    water = series(alt.Chart(df).mark_area(opacity=0.75).encode(x=x, y=y, y2="high:Q", detail="name:N"), "other bars")
    gates = series(alt.Chart(pd.DataFrame({"x": range(1, len(names))})).mark_rule(strokeDash=[2, 4]).encode(x="x:Q"), "muted")
    dots = series(alt.Chart(df).mark_circle(size=500, opacity=0).encode(x="x:Q", y="lane_y:Q", tooltip=tips), "text")
    dots = dots.transform_calculate(lane_y="-datum.lane")
    start, end = df[df["x"] == 0], df.sort_values("x").groupby("name", as_index=False).last()
    left = value_labels(alt.Chart(start.assign(y=-start["lane"], text=[f"{n}  {r}" for n, r in zip(start["name"], start["rows"])])),
                        align="right", dx=-10, fontSize=14).encode(x="x:Q", y="y:Q", text="text:N")
    right = value_labels(alt.Chart(end.assign(y=-end["lane"])), align="left", dx=10, fontSize=14, fontWeight=600).encode(
        x="x:Q", y="y:Q", text="rows:Q")
    layers = [water, gates, left, right, dots]
    if cuts:
        biggest = max(cuts, key=lambda c: c["before"] - c["after"])
        piece = shape(pd.DataFrame([{**biggest, "x": biggest["x"], "rows": biggest["before"]},
                                    {**biggest, "x": biggest["x"] + 1, "rows": biggest["after"]}]))
        layers.insert(1, series(alt.Chart(piece).mark_area().encode(x="x:Q", y="low:Q", y2="high:Q"), "accent"))
        for role, chosen in (("on accent", [biggest]), ("text", [c for c in cuts if c is not biggest])):
            if chosen:
                text = pd.DataFrame([{"x": c["x"] + 0.5, "y": -c["lane"], "text": f"−{c['before'] - c['after']}"} for c in chosen])
                layers.append(series(alt.Chart(text).mark_text(fontSize=16, fontWeight=600).encode(x="x:Q", y="y:Q", text="text:N"), role))
    return alt.layer(*layers).properties(height=height), cuts


# --- Sync now: counts before and after (Warehouse) -------------------------------------------

_SYNC_CSS = """
<style>
.st-sync { display: flex; flex-wrap: wrap; gap: 1rem 2.5rem; margin: 0; font-family: var(--body); }
.st-sync > div { min-width: 9.5rem; }
.st-sync .st-name { color: var(--muted); font-size: .9rem; }
.st-sync .st-nums { display: flex; align-items: baseline; gap: .55rem; color: var(--text); font: 600 2.3rem/1.25 var(--head); }
.st-sync .st-old { color: var(--muted); font-size: 1.5rem; }
.st-sync .st-arrow { color: var(--muted); font: 400 1.2rem/1 var(--body); }
.st-sync .st-change { color: var(--accent-text); font: 600 1rem/1.4 var(--body); }
.st-sync .st-word { color: var(--muted); font-size: .8rem; }
</style>
"""


def sync_counts(labels, before, after=None):
    """The row counts of each layer: the numbers now, or before → after with the change once a sync has run."""
    cells = []
    for i, name in enumerate(labels):
        old = int(before[i])
        if after is None:
            numbers, note = f"<span>{old}</span>", "rows now"
        else:
            new = int(after[i])
            numbers = (f'<span class="st-old">{old}</span><span class="st-arrow">→</span><span>{new}</span>')
            note = f"before → after, {'no change' if new == old else f'{new - old:+d}'.replace('-', '−')}"
            if new != old:
                note = f'before → after <span class="st-change">{f"{new - old:+d}".replace("-", "−")}</span>'
        cells.append(f'<div><div class="st-name">{escape(name)}</div><div class="st-nums">{numbers}</div>'
                     f'<div class="st-word">{note}</div></div>')
    st.html(f'{_SYNC_CSS}<div class="st-sync">{"".join(cells)}</div>')


def office_funnel(df, height=230):
    """Booked, completed and offers for the two offices, back to back: agency to the left, franchise to
    the right, with the offers also as a share of the completed viewings. df has the columns office, booked, completed, offers."""
    stages = [("Viewings booked", "booked"), ("Completed", "completed"), ("Ended in an offer", "offers")]
    rows = []
    for r in df.itertuples():
        for name, column in stages:
            n = int(getattr(r, column))
            share = f"  ({100 * n / r.completed:.1f}%)" if column == "offers" and r.completed else ""
            rows.append({"office": r.office, "stage": name, "n": n, "x": -n if r.office == "agency" else n,
                         "text": f"{share.strip()}  {n}".strip() if r.office == "agency" else f"{n}{share}"})
    data = pd.DataFrame(rows)
    edge = float(data["n"].max()) * 1.24
    order = [name for name, _ in stages]
    y = alt.Y("stage:N", title=None, sort=order, scale=alt.Scale(paddingInner=0.28), axis=alt.Axis(labelLimit=150))
    x = alt.X("x:Q", title="Viewings (count)", scale=alt.Scale(domain=[-edge, edge], nice=False),
              axis=alt.Axis(labelExpr="abs(datum.value)", tickCount=7))
    bars = alt.Chart(data).mark_bar().encode(
        x=x, y=y, color=alt.Color("office:N", title="Office", scale=alt.Scale(domain=["agency", "franchise"])),
        tooltip=[alt.Tooltip("office:N", title="Office"), alt.Tooltip("stage:N", title="Step"), alt.Tooltip("n:Q", title="Viewings")])
    labels = [value_labels(alt.Chart(data[data["office"] == office]), align=align, dx=dx).encode(x="x:Q", y=y, text="text:N")
              for office, align, dx in (("agency", "right", -6), ("franchise", "left", 6))]
    return alt.layer(bars, *labels).resolve_scale(color="independent").properties(height=height)


# --- What buyers say (Buyer Interest) ---------------------------------------------------------

_QUOTE_CSS = """
<style>
.st-quotes { margin: 0 !important; padding: 0 !important; list-style: none; font-family: var(--body); }
.st-quotes li { margin: 0 !important; padding: 1rem 0 !important; border-bottom: 1px solid var(--line); }
.st-quotes blockquote { margin: 0; padding: 0; border: none; color: var(--text); font: 500 1.3rem/1.4 var(--head); word-spacing: .08em; overflow-wrap: anywhere; }
.st-quotes .st-by { display: flex; flex-wrap: wrap; align-items: center; gap: .3rem .9rem; margin: .5rem 0 0; color: var(--muted); font-size: .9rem; }
.st-panes { display: inline-flex; gap: 3px; }
.st-panes i { width: 9px; height: 13px; background: var(--raised); box-shadow: inset 0 0 0 1px var(--other); }
.st-panes i.on { background: var(--accent); box-shadow: none; }
</style>
"""


def quotes(comments):
    """Buyers' comments as quotes. comments are (text, buyer, rating) with rating 1 to 5 or None; the
    rating is shown as five window panes and in words."""
    items = []
    for text, buyer, rating in comments:
        if rating is None:
            stars = "no rating"
        else:
            panes = "".join(f'<i class="{"on" if i < round(rating) else ""}"></i>' for i in range(5))
            stars = f'<span class="st-panes" aria-hidden="true">{panes}</span>{rating:g} out of 5'
        items.append(f'<li><blockquote>“{escape(str(text))}”</blockquote><p class="st-by"><span>{escape(str(buyer))}</span>{stars}</p></li>')
    st.html(f'{_QUOTE_CSS}<ul class="st-quotes">{"".join(items)}</ul>')
