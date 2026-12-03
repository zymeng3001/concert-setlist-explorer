"""Domain entities for recorded concert performances."""
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Concert:
    """One concert. songs preserve order; missing/empty songs are *unknown*, not silence.

    Invariant: concert_id is non-empty and songs contains nonempty recorded titles.
    """
    concert_id: str
    artist: str
    date: str
    venue: str
    songs: list[str] = field(default_factory=list)
    tour: str | None = None
    artist_mbid: str = ""
    url: str = ""
    encore_songs: list[str] = field(default_factory=list)
    version_id: str = ""

    @classmethod
    def from_api(cls, data: dict) -> "Concert":
        """Create a concert from a setlist.fm API record.

        Live song titles are trimmed and kept in set order. Songs in encore
        sections are also collected in ``encore_songs``. Entries marked as
        played from tape are skipped. The record must contain an ``id``.
        """
        sections = (data.get("sets") or {}).get("set") or []
        songs, encore = [], []
        for section in sections:
            for song in section.get("song") or []:
                if song.get("tape") is True:
                    continue
                title = (song.get("name") or "").strip()
                if title:
                    songs.append(title)
                    if section.get("encore"):
                        encore.append(title)
        artist = data.get("artist") or {}
        venue = data.get("venue") or {}
        tour = data.get("tour") or {}
        return cls(
            concert_id=str(data["id"]),
            artist=artist.get("name") or "Unknown",
            date=data.get("eventDate") or "",
            venue=venue.get("name") or "Unknown",
            songs=songs,
            tour=tour.get("name"),
            artist_mbid=artist.get("mbid") or "",
            url=data.get("url") or "",
            encore_songs=encore,
            version_id=data.get("versionId") or "",
        )

    @property
    def has_setlist(self) -> bool:
        """True when at least one song is recorded; does not guarantee completeness."""
        return bool(self.songs)

    @property
    def song_count(self) -> int:
        return len(self.songs)

    @property
    def unique_songs(self) -> set[str]:
        return set(self.songs)

    @property
    def year(self) -> int:
        return datetime.strptime(self.date, "%d-%m-%Y").year
