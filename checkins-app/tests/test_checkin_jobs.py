import json
from datetime import datetime, timezone

import pytest

from checkin_fixture import make_workbook
from fakes import FIX, text_response

from rsa_checkins import db, output, players, rules
from rsa_checkins.checkin_sheet import CheckinFormatError
from rsa_checkins.claude_api import Fact, Research
from rsa_checkins.descriptions import auth_sentence
from rsa_checkins.jobs import create_checkin_run, create_run, list_runs, run_notes, set_run_status
from rsa_checkins.worker import process_one

KEENAN = "keenan-allen-autographed-indianapolis-colts-authentic-nfl-white-mitchell-ness-jersey-jsa"
KEENAN_ROW = {"sport": "Football", "league": "NFL", "product": "Jersey", "type": "Authentic",
              "model": "Mitchell & Ness", "inv": 1, "first-name": "Keenan", "last-name": "Allen",
              "team": "Indianapolis", "mascot": "Colts", "color": "White", "cert": "JSA"}


def _run(conn, tmp_path, extra=None):
    path = make_workbook(tmp_path / "c.xlsx", extra)
    return create_checkin_run(conn, path, "c.xlsx")


def _products(conn, run_id):
    return conn.execute("SELECT * FROM products WHERE run_id = ? ORDER BY id", (run_id,)).fetchall()


def test_create_checkin_run(conn, tmp_path):
    run_id = _run(conn, tmp_path)
    run = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    assert (run["status"], run["input_kind"]) == ("ready", "checkin_sheet")
    rows = _products(conn, run_id)
    assert len(rows) == 10
    assert {(p["shop_status"], p["kind"]) for p in rows} == {("draft", "signed")}
    assert run_notes(conn, run_id)["tabs"] == {"jerseys": 5, "fs-helm": 1, "minis": 2, "fb-balls": 2}
    keenan = next(p for p in rows if p["handle"] == KEENAN)
    assert keenan["auth"] == "JSA"
    assert keenan["seo_title"] == "Keenan Allen Autographed Indianapolis Jersey - JSA Authentication"
    assert keenan["team"] == "Indianapolis Colts" and keenan["league"] == "NFL"
    assert json.loads(keenan["first_row"])["Variant Price"] == "349.99"
    kamara = next(p for p in rows if "kamara" in p["handle"])
    assert kamara["team"] == "Tennessee Volunteers"     # the AI still knows the college


def test_each_product_links_its_player(conn, tmp_path):
    run_id = _run(conn, tmp_path)
    names = [r["name"] for r in conn.execute(
        "SELECT s.name FROM products p JOIN product_subjects ps ON ps.product_id = p.id "
        "JOIN subjects s ON s.id = ps.subject_id WHERE p.run_id = ? ORDER BY p.id", (run_id,))]
    assert names[:2] == ["Keenan Allen", "Keenan Allen"]
    assert "LeGarrette Blount" in names and len(names) == 10


def test_duplicate_titles_get_numbered_handles(conn, tmp_path):
    run_id = _run(conn, tmp_path, {"jerseys": [KEENAN_ROW, KEENAN_ROW]})
    handles = [p["handle"] for p in _products(conn, run_id)]
    assert handles.count(KEENAN) == 1
    assert f"{KEENAN}-2" in handles and f"{KEENAN}-3" in handles


def test_problems_and_warnings_recorded(conn, tmp_path):
    no_cert = {"sport": "Football", "league": "NFL", "type": "Custom", "inv": 1, "first-name": "Joe",
               "last-name": "Namath", "team": "New York", "mascot": "Jets"}
    no_mascot = {**no_cert, "first-name": "Kevin", "last-name": "Mawae", "mascot": None, "cert": "JSA"}
    run_id = _run(conn, tmp_path, {"jerseys": [no_cert, no_mascot]})
    notes = run_notes(conn, run_id)
    assert [(p["tab"], p["row"], p["name"]) for p in notes["problems"]] == [("jerseys", 8, "Joe Namath")]
    assert "cert" in notes["problems"][0]["reason"]
    mascot = [w for w in notes["warnings"] if "mascot" in w["warning"]]
    assert [(w["tab"], w["row"], w["name"]) for w in mascot] == [("jerseys", 9, "Kevin Mawae")]
    assert any(w["name"] == "Kevin Mawae" and w["warning"].startswith("missing price") for w in notes["warnings"])
    assert not any("namath" in p["handle"] for p in _products(conn, run_id))
    assert notes["ignored_tabs"] == []


