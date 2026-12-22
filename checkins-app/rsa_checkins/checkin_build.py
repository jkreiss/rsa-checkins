"""Turns one check-in row into a Shopify product's text: title, SEO title, alt text and tags.

The first four tabs' patterns come from their example rows in the older check-in workbook; the
other tabs follow them (see docs/superpowers/specs/2026-10-27-checkins-sheet-design.md §4).
"""
import re
from dataclasses import dataclass, field

from . import teams
from .checkin_sheet import RawRow
from .config import (METAFIELD_AUTHENTICITY, METAFIELD_LEAGUE, METAFIELD_PLAYER, METAFIELD_SPORT,
                     METAFIELD_TEAM, METAFIELD_WHOLESALE)
from .descriptions import sport_value
from .rules import (AUTHENTICATOR_CASE, AUTHENTICITY_VALUES, BALL_STYLE_WORDS, BAT_BRAND_WORDS,
                    CHECKIN_FIXED_VALUES, CHECKIN_TYPE_PATTERNS, PRODUCT_TYPES, SPECIAL_OML_WORDS, SPORT_CODES,
                    TYPE_SPORT_WORDS)

SEO_MAX = 70
_JERSEY_SPORTS = {"Football", "Baseball", "Basketball", "Hockey", "Soccer"}
_SPORT_WORD_TO_CODE = {word.lower(): code for code, word in SPORT_CODES.items()}


def _join(*parts: str) -> str:
    return " ".join(p for p in parts if p)


def _inscription(v: dict, word: str) -> str:
    return f"{v['inscription']} {word}" if v["inscription"] else ""


def cert_name(cert: str) -> str:
    return AUTHENTICATOR_CASE.get(cert.strip().lower(), cert.strip())


def sport_code(sport: str) -> str:
    return _SPORT_WORD_TO_CODE.get(sport.strip().lower(), "")


def _name(v: dict) -> str:
    return _join(v["first"], v["last"])


def _is_ncaa(v: dict) -> bool:
    return v["league"].strip().upper() == "NCAA"


_PHOTO_SIZE = re.compile(r"^(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)$", re.I)   # 8x10, 8X10, 8 x 10, 8.5x11


def _photo_size(v: dict) -> str:
    """The photo size written the store's way ("8 X 10" -> "8x10"), or "" when the type isn't a size."""
    m = _PHOTO_SIZE.match(v["style"].strip())
    return f"{m.group(1)}x{m.group(2)}" if m else ""


def _sport_word(v: dict) -> str:
    sport = v["sport"].strip().title()
    return sport if sport in _JERSEY_SPORTS else ""


def _with_desc(desc: str, item: str) -> str:
    """The sheet's desc goes just before the item words. Words at the end of the desc that the item
    already has are dropped, so "Throwback Jersey" + "Football Jersey" -> "Throwback Football Jersey"."""
    words, item_words = desc.split(), {w.lower() for w in item.split()}
    while words and words[-1].lower() in item_words:
        words.pop()
    return _join(" ".join(words), item)


def _helmet_kind(product: str) -> str:
    """bs-helm product "Souvenir Helmets" -> "Souvenir"."""
    return re.sub(r"\s*helmets?$", "", product.strip(), flags=re.I)


def _photo_item(v: dict, with_sport: bool) -> str:
    """photos tab: "Baseball 8x10 Photo" for a size, else what the type says ("Postcard"), else "Photo"."""
    size = _photo_size(v)
    if size:
        return _join(_sport_word(v) if with_sport else "", size, "Photo")
    return v["style"].strip() or "Photo"


