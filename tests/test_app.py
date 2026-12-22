"""End-to-end smoke test of the UI: load data, apply fixes, clean in a database, write back, export.

Catches regressions an AI edit can cause in features it didn't touch. Run: python -m pytest -q
"""
import shutil
from pathlib import Path

import pytest
import sqlalchemy as sa
from streamlit.testing.v1 import AppTest

from core import sources

ROOT = Path(__file__).resolve().parent.parent


def _btn(at, label):
    return next(b for b in at.button if b.label.startswith(label))


def _widget(items, label):
    return next(w for w in items if w.label == label)


@pytest.fixture
def at():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180).run()
    assert not app.exception, app.exception
    return app


def test_file_flow(at):
    _btn(at, "Load sample data").click().run()
    assert list(at.session_state["datasets"]) == ["messy_customers"]
    _btn(at, "Apply ").click().run()
    assert not at.exception, at.exception
    steps = [s.op for s in at.session_state["datasets"]["messy_customers"]["steps"]]
    assert steps[-1] == "clean_column_names" and "standardize_nulls" in steps
    score = dict((m.label, m.value) for m in at.metric)["Quality score"]
    assert float(score) > 90
    _btn(at, "Build Excel workbook").click().run()
    assert len(at.session_state["xlsx"]) > 10_000


def test_database_flow(at, tmp_path):
    db = tmp_path / "wh.sqlite"
    sources.make_sample_db(ROOT / "samples" / "messy_customers.csv", db)
    _widget(at.selectbox, "Database").set_value("SQLite file").run()
    _widget(at.text_input, "Database file path").set_value(str(db)).run()
    _btn(at, "Connect").click().run()
    _widget(at.selectbox, "Table").set_value("customers_raw").run()
    _btn(at, "Load table").click().run()
    assert at.session_state["active"] == "customers_raw"
    _btn(at, "Apply ").click().run()
    _widget(at.checkbox, "I reviewed this SQL").check().run()
    _btn(at, "Run in database").click().run()
    assert not at.error, [e.value for e in at.error]
    _widget(at.checkbox, "Write to this table").check().run()
    _widget(at.text_input, "Table").set_value("customers_written").run()
    _btn(at, "Write cleaned data").click().run()
    assert not at.error, [e.value for e in at.error]
    tables = set(sa.inspect(sa.create_engine(f"sqlite:///{db}")).get_table_names())
    assert {"customers_raw", "customers_raw_clean", "customers_written", "_cleaning_audit"} <= tables


def test_mcp_view_shows_and_opens_in_cleaner(monkeypatch, tmp_path):
    from core import views
    import streamlit as st
    monkeypatch.setattr(views, "WORKSPACE", tmp_path)
    st.cache_resource.clear()        # the app caches its view store per process
    store = views.Store(tmp_path)
    v = views.normalize_view("Pushed deals", [{"key": "deal", "label": "Deal", "format": "text"},
                                              {"key": "amount", "label": "Amount", "format": "currency"}],
                             [{"deal": "Acme", "amount": 1200.5}], None, "deal")
    vid, _ = store.put_view(v)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180)
    app.query_params["view"] = vid
    app.run()
    assert not app.exception, app.exception
    assert any(d.value.shape == (1, 3) for d in app.dataframe)
    _btn(app, "Open in cleaner").click().run()
    assert not app.exception, app.exception
    assert "Pushed deals" in app.session_state.datasets


def test_save_recipe_to_pipeline_and_run(at, tmp_path):
    _btn(at, "Load sample data").click().run()
    _btn(at, "Apply ").click().run()
    _widget(at.text_input, "Project folder").set_value(str(tmp_path / "proj")).run()
    _btn(at, "Save to pipeline").click().run()
    assert not at.exception, at.exception
    assert (tmp_path / "proj" / "dataclean_project.yml").exists()
    _btn(at, "Run pipeline now").click().run()
    assert not at.exception, at.exception
    assert any("All models and tests passed" in s.value for s in at.success), [e.value for e in at.error] + [c.value for c in at.code][-2:]
