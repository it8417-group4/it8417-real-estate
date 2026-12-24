"""Regenerate the operational ERD from the implemented CREATE TABLE scripts.

Run from any directory: python docs/generate_operational_erd.py
Requires Pillow. No database connection, credentials, network or AI image service.
The parser deliberately fails if the expected nine-table/six-FK contract changes.
Week 3: adds the Flow 4 target agency_listings.property_interest_summary (sql/07).
25 Dec: also saves one picture per schema (docs/erd_agency_listings.png and docs/erd_franchise_office.png),
because the text of the combined picture is too small on a printed A4 page.
"""

from __future__ import annotations

import math
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "erd_operational_v0.png"
SOURCES = [ROOT / "sql" / "01_agency_listings.sql", ROOT / "sql" / "02_franchise_office.sql",
           ROOT / "sql" / "07_sync_back_target.sql"]
EXPECTED = {
    "agency_listings.agent", "agency_listings.property", "agency_listings.listing",
    "agency_listings.viewing", "franchise_office.realtor", "franchise_office.unit",
    "franchise_office.prospect", "franchise_office.showing",
    "agency_listings.property_interest_summary",
}
DROP = {
    "agent": {"internal_notes", "desk_extension"},
    "property": {"maintenance_notes", "internal_reference"},
    "listing": {"commission_rate", "marketing_notes"},
    "viewing": {"staff_comment", "internal_followup_code"},
    "realtor": {"private_memo", "desk_location"},
    "unit": {"mls_internal_code", "owner_private_notes"},
    "prospect": {"staff_private_memo", "desk_callback_note"},
    "showing": {"internal_route_code", "staff_private_notes"},
}


def statements(text: str) -> list[str]:
    """Split a table body on commas outside quoted literals and parentheses."""
    parts, start, depth, quoted, i = [], 0, 0, False, 0
    while i < len(text):
        ch = text[i]
        if ch == "'":
            if quoted and i + 1 < len(text) and text[i + 1] == "'":
                i += 2
                continue
            quoted = not quoted
        elif not quoted:
            depth += (ch == "(") - (ch == ")")
            if ch == "," and depth == 0:
                parts.append(text[start:i].strip())
                start = i + 1
        i += 1
    return parts + [text[start:].strip()]


