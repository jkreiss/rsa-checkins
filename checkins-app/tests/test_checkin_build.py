import pytest

from rsa_checkins import teams
from rsa_checkins.checkin_build import (alt_text_for, cert_name, seo_title_for, sport_code, tags_for,
                                        title_for)
from rsa_checkins.checkin_sheet import MEANINGS


def _v(**kw):
    return {**{m: "" for m in MEANINGS}, "sport": "Football", "league": "NFL", **kw}


KEENAN_AUTH = _v(jersey_type="Authentic", model="Mitchell & Ness", first="Keenan", last="Allen",
                 city="Indianapolis", mascot="Colts", color="White", player_type="Current", cert="JSA",
                 bag="Green Bag")
KEENAN_CUSTOM = _v(jersey_type="Custom", model="Throwback", first="Keenan", last="Allen", city="Indianapolis",
                   mascot="Colts", color="Blue", player_type="Current", cert="JSA")
MUNOZ = _v(jersey_type="Custom", first="Anthony", last="Munoz", city="Cincinnati", mascot="Bengals",
           color="Black", inscription="HOF 98", player_type="HOF", cert="JSA")
KAMARA = _v(jersey_type="Custom", league="NCAA", first="Alvin", last="Kamara", city="Tennessee",
            mascot="Volunteers", color="Black", cert="Beckett")
GRIESE = _v(rep_auth="Authentic", model="Speedflex", style="Eclipse", first="Bob", last="Griese", city="Miami",
            mascot="Dolphins", color="Black", player_type="HOF", cert="JSA")
BRADSHAW = _v(style="Throwback Gold", first="Terry", last="Bradshaw", city="Pittsburgh", mascot="Steelers",
              color="Yellow", cert="Beckett")
CROSBY = _v(style="Logo", first="Maxx", last="Crosby", city="Oakland", mascot="Raiders", cert="JSA",
            bag="Gold Bag")
DEVONTA = _v(league="NCAA", style="Logo", first="Devonta", last="Smith", city="Alabama", mascot="Crimson Tide",
             cert="Beckett")
KELCE = _v(style="The Duke", first="Jason", last="Kelce", city="Philadelphia", mascot="Eagles", cert="JSA",
           inscription="Hungry Dogs")


def test_jersey_titles():
    assert title_for("jerseys", KEENAN_AUTH) == \
        "Keenan Allen Autographed Indianapolis Colts Authentic NFL White Mitchell & Ness Jersey - JSA"
    assert title_for("jerseys", KEENAN_CUSTOM) == \
        "Keenan Allen Autographed Indianapolis Colts Custom NFL Blue Throwback Jersey - JSA"
    assert title_for("jerseys", MUNOZ) == \
        "Anthony Munoz Autographed Cincinnati Bengals Custom NFL Black Jersey HOF 98 Inscription - JSA"
    assert title_for("jerseys", KAMARA) == "Alvin Kamara Autographed College Volunteers Custom NCAA Black Jersey - Beckett"
    hockey = _v(sport="Hockey", league="NHL", jersey_type="Custom", first="Philipp", last="Grubauer",
                city="Washington", color="White", cert="Beckett")
    assert title_for("jerseys", hockey) == "Philipp Grubauer Autographed Washington Custom NHL White Hockey Jersey - Beckett"
    showbiz = _v(sport="Entertainment", jersey_type="Custom", first="Andre", last="Reed", city="Buffalo",
                 color="Red", cert="JSA")
    assert title_for("jerseys", showbiz) == "Andre Reed Autographed Buffalo Custom NFL Red Jersey - JSA"


def test_other_tab_titles():
    assert title_for("fs-helm", GRIESE) == \
        "Bob Griese Autographed Miami Dolphins NFL Speedflex Eclipse Authentic Football Helmet - JSA"
    assert title_for("minis", BRADSHAW) == \
        "Terry Bradshaw Autographed Pittsburgh Steelers Throwback Gold Mini Helmet - Beckett"
    assert title_for("fb-balls", CROSBY) == "Maxx Crosby Autographed Oakland Raiders NFL Logo Football - JSA"
    assert title_for("fb-balls", DEVONTA) == "Devonta Smith Autographed Alabama Crimson Tide Logo Football - Beckett"
    assert title_for("fb-balls", KELCE) == \
        "Jason Kelce Autographed Philadelphia Eagles NFL The Duke Football Hungry Dogs Inscribed - JSA"


