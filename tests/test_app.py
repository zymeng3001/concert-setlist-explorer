"""Exercise all three Streamlit views with local concert fixtures."""

import pytest


@pytest.fixture
def app_path(require_source):
    return require_source("app.py")


def test_app_displays_frequency_comparison_and_history(app_path, concerts):
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(app_path))
    app.session_state["concerts"] = concerts
    app.run()
    assert not app.exception

    app.selectbox(key="comparison_first").select("old")
    app.selectbox(key="comparison_second").select("same-day-a")
    app.text_input(key="song_query").set_value("  signal  ")
    app.run()
    assert not app.exception

    tabs = {tab.label: tab for tab in app.tabs}
    ranking = tabs["Song Frequency"].dataframe[0].value
    assert ranking.iloc[0][["Song", "Concerts"]].tolist() == ["Signal", 3]

    similarity = tabs["Concert Comparison"].metric[0].value
    assert similarity.endswith("%")
    assert float(similarity.rstrip("%")) == pytest.approx(25.0)

    history = tabs["Song History"].dataframe[0].value
    assert history["Venue"].tolist() == ["West Hall", "East Hall", "Old Hall"]
