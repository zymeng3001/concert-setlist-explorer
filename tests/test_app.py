"""Exercise the Streamlit loader and analysis views with local fixtures."""

import json
from pathlib import Path
from unittest.mock import Mock

import pyarrow as pa
import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture
def app_path():
    return Path(__file__).resolve().parents[1] / "app.py"


def submit(app, label):
    next(button for button in app.button if button.label == label).click().run()


def test_app_shows_api_key_setup_before_search(app_path, monkeypatch):
    import api_client

    monkeypatch.setattr(api_client, "api_key", None)
    app = AppTest.from_file(str(app_path)).run()

    assert not app.exception
    assert any("SETLIST_API_KEY" in message.value for message in app.sidebar.info)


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
    assert app.title[0].value == "Concert Setlist Explorer"
    assert any("Search for an artist in the sidebar" in item.value for item in app.markdown)
    assert not app.tabs
    search.assert_not_called()
    fake_fetch.assert_not_called()
    app.text_input(key="artist_name").set_value("  Example Artist  ")
    submit(app, "Search artists")
    assert not app.title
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
        {"Song": "Signal", "Concerts": 1, "Appearance rate": 1.0}
    ]

    app.run()
    assert not app.exception
    search.assert_called_once()
    fake_fetch.assert_called_once()


def test_app_distinguishes_identical_artist_labels_and_loads_selected_id(app_path, monkeypatch):
    import api_client

    monkeypatch.setattr(
        api_client, "search_artists",
        Mock(return_value=[
            {"mbid": "first-id", "name": "Same Artist"},
            {"mbid": "second-id", "name": "Same Artist"},
        ]),
    )
    fetch = Mock(return_value=[])
    monkeypatch.setattr(api_client, "fetch_artist_setlists", fetch)

    app = AppTest.from_file(str(app_path)).run()
    app.text_input(key="artist_name").set_value("Same Artist")
    submit(app, "Search artists")
    selector = app.selectbox(key="selected_artist")
    assert selector.options == ["Same Artist [first-id]", "Same Artist [second-id]"]
    selector.select("second-id")
    submit(app, "Load setlists")

    assert not app.exception
    fetch.assert_called_once_with("second-id", max_pages=2)


def test_app_reports_nested_setlist_error_without_showing_partial_results(app_path, monkeypatch):
    import api_client

    monkeypatch.setattr(
        api_client, "search_artists",
        Mock(return_value=[{"mbid": "artist-id", "name": "Example Artist"}]),
    )
    monkeypatch.setattr(
        api_client, "fetch_artist_setlists",
        Mock(return_value=[
            {
                "id": "good", "eventDate": "05-09-2024",
                "sets": {"set": [{"song": [{"name": "Signal"}]}]},
            },
            {"id": "bad", "sets": {"set": [{"song": "invalid"}]}},
        ]),
    )

    app = AppTest.from_file(str(app_path)).run()
    app.text_input(key="artist_name").set_value("Example Artist")
    submit(app, "Search artists")
    app.selectbox(key="selected_artist").select("artist-id")
    submit(app, "Load setlists")

    assert not app.exception
    assert app.error[0].value == "Setlist bad: sets.set[0].song must be a JSON array."
    assert "concerts" not in app.session_state
    assert not app.tabs


def test_app_shows_fetch_error_and_keeps_dashboard_empty(app_path, concerts, monkeypatch):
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
    assert app.tabs
    app.text_input(key="artist_name").set_value("Example Artist")
    submit(app, "Search artists")
    assert not app.tabs
    app.selectbox(key="selected_artist").select("example-mbid")
    submit(app, "Load setlists")

    assert not app.exception
    assert "page 1, HTTP 403" in app.error[0].value
    assert "concerts" not in app.session_state
    assert not app.tabs


