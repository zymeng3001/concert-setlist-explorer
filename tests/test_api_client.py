"""Offline tests for the setlist.fm pagination client."""

import json
from datetime import datetime, timezone
from unittest.mock import Mock, call

import pytest
from requests import ConnectionError, Response, Timeout

import api_client


@pytest.fixture
def request_mocks(monkeypatch):
    get = Mock()
    sleep = Mock()
    monkeypatch.setattr(api_client, "api_key", "test-key")
    monkeypatch.setattr(api_client.requests, "get", get)
    monkeypatch.setattr(api_client, "sleep", sleep)
    return get, sleep


def api_response(status=200, payload=None, *, body=None, retry_after=None):
    response = Response()
    response.status_code = status
    response.url = "https://api.setlist.fm/rest/1.0/artist/artist-id/setlists"
    response.encoding = "utf-8"
    response._content = json.dumps(payload).encode("utf-8") if body is None else body
    if retry_after is not None:
        response.headers["Retry-After"] = retry_after
    return response


@pytest.mark.parametrize(
    ("max_pages", "expected_ids", "expected_pages"),
    [
        (None, ["a", "b", "c", "d", "e"], [1, 2, 3]),
        (2, ["a", "b", "c", "d"], [1, 2]),
        (1, ["a", "b"], [1]),
        (9, ["a", "b", "c", "d", "e"], [1, 2, 3]),
    ],
)
def test_fetches_pages_in_order(monkeypatch, max_pages, expected_ids, expected_pages):
    fetch_page = Mock(side_effect=[
        {"total": 5, "itemsPerPage": 2, "setlist": [{"id": "a"}, {"id": "b"}]},
        {"setlist": [{"id": "c"}, {"id": "d"}]},
        {"setlist": [{"id": "e"}]},
    ])
    monkeypatch.setattr(api_client, "fetch_setlist_page", fetch_page)

    records = api_client.fetch_artist_setlists("artist-id", max_pages=max_pages)

    assert [record["id"] for record in records] == expected_ids
    assert fetch_page.call_args_list == [
        (("artist-id",), {"page": page}) for page in expected_pages
    ]


def test_later_page_error_reports_the_page_and_stops_pagination(request_mocks):
    get, sleep = request_mocks
    get.side_effect = [
        api_response(payload={"total": 3, "itemsPerPage": 1, "setlist": [{"id": "a"}]}),
        api_response(404),
    ]

    with pytest.raises(api_client.SetlistAPIError, match="page 2, HTTP 404"):
        api_client.fetch_artist_setlists("artist-id")

    assert [request.kwargs["params"]["p"] for request in get.call_args_list] == [1, 2]
    sleep.assert_not_called()


def test_deduplicates_setlist_ids_and_keeps_first_version(monkeypatch):
    fetch_page = Mock(side_effect=[
        {
            "total": 4,
            "itemsPerPage": 3,
            "setlist": [
                {"id": "a", "versionId": "old"},
                {"id": "b"},
                {"id": "a", "versionId": "middle"},
            ],
        },
        {"setlist": [{"id": "a", "versionId": "new"}, {"id": "c"}]},
    ])
    monkeypatch.setattr(api_client, "fetch_setlist_page", fetch_page)

    records = api_client.fetch_artist_setlists("artist-id")

    assert records == [
        {"id": "a", "versionId": "old"},
        {"id": "b"},
        {"id": "c"},
    ]


def test_missing_api_key_fails_before_request(monkeypatch, request_mocks):
    get, _ = request_mocks
    monkeypatch.setattr(api_client, "api_key", None)

    with pytest.raises(api_client.SetlistAPIError, match="Set SETLIST_API_KEY"):
        api_client.fetch_setlist_page("artist-id")

    get.assert_not_called()


@pytest.mark.parametrize(
    ("status", "message"),
    [
        (400, "Invalid request"),
        (401, "Authentication failed"),
        (403, "Access denied"),
        (404, "No setlists found"),
    ],
)
def test_request_errors_get_actionable_messages_without_retry(
    request_mocks, status, message
):
    get, sleep = request_mocks
    get.return_value = api_response(status)

    with pytest.raises(api_client.SetlistAPIError, match=message) as raised:
        api_client.fetch_setlist_page("artist-id")

    assert raised.value.status_code == status
    assert raised.value.page == 1
    get.assert_called_once()
    sleep.assert_not_called()


