import os
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("SETLIST_API_KEY")

def fetch_setlist_page(artist_mbid, page=1):
    """Fetch one page of setlists for an artist."""
    if not api_key:
        raise RuntimeError("Set SETLIST_API_KEY in your local .env file.")

    response = requests.get(
        f"https://api.setlist.fm/rest/1.0/artist/{artist_mbid}/setlists",
        headers={"Accept": "application/json", "x-api-key": api_key},
        params={"p": page},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()