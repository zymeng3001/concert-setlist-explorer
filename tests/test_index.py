"""Behavioral tests for the inverted index and linear baseline."""

import pytest


@pytest.fixture
def index_module(require_source):
    require_source("index.py")
    import index

    return index


@pytest.mark.parametrize(
    ("query", "expected_ids"),
    [
        ("  sIgNaL  ", ["old", "same-day-a", "same-day-b"]),
        ("Encore", ["different"]),
        ("Missing Song", []),
    ],
)
def test_index_and_linear_scan_find_exactly_the_expected_concerts(
    index_module, concerts, query, expected_ids
):
    indexed = index_module.SongIndex(concerts).search(query)
    scanned = index_module.linear_search(concerts, query)

    assert sorted(concert.concert_id for concert in indexed) == expected_ids
    assert sorted(concert.concert_id for concert in scanned) == expected_ids