def test_not_a_checkin_sheet_raises(conn, tmp_path):
    import openpyxl
    path = tmp_path / "x.xlsx"
    openpyxl.Workbook().save(path)
    with pytest.raises(CheckinFormatError):
        create_checkin_run(conn, path, "x.xlsx")
    assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 0


def test_known_player_reused(conn, tmp_path):
    sid = players.get_or_create_subject(conn, "LeGarrette Blount", "person")
    run_id = _run(conn, tmp_path)
    linked = conn.execute(
        "SELECT ps.subject_id FROM products p JOIN product_subjects ps ON ps.product_id = p.id "
        "WHERE p.run_id = ? AND p.handle LIKE 'legarrette-blount%'", (run_id,)).fetchone()["subject_id"]
    assert linked == sid


def test_out_of_attempts_player_gets_new_attempts(conn, tmp_path):
    sid = players.get_or_create_subject(conn, "Bob Griese", "person")
    conn.execute("UPDATE subjects SET research_attempts = 3 WHERE id = ?", (sid,))
    _run(conn, tmp_path)
    assert conn.execute("SELECT research_attempts FROM subjects WHERE id = ?", (sid,)).fetchone()[0] == 0


def test_list_runs_by_kind(conn, tmp_path):
    export = create_run(conn, FIX, "export_small.csv", include_drafts=True)
    checkin = _run(conn, tmp_path)
    assert [r["id"] for r in list_runs(conn, "shopify_export")] == [export]
    assert [r["id"] for r in list_runs(conn, "checkin_sheet")] == [checkin]
    assert [r["id"] for r in list_runs(conn)] == [checkin, export]


def test_auth_sentence_uses_given_auth():
    assert "authenticated by JSA" in auth_sentence("Some Item", "signed", 0, auth="JSA")
    assert "authenticated by" not in auth_sentence("Some Item", "signed", 0)


def _write_reply(kw):
    payload = json.loads(kw["messages"][0]["content"])
    return text_response({"products": [
        {"handle": p["handle"], "sentence1": "Signed.", "call_to_action": "Buy.", "note": "Note.",
         "seo_title": "AI SEO"} for p in payload["products"]]})


def test_worker_writes_checkin_product(conn, tmp_path, fake_client_factory):
    run_id = _run(conn, tmp_path)
    for s in conn.execute("SELECT id, name FROM subjects").fetchall():     # every player already looked up
        players.save_research(conn, s["id"], Research(s["name"], "active", "Football", [], None,
                                                      [Fact(f"{s['name']} fact", "https://example.com")]))
    set_run_status(conn, run_id, "running")
    client = fake_client_factory(responder=lambda kw: (_write_reply(kw) if kw["system"] == rules.WRITE_PROMPT
                                                       else (_ for _ in ()).throw(AssertionError("only writes"))))
    assert process_one(conn, client, "w1", datetime.now(timezone.utc)) is True
    keenan = conn.execute("SELECT * FROM products WHERE handle = ?", (KEENAN,)).fetchone()
    assert keenan["state"] == "done"
    assert "authenticated by JSA" in keenan["description_html"]
    assert keenan["seo_title"] == "Keenan Allen Autographed Indianapolis Jersey - JSA Authentication"
    sent = json.loads(client.calls[0]["messages"][0]["content"])
    item = next(p for p in sent["products"] if p["handle"] == KEENAN)
    assert item["authenticator"] == "JSA"
    assert item["team"] == "Indianapolis Colts"


# ---- Task 5: the import file ----

import csv  # noqa: E402
import io  # noqa: E402

from rsa_checkins.config import TEMPLATE_COLUMNS  # noqa: E402
from rsa_checkins.jobs import complete_product  # noqa: E402
from rsa_checkins.output import build_checkin_csv  # noqa: E402