def test_helmet_title_with_inscription_matches_the_sheet():
    kamara = _v(league="NCAA", rep_auth="Replica", model="Speed", first="Alvin", last="Kamara", city="Tennessee",
                mascot="Volunteers", inscription="6 TDs", cert="Beckett")
    assert title_for("fs-helm", kamara) == \
        "Alvin Kamara Autographed Tennessee Volunteers Speed Replica Football Helmet 6 TDs Inscription - Beckett"


def test_seo_titles():
    assert seo_title_for("jerseys", KEENAN_AUTH) == "Keenan Allen Autographed Indianapolis Jersey - JSA Authentication"
    assert seo_title_for("fs-helm", GRIESE) == "Bob Griese Autographed Miami Dolphins Helmet - JSA Authentication"
    assert seo_title_for("fb-balls", CROSBY) == "Maxx Crosby Autographed Oakland Raiders Football - JSA Authentication"
    assert seo_title_for("minis", BRADSHAW) == "Terry Bradshaw Autographed Mini Helmet - Beckett Authentication"
    long = _v(first="Bartholomew-Maximilian", last="Featherstonehaugh-Wolfeschlegelsteinhausen",
              city="Jacksonville", mascot="Jaguars", cert="JSA")
    assert seo_title_for("fb-balls", long).endswith(" Football - JSA Authentication")


def test_seo_titles_fit_70_characters():
    for tab, v in [("jerseys", KEENAN_AUTH), ("fs-helm", GRIESE), ("minis", BRADSHAW), ("fb-balls", DEVONTA)]:
        assert len(seo_title_for(tab, v)) <= 70


def test_alt_text():
    assert alt_text_for("jerseys", KEENAN_AUTH) == "Keenan Allen Autographed Jersey"
    assert alt_text_for("fs-helm", GRIESE) == "Bob Griese Autographed Dolphins Helmet"
    assert alt_text_for("minis", BRADSHAW) == "Terry Bradshaw Autographed Steelers Mini Helmet"
    assert alt_text_for("fb-balls", CROSBY) == "Maxx Crosby Autographed Raiders Football"


def test_tags():
    assert tags_for("jerseys", KEENAN_AUTH) == "Jerseys, Current, Colts, Authentic, NFL, GREEN BAG, FB, imported"
    assert tags_for("jerseys", {**KEENAN_CUSTOM, "model": ""}) == "Jerseys, Current, Colts, Custom, NFL, FB, imported"
    assert tags_for("fs-helm", GRIESE) == "Dolphins, Authentic, NFL, FB, HOF, imported"
    assert tags_for("minis", BRADSHAW) == "Steelers, NFL, FB"
    assert tags_for("fb-balls", CROSBY) == "NFL, Raiders, imported, GOLD BAG, FB"
    baseball = tags_for("fs-helm", {**GRIESE, "sport": "Baseball"}).split(", ")
    assert "BS" in baseball and "FB" not in baseball


def test_bag_from_the_tag_column_when_green_gold_is_blank():
    bo = _v(jersey_type="Custom", first="Bo", last="Jackson", city="Los Angeles", mascot="Raiders", cert="Beckett",
            tags="GOLD BAG, Raiders")
    assert tags_for("jerseys", bo) == "Jerseys, Raiders, Custom, NFL, GOLD BAG, FB, imported"
    bradshaw = {**BRADSHAW, "tags": "Steelers, gold bag"}
    assert tags_for("minis", bradshaw) == "Steelers, NFL, GOLD BAG, FB"


def test_green_gold_column_wins_over_the_tag_column():
    keenan = {**KEENAN_AUTH, "tags": "Colts, GOLD BAG"}           # Green/Gold says Green Bag
    tags = tags_for("jerseys", keenan).split(", ")
    assert "GREEN BAG" in tags and "GOLD BAG" not in tags


