"""Domain entities for recorded concert performances."""
from dataclasses import dataclass, field
from datetime import datetime


class InvalidSetlistError(ValueError):
    """A setlist.fm record contains an invalid field."""


def _object(value: object, path: str, *, optional: bool = False) -> dict:
    if value is None and optional:
        return {}
    if not isinstance(value, dict):
        raise InvalidSetlistError(f"{path} must be a JSON object.")
    return value


def _array(value: object, path: str) -> list:
    if value is None:
        return []
    if not isinstance(value, list):
        raise InvalidSetlistError(f"{path} must be a JSON array.")
    return value


def _text(value: object, path: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise InvalidSetlistError(f"{path} must be a string.")
    return value


@dataclass
class Concert:
    """One concert record, which may have an incomplete setlist or date.

    At construction, the ID and every supplied song title must be nonblank
    strings. Song lists preserve order and may be empty. The source date can
    be missing or invalid. The dashboard only uses concerts with a valid date
    and at least one live song.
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

    def __post_init__(self) -> None:
        if not isinstance(self.concert_id, str) or not self.concert_id.strip():
            raise InvalidSetlistError("id must be a nonempty string.")
        for field_name, titles in (("songs", self.songs), ("encore_songs", self.encore_songs)):
            if not isinstance(titles, list) or any(
                not isinstance(title, str) or not title.strip() for title in titles
            ):
                raise InvalidSetlistError(f"{field_name} must be a list of nonempty strings.")

    @classmethod
    def from_api(cls, data: dict) -> "Concert":
        """Create a concert from a setlist.fm API record.

        Live song titles are trimmed and kept in set order. Songs in encore
        sections are also collected in ``encore_songs``. Entries marked as
        played from tape are skipped. The record must contain an ``id``.
        """
        data = _object(data, "setlist")
        sets = _object(data.get("sets"), "sets", optional=True)
        sections = _array(sets.get("set"), "sets.set")
        songs, encore = [], []
        for section_number, raw_section in enumerate(sections):
            section_path = f"sets.set[{section_number}]"
            section = _object(raw_section, section_path)
            encore_number = section.get("encore")
            if encore_number is not None and (
                type(encore_number) is not int or encore_number < 0
            ):
                raise InvalidSetlistError(f"{section_path}.encore must be a nonnegative integer.")

            entries = _array(section.get("song"), f"{section_path}.song")
            for song_number, raw_song in enumerate(entries):
                song_path = f"{section_path}.song[{song_number}]"
                song = _object(raw_song, song_path)
                tape = song.get("tape")
                if tape is not None and not isinstance(tape, bool):
                    raise InvalidSetlistError(f"{song_path}.tape must be a boolean.")
                title = _text(song.get("name"), f"{song_path}.name").strip()
                if tape:
                    continue
                if title:
                    songs.append(title)
                    if encore_number:
                        encore.append(title)
        artist = _object(data.get("artist"), "artist", optional=True)
        venue = _object(data.get("venue"), "venue", optional=True)
        tour = _object(data.get("tour"), "tour", optional=True)
        return cls(
            concert_id=_text(data.get("id"), "id"),
            artist=_text(artist.get("name"), "artist.name") or "Unknown",
            date=_text(data.get("eventDate"), "eventDate"),
            venue=_text(venue.get("name"), "venue.name") or "Unknown",
            songs=songs,
            tour=_text(tour.get("name"), "tour.name") or None,
            artist_mbid=_text(artist.get("mbid"), "artist.mbid"),
            url=_text(data.get("url"), "url"),
            encore_songs=encore,
            version_id=_text(data.get("versionId"), "versionId"),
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