def title_for(tab: str, v: dict) -> str:
    name, cert = _name(v), cert_name(v["cert"])
    desc = v["desc"]
    inscription = _inscription(v, "Inscription")
    if tab in ("jerseys", "framed jerseys"):
        framed = "Framed" if tab == "framed jerseys" else ""
        place = "College" if _is_ncaa(v) else v["city"]
        # The sheet's type always goes in the title. Custom (or blank) keeps the custom layout, without
        # the mascot or league; any other type (Authentic, Nike Replica, On Field Authentic, ...) is a
        # licensed team jersey, so it gets the mascot and league.
        jersey_type = v["jersey_type"].strip()
        if jersey_type and jersey_type.lower() != "custom":
            body = _join(place, v["mascot"], jersey_type, v["league"], v["color"], v["model"],
                         _with_desc(desc, _join(framed, "Jersey")))
        else:
            body = _join(place, v["color"], v["model"],
                         _with_desc(desc, _join(jersey_type, framed, _sport_word(v), "Jersey")))
        body = _join(body, inscription)
    elif tab == "fs-helm":
        nfl = "NFL" if v["league"].strip().upper() == "NFL" else ""
        body = _join(v["city"], v["mascot"], nfl, v["model"], v["style"], v["rep_auth"],
                     _with_desc(desc, "Football Helmet"), inscription)
    elif tab == "minis":
        body = _join(v["city"], v["mascot"], v["style"], _with_desc(desc, "Mini Helmet"), inscription)
    elif tab in ("fb-balls", "bk-balls"):
        league = "" if _is_ncaa(v) else v["league"]
        if tab == "fb-balls":     # the sheet's own football formula says "Inscribed"
            item, words = "Football", _inscription(v, "Inscribed")
        else:
            item, words = "Basketball", inscription
        body = _join(v["city"], v["mascot"], league, v["style"], _with_desc(desc, item), words)
    elif tab == "bs-balls":
        code = v["style"].strip().upper()
        style = SPECIAL_OML_WORDS if code == "OML" and desc else BALL_STYLE_WORDS.get(code, v["style"])
        body = _join(v["city"], v["mascot"], style, _with_desc(desc, "Baseball"), inscription)
    elif tab == "bats":
        brand = BAT_BRAND_WORDS.get(v["style"].strip().lower(), v["style"])
        body = _join(v["city"], v["mascot"], brand, v["color"], _with_desc(desc, "Baseball Bat"), inscription)
    elif tab == "bs-helm":
        mlb = "MLB" if v["league"].strip().upper() == "MLB" else ""
        body = _join(v["city"], v["mascot"], v["style"], _helmet_kind(v["product"]), mlb,
                     _with_desc(desc, "Baseball Batting Helmet"), inscription)
    elif tab == "photos":
        body = _join(v["city"], v["mascot"], _with_desc(desc, _photo_item(v, with_sport=True)), inscription)
    else:  # other: the product as typed ("Funko", "Puck", "Caddyshack Flag")
        body = _join(v["city"], v["mascot"], v["color"], _with_desc(desc, v["product"]), inscription)
    return f"{name} Autographed {body} - {cert}"


# The item words for the SEO title and alt text; photos and other build theirs from the row.
_SHORT_ITEMS = {"jerseys": "Jersey", "framed jerseys": "Framed Jersey", "fs-helm": "Helmet", "minis": "Mini Helmet",
                "fb-balls": "Football", "bs-balls": "Baseball", "bk-balls": "Basketball", "bats": "Baseball Bat",
                "bs-helm": "Baseball Helmet"}
# First tag on these tabs (bs-helm uses its product, e.g. "Souvenir Helmets").
_KIND_TAGS = {"bs-balls": "Baseballs", "bk-balls": "Basketballs", "bats": "Baseball Bats"}


def _short_item(tab: str, v: dict) -> str:
    """The item words for the SEO title and alt text."""
    if tab in _SHORT_ITEMS:
        return _SHORT_ITEMS[tab]
    return _photo_item(v, with_sport=False) if tab == "photos" else v["product"]


_SEO_PARTS = {  # (city, mascot, style) - which parts each tab's SEO title uses; every other tab: city + mascot
    "jerseys": (True, False, False),
    "framed jerseys": (True, False, False),
    "minis": (True, True, True),
}


def seo_title_for(tab: str, v: dict) -> str:
    """At most 70 characters: drop the style, then the mascot, then the city; never the ending."""
    use_city, use_mascot, use_style = _SEO_PARTS.get(tab, (True, True, False))
    parts = {"city": v["city"] if use_city else "", "mascot": v["mascot"] if use_mascot else "",
             "style": v["style"] if use_style else ""}
    ending = f" - {cert_name(v['cert'])} Authentication"
    item = _short_item(tab, v)
    for drop in (None, "style", "mascot", "city"):
        if drop:
            parts[drop] = ""
        text = _join(_name(v), "Autographed", parts["city"], parts["mascot"], parts["style"], item) + ending
        if len(text) <= SEO_MAX:
            break
    return text