def test_other_sheet_tags_are_added_once():
    keenan = {**KEENAN_AUTH, "tags": "Colts, GREEN BAG, Rookie, nfl,  , Pro Bowl"}
    assert tags_for("jerseys", keenan) == \
        "Jerseys, Current, Colts, Authentic, NFL, GREEN BAG, FB, imported, Rookie, Pro Bowl"


@pytest.mark.parametrize("sport,code", [("Football", "FB"), ("baseball", "BS"), ("Hockey", "HK"),
                                        ("Entertainment", ""), ("", "")])
def test_sport_code(sport, code):
    assert sport_code(sport) == code


def test_mascot_for():
    assert teams.mascot_for("NFL", "Pittsburgh") == "Steelers"
    assert teams.mascot_for("nfl", "tampa bay") == "Buccaneers"
    assert teams.mascot_for("NFL", "New York") == ""
    assert teams.mascot_for("NCAA", "Tennessee") == ""


def test_cert_name():
    assert cert_name("jsa") == "JSA"
    assert cert_name("Beckett") == "Beckett"
    assert cert_name("SGC") == "SGC"


# ---- Task 3: one row -> every Shopify column ----

from rsa_checkins.checkin_build import Built, Problem, build, money, type_for, whole  # noqa: E402
from rsa_checkins.rules import PRODUCT_TYPES  # noqa: E402
from rsa_checkins.checkin_sheet import RawRow, read_workbook  # noqa: E402
from rsa_checkins.config import (METAFIELD_AUTHENTICITY, METAFIELD_LEAGUE, METAFIELD_PLAYER,  # noqa: E402
                                 METAFIELD_SPORT, METAFIELD_TEAM, METAFIELD_WHOLESALE, TEMPLATE_COLUMNS)
from checkin_fixture import make_workbook  # noqa: E402


@pytest.fixture
def sheet(tmp_path):
    return read_workbook(make_workbook(tmp_path / "c.xlsx")).rows


def _row(sheet, last, **match):
    return next(r for r in sheet if r.values["last"] == last and all(r.values[k] == v for k, v in match.items()))


def test_template_columns():
    assert len(TEMPLATE_COLUMNS) == 88
    assert TEMPLATE_COLUMNS[0] == "Handle"
    assert TEMPLATE_COLUMNS.index(METAFIELD_WHOLESALE) == TEMPLATE_COLUMNS.index("Text (product.metafields.custom.text)") + 1
    assert "Option1 Name" in TEMPLATE_COLUMNS and "Variant Barcodes" in TEMPLATE_COLUMNS


def test_build_keenan_authentic(sheet):
    b = build(_row(sheet, "Allen", jersey_type="Authentic"))
    assert isinstance(b, Built)
    c = b.columns
    assert c["Title"] == "Keenan Allen Autographed Indianapolis Colts Authentic NFL White Mitchell & Ness Jersey - JSA"
    assert (c["Vendor"], c["Published"], c["Status"]) == ("RSA", "FALSE", "draft")
    assert c["Type"] == "Autographed Football Jerseys"
    assert c["Variant Price"] == "349.99"
    assert c["Variant Compare At Price"] == "400.00"
    assert c["Cost per item"] == "150.00"
    assert c[METAFIELD_WHOLESALE] == "200.00"
    assert c["Variant Inventory Qty"] == "15"
    assert c["Variant Grams"] == "896"
    assert c["Variant Weight Unit"] == "oz"
    assert c["Tags"] == "Jerseys, Current, Colts, Authentic, NFL, GREEN BAG, FB, imported"
    assert c["SEO Title"] == "Keenan Allen Autographed Indianapolis Jersey - JSA Authentication"
    assert c["Image Alt Text"] == "Keenan Allen Autographed Jersey"
    assert (c[METAFIELD_AUTHENTICITY], c[METAFIELD_LEAGUE], c[METAFIELD_PLAYER], c[METAFIELD_SPORT],
            c[METAFIELD_TEAM]) == ("JSA", "NFL", "Keenan Allen", "Football", "Indianapolis Colts")
    assert (c["Option1 Name"], c["Option1 Value"]) == ("Title", "Default Title")
    assert c["Product Category"] == "Arts & Entertainment > Hobbies & Creative Arts > Collectibles > Autographs"
    assert "Handle" not in c and "Body (HTML)" not in c
    assert set(c) <= set(TEMPLATE_COLUMNS)
    assert b.warnings == []
    assert (b.auth, b.player, b.seo_title) == ("JSA", "Keenan Allen", c["SEO Title"])


