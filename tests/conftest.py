"""Fixtures shared by the offline capstone tests."""

from pathlib import Path

import pytest


@pytest.fixture
def require_source():
    """Skip a test while its module is still an empty scaffold file."""
    root = Path(__file__).resolve().parents[1]

    def check(filename):
        path = root / filename
        if not path.read_text(encoding="utf-8").strip():
            pytest.skip(f"{filename} is still an empty project scaffold.")
        return path

    return check


@pytest.fixture
def concerts(require_source):
    """Provide concerts with repeat songs, overlapping sets, and tied dates."""
    require_source("models.py")
    from models import Concert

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
