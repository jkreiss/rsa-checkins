"""Builds a small check-in workbook shaped like "Football checkin sheet.xlsx"."""
from pathlib import Path

import openpyxl

# Headers copied from the real workbook (spelling and stray spaces included).
HEADERS = {
    "jerseys": ["sport", "league", "product", "type", "model", "inv", "first-name", "last-name", "team",
                "mascot", "color", "inscription", "desc", "player-type", "cert", "class", "Green/Gold",
                "sku", "upc", "weight", "cost", "price", "compare", "WS", "Tag"],
    "fs-helm": ["date", "sport", "league", "product", "rep/auth", "model", "type", "inv", "first-name",
                "last-name", "team", "mascot", "color", "inscription", "desc", "player-type", "cert", "class",
                "Green/Gold", "sku", "upc", "weight", "cost", "price", "compare", "WS ", "Tag"],
    "minis": ["date", "sport", "category1", "category2", "category3", "product", "type", "inv", "first-name",
              "last-name", "team", "mascot", "color", "inscription", "desc", "player-type", "cert", "class",
              "Green/Gold", "sku", "upc", "weight", "cost", "price", "compare", "WS price", "Tag"],
    "fb-balls": ["date", "sport", "category1", "category2", "category3", "product", "type", "inv",
                 "first-name", "last-name", "team", "mascot", "color", "inscription", "desc", "player-type",
                 "cert", "green/gold", "class", "sku", "upc", "weight", "cost", "price", "compare", "Ws ", "Tag"],
}

_JERSEY = {"sport": "Football", "league": "NFL", "product": "Jersey", "type": "Custom", "weight": 32,
           "class": "Witnessed"}
ROWS = {
    "jerseys": [
        {**_JERSEY, "sport": "Hockey", "league": "NHL", "inv": 10, "first-name": "Philipp",
         "last-name": "Grubauer", "team": "Washington", "mascot": "#NAME?", "color": "White",
         "cert": "Beckett", "cost": 1, "price": 2, "compare": 4, "WS": "x"},
        {**_JERSEY, "type": "Authentic", "model": "Mitchell & Ness", "inv": 15, "first-name": "Keenan",
         "last-name": "Allen", "team": "Indianapolis", "mascot": "Colts", "color": "White",
         "player-type": "Current", "cert": "JSA", "Green/Gold": "Green Bag", "cost": 150,
         "price": "$349.99", "compare": 400, "WS": 200},
        {**_JERSEY, "model": "Throwback", "inv": 80, "first-name": "Keenan", "last-name": "Allen",
         "team": "Indianapolis", "mascot": "Colts", "color": "Blue", "player-type": "Current", "cert": "JSA",
         "Tag": "Colts, GREEN BAG"},
        {**_JERSEY, "inv": 5, "first-name": "Anthony", "last-name": "Munoz", "team": "Cincinnati",
         "mascot": "Bengals", "color": "Black", "inscription": "HOF 98", "player-type": "HOF", "cert": "JSA"},
        {**_JERSEY, "league": "NCAA", "inv": 9, "first-name": "Alvin", "last-name": "Kamara",
         "team": "Tennessee", "mascot": "Volunteers", "color": "Black", "cert": "Beckett"},
        {**_JERSEY, "inv": 8, "first-name": "Ron", "last-name": "Jaworski", "team": "Philadelphia",
         "mascot": "#REF!", "color": "Green", "cert": "JSA"},
    ],
    "fs-helm": [
        {"date": "sample", "sport": "Football", "league": "NFL", "product": "Full-Size Helmets",
         "rep/auth": "Authentic", "inv": 60, "first-name": "Sam", "last-name": "Sample", "cert": "JSA",
         "WS ": "x"},
        {"sport": "Football", "league": "NFL", "product": "Full-Size Helmets", "rep/auth": "Authentic",
         "model": "Speedflex", "type": "Eclipse", "inv": 1, "first-name": "Bob", "last-name": "Griese",
         "team": "Miami", "mascot": "Dolphins", "color": "Black", "player-type": "HOF", "cert": "JSA",
         "weight": 128},
    ],
    "minis": [
        {"date": "sample", "sport": "Football", "category1": "NFL", "product": "Mini Helmets", "inv": 60,
         "first-name": "Sam", "last-name": "Sample", "cert": "JSA"},
        {"sport": "Football", "category1": "NFL", "product": "Mini Helmets", "type": "Throwback Gold",
         "inv": 1, "first-name": "Terry", "last-name": "Bradshaw", "team": "Pittsburgh", "mascot": "Steelers",
         "color": "Yellow", "cert": "Beckett", "weight": 32, "cost": 95, "price": 199.99, "compare": 250},
        {"sport": "Football", "category1": "NFL", "product": "Mini Helmets", "type": "Speed", "inv": 24,
         "first-name": "LeGarrette", "last-name": "Blount ", "team": "Tampa Bay", "mascot": "#NAME?",
         "color": "Brown", "cert": "JSA", "weight": 32, "cost": 34, "price": 69.98999999999999,
         "compare": 120, "WS price": 54},
    ],
    "fb-balls": [
        {"date": "sample", "sport": "Football", "category1": "NFL", "product": "Footballs", "type": "Logo",
         "inv": 48, "first-name": "Maxx", "last-name": "Crosby", "team": "Oakland", "mascot": "Raiders",
         "cert": "JSA", "green/gold": "Gold Bag", "Ws ": "x"},
        {"sport": "Football", "category1": "NCAA", "product": "Footballs", "type": "Logo", "inv": 3,
         "first-name": "Devonta", "last-name": "Smith", "team": "Alabama", "mascot": "Crimson Tide",
         "cert": "Beckett", "weight": 32, "cost": 52, "price": 199.99, "compare": 250},
        {"sport": "Football", "category1": "NFL", "product": "Footballs", "type": "The Duke", "inv": 1,
         "first-name": "Jason", "last-name": "Kelce", "team": "Philadelphia", "mascot": "Eagles",
         "cert": "JSA", "weight": 32, "cost": 141, "price": 299.99, "compare": 350, "Ws ": 180},
    ],
}


