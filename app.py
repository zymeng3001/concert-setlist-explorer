"""Streamlit entry point for exploring setlist.fm concert records."""

from datetime import datetime

import streamlit as st

from analyzer import song_frequency
from api_client import SetlistAPIError, fetch_artist_setlists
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


def main() -> None:
    """Render loading controls and the first release's three tabs."""
    st.title("Concert Setlist Explorer")

    with st.sidebar.form("setlist_loader"):
        artist_mbid = st.text_input("Artist MusicBrainz ID", key="artist_mbid")
        max_pages = st.number_input("Page limit", min_value=1, value=2, step=1)
        submitted = st.form_submit_button("Load setlists")

    if submitted:
        if not artist_mbid.strip():
            st.error("Enter an artist MusicBrainz ID.")
        else:
            try:
                with st.spinner("Loading setlists…"):
                    st.session_state["concerts"] = load_concerts(
                        artist_mbid.strip(), int(max_pages)
                    )
            except SetlistAPIError as error:
                st.error(str(error))

    concerts = st.session_state.get("concerts")
    if concerts is None:
        st.info("Enter an artist MusicBrainz ID to load setlists.")
        return
    if not concerts:
        st.warning("The fetched pages contain no concerts with a valid date and songs.")
        return

    st.caption(f"{concerts[0].artist} · {len(concerts)} usable concerts")
    frequency, comparison, history = st.tabs(
        ["Song Frequency", "Concert Comparison", "Song History"]
    )
    with frequency:
        ranking = song_frequency(concerts)
        st.dataframe(
            {
                "Song": [title for title, _ in ranking],
                "Concerts": [count for _, count in ranking],
            },
            hide_index=True,
        )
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


if __name__ == "__main__":
    main()
