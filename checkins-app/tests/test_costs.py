from types import SimpleNamespace

import pytest

from fakes import FIX, text_response
from rsa_checkins import costs
from rsa_checkins.claude_api import ClaudeRefusal, call, usage_listener
from rsa_checkins.jobs import complete_product, create_run


def usage(input=0, output=0, cache_read=0, cache_write=0, searches=0, iterations=None):
    return SimpleNamespace(input_tokens=input, output_tokens=output, cache_read_input_tokens=cache_read,
                           cache_creation_input_tokens=cache_write, iterations=iterations,
                           server_tool_use=SimpleNamespace(web_search_requests=searches) if searches else None)


def reply(model="claude-sonnet-5-5", **kw):
    r = text_response("{}")
    r.model, r.usage = model, usage(**kw)
    return r


def test_sonnet_tokens_and_searches_priced():
    s = costs.spend(reply(input=1_000_000, output=100_000, cache_read=1_000_000, cache_write=1_000_000, searches=3),
                    "claude-sonnet-5-5")
    # $2 input + $1 output + $0.20 cache read + $2.50 cache write (1.25x input) + 3 searches at $0.01
    assert s.cost == pytest.approx(2 + 1 + 0.20 + 2.50 + 0.03)
    assert (s.input_tokens, s.output_tokens, s.cache_read_tokens, s.cache_write_tokens, s.web_searches) == \
           (1_000_000, 100_000, 1_000_000, 1_000_000, 3)
    assert s.model == "claude-sonnet-5-5"


def test_fallback_attempts_priced_at_each_model():
    tries = [SimpleNamespace(type="message", model="claude-sonnet-5-5", input_tokens=1_000_000, output_tokens=0,
                             cache_read_input_tokens=0, cache_creation_input_tokens=0),
             SimpleNamespace(type="fallback_message", model="claude-opus-5-5", input_tokens=1_000_000,
                             output_tokens=0, cache_read_input_tokens=0, cache_creation_input_tokens=0)]
    r = reply(model="claude-opus-5-5", input=1_000_000, searches=1, iterations=tries)
    s = costs.spend(r, "claude-sonnet-5-5")
    assert s.cost == pytest.approx(2 + 4 + 0.01)
    assert s.input_tokens == 2_000_000
    assert s.model == "claude-sonnet-5-5 > claude-opus-5-5"


def test_unknown_model_priced_as_default():
    s = costs.spend(reply(model="claude-future-9", input=1_000_000), "claude-future-9")
    assert s.cost == pytest.approx(2.0)


def test_no_usage_means_nothing_to_record():
    assert costs.spend(text_response("{}"), "claude-sonnet-5-5") is None


def test_call_tells_the_listener_even_when_refused(fake_client_factory):
    refused = reply(input=10)
    refused.stop_reason, refused.stop_details = "refusal", None
    client = fake_client_factory([reply(input=5), refused, reply(input=7)])
    heard = []
    with usage_listener(lambda response, model: heard.append((response.usage.input_tokens, model))):
        call(client, model="claude-sonnet-5-5", max_tokens=10, messages=[])
        with pytest.raises(ClaudeRefusal):
            call(client, model="claude-sonnet-5-5", max_tokens=10, messages=[])
    call(client, model="claude-sonnet-5-5", max_tokens=10, messages=[])     # not listening any more
    assert heard == [(5, "claude-sonnet-5-5"), (10, "claude-sonnet-5-5")]


def test_a_broken_listener_doesnt_stop_the_call(fake_client_factory):
    client = fake_client_factory([reply(input=5)])

    def boom(response, model):
        raise RuntimeError("db locked")

    with usage_listener(boom):
        assert call(client, model="claude-sonnet-5-5", max_tokens=10, messages=[]).usage.input_tokens == 5


def test_tracking_records_calls_against_the_run(conn, fake_client_factory):
    run_id = create_run(conn, FIX, "export_small.csv", include_drafts=True)
    client = fake_client_factory([reply(input=1_000_000), reply(output=100_000, searches=2)])
    with costs.tracking(conn, run_id, "research"):
        call(client, model="claude-sonnet-5-5", max_tokens=10, messages=[])
    with costs.tracking(conn, run_id, "write"):
        call(client, model="claude-sonnet-5-5", max_tokens=10, messages=[])
    rows = conn.execute("SELECT run_id, step, model, cost FROM api_usage ORDER BY id").fetchall()
    assert [(r["run_id"], r["step"], r["model"]) for r in rows] == \
           [(run_id, "research", "claude-sonnet-5-5"), (run_id, "write", "claude-sonnet-5-5")]
    assert [r["cost"] for r in rows] == pytest.approx([2.0, 1.02])


def test_run_cost_totals_by_step_and_per_product(conn):
    run_id = create_run(conn, FIX, "export_small.csv", include_drafts=True)
    other = create_run(conn, FIX, "export_small.csv", include_drafts=True)
    for rid, step, cost, searches in [(run_id, "prepare", 0.10, 0), (run_id, "research", 0.50, 4),
                                      (run_id, "research", 0.25, 2), (run_id, "write", 0.40, 0),
                                      (other, "write", 9.0, 0)]:
        costs.save(conn, rid, step, costs.Spend("claude-sonnet-5-5", 0, 0, 0, 0, searches, cost))
    for pid in [r["id"] for r in conn.execute("SELECT id FROM products WHERE run_id=? LIMIT 2", (run_id,))]:
        complete_product(conn, pid, "<p>a</p>", "seo")
    rc = costs.run_cost(conn, run_id)
    assert rc.total == pytest.approx(1.25)
    assert rc.by_step == pytest.approx({"prepare": 0.10, "research": 0.75, "write": 0.40})
    assert (rc.calls, rc.web_searches, rc.products_written) == (4, 6, 2)
    assert rc.per_product == pytest.approx(0.625)


def test_run_without_calls_has_no_cost(conn):
    run_id = create_run(conn, FIX, "export_small.csv", include_drafts=True)
    rc = costs.run_cost(conn, run_id)
    assert (rc.total, rc.calls, rc.per_product) == (0, 0, None)

