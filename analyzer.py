"""User-facing analytics defined over a fixed set of fetched concerts."""
from datetime import datetime
from models import Concert
from index import SetlistIndex, normalize_song


def _newest_first_key(concert: Concert) -> tuple[int, str]:
    date_ordinal = datetime.strptime(concert.date, "%d-%m-%Y").toordinal()
    return -date_ordinal, concert.concert_id


def _normalized_titles(concert: Concert) -> dict[str, str]:
    titles = {}
    for title in concert.songs:
        key = normalize_song(title)
        if key:
            titles.setdefault(key, title.strip())
    return titles


def song_frequency(concerts: list[Concert]) -> list[tuple[str, int]]:
    """Rank titles by the number of concerts containing them."""
    return rank_songs(SetlistIndex(concerts))


def rank_songs(index: SetlistIndex) -> list[tuple[str, int]]:
    """Rank songs using an existing index."""
    return [
        (index.display_titles[title], count)
        for title, count in index.ranked_counts()
    ]


def compare_concerts(
    first: Concert, second: Concert
) -> tuple[float, list[str], list[str], list[str]]:
    """Compare distinct normalized titles using Jaccard similarity."""
    first_titles = _normalized_titles(first)
    second_titles = _normalized_titles(second)
    first_keys = set(first_titles)
    second_keys = set(second_titles)
    union = first_keys | second_keys
    if not union:
        raise ValueError("Both concerts must have at least one recorded song")

    display_titles = first_titles.copy()
    for key, title in second_titles.items():
        display_titles.setdefault(key, title)
    shared = first_keys & second_keys
    first_only = first_keys - second_keys
    second_only = second_keys - first_keys
    return (
        len(shared) / len(union),
        [display_titles[key] for key in sorted(shared)],
        [display_titles[key] for key in sorted(first_only)],
        [display_titles[key] for key in sorted(second_only)],
    )


def song_history(index: SetlistIndex, song: str) -> list[Concert]:
    """Return matching concerts newest first, breaking date ties by concert ID."""
    return sorted(
        (index.concerts[concert_id] for concert_id in index.search_indexed(song)),
        key=_newest_first_key,
    )


class SetlistAnalyzer:
    """Analyze a collection of concerts using the setlist index."""

    def __init__(self, concerts: list[Concert]):
        """Create an analyzer for the supplied concerts."""
        self.index = SetlistIndex(concerts)

    @property
    def concerts(self) -> list[Concert]:
        """Return the indexed concerts in their original insertion order."""
        return list(self.index.concerts.values())

    def filter_concerts(self, year: int | None = None, tour: str | None = None,
                        recorded_only: bool = True) -> list[Concert]:
        """Filter concerts and sort matches by date, then concert ID.

        By default, concerts without recorded songs are excluded.
        """
        result = []
        for concert in self.concerts:
            if recorded_only and not concert.has_setlist:
                continue
            if year is not None and concert.year != year:
                continue
            if tour is not None and concert.tour != tour:
                continue
            result.append(concert)
        return sorted(result, key=_newest_first_key)

    def top_songs(self, n: int = 10, year: int | None = None,
                  tour: str | None = None) -> list[tuple[str, int]]:
        """Rank songs by matching concert count, optionally filtered by year or tour."""
        ids = {c.concert_id for c in self.filter_concerts(year, tour)}
        return self.index.top_songs(n=n, allowed_ids=ids)

    def song_history(self, song: str, year: int | None = None,
                     tour: str | None = None) -> list[Concert]:
        """Return matching concerts in date order, with optional year or tour filters."""
        return [
            concert for concert in song_history(self.index, song)
            if (year is None or concert.year == year)
            and (tour is None or concert.tour == tour)
        ]

    def jaccard_similarity(self, first_id: str, second_id: str) -> dict:
        """Compare two indexed concerts and return normalized title groups."""
        a = self.index.concerts[first_id]
        b = self.index.concerts[second_id]
        if not a.has_setlist or not b.has_setlist:
            raise ValueError("Both concerts must have at least one recorded song")
        similarity, shared, first_only, second_only = compare_concerts(a, b)
        return {
            "similarity": similarity,
            "shared": [normalize_song(title) for title in shared],
            "first_only": [normalize_song(title) for title in first_only],
            "second_only": [normalize_song(title) for title in second_only],
            "first": a,
            "second": b,
        }

    def yearly_song_frequency(self, song: str, year: int | None = None,
                              tour: str | None = None) -> dict[int, int]:
        """Include zero-match years within the filtered recorded sample."""
        counts = {c.year: 0 for c in self.filter_concerts(year, tour)}
        for c in self.song_history(song, year, tour):
            counts[c.year] += 1
        return dict(sorted(counts.items()))
