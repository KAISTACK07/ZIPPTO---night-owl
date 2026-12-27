from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")

from streamlit.testing.v1 import AppTest


def test_public_demo_uses_free_mode_even_with_a_shared_server_key(monkeypatch):
    monkeypatch.delenv("NIGHT_OWL_ENABLE_OPENAI", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60).run()
    assert not app.exception and not app.error
    assert any("Research only" in item.value for item in app.warning)
    assert not any("OpenAI" in item.label for item in app.toggle)
    assert any("Free mode" in item.value for item in app.caption)
    next(b for b in app.button if b.label == "Should we roll out free delivery?").click().run()
    assert app.session_state["owl_history"][0][1] == "Local topic matching"
    assert "14.855%" in app.session_state["owl_history"][0][2][0][1]


def test_assistant_and_responsible_ai_interactions(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60).run()

    def click(label):
        next(button for button in app.button if button.label == label).click().run()
        assert not app.exception and not app.error

    click("Can we trust the model?")
    assert "0.4949" in app.session_state["owl_history"][0][2][0][1]
    next(w for w in app.radio if w.label == "Compare groups by").set_value("Night activity").run()
    assert any("3.40 percentage points" in item.value for item in app.markdown)
    next(w for w in app.selectbox if w.label == "Explain a feature").select("night_recency_days").run()
    assert any("-0.0213" in item.value for item in app.markdown)
    click("Explain my current scenario")
    original = app.session_state["owl_history"][0][2][0][1]
    next(w for w in app.slider if w.label == "Night order volume change (%)").set_value(25).run()
    click("Explain my current scenario")
    history = app.session_state["owl_history"]
    assert "volume +25%" in history[0][2][0][1] and original == history[1][2][0][1]
    click("Clear history")
    assert app.session_state["owl_history"] == []


def test_dashboard_renders_all_sections_without_runtime_exceptions():
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=45).run()

    assert not app.exception, [error.message for error in app.exception]
    assert [tab.label for tab in app.tabs] == [
        "Overview",
        "Experiment",
        "Cities & stores",
        "Operations",
        "Scenarios",
        "Data quality",
        "Responsible AI",
    ]
    assert any(metric.label == "Night order share" and metric.value == "16.89%" for metric in app.metric)
    assert any(metric.label == "SQL / Pandas questions" and metric.value == "12 / 12 pass" for metric in app.metric)
    assert next(w.value for w in app.selectbox if w.label == "Hour band (IST)") == "Night"
    assert next(m.value for m in app.metric if m.label == "Delivered orders in selection") == "29,343"
    assert next(m.value for m in app.metric if m.label == "Repeat rate") == "85.72%"
    assert len(app.get("download_button")) == 1

    next(w for w in app.selectbox if w.label == "KPI city").select("Bengaluru").run()
    store = next(w for w in app.selectbox if w.label == "KPI store drill-down")
    store.select(store.options[1]).run()
    next(w for w in app.selectbox if w.label == "KPI ISO week").select("2026-W40").run()
    next(w for w in app.selectbox if w.label == "Experiment group").select("control").run()
    assert not app.exception and not app.error
    next(w for w in app.selectbox if w.label == "KPI city").select("Mumbai").run()
    assert next(w.value for w in app.selectbox if w.label == "KPI store drill-down") == "All"
    next(w for w in app.selectbox if w.label == "Hour band (IST)").select("Day").run()
    next(b for b in app.button if b.label == "Reset filters").click().run()
    assert not app.exception and not app.error
    assert next(w.value for w in app.selectbox if w.label == "Hour band (IST)") == "Night"
    assert next(m.value for m in app.metric if m.label == "Delivered orders in selection") == "29,343"
    assert next(w.value for w in app.selectbox if w.label == "KPI ISO week") == "All"
    assert next(w.value for w in app.selectbox if w.label == "Experiment group") == "All"

    city_filter = next(widget for widget in app.selectbox if widget.label == "Filter city and store views")
    city_filter.select("Hyderabad").run()
    attainment = next(metric for metric in app.metric if metric.label == "Store-nights at break-even")
    assert attainment.value.endswith("/ 224")


def test_simulator_updates_and_resets():
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=45).run()
    assert not app.exception
    def value(label):
        return next(m.value for m in app.metric if m.label == label)
    old = value("Scenario contribution")
    assert old == "−₹6,31,513"
    next(w for w in app.slider if w.label == "Night order volume change (%)").set_value(50).run()
    assert not app.exception
    assert value("Scenario contribution") != old
    next(w for w in app.button if w.label == "Reset scenario inputs").click().run()
    assert not app.exception
    assert value("Scenario contribution") == old
    next(w for w in app.selectbox if w.label == "Simulator scope").select("Bengaluru").run()
    assert not app.exception
    assert value("Scenario night orders") == "10,070"


def test_overview_and_experiment_report_units():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=45).run()
    assert not app.exception and not app.error
    values = {metric.label: metric.value for metric in app.metric}
    assert values["Night contribution"] == "−₹6,31,513"
    assert values["Contribution per night order"] == "−₹21.52"
    assert values["Night-order lift"] == "14.855%"
    assert any("per assigned customer" in caption.value and "+0.066 to +0.124" in caption.value for caption in app.caption)
