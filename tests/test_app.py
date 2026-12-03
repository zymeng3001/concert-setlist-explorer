"""Exercise the Streamlit loader and analysis views with local fixtures."""

from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture
def app_path(require_source):
    return require_source("app.py")


def submit(app, label):
    next(button for button in app.button if button.label == label).click().run()


def test_app_loads_and_keeps_usable_concerts_across_reruns(app_path, monkeypatch):
    import api_client

    search = Mock(return_value=[
        {"mbid": "other-mbid", "name": "Example Artist", "disambiguation": "Tribute"},
        {"mbid": "example-mbid", "name": "Example Artist", "disambiguation": "Original"},
    ])
    recorded_songs = {"set": [{"song": [{"name": "Signal"}, {"name": "Signal"}]}]}
    fake_fetch = Mock(return_value=[
        {"id": "usable", "eventDate": "05-09-2024", "sets": recorded_songs},
        {"id": "bad-date", "eventDate": "31-02-2024", "sets": recorded_songs},
        {"id": "unknown-songs", "eventDate": "06-09-2024"},
    ])
    monkeypatch.setattr(api_client, "search_artists", search)
    monkeypatch.setattr(api_client, "fetch_artist_setlists", fake_fetch)

    app = AppTest.from_file(str(app_path)).run()
    app.text_input(key="artist_name").set_value("  Example Artist  ")
    submit(app, "Search artists")
    search.assert_called_once_with("Example Artist")
    fake_fetch.assert_not_called()
    assert app.selectbox(key="selected_artist").options == [
        "Example Artist — Tribute", "Example Artist — Original"
    ]
    app.selectbox(key="selected_artist").select("example-mbid")
    submit(app, "Load setlists")
    assert not app.exception
    fake_fetch.assert_called_once_with("example-mbid", max_pages=2)
    assert [concert.concert_id for concert in app.session_state["concerts"]] == ["usable"]
    assert {tab.label for tab in app.tabs} == {
        "Song Frequency", "Concert Comparison", "Song History"
    }
    assert app.tabs[0].dataframe[0].value.to_dict("records") == [
        {"Song": "Signal", "Concerts": 1}
    ]

    app.run()
    assert not app.exception
    search.assert_called_once()
    fake_fetch.assert_called_once()


def test_app_shows_fetch_error_and_keeps_previous_data(app_path, concerts, monkeypatch):
    import api_client

    monkeypatch.setattr(
        api_client,
        "search_artists",
        Mock(return_value=[{"mbid": "example-mbid", "name": "Example Artist"}]),
    )
    monkeypatch.setattr(
        api_client,
        "fetch_artist_setlists",
        Mock(side_effect=api_client.SetlistAPIError("Access denied.", page=1, status_code=403)),
    )
    app = AppTest.from_file(str(app_path))
    app.session_state["concerts"] = concerts
    app.run()
    app.text_input(key="artist_name").set_value("Example Artist")
    submit(app, "Search artists")
    app.selectbox(key="selected_artist").select("example-mbid")
    submit(app, "Load setlists")

    assert not app.exception
    assert "page 1, HTTP 403" in app.error[0].value
    assert app.session_state["concerts"] == concerts
    assert app.tabs[0].dataframe[0].value.iloc[0][["Song", "Concerts"]].tolist() == [
        "Signal", 3
    ]


def test_new_search_clears_previous_options_when_no_artist_matches(app_path, monkeypatch):
    import api_client

    monkeypatch.setattr(api_client, "search_artists", Mock(side_effect=[
        [{"mbid": "old-mbid", "name": "First Artist"}],
        [],
    ]))
    app = AppTest.from_file(str(app_path)).run()
    app.text_input(key="artist_name").set_value("First Artist")
    submit(app, "Search artists")
    assert app.selectbox(key="selected_artist").options == ["First Artist"]

    app.text_input(key="artist_name").set_value("Unknown Artist")
    submit(app, "Search artists")

    assert not app.exception
    assert not app.selectbox
    assert any("No artists found" in message.value for message in app.info)


@pytest.mark.skip(reason="Comparison and history views are scheduled for the next build step.")
def test_app_displays_frequency_comparison_and_history(app_path, concerts):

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
