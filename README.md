# Concert Setlist Explorer

SI 507 Fall 2026 capstone. Concert setlists are typically viewed one show at a time. This project will bring together an artist's recorded setlists so users can explore patterns across shows.

## Planned interactions

| Question | Planned result |
| --- | --- |
| Which songs does an artist perform most frequently? | Rank songs by the number of recorded concerts that include them. |
| How similar are two concerts? | Report their song overlap and show shared and unique titles. |
| Which concerts included a particular song? | Look up a song and list the matching concerts. |
| How does recorded song frequency change over time? | Show year-by-year counts and the share of usable concerts in each year. |
| Does the artist perform different songs during different tours? | Compare song counts and appearance rates across named tours. |

## Repository status

This is the setup stage. [SPEC.md](SPEC.md) describes the proposed contract and data structure. [AI_LOG.md](AI_LOG.md) records AI-assisted work. The interface format and initial artist are open.

## Local setup

Run these commands from the repository root in PowerShell with Python available.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The first planned build step is to load a small real setlist sample for one artist and report how many usable concert records it contains. The candidate source is the [setlist.fm API](https://api.setlist.fm/docs/1.0/index.html), which requires an API key. Data acquisition, test, and interface launch commands will be added here as those pieces are built.
