"""Offline tests for the setlist.fm pagination client."""

from unittest.mock import Mock

import pytest
from requests import HTTPError

import api_client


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


def test_propagates_later_page_error(monkeypatch):
    fetch_page = Mock(side_effect=[
        {"total": 2, "itemsPerPage": 1, "setlist": [{"id": "a"}]},
        HTTPError("second page failed"),
    ])
    monkeypatch.setattr(api_client, "fetch_setlist_page", fetch_page)

    with pytest.raises(HTTPError, match="second page failed"):
        api_client.fetch_artist_setlists("artist-id")
