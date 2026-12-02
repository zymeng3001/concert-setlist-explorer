# Concert Setlist Explorer

SI 507 Fall 2026 capstone. Concert setlists are typically viewed one show at a time. This project will bring together an artist's recorded setlists so users can explore patterns across shows.

## First release

| Question | Planned result |
| --- | --- |
| Song Frequency | Count appearances across recorded concerts and sort songs from most to least frequent. |
| Concert Comparison | Use Jaccard similarity to compare two concerts and show their shared and unique song titles. |
| Song History | Use the inverted index to find where and when a song was performed. |

Yearly trends and tour comparisons can follow the first release.

## Repository layout

| File | Responsibility |
| --- | --- |
| `api_client.py` | Request setlists from setlist.fm, handle pagination, and report request errors. |
| `models.py` | Parse setlist JSON into `Concert` objects. |
| `index.py` | Build the song-to-concert inverted index and provide a linear scan for comparison. |
| `analyzer.py` | Count and rank songs, compare concerts, apply filters, and format song history results. |
| `app.py` | Provide the Streamlit interface and manage session state. |
| `tests/` | Hold pytest checks, including an opt-in live API connection test. |

## Repository status

Authenticated access to setlist.fm is verified. [SPEC.md](SPEC.md) describes the observed JSON structure and proposed analysis. [AI_LOG.md](AI_LOG.md) records AI-assisted work. The initial artist is open.

## Local setup

Run these commands from the repository root in WSL with Python 3 available.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Tests

Run the suite with `.venv/bin/python -m pytest -ra`. The model tests use local JSON fixtures. The index, analyzer, and Streamlit tests define the expected behavior and skip while their modules are empty scaffolds. The Streamlit test seeds session state with fixture concerts so it can exercise all three views offline. The live connection test skips by default.

To check the [setlist.fm artist setlists endpoint](https://api.setlist.fm/docs/1.0/resource__1.0_artist__mbid__setlists.html), put your key in your local `.env` as `SETLIST_API_KEY` and run this from the repository root in WSL.

```bash
(
  set -a
  source .env
  set +a
  RUN_LIVE_API_TESTS=1 .venv/bin/python -m pytest -q tests/test_api_connection.py
)
```

The test makes one authenticated request for the first page of The Beatles' setlists and checks that the response includes a setlist ID and date.
