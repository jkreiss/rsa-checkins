"""What each run spent on Claude: every call's tokens and web searches, priced and saved against its run.

Prices are Anthropic's list prices (checked 2026-11-04), so totals are estimates of the bill, not the bill.
"""
import logging
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass

from .claude_api import usage_listener
from .db import now_iso

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Price:
    input: float              # $ per million tokens
    output: float
    cache_read: float | None = None   # None: 10% of input


PRICES = {
    "claude-sonnet-5-5": Price(2.00, 10.00, 0.20),
    "claude-opus-5-5": Price(4.00, 20.00, 0.20),
    "claude-haiku-5-5": Price(0.10, 0.50),
    "claude-fable-5-1": Price(10.00, 50.00, 0.25),
    # models the server may fall back to when the main one declines
    "claude-opus-5": Price(5.00, 25.00),
    "claude-opus-4-8": Price(5.00, 25.00),
    "claude-sonnet-5": Price(2.00, 10.00),
    "claude-sonnet-4-6": Price(3.00, 15.00),
}
DEFAULT_MODEL = "claude-sonnet-5-5"   # how a model missing from PRICES is priced
CACHE_WRITE = 1.25                    # cache writes cost 1.25x input (5-minute cache)
WEB_SEARCH = 0.01                     # $10 per 1,000 searches


@dataclass(frozen=True)
class Spend:
    model: str
    input_tokens: int
    cache_write_tokens: int
    cache_read_tokens: int
    output_tokens: int
    web_searches: int
    cost: float


def _price(model: str) -> Price:
    if model not in PRICES:
        log.warning("no price for %s; pricing it as %s", model, DEFAULT_MODEL)
    return PRICES.get(model) or PRICES[DEFAULT_MODEL]


def _n(obj, name: str) -> int:
    return getattr(obj, name, 0) or 0


def spend(response, requested_model: str | None) -> Spend | None:
    """One reply's tokens and cost. With a fallback, each attempt is priced at the model that ran it."""
    usage = getattr(response, "usage", None)
    if usage is None:
        return None
    attempts = [a for a in (getattr(usage, "iterations", None) or []) if getattr(a, "model", None)]
    if not attempts:
        attempts = [usage]
    served = getattr(response, "model", None) or requested_model or DEFAULT_MODEL
    models, totals, cost = [], [0, 0, 0, 0], 0.0
    for a in attempts:
        model = getattr(a, "model", None) if a is not usage else served
        p = _price(model)
        tokens = [_n(a, "input_tokens"), _n(a, "cache_creation_input_tokens"), _n(a, "cache_read_input_tokens"),
                  _n(a, "output_tokens")]
        read_rate = p.cache_read if p.cache_read is not None else p.input * 0.1
        cost += (tokens[0] * p.input + tokens[1] * p.input * CACHE_WRITE + tokens[2] * read_rate
                 + tokens[3] * p.output) / 1_000_000
        totals = [t + n for t, n in zip(totals, tokens)]
        if model not in models:
            models.append(model)
    tool = getattr(usage, "server_tool_use", None)
    searches = _n(tool, "web_search_requests") if tool is not None else 0
    return Spend(" > ".join(models), *totals, searches, cost + searches * WEB_SEARCH)


def save(conn: sqlite3.Connection, run_id: int | None, step: str, s: Spend) -> None:
    conn.execute(
        "INSERT INTO api_usage (at, run_id, step, model, input_tokens, cache_write_tokens, cache_read_tokens, "
        "output_tokens, web_searches, cost) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (now_iso(), run_id, step, s.model, s.input_tokens, s.cache_write_tokens, s.cache_read_tokens,
         s.output_tokens, s.web_searches, s.cost))


@contextmanager
def tracking(conn: sqlite3.Connection, run_id: int | None, step: str):
    """Every Claude call made inside this block is saved against run_id under step."""
    def record(response, requested_model):
        s = spend(response, requested_model)
        if s is not None:
            save(conn, run_id, step, s)

    with usage_listener(record):
        yield


@dataclass(frozen=True)
class RunCost:
    total: float
    by_step: dict[str, float]
    calls: int
    web_searches: int
    products_written: int     # written by Claude in this run (reused descriptions cost nothing)

    @property
    def per_product(self) -> float | None:
        return self.total / self.products_written if self.products_written else None


def run_cost(conn: sqlite3.Connection, run_id: int) -> RunCost:
    rows = conn.execute("SELECT step, SUM(cost) AS cost, COUNT(*) AS calls, SUM(web_searches) AS searches "
                        "FROM api_usage WHERE run_id = ? GROUP BY step", (run_id,)).fetchall()
    written = conn.execute("SELECT COUNT(*) FROM products WHERE run_id = ? AND state = 'done' AND reused = 0",
                           (run_id,)).fetchone()[0]
    return RunCost(total=sum(r["cost"] for r in rows), by_step={r["step"]: r["cost"] for r in rows},
                   calls=sum(r["calls"] for r in rows), web_searches=sum(r["searches"] for r in rows),
                   products_written=written)