def _csv(data: bytes):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8")))), next(csv.reader(io.StringIO(data.decode("utf-8"))))


def test_checkin_csv(conn, tmp_path):
    run_id = _run(conn, tmp_path)
    rows = _products(conn, run_id)
    for p in rows[:2]:
        complete_product(conn, p["id"], "<p>a</p>", p["seo_title"])
    data = build_checkin_csv(conn, run_id)
    assert not data.startswith(b"\xef\xbb\xbf")
    out, header = _csv(data)
    assert header == TEMPLATE_COLUMNS
    assert len(out) == 2
    keenan = out[0]
    assert keenan["Handle"] == KEENAN
    assert keenan["Title"] == "Keenan Allen Autographed Indianapolis Colts Authentic NFL White Mitchell & Ness Jersey - JSA"
    assert (keenan["Variant Price"], keenan["Status"], keenan["Published"]) == ("349.99", "draft", "FALSE")
    assert keenan["Body (HTML)"] == "<p>a</p>"
    assert keenan["SEO Title"] == "Keenan Allen Autographed Indianapolis Jersey - JSA Authentication"
    assert keenan["Image Src"] == ""
    assert out[1]["Handle"] == f"{KEENAN.replace('authentic-nfl-white-mitchell-ness', 'custom-nfl-blue-throwback')}"


def test_checkin_csv_keeps_a_jersey_type_from_the_sheet(conn, tmp_path):
    replica = {"sport": "Football", "league": "NFL", "product": "Jersey", "type": "Replica",
               "inv": 1, "first-name": "Jim", "last-name": "Kelly", "team": "Buffalo", "mascot": "Bills",
               "color": "White", "cert": "JSA", "price": 10, "compare": 20, "WS": 5, "cost": 4, "weight": 32}
    signed = {**replica, "type": "Signed Photo", "first-name": "Andre", "last-name": "Reed"}
    run_id = _run(conn, tmp_path, {"jerseys": [replica, signed]})
    rows = _products(conn, run_id)
    kelly = next(p for p in rows if p["title"].startswith("Jim Kelly"))
    reed = next(p for p in rows if p["title"].startswith("Andre Reed"))
    assert kelly["title"] == "Jim Kelly Autographed Buffalo Bills Replica NFL White Jersey - JSA"
    assert "Replica" in kelly["tags"].split(", ")
    assert "Authentic" not in kelly["tags"].split(", ") and "Custom" not in kelly["tags"].split(", ")
    assert reed["title"] == "Andre Reed Autographed Buffalo Bills Signed Photo NFL White Jersey - JSA"
    assert "Signed Photo" in reed["tags"].split(", ")
    for p in (kelly, reed):
        complete_product(conn, p["id"], "<p>a</p>", p["seo_title"])
    out, _ = _csv(build_checkin_csv(conn, run_id))
    titles = {row["Title"] for row in out}
    assert kelly["title"] in titles and reed["title"] in titles
    tags = {row["Title"]: row["Tags"] for row in out}
    assert "Replica" in tags[kelly["title"]].split(", ")
    assert "Signed Photo" in tags[reed["title"]].split(", ")


def test_checkin_csv_only_done(conn, tmp_path):
    run_id = _run(conn, tmp_path)
    out, _ = _csv(build_checkin_csv(conn, run_id))
    assert out == []


# ---- Types the lookup can't find: the AI picks, the page shows them as unconfirmed ----

from rsa_checkins.claude_api import ClaudeNoResult  # noqa: E402
from rsa_checkins.worker import _prepare_pending_runs  # noqa: E402

RUTH = {"sport": "Baseball", "league": "MLB", "product": "Full-Size Helmets", "rep/auth": "Authentic", "inv": 1,
        "first-name": "Babe", "last-name": "Ruth", "team": "New York", "mascot": "Yankees", "cert": "JSA"}


def test_sheet_fully_typed_by_code_needs_no_ai(conn, tmp_path, fake_client_factory):
    run_id = _run(conn, tmp_path)
    assert conn.execute("SELECT status FROM runs WHERE id = ?", (run_id,)).fetchone()["status"] == "ready"
    assert all(p["product_type"] for p in _products(conn, run_id))
    assert run_notes(conn, run_id)["unconfirmed_types"] == []