def test_new_search_resets_selection_and_waits_for_a_successful_load(app_path, monkeypatch):
    import api_client

    artists = [
        {"mbid": "first", "name": "First Artist"},
        {"mbid": "second", "name": "Second Artist"},
    ]
    monkeypatch.setattr(api_client, "search_artists", Mock(return_value=artists))
    fetch = Mock(side_effect=[
        [{
            "id": "first-concert", "eventDate": "05-09-2024", "artist": artists[0],
            "sets": {"set": [{"song": [{"name": "First Song"}]}]},
        }],
        [{
            "id": "second-concert", "eventDate": "05-09-2024", "artist": artists[1],
            "sets": {"set": [{"song": [{"name": "Second Song"}]}]},
        }],
    ])
    monkeypatch.setattr(api_client, "fetch_artist_setlists", fetch)

    app = AppTest.from_file(str(app_path)).run()
    app.text_input(key="artist_name").set_value("First Artist")
    submit(app, "Search artists")
    app.selectbox(key="selected_artist").select("first")
    submit(app, "Load setlists")
    app.text_input(key="ranking_query").set_value("First Song").run()
    assert app.tabs[0].dataframe[0].value["Song"].tolist() == ["First Song"]

    app.text_input(key="artist_name").set_value("Second Artist")
    submit(app, "Search artists")
    assert not app.exception
    assert app.selectbox(key="selected_artist").value is None
    assert app.selectbox(key="selected_artist").options == ["First Artist", "Second Artist"]
    assert not app.tabs
    assert not app.dataframe
    assert not app.get("vega_lite_chart")
    assert "concerts" not in app.session_state
    assert "setlist_index" not in app.session_state

    submit(app, "Load setlists")
    assert app.error[0].value == "Select a matching artist."
    assert not app.tabs
    fetch.assert_called_once_with("first", max_pages=2)

    app.selectbox(key="selected_artist").select("second")
    submit(app, "Load setlists")
    assert not app.exception
    assert app.text_input(key="ranking_query").value == ""
    assert app.tabs[0].dataframe[0].value["Song"].tolist() == ["Second Song"]
    assert fetch.call_args.args == ("second",)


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


def test_frequency_charts_show_top_songs_and_loaded_year_counts(app_path, concerts):
    from models import Concert

    extra = Concert(
        "extra", "Example Artist", "09-02-2024", "New Hall",
        [f"Extra {number}" for number in range(10)],
    )
    app = AppTest.from_file(str(app_path))
    app.session_state["concerts"] = [*concerts, extra]
    app.run()
    assert not app.exception

    frequency = app.tabs[0]
    ranking = frequency.dataframe[0].value
    assert len(ranking) > 10
    top_chart, year_chart = frequency.get("vega_lite_chart")
    top_rows = pa.ipc.open_stream(top_chart.proto.data.data).read_all().to_pylist()
    year_rows = pa.ipc.open_stream(year_chart.proto.data.data).read_all().to_pylist()

    assert top_rows == ranking[["Song", "Concerts"]].head(10).to_dict("records")
    assert top_rows[0] == {"Song": "Signal", "Concerts": 3}
    song_axis = json.loads(top_chart.proto.spec)["encoding"]["y"]
    assert song_axis["sort"] == [row["Song"] for row in top_rows]
    assert song_axis["axis"]["labelOverlap"] is False
    assert year_rows == [
        {"Year": "2023", "Concerts": 1},
        {"Year": "2024", "Concerts": 4},
    ]


def test_ranking_search_preserves_appearance_rates_and_chart_data(app_path, concerts):
    app = AppTest.from_file(str(app_path))
    app.session_state["concerts"] = concerts
    app.run()
    frequency = app.tabs[0]
    original_ranking = frequency.dataframe[0].value.to_dict("records")
    original_charts = [
        chart.proto.data.data for chart in frequency.get("vega_lite_chart")
    ]
    assert original_ranking[0] == {
        "Song": "Signal", "Concerts": 3, "Appearance rate": 0.75
    }

    app.text_input(key="ranking_query").set_value("  SiDe  ").run()
    frequency = app.tabs[0]
    assert not app.exception
    assert frequency.dataframe[0].value.to_dict("records") == [
        {"Song": "B-side", "Concerts": 2, "Appearance rate": 0.5}
    ]
    assert [
        chart.proto.data.data for chart in frequency.get("vega_lite_chart")
    ] == original_charts

    app.text_input(key="ranking_query").set_value("Missing title").run()
    assert not app.tabs[0].dataframe
    assert app.tabs[0].info[0].value == "No songs match your search."

    app.text_input(key="ranking_query").set_value("").run()
    assert app.tabs[0].dataframe[0].value.to_dict("records") == original_ranking


def test_app_displays_frequency_comparison_and_history(app_path, concerts, monkeypatch):
    import index

    build_index = Mock(wraps=index.SetlistIndex)
    monkeypatch.setattr(index, "SetlistIndex", build_index)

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
    assert any(
        "Signal" in element.value
        for element in tabs["Concert Comparison"].markdown
    )

    history = tabs["Song History"].dataframe[0].value
    assert history["Venue"].tolist() == ["West Hall", "East Hall", "Old Hall"]
    build_index.assert_called_once_with(concerts)
