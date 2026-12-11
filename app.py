"""Streamlit entry point for exploring setlist.fm concert records."""

from collections import Counter
from datetime import datetime

import streamlit as st

from analyzer import compare_concerts, rank_songs, song_history
from api_client import SetlistAPIError, api_key, fetch_artist_setlists, search_artists
from index import SetlistIndex, normalize_song
from models import Concert, InvalidSetlistError


def load_concerts(artist_mbid: str, max_pages: int) -> list[Concert]:
    """Fetch concerts and keep those with a usable date and recorded songs."""
    concerts = []
    for record in fetch_artist_setlists(artist_mbid, max_pages=max_pages):
        try:
            concert = Concert.from_api(record)
        except InvalidSetlistError as error:
            raise InvalidSetlistError(f"Setlist {record['id']}: {error}") from error
        if not concert.songs:
            continue
        try:
            datetime.strptime(concert.date, "%d-%m-%Y")
        except ValueError:
            continue
        concerts.append(concert)
    return concerts


def artist_label(artist: dict) -> str:
    """Show the artist name and any description provided to distinguish matches."""
    description = (artist.get("disambiguation") or "").strip()
    return f"{artist['name']} — {description}" if description else artist["name"]


def clear_analysis() -> None:
    """Discard the loaded sample and its derived state before an artist change."""
    for key in (
        "concerts", "setlist_index", "ranking_query",
        "comparison_first", "comparison_second", "song_query",
    ):
        st.session_state.pop(key, None)


def render_artist_controls() -> None:
    """Search for an artist and load setlists for the selected match."""
    with st.form("artist_search"):
        artist_name = st.text_input("Artist name", key="artist_name")
        searched = st.form_submit_button("Search artists")

    match_panel = st.empty()
    if searched:
        st.session_state["selected_artist"] = None
        st.session_state["artist_matches"] = {}
        clear_analysis()
        if not artist_name.strip():
            st.error("Enter an artist name.")
        else:
            try:
                with st.spinner("Searching artists…"):
                    matches = search_artists(artist_name.strip())
                st.session_state["artist_matches"] = {
                    artist["mbid"]: artist for artist in matches
                }
                if not matches:
                    st.info("No artists found. Try another name.")
            except SetlistAPIError as error:
                st.error(str(error))

    matches = st.session_state.get("artist_matches", {})
    if not matches:
        return
    labels = {mbid: artist_label(artist) for mbid, artist in matches.items()}
    label_counts = Counter(labels.values())
    labels = {
        mbid: f"{label} [{mbid}]" if label_counts[label] > 1 else label
        for mbid, label in labels.items()
    }
    with match_panel.container(), st.form("setlist_loader"):
        artist_mbid = st.selectbox(
            "Matching artists",
            list(matches),
            index=None,
            placeholder="Choose an artist",
            format_func=labels.__getitem__,
            key="selected_artist",
        )
        max_pages = st.number_input("Page limit", min_value=1, value=2, step=1)
        submitted = st.form_submit_button("Load setlists")

    if submitted:
        clear_analysis()
        if artist_mbid is None:
            st.error("Select a matching artist.")
        else:
            try:
                with st.spinner("Loading setlists…"):
                    concerts = load_concerts(artist_mbid, int(max_pages))
            except (SetlistAPIError, InvalidSetlistError) as error:
                st.error(str(error))
            else:
                if concerts:
                    st.session_state["concerts"] = concerts
                else:
                    st.warning(
                        "The fetched pages contain no concerts with a valid date and songs."
                    )


def render_frequency(concerts: list[Concert], index: SetlistIndex) -> None:
    """Show the full ranking alongside summaries of the loaded concerts."""
    ranking = rank_songs(index)
    table, charts = st.columns([1, 1.25], gap="large")

    with table:
        st.subheader("Song ranking")
        query = normalize_song(
            st.text_input(
                "Search songs",
                placeholder="Enter a song title or part of it",
                key="ranking_query",
            )
        )
        matches = ranking
        if query:
            matches = [
                (title, count) for title, count in ranking
                if query in normalize_song(title)
            ]
            st.caption(f"{len(matches):,} of {len(ranking):,} songs")
        else:
            st.caption(f"{len(ranking):,} distinct songs")

        if matches:
            st.dataframe(
                [
                    {
                        "Song": title,
                        "Concerts": count,
                        "Appearance rate": count / len(concerts),
                    }
                    for title, count in matches
                ],
                column_config={
                    "Appearance rate": st.column_config.NumberColumn(
                        format="percent",
                        help="Share of loaded usable concerts that included the song.",
                    ),
                },
                height=500,
                hide_index=True,
            )
        else:
            st.info("No songs match your search.")

    with charts:
        top_songs = ranking[:10]
        st.subheader("Most-played songs")
        st.vega_lite_chart(
            data=[{"Song": title, "Concerts": count} for title, count in top_songs],
            spec={
                "description": "Up to ten songs ranked by their appearances in loaded concerts.",
                "mark": {"type": "bar", "color": "#5B91FF", "tooltip": True},
                "encoding": {
                    "y": {
                        "field": "Song",
                        "type": "nominal",
                        "sort": [title for title, _ in top_songs],
                        "title": None,
                        "axis": {"labelLimit": 200, "labelOverlap": False},
                    },
                    "x": {
                        "field": "Concerts",
                        "type": "quantitative",
                        "axis": {"tickMinStep": 1, "labelFlush": True},
                    },
                },
            },
            height=max(120, 26 * len(top_songs)),
        )

        st.subheader("Loaded concerts by year")
        counts_by_year = Counter(concert.year for concert in concerts)
        st.vega_lite_chart(
            data=[
                {"Year": str(year), "Concerts": count}
                for year, count in sorted(counts_by_year.items())
            ],
            spec={
                "description": "Usable concerts in the loaded sample, grouped by year.",
                "mark": {"type": "bar", "color": "#37AA99", "tooltip": True},
                "encoding": {
                    "x": {
                        "field": "Year",
                        "type": "ordinal",
                        "sort": "ascending",
                        "title": None,
                        "axis": {"labelAngle": 0, "labelOverlap": "greedy"},
                    },
                    "y": {
                        "field": "Concerts",
                        "type": "quantitative",
                        "axis": {"tickMinStep": 1},
                    },
                },
            },
            height=170,
        )


