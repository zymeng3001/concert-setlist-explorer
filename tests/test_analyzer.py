"""Contract tests for frequency, Jaccard similarity, and song history."""

import pytest

from analyzer import SetlistAnalyzer, compare_concerts, song_frequency, song_history
from index import SetlistIndex


def test_song_frequency_counts_concerts_and_breaks_ties_by_title(concerts):
    assert song_frequency(concerts) == [
        ("Signal", 3),
        ("B-side", 2),
        ("Closer", 1),
        ("Encore", 1),
        ("Intro", 1),
    ]


def test_comparison_uses_distinct_song_union_for_jaccard(concerts):
    older, _, newer, _ = concerts
    score, shared, only_first, only_second = compare_concerts(older, newer)

    assert score == pytest.approx(0.25)
    assert set(shared) == {"Signal"}
    assert set(only_first) == {"Closer"}
    assert set(only_second) == {"B-side", "Intro"}


@pytest.mark.parametrize(("second", "expected"), [(0, 1.0), (3, 0.0)])
def test_comparison_handles_identical_and_disjoint_setlists(
    concerts, second, expected
):
    score, *_ = compare_concerts(concerts[0], concerts[second])
    assert score == pytest.approx(expected)


def test_song_history_sorts_by_real_date_then_concert_id(concerts):
    song_index = SetlistIndex(concerts)
    history = song_history(song_index, "  signal  ")

    assert [(concert.concert_id, concert.date, concert.venue) for concert in history] == [
        ("same-day-a", "02-01-2024", "West Hall"),
        ("same-day-b", "02-01-2024", "East Hall"),
        ("old", "31-12-2023", "Old Hall"),
    ]
    assert song_history(song_index, "Missing Song") == []


def test_analyzer_methods_keep_filtered_history_and_normalized_comparison(concerts):
    analyzer = SetlistAnalyzer(concerts)
    earlier, _, newer, _ = concerts
    newer.tour = "Summer Tour"

    assert analyzer.song_history("signal", year=2024, tour="Summer Tour") == [newer]
    assert analyzer.top_songs(n=2, year=2024) == [("b-side", 2), ("signal", 2)]
    result = analyzer.jaccard_similarity(earlier.concert_id, newer.concert_id)
    assert result["similarity"] == pytest.approx(0.25)
    assert result["shared"] == ["signal"]
    assert result["first_only"] == ["closer"]
    assert result["second_only"] == ["b-side", "intro"]