def test_untyped_row_waits_for_the_ai(conn, tmp_path):
    run_id = _run(conn, tmp_path, {"fs-helm": [RUTH]})
    assert conn.execute("SELECT status FROM runs WHERE id = ?", (run_id,)).fetchone()["status"] == "parsing"
    ruth = next(p for p in _products(conn, run_id) if "ruth" in p["handle"])
    assert ruth["product_type"] == "" and json.loads(ruth["first_row"])["Type"] == ""


def test_ai_type_is_used_and_listed_as_unconfirmed(conn, tmp_path, fake_client_factory):
    run_id = _run(conn, tmp_path, {"fs-helm": [RUTH]})
    ruth_id = next(p["id"] for p in _products(conn, run_id) if "ruth" in p["handle"])

    def reply(kw):
        assert kw["system"] == rules.TYPE_PICK_PROMPT
        sent = json.loads(kw["messages"][0]["content"])
        assert [i["id"] for i in sent] == [ruth_id]          # only the row the lookup couldn't type
        assert "Babe Ruth" in sent[0]["title"] and "BS" in sent[0]["tags"]
        return text_response({"results": [{"id": ruth_id, "type": "Autographed Baseball Souvenir Helmets"}]})

    assert _prepare_pending_runs(conn, fake_client_factory(responder=reply), "m") is True
    assert conn.execute("SELECT status FROM runs WHERE id = ?", (run_id,)).fetchone()["status"] == "ready"
    ruth = conn.execute("SELECT * FROM products WHERE id = ?", (ruth_id,)).fetchone()
    assert ruth["product_type"] == "Autographed Baseball Souvenir Helmets"
    assert json.loads(ruth["first_row"])["Type"] == "Autographed Baseball Souvenir Helmets"   # clean type in the CSV
    assert run_notes(conn, run_id)["unconfirmed_types"] == [
        {"tab": "fs-helm", "row": 4, "name": "Babe Ruth", "suspected": "Autographed Baseball Souvenir Helmets"}]
    assert ruth["kind"] == "signed" and ruth["team"] == "New York Yankees"     # check-in values kept


def test_ai_type_failure_stops_the_run_with_try_again(conn, tmp_path, fake_client_factory):
    run_id = _run(conn, tmp_path, {"fs-helm": [RUTH]})
    _prepare_pending_runs(conn, fake_client_factory(responder=lambda kw: ClaudeNoResult("no")), "m")
    run = conn.execute("SELECT status, error FROM runs WHERE id = ?", (run_id,)).fetchone()
    assert run["status"] == "error" and "no" in run["error"]


def test_worker_logs_picked_types(conn, tmp_path, fake_client_factory):
    from rsa_checkins.jobs import recent_events
    run_id = _run(conn, tmp_path, {"fs-helm": [RUTH]})
    ruth_id = next(p["id"] for p in _products(conn, run_id) if "ruth" in p["handle"])
    _prepare_pending_runs(conn, fake_client_factory(
        [text_response({"results": [{"id": ruth_id, "type": "Autographed Baseball Souvenir Helmets"}]})]), "m")
    assert recent_events(conn)[0]["message"] == f"Picked 1 product type for run {run_id}"


# ---- SKUs: RSA- numbers from 20000, handed out at upload ----

from checkin_fixture import make_new_workbook  # noqa: E402


def _skus(conn, run_id):
    return [json.loads(p["first_row"])["Variant SKU"] for p in _products(conn, run_id)]


def test_new_products_get_skus_in_sheet_order(conn, tmp_path):
    run_id = _run(conn, tmp_path)
    assert _skus(conn, run_id) == [f"RSA-{n}" for n in range(20000, 20010)]
    assert run_notes(conn, run_id)["skus"] == {"count": 10, "first": "RSA-20000", "last": "RSA-20009"}
    assert db.get_setting(conn, "next_sku") == 20010