def concert_option(concert: Concert) -> str:
    """Provide enough context to distinguish concerts in comparison controls."""
    return f"{concert.date} · {concert.venue} · {concert.concert_id}"


def render_song_list(songs: list[str]) -> None:
    """Render songs as readable bullets instead of Streamlit's object viewer."""
    if songs:
        st.markdown("\n".join(f"- {song}" for song in songs))
    else:
        st.caption("None")


def render_comparison(concerts: list[Concert]) -> None:
    """Let the user compare two setlists and inspect shared and unique songs."""
    if len(concerts) < 2:
        st.info("Load at least two concerts to compare setlists.")
        return

    concerts_by_id = {concert.concert_id: concert for concert in concerts}
    concert_ids = list(concerts_by_id)
    first_id, second_id = st.columns(2)
    with first_id:
        selected_first = st.selectbox(
            "First concert",
            concert_ids,
            format_func=lambda concert_id: concert_option(concerts_by_id[concert_id]),
            key="comparison_first",
        )
    with second_id:
        selected_second = st.selectbox(
            "Second concert",
            concert_ids,
            index=1,
            format_func=lambda concert_id: concert_option(concerts_by_id[concert_id]),
            key="comparison_second",
        )

    score, shared, first_only, second_only = compare_concerts(
        concerts_by_id[selected_first],
        concerts_by_id[selected_second],
    )
    st.metric(
        "Jaccard similarity",
        f"{score:.0%}",
        help="Shared distinct songs divided by all distinct songs in both setlists.",
    )
    shared_column, first_column, second_column = st.columns(3)
    with shared_column:
        st.subheader(f"Shared songs ({len(shared)})")
        render_song_list(shared)
    with first_column:
        first_concert = concerts_by_id[selected_first]
        st.subheader(f"Only in {first_concert.date} · {first_concert.venue} ({len(first_only)})")
        render_song_list(first_only)
    with second_column:
        second_concert = concerts_by_id[selected_second]
        st.subheader(f"Only in {second_concert.date} · {second_concert.venue} ({len(second_only)})")
        render_song_list(second_only)


def render_history(index: SetlistIndex) -> None:
    """Search for a song and list matching concerts newest first."""
    query = st.text_input(
        "Song title",
        placeholder="Enter an exact song title",
        key="song_query",
    )
    if not query.strip():
        st.info("Enter a song title to find its concert history.")
        return

    matches = song_history(index, query)
    if not matches:
        st.info("No concerts found for that song.")
        return

    st.caption(f"{len(matches):,} matching concerts")
    st.dataframe(
        [
            {
                "Date": concert.date,
                "Venue": concert.venue,
                "Tour": concert.tour or "Unknown",
            }
            for concert in matches
        ],
        hide_index=True,
        width="stretch",
    )


def render_dashboard(concerts: list[Concert], index: SetlistIndex) -> None:
    """Render the dashboard for the active set of loaded concerts."""
    st.title("Concert Setlist Explorer")
    st.caption(f"{concerts[0].artist} · {len(concerts)} usable concerts")
    frequency, comparison, history = st.tabs(
        ["Song Frequency", "Concert Comparison", "Song History"]
    )
    with frequency:
        render_frequency(concerts, index)
    with comparison:
        render_comparison(concerts)
    with history:
        render_history(index)

    sources = [concert for concert in concerts if concert.url]
    if sources:
        with st.expander("Source setlists on setlist.fm"):
            st.markdown(
                "\n".join(
                    f"- [{concert.date} · {concert.venue}]({concert.url})"
                    for concert in sources
                )
            )


def main() -> None:
    """Render the sidebar and show results only after a successful load."""
    st.set_page_config(page_title="Concert Setlist Explorer", layout="wide")
    results_panel = st.empty()
    with st.sidebar:
        if not api_key:
            st.info(
                "To load live setlists, add a setlist.fm API key as "
                "`SETLIST_API_KEY` in your local `.env` file, then restart the app. "
                "[Get an API key](https://api.setlist.fm/docs/1.0/index.html)"
            )
        render_artist_controls()

    concerts = st.session_state.get("concerts")
    if concerts:
        index = st.session_state.get("setlist_index")
        if index is None:
            index = SetlistIndex(concerts)
            st.session_state["setlist_index"] = index
        with results_panel.container():
            render_dashboard(concerts, index)
    elif "artist_matches" not in st.session_state:
        with results_panel.container():
            st.title("Concert Setlist Explorer")
            st.markdown(
                "Search for an artist in the sidebar, choose a match, "
                "then click **Load setlists** to explore their concerts."
            )


if __name__ == "__main__":
    main()
