"""Checks for parsing setlist.fm records into Concert objects."""

import pytest

from models import Concert, InvalidSetlistError


def test_from_api_preserves_set_order_and_encore_membership():
    concert = Concert.from_api({
        "id": "concert-a",
        "versionId": "revision-2",
        "eventDate": "05-09-2024",
        "artist": {"name": "Example Artist", "mbid": "example-mbid"},
        "venue": {"name": "West Hall"},
        "tour": {"name": "Summer Tour"},
        "url": "https://www.setlist.fm/setlist/example/concert-a.html",
        "sets": {"set": [
            {"song": [{"name": " Signal "}, {}, {"name": " "}]},
            {"encore": 1, "song": [{"name": "Closer"}, {"name": "Signal"}]},
            {"encore": 2, "song": [{"name": "Finale"}]},
        ]},
    })

    assert concert.concert_id == "concert-a"
    assert concert.version_id == "revision-2"
    assert concert.date == "05-09-2024"
    assert concert.artist == "Example Artist"
    assert concert.artist_mbid == "example-mbid"
    assert concert.venue == "West Hall"
    assert concert.tour == "Summer Tour"
    assert concert.url == "https://www.setlist.fm/setlist/example/concert-a.html"
    assert concert.songs == ["Signal", "Closer", "Signal", "Finale"]
    assert concert.encore_songs == ["Closer", "Signal", "Finale"]


def test_from_api_excludes_tape_entries_from_all_sets():
    concert = Concert.from_api({
        "id": "concert-a",
        "sets": {"set": [
            {"song": [
                {"name": "Recorded Intro", "tape": True},
                {"name": "Signal"},
            ]},
            {"encore": 1, "song": [
                {"name": "Signal", "tape": True},
                {"name": "Finale", "tape": False},
            ]},
        ]},
    })

    assert concert.songs == ["Signal", "Finale"]
    assert concert.encore_songs == ["Finale"]


def test_from_api_keeps_concert_when_optional_sections_are_missing():
    concert = Concert.from_api({
        "id": "concert-a",
        "eventDate": "05-09-2024",
        "venue": None,
        "tour": None,
        "sets": None,
    })

    assert concert.venue == "Unknown"
    assert concert.tour is None
    assert concert.songs == []
    assert concert.encore_songs == []


def test_from_api_keeps_concert_id_across_revisions():
    old = Concert.from_api({"id": "concert-a", "versionId": "revision-1"})
    new = Concert.from_api({"id": "concert-a", "versionId": "revision-2"})

    assert old.concert_id == new.concert_id == "concert-a"
    assert old.version_id != new.version_id


@pytest.mark.parametrize(
    ("concert_id", "songs"), [(" ", []), ("a", [" "]), ("a", "Signal"), ("a", None)]
)
def test_concert_rejects_invalid_ids_and_song_lists(concert_id, songs):
    with pytest.raises(InvalidSetlistError):
        Concert(concert_id, "Artist", "", "Venue", songs)


@pytest.mark.parametrize(
    ("fields", "path"),
    [
        ({"sets": []}, "sets"),
        ({"sets": {"set": {}}}, "sets.set"),
        ({"sets": {"set": [None]}}, "sets.set[0]"),
        ({"sets": {"set": [{"encore": "1"}]}}, "sets.set[0].encore"),
        ({"sets": {"set": [{"song": {}}]}}, "sets.set[0].song"),
        ({"sets": {"set": [{"song": [None]}]}}, "sets.set[0].song[0]"),
        ({"sets": {"set": [{"song": [{"name": []}]}]}}, "sets.set[0].song[0].name"),
        ({"sets": {"set": [{"song": [{"tape": "false"}]}]}}, "sets.set[0].song[0].tape"),
        ({"artist": "Artist"}, "artist"),
        ({"artist": {"mbid": []}}, "artist.mbid"),
        ({"venue": {"name": 12}}, "venue.name"),
        ({"tour": {"name": []}}, "tour.name"),
        ({"eventDate": 2024}, "eventDate"),
    ],
)
def test_parser_reports_invalid_nested_field(fields, path):
    with pytest.raises(InvalidSetlistError) as error:
        Concert.from_api({"id": "concert-a", **fields})

    assert str(error.value).startswith(f"{path} must")