def test_second_upload_continues(conn, tmp_path):
    _run(conn, tmp_path)
    run_id = _run(conn, tmp_path)
    assert _skus(conn, run_id)[0] == "RSA-20010"


def test_sheet_sku_is_kept_and_skipped(conn, tmp_path):
    row = {**KEENAN_ROW, "sku": "rsa-20001"}
    run_id = _run(conn, tmp_path, {"jerseys": [row]})
    skus = _skus(conn, run_id)
    assert "rsa-20001" in skus and "RSA-20001" not in skus
    assert len({s.upper() for s in skus}) == len(skus)
    assert run_notes(conn, run_id)["skus"]["count"] == 10      # the typed one isn't counted as handed out


def test_left_out_rows_get_no_sku(conn, tmp_path):
    no_cert = {**KEENAN_ROW, "cert": None}
    run_id = _run(conn, tmp_path, {"jerseys": [no_cert]})
    assert run_notes(conn, run_id)["skus"]["count"] == 10
    assert db.get_setting(conn, "next_sku") == 20010


def test_lowered_counter_never_repeats(conn, tmp_path):
    _run(conn, tmp_path)
    db.set_setting(conn, "next_sku", 20000)
    run_id = _run(conn, tmp_path)
    assert _skus(conn, run_id)[0] == "RSA-20010"


def test_download_keeps_skus(conn, tmp_path):
    run_id = _run(conn, tmp_path)
    conn.execute("UPDATE products SET state = 'done' WHERE run_id = ?", (run_id,))
    first, second = output.build_checkin_csv(conn, run_id), output.build_checkin_csv(conn, run_id)
    assert first == second and b"RSA-20000" in first


def test_export_runs_get_no_skus(conn):
    # Part 1 unchanged: creating an export run doesn't move the counter
    create_run(conn, FIX, "x.csv", include_drafts=True)
    assert db.get_setting(conn, "next_sku") == 20000


def test_skus_in_export_runs_are_skipped(conn, tmp_path):
    # a store SKU seen in an uploaded export counts as used
    run_id = create_run(conn, FIX, "x.csv", include_drafts=True)
    pid = conn.execute("SELECT id, first_row FROM products WHERE run_id = ? LIMIT 1", (run_id,)).fetchone()
    conn.execute("UPDATE products SET first_row = ? WHERE id = ?",
                 (json.dumps({**json.loads(pid["first_row"]), "Variant SKU": " rsa-20000 "}), pid["id"]))
    assert _skus(conn, _run(conn, tmp_path))[0] == "RSA-20001"


def test_skus_kept_when_the_ai_picks_types(conn, tmp_path, fake_client_factory):
    run_id = _run(conn, tmp_path, {"fs-helm": [RUTH]})
    before = _skus(conn, run_id)
    ruth_id = next(p["id"] for p in _products(conn, run_id) if "ruth" in p["handle"])
    _prepare_pending_runs(conn, fake_client_factory(
        [text_response({"results": [{"id": ruth_id, "type": "Autographed Baseball Souvenir Helmets"}]})]), "m")
    assert conn.execute("SELECT status FROM runs WHERE id = ?", (run_id,)).fetchone()["status"] == "ready"
    assert _skus(conn, run_id) == before == [f"RSA-{n}" for n in range(20000, 20011)]
    assert run_notes(conn, run_id)["skus"]["count"] == 11


def test_newer_layout_gets_skus(conn, tmp_path):
    run_id = create_checkin_run(conn, make_new_workbook(tmp_path / "n.xlsx"), "n.xlsx")
    skus = _skus(conn, run_id)
    assert skus and skus == [f"RSA-{n}" for n in range(20000, 20000 + len(skus))]


def test_sku_typed_on_a_left_out_row_is_not_handed_out(conn, tmp_path):
    # fixed and uploaded again later, that row keeps its typed SKU, so the app mustn't use it now
    no_cert = {**KEENAN_ROW, "cert": None, "sku": "RSA-20000"}
    run_id = _run(conn, tmp_path, {"jerseys": [no_cert]})
    assert run_notes(conn, run_id)["problems"][0]["name"] == "Keenan Allen"
    assert _skus(conn, run_id)[0] == "RSA-20001"
