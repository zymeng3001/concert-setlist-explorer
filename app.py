"""Streamlit entry point for exploring setlist.fm concert records."""

from collections import Counter
from datetime import datetime

import streamlit as st

from analyzer import song_frequency
from api_client import SetlistAPIError, fetch_artist_setlists, search_artists
from index import normalize_song
from models import Concert


def load_concerts(artist_mbid: str, max_pages: int) -> list[Concert]:
    """Fetch concerts and keep those with a usable date and recorded songs."""
    concerts = []
    for record in fetch_artist_setlists(artist_mbid, max_pages=max_pages):
        concert = Concert.from_api(record)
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
    description = artist.get("disambiguation")
    return f"{artist['name']} — {description}" if description else artist["name"]


def render_artist_controls() -> None:
    """Search for an artist and load setlists for the selected match."""
    with st.form("artist_search"):
        artist_name = st.text_input("Artist name", key="artist_name")
        searched = st.form_submit_button("Search artists")

    match_panel = st.empty()
    if searched:
        st.session_state["selected_artist"] = None
        st.session_state["artist_matches"] = {}
        st.session_state.pop("concerts", None)
        st.session_state.pop("ranking_query", None)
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
    with match_panel.container(), st.form("setlist_loader"):
        artist_mbid = st.selectbox(
            "Matching artists",
            list(matches),
            index=None,
            placeholder="Choose an artist",
            format_func=lambda mbid: artist_label(matches[mbid]),
            key="selected_artist",
        )
        max_pages = st.number_input("Page limit", min_value=1, value=2, step=1)
        submitted = st.form_submit_button("Load setlists")

    if submitted:
        st.session_state.pop("concerts", None)
        st.session_state.pop("ranking_query", None)
        if artist_mbid is None:
            st.error("Select a matching artist.")
        else:
            try:
                with st.spinner("Loading setlists…"):
                    concerts = load_concerts(artist_mbid, int(max_pages))
            except SetlistAPIError as error:
                st.error(str(error))
            else:
                if concerts:
                    st.session_state["concerts"] = concerts
                else:
                    st.warning(
                        "The fetched pages contain no concerts with a valid date and songs."
                    )


def render_frequency(concerts: list[Concert]) -> None:
    """Show the full ranking alongside summaries of the loaded concerts."""
    ranking = song_frequency(concerts)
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


def render_dashboard(concerts: list[Concert]) -> None:
    """Render the dashboard for the active set of loaded concerts."""
    st.title("Concert Setlist Explorer")
    st.caption(f"{concerts[0].artist} · {len(concerts)} usable concerts")
    frequency, comparison, history = st.tabs(
        ["Song Frequency", "Concert Comparison", "Song History"]
    )
    with frequency:
        render_frequency(concerts)
    with comparison:
        st.info("Concert comparison is coming in the next build step.")
    with history:
        st.info("Song history is coming in the next build step.")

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
        render_artist_controls()

    concerts = st.session_state.get("concerts")
    if concerts:
        with results_panel.container():
            render_dashboard(concerts)


if __name__ == "__main__":
    main()
