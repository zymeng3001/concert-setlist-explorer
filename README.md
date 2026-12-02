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
| `tests/` | Hold the pytest suite as it is added. |

## Repository status

The Python modules are empty placeholders, and `tests/` is ready for the test suite. [SPEC.md](SPEC.md) describes the proposed contract and data structure. [AI_LOG.md](AI_LOG.md) records AI-assisted work. The initial artist is open.

## Local setup

Run these commands from the repository root in WSL with Python 3 available.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

The first planned build step is to load a small real setlist sample for one artist and report how many usable concert records it contains. The candidate source is the [setlist.fm API](https://api.setlist.fm/docs/1.0/index.html), which requires an API key. Data acquisition, test, and interface launch commands will be added here as those pieces are built.