def test_product_types_list_is_clean():
    assert len(PRODUCT_TYPES) == 59 and len(set(PRODUCT_TYPES)) == 59
    for added in ("Framed Basketball Jerseys", "Framed Hockey Jerseys", "Framed Soccer Jerseys",
                  "Autographed Hockey Collectibles", "Autographed Soccer Collectibles",
                  "Autographed Baseball Replica Helmets"):      # added 2026-11-03 (owner)
        assert added in PRODUCT_TYPES
    assert all(t and t.strip() == t for t in PRODUCT_TYPES)
    assert "Autographed Movie Memorabilia" in PRODUCT_TYPES
    assert "Autographed Movie Memorbilia" not in PRODUCT_TYPES


@pytest.mark.parametrize("tab, sport, expected", [
    ("jerseys", "Football", "Autographed Football Jerseys"),
    ("jerseys", "hockey", "Autographed Hockey Jerseys"),
    ("jerseys", "Entertainment", "Autographed Entertainment Jerseys"),
    ("fs-helm", "Football", "Autographed Football Full-Size Helmets"),
    ("minis", "Football", "Autographed Football Mini Helmets"),
    ("minis", "Baseball", "Autographed Baseball Mini Helmets"),
    ("fb-balls", "Football", "Autographed Footballs"),
    ("fs-helm", "Baseball", ""),      # no "Autographed Baseball Full-Size Helmets" on the list: the AI picks
    ("fb-balls", "Basketball", "Autographed Basketballs"),
    ("fb-balls", "Soccer", "Autographed Soccer Balls"),
    ("fb-balls", "Hockey", ""),
    ("jerseys", "", ""),
])
def test_type_for(tab, sport, expected):
    assert type_for(tab, _v(sport=sport)) == expected


def test_build_other_tabs_get_type(sheet):
    b = build(_row(sheet, "Griese"))
    c = b.columns
    assert c["Type"] == b.product_type == "Autographed Football Full-Size Helmets"
    assert build(_row(sheet, "Bradshaw")).columns["Type"] == "Autographed Football Mini Helmets"
    assert build(_row(sheet, "Kelce")).columns["Type"] == "Autographed Footballs"
    assert c[METAFIELD_SPORT] == "Football"
    assert c[METAFIELD_TEAM] == "Miami Dolphins"
    assert c["Variant Grams"] == "3584"


def test_ncaa_team_blank(sheet):
    b = build(_row(sheet, "Kamara"))
    assert b.columns[METAFIELD_TEAM] == ""
    assert b.columns[METAFIELD_LEAGUE] == "NCAA"
    assert b.team_for_ai == "Tennessee Volunteers"


def test_mascot_looked_up(sheet):
    jaws = build(_row(sheet, "Jaworski"))
    assert jaws.columns[METAFIELD_TEAM] == "Philadelphia Eagles"
    assert not any("mascot" in w for w in jaws.warnings)
    assert "Eagles" in jaws.columns["Tags"]
    blount = build(_row(sheet, "Blount"))
    assert blount.columns[METAFIELD_TEAM] == "Tampa Bay Buccaneers"
    assert blount.columns["Variant Price"] == "69.99"


def _raw(tab="jerseys", **kw):
    base = dict(jersey_type="Custom", first="Kevin", last="Mawae", city="Philadelphia", cert="JSA")
    return RawRow(tab, 9, _v(**{**base, **kw}))


def test_mascot_not_found_warns():
    b = build(_raw(city="New York"))
    assert isinstance(b, Built)
    assert b.columns[METAFIELD_TEAM] == ""
    assert any("mascot" in w for w in b.warnings)


