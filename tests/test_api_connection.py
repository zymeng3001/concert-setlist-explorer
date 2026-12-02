"""Opt-in smoke test for the live setlist.fm API."""

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pytest


# The Beatles' MusicBrainz ID is used in the setlist.fm endpoint documentation.
SETLISTS_URL = (
    "https://api.setlist.fm/rest/1.0/artist/"
    "b10bbbfc-cf9e-42e0-be17-e2c3e1d2600d/setlists?p=1"
)


@pytest.mark.skipif(
    os.environ.get("RUN_LIVE_API_TESTS") != "1",
    reason="Set RUN_LIVE_API_TESTS=1 to make a live setlist.fm request.",
)
def test_setlist_api_connection():
    """A valid API key should return a JSON page with real setlist records."""
    api_key = os.environ.get("SETLIST_API_KEY", "").strip()
    if not api_key:
        pytest.fail("Export SETLIST_API_KEY before running the live test.", pytrace=False)

    request = Request(
        SETLISTS_URL,
        headers={"Accept": "application/json", "x-api-key": api_key},
    )
    try:
        with urlopen(request, timeout=15) as response:
            assert response.status == 200
            payload = json.load(response)
    except HTTPError as error:
        pytest.fail(f"setlist.fm returned HTTP {error.code}.", pytrace=False)
    except (URLError, TimeoutError):
        pytest.fail("Could not connect to setlist.fm within the request timeout.", pytrace=False)
    except (UnicodeDecodeError, json.JSONDecodeError):
        pytest.fail("setlist.fm did not return valid JSON.", pytrace=False)

    assert isinstance(payload, dict), "Expected a JSON object."
    setlists = payload.get("setlist")
    assert isinstance(setlists, list) and setlists, "Expected a nonempty setlist page."
    assert any(
        isinstance(record, dict) and record.get("id") and record.get("eventDate")
        for record in setlists
    ), "Expected a setlist with an ID and event date."
