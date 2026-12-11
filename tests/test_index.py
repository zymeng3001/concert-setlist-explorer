"""Behavioral tests for the inverted index and linear baseline."""

import pytest

from index import SetlistIndex


@pytest.mark.parametrize(
    ("query", "expected_ids"),
    [
        ("  sIgNaL  ", ["old", "same-day-a", "same-day-b"]),
        ("Encore", ["different"]),
        ("Missing Song", []),
    ],
)
def test_index_and_linear_scan_find_exactly_the_expected_concerts(
    concerts, query, expected_ids
):
    index = SetlistIndex(concerts)
    indexed = index.search_indexed(query)
    scanned = index.search_linear(query)

    assert sorted(indexed) == expected_ids
    assert sorted(scanned) == expected_ids