def type_for(tab: str, v: dict) -> str:
    """The product Type from the tab, sport and product, or "" when no type on the list fits (the AI picks then)."""
    sport = v["sport"].strip().title()
    if not sport:
        return ""
    for pattern in CHECKIN_TYPE_PATTERNS[tab]:
        for word in TYPE_SPORT_WORDS.get(sport, (sport,)):
            t = pattern.format(sport=word, product=v["product"].strip())
            if t in PRODUCT_TYPES:
                return t
    return ""


def alt_text_for(tab: str, v: dict) -> str:
    mascot = "" if tab in ("jerseys", "framed jerseys") else v["mascot"]
    return _join(_name(v), "Autographed", mascot, _short_item(tab, v))


# Bag tags as the store writes them (525 products in the 10.20 export use these exact tags).
_BAG_TAGS = {"green bag": "GREEN BAG", "gold bag": "GOLD BAG"}


def _sheet_tags(v: dict) -> list[str]:
    """The sheet's own "Tag" column, e.g. "Colts, GREEN BAG"."""
    return [t.strip() for t in v["tags"].split(",") if t.strip()]


def _bag(v: dict) -> str:
    """The Green/Gold column; when it's blank, a bag named in the Tag column."""
    if v["bag"]:
        text = v["bag"].strip().lower()
        return next((tag for word, tag in (("green", "GREEN BAG"), ("gold", "GOLD BAG")) if word in text),
                    v["bag"].strip())
    return next((_BAG_TAGS[t.lower()] for t in _sheet_tags(v) if t.lower() in _BAG_TAGS), "")


def tags_for(tab: str, v: dict) -> str:
    code, bag, league, mascot, ptype = sport_code(v["sport"]), _bag(v), v["league"], v["mascot"], v["player_type"]
    if tab == "jerseys":
        tags = ["Jerseys", ptype, mascot, v["jersey_type"], league, bag, code, "imported"]
    elif tab == "framed jerseys":
        tags = ["Framed Jerseys", ptype, mascot, v["jersey_type"], league, bag, code, "imported"]
    elif tab == "fs-helm":
        # the newer sheet has no rep/auth column: an "Authentic ..." type means an authentic helmet
        rep_auth = v["rep_auth"] or ("Authentic" if "authentic" in v["style"].lower() else "")
        tags = [mascot, rep_auth, league, code, ptype, bag, "imported"]
    elif tab == "minis":
        tags = [mascot, league, ptype, bag, code]
    elif tab == "fb-balls":
        tags = [league, mascot, "imported", ptype, bag, code]
    elif tab in ("bs-balls", "bk-balls", "bats", "bs-helm"):
        kind = _KIND_TAGS.get(tab, v["product"])
        tags = [kind, league, mascot, ptype, bag, code, "imported"]
    elif tab == "photos":
        size = _photo_size(v)
        tags = ["Photos" if size else _photo_item(v, with_sport=False), size, league,
                mascot, ptype, bag, code, "imported"]
    else:  # other
        tags = [league, mascot, ptype, bag, code, "imported"]
    tags = [t for t in tags if t]
    # Then anything else from the sheet's Tag column, once. Its bag was handled above (Green/Gold wins).
    seen = {t.lower() for t in tags}
    for t in _sheet_tags(v):
        if t.lower() not in seen and t.lower() not in _BAG_TAGS:
            tags.append(t)
            seen.add(t.lower())
    return ", ".join(tags)


# ---- One row -> every Shopify column ----

@dataclass
class Built:
    tab: str
    row: int
    player: str
    title: str
    seo_title: str
    product_type: str
    tags: str
    auth: str
    team_for_ai: str
    league: str
    columns: dict[str, str]
    warnings: list[str] = field(default_factory=list)


@dataclass
class Problem:
    tab: str
    row: int
    name: str
    reason: str