def parse_tables() -> dict:
    tables = {}
    create = re.compile(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+\.\w+)\s*\(", re.I)
    datatype = re.compile(r"(BIGINT|TEXT|INTEGER|NUMERIC\(\d+,\d+\)|NUMERIC(?!\()|TIMESTAMPTZ|TIMESTAMP WITHOUT TIME ZONE|DATE|BOOLEAN)\b", re.I)
    for source in SOURCES:
        text = source.read_text(encoding="utf-8")
        for match in create.finditer(text):
            start, pos, depth, quoted = match.end(), match.end(), 1, False
            while depth:
                if pos >= len(text):
                    raise ValueError(f"Unclosed table body: {match[1]}")
                ch = text[pos]
                if ch == "'":
                    if quoted and pos + 1 < len(text) and text[pos + 1] == "'":
                        pos += 2
                        continue
                    quoted = not quoted
                elif not quoted:
                    depth += (ch == "(") - (ch == ")")
                pos += 1
            body = text[start:pos - 1]
            columns = []
            for part in statements(body):
                if part.upper().startswith("CONSTRAINT "):
                    continue
                column = re.match(r"(\w+)\s+(.+)", part, re.S)
                if not column:
                    raise ValueError(f"Unrecognized column: {part}")
                found_type = datatype.match(column[2])
                # NUMERIC ends with ')' rather than a word character.
                if not found_type:
                    found_type = re.match(r"NUMERIC\(\d+,\d+\)", column[2], re.I)
                if not found_type:
                    raise ValueError(f"Unrecognized type: {part}")
                columns.append({"name": column[1], "type": found_type[0].upper(),
                                "nullable": "NOT NULL" not in column[2].upper()})
            primary = re.findall(r"PRIMARY\s+KEY\s*\(\s*(\w+)\s*\)", body, re.I)
            unique = re.findall(r"UNIQUE\s*\(\s*(\w+)\s*\)", body, re.I)
            foreign = re.findall(r"FOREIGN\s+KEY\s*\(\s*(\w+)\s*\)\s+REFERENCES\s+(\w+\.\w+)\s*\(\s*(\w+)\s*\)", body, re.I)
            tables[match[1]] = {"columns": columns, "pk": primary, "unique": unique, "fk": foreign}
    assert set(tables) == EXPECTED, f"Unexpected tables: {set(tables) ^ EXPECTED}"
    assert sum(len(t["pk"]) for t in tables.values()) == 9
    assert sum(len(t["fk"]) for t in tables.values()) == 6
    for name, table in tables.items():
        names = {c["name"] for c in table["columns"]}
        assert DROP.get(name.split(".")[1], set()) <= names
        for child, parent, pk in table["fk"]:
            assert child in names and pk in tables[parent]["pk"]
    assert not tables["franchise_office.unit"]["fk"]
    assert not tables["franchise_office.realtor"]["fk"]
    return tables


def font(size: int, bold: bool = False):
    candidates = [
        Path("C:/Windows/Fonts") / ("arialbd.ttf" if bold else "arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def generate(tables: dict) -> None:
    width, height = 3440, 2370
    canvas = Image.new("RGB", (width, height), "#f4f7fb")
    draw = ImageDraw.Draw(canvas)
    title, subtitle, heading, body, small = font(58, True), font(28), font(32, True), font(25), font(24)
    badge = font(21, True)
    ink, muted, blue, teal = "#172c46", "#53657b", "#2455a0", "#087e8b"
    draw.text((70, 38), "Operational PostgreSQL ERD", font=title, fill=ink)
    draw.text((73, 112), "IT8417 / Appendix H - Real Estate Listings / S1 Ammar / 9 tables / 9 primary keys / 6 foreign keys", font=subtitle, fill=muted)

    panel_y, panel_h, panel_w, gap = 188, 2002, 1615, 60
    panels = {"agency_listings": (70, blue), "franchise_office": (70 + panel_w + gap, teal)}
    card_w, row_h, card_header = 690, 43, 88
    top_y, bottom_y = 342, 1110
    layout = {}
    positions = {
        "agency_listings": [("agent", 0, top_y), ("property", 1, top_y), ("listing", 0, bottom_y), ("viewing", 1, bottom_y),
                            ("property_interest_summary", 1, 1720)],
        "franchise_office": [("unit", 0, top_y), ("prospect", 1, top_y), ("showing", 0, bottom_y), ("realtor", 1, bottom_y)],
    }
    for schema, (px, color) in panels.items():
        draw.rounded_rectangle((px, panel_y, px + panel_w, panel_y + panel_h), radius=24, fill="#e8eef7", outline="#d4deec", width=2)
        draw.text((px + 36, panel_y + 26), schema, font=font(41, True), fill=color)
        note = "Normalised listings and viewing events" if schema == "agency_listings" else "Denormalised raw unit and showing source"
        draw.text((px + 38, panel_y + 82), note, font=subtitle, fill=muted)
        for name, col, y in positions[schema]:
            full_name = schema + "." + name
            x = px + 72 + col * (card_w + 91)
            h = card_header + len(tables[full_name]["columns"]) * row_h + 18
            layout[full_name] = (x, y, card_w, h)

    def anchor(table, column, side):
        x, y, w, _ = layout[table]
        index = [c["name"] for c in tables[table]["columns"]].index(column)
        return (x if side == "left" else x + w, y + card_header + index * row_h + row_h // 2)

    def edge(points, color, parent_optional=False):
        draw.line(points, fill=color, width=6, joint="curve")
        x, y = points[-1]
        before_x, before_y = points[-2]
        angle = math.atan2(y - before_y, x - before_x)
        triangle = [(x, y)] + [(x - 19 * math.cos(angle + a), y - 19 * math.sin(angle + a)) for a in (-.45, .45)]
        draw.polygon(triangle, fill=color)
        # Unambiguous cardinalities are repeated in the relationship key below.
        for point in (points[0],):
            draw.ellipse((point[0] - 5, point[1] - 5, point[0] + 5, point[1] + 5), fill=color)

    # Exact FK connections parsed from SQL, routed through clear diagram gutters.
    edge_specs = {
        ("agency_listings.listing", "agent_id"): "left",
        ("agency_listings.listing", "property_id"): "center",
        ("agency_listings.viewing", "listing_id"): "bottom",
        ("franchise_office.showing", "unit_id"): "left",
        ("franchise_office.showing", "prospect_id"): "center",
        ("agency_listings.property_interest_summary", "property_id"): "right",
    }
    assert {(name, fk[0]) for name, t in tables.items() for fk in t["fk"]} == set(edge_specs)
    for child, table in tables.items():
        schema = child.split(".")[0]
        px, color = panels[schema]
        for column, parent, pk in table["fk"]:
            route = edge_specs[child, column]
            if route == "left":
                start, finish = anchor(child, column, "left"), anchor(parent, pk, "left")
                points = [start, (px + 26, start[1]), (px + 26, finish[1]), finish]
            elif route == "center":
                start, finish = anchor(child, column, "right"), anchor(parent, pk, "left")
                middle_x = px + 72 + card_w + 57
                points = [start, (middle_x, start[1]), (middle_x, finish[1]), finish]
            elif route == "right":
                start, finish = anchor(child, column, "right"), anchor(parent, pk, "right")
                gutter_x = px + panel_w - 34
                points = [start, (gutter_x, start[1]), (gutter_x, finish[1]), finish]
            else:
                start, finish = anchor(child, column, "left"), anchor(parent, pk, "right")
                middle_x = px + 72 + card_w + 78
                points = [start, (middle_x, start[1]), (middle_x, 1772), (finish[0] + 12, 1772), (finish[0] + 12, finish[1]), finish]
            edge(points, color, next(c for c in table["columns"] if c["name"] == column)["nullable"])

    raw_fields = {("unit", "asking_price"), ("showing", "shown_at"), ("showing", "offer_made"), ("showing", "duration_minutes")}
    for full_name, (x, y, w, h) in layout.items():
        schema, name = full_name.split(".")
        color, table = panels[schema][1], tables[full_name]
        draw.rounded_rectangle((x, y, x + w, y + h), radius=16, fill="white", outline="#bdcbde", width=2)
        draw.rounded_rectangle((x, y, x + w, y + 72), radius=16, fill=color)
        draw.rectangle((x + 1, y + 48, x + w - 1, y + 72), fill=color)
        draw.text((x + 20, y + 17), name, font=heading, fill="white")
        draw.text((x + w - 20, y + 25), f"{len(table['columns'])} columns", font=small, fill="#e6f1ff", anchor="ra")
        for index, column in enumerate(table["columns"]):
            cy = y + card_header + index * row_h
            col = column["name"]
            is_drop = col in DROP.get(name, set())
            if is_drop:
                draw.rectangle((x + 2, cy, x + w - 2, cy + row_h), fill="#f0f3f7")
            elif (name, col) in raw_fields:
                draw.rectangle((x + 2, cy, x + w - 2, cy + row_h), fill="#fff3d5")
            tag = "PK" if col in table["pk"] else "FK" if col in {f[0] for f in table["fk"]} else "UQ" if col in table["unique"] else ""
            if tag:
                draw.rounded_rectangle((x + 14, cy + 6, x + 65, cy + 34), radius=6, fill="#e4edf9")
                draw.text((x + 39, cy + 9), tag, font=badge, fill=color, anchor="ma")
            label = col + (" *" if is_drop else "")
            draw.text((x + 78, cy + 7), label, font=body, fill=muted if is_drop else ink)
            kind = column["type"].replace("INTEGER", "INT").replace("TIMESTAMP WITHOUT TIME ZONE", "TIMESTAMP")
            kind += " ?" if column["nullable"] else ""
            draw.text((x + w - 17, cy + 8), kind, font=small, fill=muted, anchor="ra")

    # Card labels and relationship legend state nullability without invented edges.
    x, y, w, h = layout["franchise_office.realtor"]
    draw.text((x + 8, y + h + 28), "Independent source directory; no operational FK.", font=small, fill=muted)
    draw.text((x + 8, y + h + 62), "unit.agent_name is reconciled by S2 during ETL.", font=small, fill=muted)
    x, y, w, h = layout["agency_listings.property_interest_summary"]
    draw.text((x - 450, y + 20), "Flow 4 target", font=font(30, True), fill=panels["agency_listings"][1])
    draw.text((x - 450, y + 62), "MongoDB totals synced back", font=small, fill=muted)
    draw.text((x - 450, y + 96), "per property (sql/07)", font=small, fill=muted)

    for schema, (px, color) in panels.items():
        lines = (["agent 1 <- 0..N listing; property 1 <- 0..N listing",
                  "listing 1 <- 0..N viewing; property 1 <- 0..1 property_interest_summary"] if schema == "agency_listings" else
                 ["unit 1 <- 0..N showing; prospect 0..1 <- 0..N showing",
                  "Raw TEXT formats and the -15 duration fixture are intentional."])
        for i, line in enumerate(lines):
            draw.text((px + 40, 2098 + i * 37), line, font=small, fill=color)

    draw.text((74, 2226), "Arrows: child FK -> parent PK     PK: primary key     FK: foreign key     UQ: unique     ?: nullable     *: exclude during ETL", font=small, fill=ink)
    draw.text((74, 2267), "INT = INTEGER; TIMESTAMP = WITHOUT TIME ZONE (Bahrain local time); TIMESTAMPTZ = with time zone. No cross-schema foreign keys. Source IDs remain distinct.", font=small, fill=muted)
    draw.text((74, 2308), "Generated from sql/01_agency_listings.sql, sql/02_franchise_office.sql and sql/07_sync_back_target.sql; compare live catalog with sql/03_verify_operational.sql.", font=small, fill=muted)
    canvas.save(OUTPUT, optimize=True)
    save_per_schema(canvas, muted, ink)


def save_per_schema(canvas, muted: str, ink: str) -> None:
    """Cut the combined picture into one per schema. Only empty rows between and below the tables are left
    out (the arrows run straight down there), and the key is written again under each panel."""
    keep = {
        "agency_listings": (55, [(175, 892), (1080, 2203)]),
        "franchise_office": (1730, [(175, 980), (1080, 1670), (2075, 2203)]),
    }
    key = ["Arrows: child FK -> parent PK     PK: primary key     FK: foreign key     UQ: unique",
           "?: nullable     *: excluded during ETL     TIMESTAMP: without time zone (Bahrain local time)"]
    for schema, (left, bands) in keep.items():
        width = 1645
        height = sum(bottom - top for top, bottom in bands)
        picture = Image.new("RGB", (width, height + 100), "#f4f7fb")
        y = 0
        for top, bottom in bands:
            picture.paste(canvas.crop((left, top, left + width, bottom)), (0, y))
            y += bottom - top
        draw = ImageDraw.Draw(picture)
        draw.text((20, y + 14), key[0], font=font(26), fill=ink)
        draw.text((20, y + 52), key[1], font=font(26), fill=muted)
        picture.save(ROOT / "docs" / f"erd_{schema}.png", optimize=True)


if __name__ == "__main__":
    schema_tables = parse_tables()
    generate(schema_tables)
    print(f"Created {OUTPUT}: {len(schema_tables)} tables / 9 PK / 6 FK")
