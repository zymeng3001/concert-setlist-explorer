"""Contract tests for frequency, Jaccard similarity, and song history."""

import pytest


@pytest.fixture
def analyzer_module(require_source):
    require_source("analyzer.py")
    import analyzer

    return analyzer


def test_song_frequency_counts_concerts_and_breaks_ties_by_title(
    analyzer_module, concerts
):
    assert analyzer_module.song_frequency(concerts) == [
        ("Signal", 3),
        ("B-side", 2),
        ("Closer", 1),
        ("Encore", 1),
        ("Intro", 1),
    ]


def test_comparison_uses_distinct_song_union_for_jaccard(analyzer_module, concerts):
    older, _, newer, _ = concerts
    score, shared, only_first, only_second = analyzer_module.compare_concerts(
        older, newer
    )

    assert score == pytest.approx(0.25)
    assert set(shared) == {"Signal"}
    assert set(only_first) == {"Closer"}
    assert set(only_second) == {"B-side", "Intro"}


@pytest.mark.parametrize(("second", "expected"), [(0, 1.0), (3, 0.0)])
def test_comparison_handles_identical_and_disjoint_setlists(
    analyzer_module, concerts, second, expected
):
    score, *_ = analyzer_module.compare_concerts(concerts[0], concerts[second])
    assert score == pytest.approx(expected)


def test_song_history_sorts_by_real_date_then_concert_id(
    analyzer_module, require_source, concerts
):
    require_source("index.py")
    from index import SongIndex

    song_index = SongIndex(concerts)
    history = analyzer_module.song_history(song_index, "  signal  ")

    assert [(concert.concert_id, concert.date, concert.venue) for concert in history] == [
        ("same-day-a", "02-01-2024", "West Hall"),
        ("same-day-b", "02-01-2024", "East Hall"),
        ("old", "31-12-2023", "Old Hall"),
    ]
    assert analyzer_module.song_history(song_index, "Missing Song") == []