@pytest.mark.parametrize(
    ("retry_after", "expected_delay"),
    [("7", 7), ("Wed, 02 Dec 2026 17:00:08 GMT", 8), ("invalid", 1)],
)
def test_rate_limit_retries_the_same_page(
    monkeypatch, request_mocks, retry_after, expected_delay
):
    get, sleep = request_mocks
    clock = Mock()
    clock.now.return_value = datetime(2026, 12, 2, 17, tzinfo=timezone.utc)
    monkeypatch.setattr(api_client, "datetime", clock)
    payload = {"setlist": [{"id": "a"}]}
    get.side_effect = [
        api_response(429, retry_after=retry_after),
        api_response(payload=payload),
    ]

    assert api_client.fetch_setlist_page("artist-id", page=2) == payload
    assert [request.kwargs["params"]["p"] for request in get.call_args_list] == [2, 2]
    sleep.assert_called_once_with(expected_delay)


def test_long_retry_after_reports_rate_limit_without_retry(request_mocks):
    get, sleep = request_mocks
    get.return_value = api_response(429, retry_after="120")

    with pytest.raises(api_client.SetlistAPIError, match="HTTP 429.*Try again later"):
        api_client.fetch_setlist_page("artist-id")

    get.assert_called_once()
    sleep.assert_not_called()


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (Timeout(), "timed out"),
        (ConnectionError(), "Could not connect"),
        (api_response(500), "HTTP 500"),
        (api_response(502), "HTTP 502"),
        (api_response(503), "HTTP 503"),
        (api_response(504), "HTTP 504"),
        (api_response(429), "Rate limit reached"),
    ],
)
def test_temporary_errors_stop_after_two_retries(request_mocks, failure, message):
    get, sleep = request_mocks
    get.side_effect = [failure, failure, failure]

    with pytest.raises(api_client.SetlistAPIError, match=message):
        api_client.fetch_setlist_page("artist-id", page=3)

    assert [request.kwargs["params"]["p"] for request in get.call_args_list] == [3, 3, 3]
    assert sleep.call_args_list == [call(1), call(2)]


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (api_response(body=b"<html>"), "valid JSON"),
        (api_response(payload=[]), "setlist list"),
        (api_response(payload={"setlist": {}}), "setlist list"),
        (api_response(payload={"setlist": [], "itemsPerPage": 10}), "total"),
        (api_response(payload={"setlist": [], "total": 1}), "itemsPerPage"),
    ],
)
def test_invalid_response_reports_the_field_without_retry(request_mocks, response, message):
    get, sleep = request_mocks
    get.return_value = response

    with pytest.raises(api_client.SetlistAPIError, match=message) as raised:
        api_client.fetch_artist_setlists("artist-id")

    assert raised.value.page == 1
    get.assert_called_once()
    sleep.assert_not_called()


def test_record_with_missing_id_reports_its_page(request_mocks):
    get, _ = request_mocks
    get.side_effect = [
        api_response(payload={"total": 2, "itemsPerPage": 1, "setlist": [{"id": "a"}]}),
        api_response(payload={"setlist": [{}]}),
    ]

    with pytest.raises(api_client.SetlistAPIError, match="page 2.*nonempty ID"):
        api_client.fetch_artist_setlists("artist-id")


def test_rejects_setlist_records_without_ids(monkeypatch):
    fetch_page = Mock(return_value={
        "total": 1,
        "itemsPerPage": 1,
        "setlist": [{}],
    })
    monkeypatch.setattr(api_client, "fetch_setlist_page", fetch_page)

    with pytest.raises(api_client.SetlistAPIError, match="page 1.*nonempty ID"):
        api_client.fetch_artist_setlists("artist-id")


def test_search_artists_uses_name_and_relevance(request_mocks):
    get, _ = request_mocks
    matches = [{"mbid": "artist-id", "name": "Two Words"}]
    get.return_value = api_response(payload={"artist": matches})

    assert api_client.search_artists("  Two Words  ") == matches
    assert get.call_args.args == ("https://api.setlist.fm/rest/1.0/search/artists",)
    assert get.call_args.kwargs["params"] == {
        "p": 1, "artistName": "Two Words", "sort": "relevance"
    }


def test_search_returns_no_matches_for_not_found(request_mocks):
    get, sleep = request_mocks
    get.return_value = api_response(404)

    assert api_client.search_artists("Unknown Artist") == []
    sleep.assert_not_called()


def test_search_rejects_artist_without_id(request_mocks):
    get, _ = request_mocks
    get.return_value = api_response(payload={"artist": [{"name": "Two Words"}]})

    with pytest.raises(api_client.SetlistAPIError, match="artist to have a name and ID"):
        api_client.search_artists("Two Words")


def test_search_rejects_nontext_artist_description(request_mocks):
    get, _ = request_mocks
    get.return_value = api_response(payload={
        "artist": [{"mbid": "artist-id", "name": "Two Words", "disambiguation": {}}],
    })

    with pytest.raises(api_client.SetlistAPIError, match=r"artist\.disambiguation"):
        api_client.search_artists("Two Words")