def make_workbook(path: Path, extra: dict[str, list[dict]] | None = None) -> Path:
    """Write the four tabs: header, entry rows (+ extra), a blank row, then an example block."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for tab, headers in HEADERS.items():
        ws = wb.create_sheet(tab)
        ws.append(headers)
        for row in ROWS[tab] + (extra or {}).get(tab, []):
            ws.append([row.get(h) for h in headers])
        ws.append([])
        ws.append([None, "Title", "Body (HTML)", "Vendor"])
        ws.append([None, "Example Title - JSA", "SCRIPT", "RSA", "x", "y", "z", "Jersey", "Example", "Name"])
    wb.save(path)
    return Path(path)


# ---------- the newer layout ("Check In Sheet.xlsx", 2026-11): 13 tabs, league under "category1" ----------

def _new_headers(first="date", ws="listed", player_type=True, tag=True, cat2="category2"):
    h = [first, "sport", "category1", cat2, "category3", "product", "type", "inv", "first-name", "last-name",
         "team", "mascot", "color", "inscription", "desc", "player-type", "cert", "class", "sku", "upc", "weight",
         "cost", "price", "compare", ws, "Tag"]
    if not player_type:
        h.remove("player-type")
    if not tag:
        h.remove("Tag")
    return h


NEW_HEADERS = {
    "jerseys": _new_headers(first="c", ws="WS"),
    "fs-helm": _new_headers(ws="WS "),
    "minis": _new_headers(ws="WS price", cat2="category12"),
    "fb-balls": _new_headers(ws="Ws "),
    "bs-balls": _new_headers(),
    "bats": _new_headers(),
    "bs-helm": _new_headers(tag=False),
    "bk-balls": _new_headers(tag=False),
    "framed jerseys": _new_headers(player_type=False, tag=False),
    "photos": _new_headers(first="b", player_type=False, tag=False),
    "other": _new_headers(player_type=False, tag=False),
    "cnsmt": _new_headers(player_type=False, tag=False),
    "CNGS": _new_headers(player_type=False, tag=False),
}

_PRICED = {"cost": 20, "price": 49.99, "compare": 70, "weight": 16, "inv": 1}
NEW_ROWS = {
    "jerseys": [
        {"c": "sample", "sport": "Hockey", "category1": "NHL", "product": "Jerseys", "type": "Custom", "inv": 10,
         "first-name": "Philipp", "last-name": "Grubauer", "team": "Washington", "mascot": "#NAME?",
         "color": "White", "cert": "Beckett", "WS": "x"},
        {"sport": "Football", "category1": "NFL", "product": "Jerseys", "type": "Custom", "first-name": "Terance",
         "last-name": "Mathis", "team": "Atlanta", "mascot": "Falcons", "color": "White", "desc": "Black Numbers",
         "cert": "JSA", "class": "Witnessed", **_PRICED, "WS": 30},
        {"sport": "Football", "category1": "NFL", "product": "Jerseys", "type": "Custom", "first-name": "Terance",
         "last-name": "Mathis", "team": "Atlanta", "mascot": "Falcons", "color": "White", "desc": "Red Numbers",
         "cert": "JSA", **_PRICED, "WS": 30},
        {"sport": "Football", "category1": "NCAA", "product": "Jerseys", "type": "Custom", "first-name": "Jadeveon",
         "last-name": "Clowney", "team": "South Carolina", "mascot": "Gamecocks", "color": "Red", "cert": "JSA",
         **_PRICED, "WS": 30, "Tag": "NCAA"},
    ],
    "bs-balls": [
        {"date": "sample", "sport": "Baseball", "category1": "MLB", "product": "Baseballs", "type": "OML",
         "inv": 23, "first-name": "Ivan", "last-name": "Rodriguez", "cert": "JSA", "listed": "x"},
        {"sport": "Baseball", "category1": "MLB", "product": "Baseballs", "type": "OML", "inv": 1,
         "first-name": "Marcus", "last-name": "Semien", "team": "Texas", "mascot": "Rangers",
         "inscription": "23 WS Champs", "desc": "World Series 2023 Baseball", "player-type": "Current",
         "cert": "Beckett", "weight": 16, "cost": 25, "Tag": "Rangers, GREEN BAG"},
        {"sport": "Baseball", "category1": "MLB", "product": "Baseballs", "type": "ONL", "inv": 1,
         "first-name": "Dick", "last-name": "Williams", "player-type": "HOF", "cert": "JSA", "weight": 16,
         "cost": 18},
    ],
    "bats": [
        {"sport": "Baseball", "category1": "MLB", "product": "Bats", "type": "Louisville Slugger", "inv": 1,
         "first-name": "Yordan", "last-name": "Alvarez", "team": "Houston", "mascot": "Astros", "color": "Black",
         "inscription": "22 WS Winning 3 Run HR", "cert": "Beckett", "weight": 48, "cost": 118, "price": 299.99,
         "compare": 350, "listed": 200, "Tag": "Astros, GOLD BAG"},
    ],
    "bs-helm": [
        {"sport": "Baseball", "category1": "MLB", "product": "Souvenir Helmets", "first-name": "Andre",
         "last-name": "Dawson", "team": "Chicago", "mascot": "Cubs", "cert": "JSA", **_PRICED, "listed": 35},
        {"sport": "Baseball", "category1": "MLB", "product": "Replica Helmets", "first-name": "Fernando",
         "last-name": "Tatis", "team": "San Diego", "mascot": "#NAME?", "inscription": "El Nino",
         "cert": "Beckett", **_PRICED, "listed": 35},
    ],
    "bk-balls": [
        {"sport": "Basketball", "category1": "NBA", "product": "Basketballs", "type": "Signature Series",
         "first-name": "John", "last-name": "Wall", "team": "Washington", "mascot": "#NAME?",
         "desc": "Wizards Logo", "cert": "JSA", **_PRICED, "listed": 35},
    ],
    "framed jerseys": [
        {"sport": "Hockey", "category1": "NHL", "product": "Jerseys", "type": "Custom", "first-name": "Philipp",
         "last-name": "Grubauer", "team": "Washington", "mascot": "Capitals", "color": "White", "cert": "Beckett",
         **_PRICED, "listed": 35},
    ],
    "photos": [
        {"sport": "Baseball", "category1": "MLB", "product": "Photos", "type": "8x10", "first-name": "Bobby",
         "last-name": "Cox", "team": "Atlanta", "mascot": "#NAME?", "inscription": "HOF 2014", "desc": "Fielding",
         "cert": "JSA", **_PRICED, "listed": 35},
        {"sport": "Baseball", "category1": "MLB", "product": "Other Items", "type": "Postcard",
         "first-name": "Trevor", "last-name": "Hoffman", "desc": "Hall of Fame", "cert": "JSA", **_PRICED,
         "listed": 35},
    ],
    "other": [
        {"sport": "Hockey", "category1": "NHL", "product": "Funko", "first-name": "Bobby", "last-name": "Hull",
         "team": "Chicago", "mascot": "Blackhawks", "cert": "Beckett", **_PRICED, "listed": 35},
        {"sport": "Entertainment", "product": "Caddyshack Flag", "first-name": "Chevy", "last-name": "Chase",
         "color": "White", "cert": "Beckett", **_PRICED, "weight": "MANUAL", "listed": 35},
        {"sport": "Hockey", "category1": "NHL", "product": "Puck", "first-name": "Bryan", "last-name": "Trottier",
         "team": "New York", "mascot": "Islanders", "inscription": "HOF 97", "cert": "JSA", **_PRICED,
         "listed": 35},
    ],
    "cnsmt": [
        {"sport": "Football", "category1": "NFL", "product": "Funko", "first-name": "Michael", "last-name": "Irvin",
         "team": "Dallas", "mascot": "Cowboys", "cert": "Beckett", **_PRICED, "listed": 35},
    ],
    "CNGS": [
        {"sport": "Football", "category1": "NFL", "product": "Jersey", "first-name": "DK", "last-name": "Metcalf",
         "team": "Seattle", "mascot": "Seahawks", "color": "Blue", "desc": "different sig", "cert": "JSA",
         **_PRICED, "listed": 35},
    ],
}


def make_new_workbook(path: Path) -> Path:
    """The newer 13-tab layout plus its "ref" tab; no example block under the entries."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for tab, headers in NEW_HEADERS.items():
        ws = wb.create_sheet(tab)
        ws.append(headers)
        for row in NEW_ROWS.get(tab, []):
            ws.append([row.get(h) for h in headers])
    wb.create_sheet("ref").append(["id", "league", "city", "team"])
    wb.save(path)
    return Path(path)
