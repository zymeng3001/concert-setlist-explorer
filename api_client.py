"""Fetch artist setlists from the setlist.fm API."""

import os

import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("SETLIST_API_KEY")

def fetch_setlist_page(artist_mbid, page=1):
    """Fetch one page of setlists for an artist."""
    if not api_key:
        raise RuntimeError("Set SETLIST_API_KEY in your local .env file.")

    response = requests.get(
        f"https://api.setlist.fm/rest/1.0/artist/{artist_mbid}/setlists",
        headers={"Accept": "application/json", "x-api-key": api_key},
        params={"p": page},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def fetch_artist_setlists(
    artist_mbid: str, *, max_pages: int | None = None
) -> list[dict]:
    """Return raw setlist records in API order, optionally limiting the pages fetched.

    The first page's pagination metadata determines the number of requests.
    Request errors propagate to the caller without returning a partial list.
    """
    if max_pages is not None and max_pages < 1:
        raise ValueError("max_pages must be at least 1.")

    first_page = fetch_setlist_page(artist_mbid, page=1)
    total = first_page.get("total")
    page_size = first_page.get("itemsPerPage")
    if not isinstance(total, int) or total < 0:
        raise ValueError("Expected a nonnegative setlist total from setlist.fm.")
    if not isinstance(page_size, int) or page_size < 1:
        raise ValueError("Expected a positive page size from setlist.fm.")

    page_count = (total + page_size - 1) // page_size
    if max_pages is not None:
        page_count = min(page_count, max_pages)

    records = list(first_page["setlist"])
    for page_number in range(2, page_count + 1):
        page = fetch_setlist_page(artist_mbid, page=page_number)
        records.extend(page["setlist"])
    return records
