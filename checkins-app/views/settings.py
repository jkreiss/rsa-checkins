"""Settings page."""
import json

import streamlit as st

from rsa_checkins import db
from rsa_checkins.config import DEFAULT_OUTPUT_COLUMNS
from rsa_checkins.output import REQUIRED
from rsa_checkins.ui import get_conn

conn = get_conn()
st.title("Settings")

latest = conn.execute("SELECT header FROM runs ORDER BY id DESC LIMIT 1").fetchone()
header = json.loads(latest["header"]) if latest else list(DEFAULT_OUTPUT_COLUMNS)
current = [c for c in db.get_setting(conn, "output_columns") if c not in REQUIRED]
options = [c for c in header if c not in REQUIRED]
options += [c for c in current if c not in options]

# model = st.text_input("Model", value=db.get_setting(conn, "model"), key="model")
refresh_days = st.number_input("Re-check active players after (days)", min_value=1, step=1,
                               value=int(db.get_setting(conn, "refresh_days")), key="refresh_days",
                               help="30 is about a month. Players whose status is unknown count as active.")
retired_refresh_days = st.number_input("Re-check retired players after (days)", min_value=1, step=1,
                                       value=int(db.get_setting(conn, "retired_refresh_days")),
                                       key="retired_refresh_days", help="180 is about 6 months.")
# Saved only when edited here: uploads move it too, and an old copy of this page mustn't put it back.
if "next_sku" not in st.session_state:          # a fresh visit: forget an edit left unsaved last time
    st.session_state.pop("next_sku_edited", None)
next_sku = st.number_input("Next new SKU number", min_value=1, step=1,
                           value=int(db.get_setting(conn, "next_sku")), key="next_sku",
                           help="New check-in items get RSA- SKUs counting up from here. "
                                "SKUs the app already gave out are always skipped.",
                           on_change=lambda: st.session_state.update(next_sku_edited=True))
# concurrency = st.number_input("Players at a time", min_value=1, max_value=4, step=1,
#                               value=int(db.get_setting(conn, "concurrency")), key="concurrency",
#                               help="Takes effect when the worker restarts.")
# st.caption("Players at a time takes effect when the worker restarts.")
# st.write("**Output columns**")
# st.caption("Handle, Title, Option1 Name and Option1 Value are always included.")
# columns = st.multiselect("Other columns", options, default=current, key="output_columns")
# include_drafts = st.checkbox("Include drafts by default", value=bool(db.get_setting(conn, "include_drafts")),
#                              key="include_drafts")

if st.button("Save", key="save-settings", type="primary"):
    # db.set_setting(conn, "model", model.strip() or "claude-sonnet-5-5")
    db.set_setting(conn, "refresh_days", int(refresh_days))
    db.set_setting(conn, "retired_refresh_days", int(retired_refresh_days))
    if st.session_state.pop("next_sku_edited", False):
        db.set_setting(conn, "next_sku", int(next_sku))
    # db.set_setting(conn, "concurrency", int(concurrency))
    # db.set_setting(conn, "output_columns", [*REQUIRED, *columns])
    # db.set_setting(conn, "include_drafts", bool(include_drafts))
    st.success("Saved.")
