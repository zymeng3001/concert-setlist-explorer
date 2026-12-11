"""Find artists and fetch their setlists from the setlist.fm API."""

import os
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from time import sleep

import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("SETLIST_API_KEY")


MAX_RETRIES = 2
MAX_RETRY_DELAY = 30
RETRYABLE_STATUSES = {429, 500, 502, 503, 504}
HTTP_MESSAGES = {
    400: "Invalid request. Check the artist search terms or setlist page.",
    401: "Authentication failed. Check SETLIST_API_KEY.",
    403: "Access denied. Check SETLIST_API_KEY and its API access.",
    429: "Rate limit reached. Try again later or fetch fewer pages.",
}


class SetlistAPIError(RuntimeError):
    """An API failure with the requested page and optional HTTP error status."""

    def __init__(self, message: str, *, page: int, status_code: int | None = None):
        self.page = page
        self.status_code = status_code
        status = f", HTTP {status_code}" if status_code is not None else ""
        super().__init__(f"setlist.fm (page {page}{status}): {message}")


def _retry_delay(retry_after: str | None, attempt: int) -> float:
    """Use Retry-After seconds or an HTTP date, otherwise use exponential backoff."""
    if retry_after is None:
        return 2 ** attempt
    try:
        seconds = int(retry_after)
    except ValueError:
        try:
            retry_date = parsedate_to_datetime(retry_after)
        except ValueError:
            return 2 ** attempt
        if retry_date.tzinfo is None:
            retry_date = retry_date.replace(tzinfo=timezone.utc)
        return max(0, (retry_date - datetime.now(timezone.utc)).total_seconds())
    return seconds if seconds >= 0 else 2 ** attempt


def _decode_page(response: requests.Response, page: int, not_found: str) -> object:
    try:
        response.raise_for_status()
    except requests.HTTPError as error:
        status = response.status_code
        if status == 404:
            message = not_found
        elif status >= 500:
            message = "The setlist.fm server returned an error. Try again later."
        else:
            message = HTTP_MESSAGES.get(status, "setlist.fm rejected the request.")
        raise SetlistAPIError(message, page=page, status_code=status) from error

    try:
        return response.json()
    except requests.exceptions.JSONDecodeError as error:
        raise SetlistAPIError("Expected a valid JSON response.", page=page) from error


def _fetch_json(path: str, page: int, not_found: str, **query: str) -> object:
    """Request a JSON page, retrying temporary failures at most twice."""
    if not api_key:
        raise SetlistAPIError("Set SETLIST_API_KEY in your local .env file.", page=page)

    attempt = 0
    while True:
        try:
            response = requests.get(
                f"https://api.setlist.fm/rest/1.0/{path}",
                headers={"Accept": "application/json", "x-api-key": api_key},
                params={"p": page, **query},
                timeout=15,
            )
        except (requests.Timeout, requests.ConnectionError) as error:
            if attempt == MAX_RETRIES:
                message = (
                    "The request timed out."
                    if isinstance(error, requests.Timeout)
                    else "Could not connect to setlist.fm."
                )
                raise SetlistAPIError(message, page=page) from error
            delay = _retry_delay(None, attempt)
        except requests.RequestException as error:
            raise SetlistAPIError("Could not complete the request.", page=page) from error
        else:
            status = response.status_code
            if status not in RETRYABLE_STATUSES or attempt == MAX_RETRIES:
                return _decode_page(response, page, not_found)
            delay = _retry_delay(response.headers.get("Retry-After"), attempt)
            if delay > MAX_RETRY_DELAY:
                raise SetlistAPIError(
                    f"Try again later. The requested wait exceeds {MAX_RETRY_DELAY} seconds.",
                    page=page,
                    status_code=status,
                )

        sleep(delay)
        attempt += 1


def search_artists(name: str) -> list[dict]:
    """Return the first page of artist matches, ordered by API relevance."""
    name = name.strip()
    if not name:
        return []

    try:
        payload = _fetch_json(
            "search/artists", 1, "No matching artists found.",
            artistName=name, sort="relevance",
        )
    except SetlistAPIError as error:
        if error.status_code == 404:
            return []
        raise

    artists = payload.get("artist") if isinstance(payload, dict) else None
    if not isinstance(artists, list):
        raise SetlistAPIError("Expected a JSON object with an artist list.", page=1)
    for artist in artists:
        if not isinstance(artist, dict) or not all(
            isinstance(artist.get(field), str) and artist[field].strip()
            for field in ("mbid", "name")
        ):
            raise SetlistAPIError("Expected each artist to have a name and ID.", page=1)
        description = artist.get("disambiguation")
        if description is not None and not isinstance(description, str):
            raise SetlistAPIError("Expected artist.disambiguation to be a string.", page=1)
    return artists


def fetch_setlist_page(artist_mbid: str, page: int = 1) -> dict:
    """Fetch one page of setlists for an artist."""
    not_found = (
        "No setlists found for this artist."
        if page == 1
        else "The requested setlist page was not found."
    )
    payload = _fetch_json(f"artist/{artist_mbid}/setlists", page, not_found)
    if not isinstance(payload, dict) or not isinstance(payload.get("setlist"), list):
        raise SetlistAPIError("Expected a JSON object with a setlist list.", page=page)
    return payload


def fetch_artist_setlists(
    artist_mbid: str, *, max_pages: int | None = None
) -> list[dict]:
    """Return unique raw setlists in API order, optionally limiting pages fetched.

    The first page's pagination metadata determines the number of requests.
    Duplicate IDs keep their first returned record, even if versions differ.
    Request errors propagate to the caller without returning a partial list.
    """
    if max_pages is not None and max_pages < 1:
        raise ValueError("max_pages must be at least 1.")

    first_page = fetch_setlist_page(artist_mbid, page=1)
    total = first_page.get("total")
    page_size = first_page.get("itemsPerPage")
    if type(total) is not int or total < 0:
        raise SetlistAPIError("Expected a nonnegative total.", page=1)
    if type(page_size) is not int or page_size < 1:
        raise SetlistAPIError("Expected a positive itemsPerPage.", page=1)

    page_count = (total + page_size - 1) // page_size
    if max_pages is not None:
        page_count = min(page_count, max_pages)

    records_by_id = {}
    for page_number in range(1, max(1, page_count) + 1):
        payload = (
            first_page
            if page_number == 1
            else fetch_setlist_page(artist_mbid, page=page_number)
        )
        for record in payload["setlist"]:
            setlist_id = record.get("id") if isinstance(record, dict) else None
            if not isinstance(setlist_id, str) or not setlist_id.strip():
                raise SetlistAPIError(
                    "Expected each setlist record to have a nonempty ID.",
                    page=page_number,
                )
            records_by_id.setdefault(setlist_id, record)
    return list(records_by_id.values())
