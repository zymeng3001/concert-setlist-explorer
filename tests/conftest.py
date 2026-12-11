"""Fixtures shared by the offline capstone tests."""

import pytest

from models import Concert

@pytest.fixture
def concerts():
    """Provide concerts with repeat songs, overlapping sets, and tied dates."""
    return [
        Concert("old", "Example Artist", "31-12-2023", "Old Hall",
                ["Signal", "Signal", "Closer"]),
        Concert("same-day-b", "Example Artist", "02-01-2024", "East Hall",
                ["Signal", "B-side"]),
        Concert("same-day-a", "Example Artist", "02-01-2024", "West Hall",
                ["Signal", "B-side", "Intro"]),
        Concert("different", "Example Artist", "10-01-2024", "North Hall",
                ["Encore"]),
    ]
