# Concert Setlist Explorer

SI 507 Fall 2026 capstone. This project brings together an artist's recorded setlists so users can explore patterns across shows.

## First release

| Feature | Result |
| --- | --- |
| Song Frequency | Count appearances across recorded concerts and sort songs from most to least frequent. |
| Concert Comparison | Use Jaccard similarity to compare two concerts and show their shared and unique song titles. |
| Song History | Use the inverted index to find where and when a song was performed. |

Yearly trends and tour comparisons can follow the first release.

## Repository layout

| File | Responsibility |
| --- | --- |
| `api_client.py` | Request and paginate setlists, keep the first record per setlist ID, and report request errors. |
| `models.py` | Parse setlist JSON into `Concert` objects. |
| `index.py` | Build the song-to-concert inverted index and provide a linear scan for comparison. |
| `analyzer.py` | Count and rank songs, compare concerts, apply filters, and format song history results. |
| `app.py` | Provide the Streamlit interface and manage session state. |
| `tests/` | Hold pytest checks, including an opt-in live API connection test. |

## Repository status

The Streamlit app searches by artist name, loads setlists for the selected match, and provides Song Frequency, Concert Comparison, and Song History views. [SPEC.md](SPEC.md) describes the data contract and analysis. [AI_LOG.md](AI_LOG.md) records AI-assisted work.

## Local setup

Run these commands from the repository root in WSL with Python 3.10 or newer available.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Fetch data

[Request a setlist.fm API key](https://api.setlist.fm/docs/1.0/index.html). Create a local `.env` from the template if needed, then set `SETLIST_API_KEY` in that file.

```bash
test -f .env || cp .env.example .env
```

From WSL, fetch the first two pages for The Beatles and print the number of raw records.

```bash
.venv/bin/python - <<'PY'
from api_client import fetch_artist_setlists

records = fetch_artist_setlists("b10bbbfc-cf9e-42e0-be17-e2c3e1d2600d", max_pages=2)
print(f"Fetched {len(records)} setlists")
PY
```

Use another artist's MusicBrainz ID to change the artist. Omit `max_pages` to fetch all pages reported by the first response.

The client raises `SetlistAPIError` with the page number and any HTTP error status. It retries connection failures, timeouts, rate limits, and selected server errors up to twice. If setlist.fm asks for a wait longer than 30 seconds, try again later. A failed fetch raises an error before returning any records.

## Launch the app

With `SETLIST_API_KEY` in your local `.env`, run this from the repository root in WSL.

```bash
.venv/bin/python -m streamlit run app.py
```

Enter an artist name such as **The Beatles** and select **Search artists**. Choose the artist from the matches, set the page limit, and select **Load setlists**. The app shows the first page of matches and includes descriptions when setlist.fm supplies them. It defaults to loading two pages of setlists.

Submitting a new artist search clears the selected match and dashboard. The dashboard appears after you choose an artist and load usable setlists. Search and load messages appear in the sidebar.

In **Song ranking**, enter all or part of a title in **Search songs** and press Enter. The **Appearance rate** is the percentage of loaded usable concerts that included the song. Tracks marked as played from tape are excluded. The top-song and yearly charts summarize the whole loaded sample. Hover over a bar to see its count. Source links appear below the tabs.

In **Concert Comparison**, choose two setlists to see their Jaccard similarity and the songs shared by or unique to each concert. In **Song History**, enter a song title to find matching concerts, ordered newest first, with their dates, venues, and tours when available.

## Tests

Run the suite with `.venv/bin/python -m pytest -ra`. The Streamlit tests exercise artist search, setlist loading, and all three analysis views offline, including an empty search result and a simulated API failure. The live connection test skips by default.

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
