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
    index = index_module.SetlistIndex(concerts)
    indexed = index.search_indexed(query)
    scanned = index.search_linear(query)

    assert sorted(indexed) == expected_ids
    assert sorted(scanned) == expected_ids
