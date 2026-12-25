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