def test_bad_numbers_warn():
    b = build(_raw(mascot="Eagles", price="call", inv="1.5"))
    assert b.columns["Variant Price"] == ""
    assert b.columns["Variant Inventory Qty"] == ""
    assert any("price" in w for w in b.warnings)
    assert any("inv" in w for w in b.warnings)


def test_authenticity_limited():
    b = build(_raw(mascot="Eagles", cert="SGC"))
    assert b.columns[METAFIELD_AUTHENTICITY] == ""
    assert b.columns["Title"].endswith("- SGC")
    assert any("SGC" in w for w in b.warnings)


def test_problems():
    for raw, word in [(_raw(first=""), "name"), (_raw(cert=""), "cert")]:
        p = build(raw)
        assert isinstance(p, Problem), raw
        assert word in p.reason
        assert (p.tab, p.row) == ("jerseys", 9)


@pytest.mark.parametrize("jersey_type,body", [
    ("Nike Replica", "Buffalo Bills Nike Replica NFL White Jersey"),
    ("On Field Authentic", "Buffalo Bills On Field Authentic NFL White Jersey"),
    ("Nike Engineered Authentic", "Buffalo Bills Nike Engineered Authentic NFL White Jersey"),
    ("Replica", "Buffalo Bills Replica NFL White Jersey"),
    ("Signed Photo", "Buffalo Bills Signed Photo NFL White Jersey"),
    ("Custom", "Buffalo Bills Custom NFL White Jersey"),
    ("Authentic", "Buffalo Bills Authentic NFL White Jersey"),
    ("", "Buffalo Bills NFL White Jersey"),
])
def test_jersey_type_goes_in_the_title(jersey_type, body):
    v = _v(jersey_type=jersey_type, first="Jim", last="Kelly", city="Buffalo", mascot="Bills", color="White",
           cert="JSA")
    assert title_for("jerseys", v) == f"Jim Kelly Autographed {body} - JSA"


@pytest.mark.parametrize("jersey_type", ["Replica", "Signed Photo", "Nike Replica"])
def test_any_jersey_type_builds(jersey_type):
    b = build(_raw(jersey_type=jersey_type, mascot="Eagles"))
    assert not isinstance(b, Problem)
    assert jersey_type in b.title
    assert jersey_type in b.columns["Tags"].split(", ")
    assert "Authentic" not in b.title and "Custom" not in b.title
    assert "Authentic" not in b.columns["Tags"].split(", ")
    assert "Custom" not in b.columns["Tags"].split(", ")


@pytest.mark.parametrize("value,out", [("$349.99", "349.99"), ("69.98999999999999", "69.99"),
                                       ("1,200", "1200.00"), ("", ""), ("x", None)])
def test_money(value, out):
    assert money(value) == out


@pytest.mark.parametrize("value,out", [("15", "15"), ("", ""), ("1.5", None), ("ten", None)])
def test_whole(value, out):
    assert whole(value) == out


# ---------- the newer 13-tab layout ----------

from checkin_fixture import make_new_workbook  # noqa: E402


@pytest.fixture
def new_built(tmp_path):
    out = {}
    for raw in read_workbook(make_new_workbook(tmp_path / "n.xlsx")).rows:
        key = raw.values["last"] + ("/" + raw.values["desc"] if raw.values["last"] == "Mathis" else "")
        out[key] = build(raw)
    return out


