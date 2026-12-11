"""Inverted index and exhaustive baseline for concert-song membership queries."""
from collections import defaultdict
from models import Concert


def normalize_song(title: str) -> str:
    """Whitespace/case normalization only; no unsupported song identity inference."""
    return " ".join(title.casefold().split())

class SetlistIndex:
    """Map normalized song titles to unique concert IDs."""
    def __init__(self, concerts: list[Concert]):
        self.concerts: dict[str, Concert] = {}
        for concert in concerts:
            if not concert.concert_id:
                raise ValueError("Concert ID cannot be empty")
            if concert.concert_id in self.concerts:
                raise ValueError(f"Duplicate concert ID: {concert.concert_id}")
            self.concerts[concert.concert_id] = concert
        self.song_index: dict[str, set[str]] = defaultdict(set)
        self.display_titles: dict[str, str] = {}
        self._build_index()

    def _build_index(self) -> None:
        for cid, concert in self.concerts.items():
            for title in concert.songs:
                key = normalize_song(title)
                if key:
                    self.song_index[key].add(cid)
                    self.display_titles.setdefault(key, title.strip())

    def search_indexed(self, song_title: str) -> set[str]:
        return self.song_index.get(normalize_song(song_title), set()).copy()

    def search(self, song_title: str) -> list[Concert]:
        """Return matching concert records; result order follows input order."""
        matching_ids = self.search_indexed(song_title)
        return [
            concert for concert_id, concert in self.concerts.items()
            if concert_id in matching_ids
        ]

    def search_linear(self, song_title: str) -> set[str]:
        target = normalize_song(song_title)
        if not target:
            return set()
        return {
            cid for cid, concert in self.concerts.items()
            if any(normalize_song(song) == target for song in concert.songs)
        }

    def song_frequency(self, title: str) -> int:
        return len(self.song_index.get(normalize_song(title), ()))

    def top_songs(self, n: int = 10, allowed_ids: set[str] | None = None) -> list[tuple[str, int]]:
        if n < 0:
            raise ValueError("n cannot be negative")
        return self.ranked_counts(allowed_ids)[:n]

    def ranked_counts(self, allowed_ids: set[str] | None = None) -> list[tuple[str, int]]:
        """Return normalized titles by descending count, then alphabetical title."""
        ranking = []
        for title, ids in self.song_index.items():
            count = len(ids if allowed_ids is None else ids & allowed_ids)
            if count:
                ranking.append((title, count))
        return sorted(ranking, key=lambda row: (-row[1], row[0]))


SongIndex = SetlistIndex


def linear_search(concerts: list[Concert], song_title: str) -> list[Concert]:
    """Return matching concerts with a direct scan, without building an index."""
    target = normalize_song(song_title)
    if not target:
        return []
    return [
        concert for concert in concerts
        if any(normalize_song(song) == target for song in concert.songs)
    ]
