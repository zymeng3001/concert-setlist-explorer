# Concert Setlist Explorer

SI 507 Fall 2026 capstone. This project brings together an artist's recorded setlists so users can explore patterns across shows.

## Quick start

Use a WSL terminal with Git and Python 3.10 or newer. Live setlists require a [setlist.fm API key](https://api.setlist.fm/docs/1.0/index.html). The test suite can run without one.

1. Clone the repository.

   ```bash
   git clone https://github.com/zymeng3001/concert-setlist-explorer.git
   cd concert-setlist-explorer
   ```

   You can also [download the ZIP](https://github.com/zymeng3001/concert-setlist-explorer/archive/refs/heads/main.zip) and open the extracted folder in WSL.

2. Create a virtual environment and install the pinned project and test dependencies.

   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   ```

3. Create a local configuration file and fill in `SETLIST_API_KEY` with your own key.

   ```bash
   test -f .env || cp .env.example .env
   ```

4. Start the app.

   ```bash
   .venv/bin/python -m streamlit run app.py
   ```

   Open the **Local URL** printed in the terminal. The welcome screen points to the artist search in the sidebar. Search for **The Beatles**, choose a match, and click **Load setlists**. The app loads up to two pages by default and shows the number of usable concerts above the three tabs.

If imports are slow with a repo under `/mnt/c`, keep the virtual environment on the WSL filesystem. Run these commands from the repository root.

```bash
python3 -m venv "$HOME/.venvs/si507-setlist-explorer"
"$HOME/.venvs/si507-setlist-explorer/bin/python" -m pip install -r requirements.txt
"$HOME/.venvs/si507-setlist-explorer/bin/python" -m streamlit run app.py
```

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

## Use the app

The artist selector shows the first page of matches and includes descriptions when setlist.fm supplies them. When two matches have the same display label, it also shows their distinct MusicBrainz IDs. Change the page limit to control how many pages of concerts the app fetches.

Submitting a new artist search clears the selected match and dashboard. The dashboard appears after you choose an artist and load usable setlists. Search and load messages appear in the sidebar.

In **Song ranking**, enter all or part of a title in **Search songs** and press Enter. The **Appearance rate** is the percentage of loaded usable concerts that included the song. Tracks marked as played from tape are excluded. The top-song and yearly charts summarize the whole loaded sample. Hover over a bar to see its count. Source links appear below the tabs.

In **Concert Comparison**, choose two setlists to see their Jaccard similarity and the songs shared by or unique to each concert. In **Song History**, enter a song title to find matching concerts, ordered newest first, with their dates, venues, and tours when available.

## Fetch data from Python

To check data access directly, fetch two pages for The Beatles from WSL and print the number of raw records.

```bash
.venv/bin/python - <<'PY'
from api_client import fetch_artist_setlists

records = fetch_artist_setlists("b10bbbfc-cf9e-42e0-be17-e2c3e1d2600d", max_pages=2)
print(f"Fetched {len(records)} setlists")
PY
```

Use another artist's MusicBrainz ID to change the artist. Omit `max_pages` to fetch all pages reported by the first response. A failed fetch raises `SetlistAPIError`, which includes the page number and any HTTP error status. The app reports malformed concert data with the setlist ID and field path before displaying any results for that load.

## Benchmark

Run the index benchmark from the repository root. It uses local fixtures and needs no API key.

```bash
.venv/bin/python benchmark_index.py --sizes 100 1000
```

It checks the matching IDs, then times building the index, searching the existing index, and scanning the same records.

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