def _number(value: str) -> float | None:
    try:
        return float(value.replace("$", "").replace(",", "").strip())
    except ValueError:
        return None


def money(value: str) -> str | None:
    """Money with 2 decimals ("$349.99" -> "349.99"); "" stays ""; None when it isn't a number."""
    if not value.strip():
        return ""
    n = _number(value)
    return None if n is None else f"{n:.2f}"


def whole(value: str) -> str | None:
    """A whole number ("15"); "" stays ""; None when it isn't one."""
    if not value.strip():
        return ""
    n = _number(value)
    return None if n is None or not n.is_integer() else str(int(n))


# Shopify column <- sheet meaning, and how the value is checked.
_MONEY = {"Variant Price": "price", "Variant Compare At Price": "compare", "Cost per item": "cost",
          METAFIELD_WHOLESALE: "ws"}


# Blank in the sheet = a warning on the page (the CSV still gets the row).
_IMPORTANT = (("price", "price"), ("compare", "compare-at price"), ("ws", "wholesale price"), ("cost", "cost"),
              ("inv", "quantity"), ("weight", "weight"))


def build(raw: RawRow) -> Built | Problem:
    v = dict(raw.values)
    name = _name(v)
    if not (v["first"] and v["last"]):
        return Problem(raw.tab, raw.row, name, "no first or last name")
    if not v["cert"]:
        return Problem(raw.tab, raw.row, name, "no cert")
    if raw.tab == "other" and not v["product"]:
        return Problem(raw.tab, raw.row, name, "no product; the title on this tab is built from it")

    warnings = []
    if not v["mascot"] and v["city"]:      # no team at all (a HOF ball, a movie item) is fine
        v["mascot"] = teams.mascot_for(v["league"], v["city"])
        if not v["mascot"]:
            warnings.append(f"mascot not found for {v['city']} ({v['league'] or 'no league'}); "
                            "left out of the title, tags and Team")

    title, seo = title_for(raw.tab, v), seo_title_for(raw.tab, v)
    cert = cert_name(v["cert"])
    auth = cert if cert in AUTHENTICITY_VALUES else ""
    if not auth:
        warnings.append(f"cert {cert} isn't one of {', '.join(AUTHENTICITY_VALUES)}; Authenticity left blank")
    ncaa = _is_ncaa(v)
    team_for_ai = _join(v["city"], v["mascot"]) if v["mascot"] else ""
    tags = tags_for(raw.tab, v)
    product_type = type_for(raw.tab, v)
    missing = [label for meaning, label in _IMPORTANT if not v[meaning].strip()]
    if missing:
        warnings.append("missing " + ", ".join(missing))

    columns = {
        **CHECKIN_FIXED_VALUES,
        "Title": title,
        "Type": product_type,
        "Tags": tags,
        "Variant SKU": v["sku"],
        "Variant Barcodes": v["upc"],
        "Image Alt Text": alt_text_for(raw.tab, v),
        "SEO Title": seo,
        METAFIELD_AUTHENTICITY: auth,
        METAFIELD_LEAGUE: v["league"],
        METAFIELD_PLAYER: name,
        METAFIELD_SPORT: sport_value(v["sport"], "", ""),
        METAFIELD_TEAM: "" if ncaa else team_for_ai,
    }
    for column, meaning in _MONEY.items():
        value = money(v[meaning])
        if value is None:
            warnings.append(f"{meaning} \"{v[meaning]}\" isn't a number; left blank")
        columns[column] = value or ""
    qty = whole(v["inv"])
    if qty is None:
        warnings.append(f"inv \"{v['inv']}\" isn't a whole number; left blank")
    columns["Variant Inventory Qty"] = qty or ""
    weight = _number(v["weight"]) if v["weight"] else None
    if v["weight"] and weight is None:
        warnings.append(f"weight \"{v['weight']}\" isn't a number; Variant Grams left blank")
    grams = 28 * weight if weight is not None else None
    columns["Variant Grams"] = "" if grams is None else (str(int(grams)) if grams.is_integer() else f"{grams:g}")

    return Built(raw.tab, raw.row, name, title, seo, product_type, tags, cert, team_for_ai, v["league"],
                 columns, warnings)