def test_new_layout_titles(new_built):
    titles = {k: b.title for k, b in new_built.items()}
    assert titles == {
        "Mathis/Black Numbers": "Terance Mathis Autographed Atlanta Falcons Custom NFL White Black Numbers Jersey - JSA",
        "Mathis/Red Numbers": "Terance Mathis Autographed Atlanta Falcons Custom NFL White Red Numbers Jersey - JSA",
        "Clowney": "Jadeveon Clowney Autographed College Gamecocks Custom NCAA Red Jersey - JSA",
        "Semien": "Marcus Semien Autographed Texas Rangers Rawlings Official MLB World Series 2023 Baseball "
                  "23 WS Champs Inscription - Beckett",
        "Williams": "Dick Williams Autographed Official National League Baseball - JSA",
        "Alvarez": "Yordan Alvarez Autographed Houston Astros Louisville Slugger Official MLB Black Baseball Bat "
                   "22 WS Winning 3 Run HR Inscription - Beckett",
        "Dawson": "Andre Dawson Autographed Chicago Cubs Souvenir MLB Baseball Batting Helmet - JSA",
        "Tatis": "Fernando Tatis Autographed San Diego Padres Replica MLB Baseball Batting Helmet "
                 "El Nino Inscription - Beckett",
        "Wall": "John Wall Autographed Washington Wizards NBA Signature Series Wizards Logo Basketball - JSA",
        "Grubauer": "Philipp Grubauer Autographed Washington Capitals Custom NHL White Framed Jersey - Beckett",
        "Cox": "Bobby Cox Autographed Atlanta Braves Fielding Baseball 8x10 Photo HOF 2014 Inscription - JSA",
        "Hoffman": "Trevor Hoffman Autographed Hall of Fame Postcard - JSA",
        "Hull": "Bobby Hull Autographed Chicago Blackhawks Funko - Beckett",
        "Chase": "Chevy Chase Autographed White Caddyshack Flag - Beckett",
        "Trottier": "Bryan Trottier Autographed New York Islanders Puck HOF 97 Inscription - JSA",
    }


def test_new_layout_types(new_built):
    types = {k: b.product_type for k, b in new_built.items()}
    assert types == {
        "Mathis/Black Numbers": "Autographed Football Jerseys", "Mathis/Red Numbers": "Autographed Football Jerseys",
        "Clowney": "Autographed Football Jerseys", "Semien": "Autographed Baseballs",
        "Williams": "Autographed Baseballs", "Alvarez": "Autographed Baseball Bats",
        "Dawson": "Autographed Baseball Souvenir Helmets", "Tatis": "Autographed Baseball Replica Helmets",
        "Wall": "Autographed Basketballs", "Grubauer": "Framed Hockey Jerseys",
        "Cox": "Autographed Baseball Photos", "Hoffman": "",                  # postcard: the AI picks
        "Hull": "Autographed Hockey Collectibles", "Chase": "Autographed Movie Memorabilia",
        "Trottier": "Autographed Hockey Collectibles",
    }


def test_new_layout_seo_alt_and_tags(new_built):
    semien, cox, hull, grubauer = (new_built[k] for k in ("Semien", "Cox", "Hull", "Grubauer"))
    assert semien.seo_title == "Marcus Semien Autographed Texas Baseball - Beckett Authentication"   # 70-char cap
    assert semien.columns["Image Alt Text"] == "Marcus Semien Autographed Rangers Baseball"
    assert semien.tags == "Baseballs, MLB, Rangers, Current, GREEN BAG, BS, imported"
    assert cox.seo_title == "Bobby Cox Autographed Atlanta Braves 8x10 Photo - JSA Authentication"
    assert cox.tags == "Photos, 8x10, MLB, Braves, BS, imported"
    assert hull.tags == "NHL, Blackhawks, HK, imported"
    assert grubauer.seo_title == "Philipp Grubauer Autographed Framed Jersey - Beckett Authentication"
    assert grubauer.columns["Image Alt Text"] == "Philipp Grubauer Autographed Framed Jersey"
    assert grubauer.tags == "Framed Jerseys, Capitals, Custom, NHL, HK, imported"
    assert new_built["Alvarez"].tags == "Baseball Bats, MLB, Astros, GOLD BAG, BS, imported"
    assert new_built["Dawson"].tags == "Souvenir Helmets, MLB, Cubs, BS, imported"
    assert new_built["Wall"].tags == "Basketballs, NBA, Wizards, BK, imported"


def test_new_layout_columns(new_built):
    clowney = new_built["Clowney"].columns
    assert clowney[METAFIELD_LEAGUE] == "NCAA" and clowney[METAFIELD_TEAM] == ""     # college: Team blank
    alvarez = new_built["Alvarez"].columns
    assert alvarez[METAFIELD_WHOLESALE] == "200.00"                                    # from "listed"
    assert alvarez[METAFIELD_TEAM] == "Houston Astros" and alvarez[METAFIELD_SPORT] == "Baseball"


