from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")

from streamlit.testing.v1 import AppTest


def test_dashboard_renders_all_sections_without_runtime_exceptions():
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=45).run()

    assert not app.exception, [error.message for error in app.exception]
    assert [tab.label for tab in app.tabs] == [
        "Overview",
        "Free delivery experiment",
        "City & store economics",
        "Operations & retention",
        "Scenario explorer",
        "Data quality",
    ]
    assert any(metric.label == "Night order share (since launch)" and metric.value == "16.89%" for metric in app.metric)
    assert any(metric.label == "SQL / Pandas questions" and metric.value == "12 / 12 pass" for metric in app.metric)
    assert len(app.get("download_button")) == 1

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
    assert old == "INR -631,513"
    next(w for w in app.slider if w.label == "Night order volume change (%)").set_value(50).run()
    assert not app.exception
    assert value("Scenario contribution") != old
    next(w for w in app.button if w.label == "Reset scenario inputs").click().run()
    assert not app.exception
    assert value("Scenario contribution") == old
    next(w for w in app.selectbox if w.label == "Simulator scope").select("Bengaluru").run()
    assert not app.exception
    assert value("Scenario night orders") == "10,070"