def test_missing_important_values_warn(new_built):
    assert new_built["Semien"].warnings == ["missing price, compare-at price, wholesale price"]
    assert new_built["Williams"].warnings == ["missing price, compare-at price, wholesale price"]  # no team: fine
    assert new_built["Alvarez"].warnings == []
    assert any("MANUAL" in w for w in new_built["Chase"].warnings)


def test_full_size_helmet_tag_uses_the_type_column():
    v = _v(style="Authentic Speedflex", first="Bob", last="Griese", city="Miami", mascot="Dolphins", cert="JSA")
    assert "Authentic Speedflex" in tags_for("fs-helm", v).split(", ")
    assert title_for("fs-helm", v).count("Authentic") == 1
    replica = _v(style="Replica Speedflex", first="Bob", last="Griese", city="Miami", mascot="Dolphins", cert="JSA")
    assert "Replica Speedflex" in tags_for("fs-helm", replica).split(", ")
    assert "Replica Speedflex" in title_for("fs-helm", replica)


def test_baseball_wording_follows_the_store():
    plain = _v(sport="Baseball", league="MLB", style="OML", first="Bo", last="Jackson", cert="Beckett")
    assert title_for("bs-balls", plain) == "Bo Jackson Autographed Rawlings Official Major League Baseball - Beckett"
    nl = {**plain, "style": "ONL"}
    assert title_for("bs-balls", nl) == "Bo Jackson Autographed Official National League Baseball - Beckett"
    hof = {**plain, "desc": "Hall of Fame"}           # a special ball: "Official MLB [what it is]"
    assert title_for("bs-balls", hof) == "Bo Jackson Autographed Rawlings Official MLB Hall of Fame Baseball - Beckett"
    rawlings_bat = _v(sport="Baseball", league="MLB", style="Rawlings", color="Blonde", first="Andre",
                      last="Dawson", cert="JSA")
    assert title_for("bats", rawlings_bat) == "Andre Dawson Autographed Rawlings Blonde Baseball Bat - JSA"


# ---------- review fixes (2026-11-03) ----------

_COX = dict(sport="Baseball", league="MLB", first="Bobby", last="Cox", city="Atlanta", mascot="Braves", cert="JSA")


@pytest.mark.parametrize("size", ["8X10", "8 x 10", "8x10"])
def test_photo_sizes_are_read_however_they_are_typed(size):
    v = _v(**_COX, style=size, product="Photos")
    assert title_for("photos", v) == "Bobby Cox Autographed Atlanta Braves Baseball 8x10 Photo - JSA"
    assert tags_for("photos", v).startswith("Photos, 8x10, ")


def test_photo_without_a_size_is_one_photo():
    v = _v(**_COX, product="Photos")
    assert title_for("photos", v) == "Bobby Cox Autographed Atlanta Braves Photo - JSA"
    assert alt_text_for("photos", v) == "Bobby Cox Autographed Braves Photo"


@pytest.mark.parametrize("tab, kw, title", [
    ("jerseys", dict(jersey_type="Custom", city="Chicago", desc="Throwback Jersey"),
     "Joe Smith Autographed Chicago Custom NFL Throwback Football Jersey - JSA"),
    ("framed jerseys", dict(jersey_type="Authentic", city="Chicago", mascot="Bears", desc="Framed"),
     "Joe Smith Autographed Chicago Bears Authentic NFL Framed Jersey - JSA"),
    ("bs-balls", dict(sport="Baseball", league="MLB", style="OML", desc="World Series 2023 Baseball"),
     "Joe Smith Autographed Rawlings Official MLB World Series 2023 Baseball - JSA"),
])
def test_desc_words_already_in_the_item_are_not_repeated(tab, kw, title):
    assert title_for(tab, _v(first="Joe", last="Smith", cert="JSA", **kw)) == title


def test_other_row_without_a_product_is_left_out():
    p = build(RawRow("other", 5, _v(sport="Entertainment", first="Joe", last="Smith", cert="JSA")))
    assert isinstance(p, Problem) and "product" in p.reason
