# Concert Setlist Explorer Specification

Status: working draft. The Streamlit loader and all three analysis views are implemented.

## 1. System claims

The first release will accept recorded setlists for one artist and offer three Streamlit interactions.

- **Song Frequency.** Count a song once per usable concert, including when its title appears multiple times in one setlist. Sort by descending count, breaking ties by normalized title. The appearance rate is the song's count divided by the number of loaded usable concerts. The table supports partial title matches after case-folding and normalizing whitespace. Searching preserves rank order, appearance rates, and both charts. The charts show up to the first ten songs of the full ranking and count usable concerts by year within the loaded sample.
- **Concert Comparison.** Compare two usable setlists using Jaccard similarity, the number of shared distinct titles divided by the number of distinct titles across both concerts. Return the shared titles and those unique to each concert.
- **Song History.** Normalize the exact queried title and find matching concerts through the inverted index. Return each concert's date, venue, and tour when available, newest first, with setlist ID as the tie-breaker. An unknown title returns an empty result.

The Streamlit loader searches when the user submits an artist name, clearing the selected artist, dashboard, and analysis inputs. It shows the first page of matches and any descriptions supplied by setlist.fm. The user selects a match and submits the setlist form, which defaults to two pages. The setlist form clears any prior results and displays the dashboard after loading at least one concert with songs and a valid date. Failed or empty loads show a sidebar message and leave the dashboard blank. Concert Comparison lets the user select two concerts and displays the Jaccard percentage with shared and unique song lists. Song History uses an exact normalized title query and displays matching dates, venues, and tours newest first. Yearly trends and tour comparisons can be expanded later.

## 2. Data contract

- **Artist lookup.** The [setlist.fm artist search endpoint](https://api.setlist.fm/docs/1.0/resource__1.0_search_artists.html) receives the trimmed artist name and returns the first page of relevance-sorted `artist[]` records. The app displays `name` and optional `disambiguation`, then uses the selected record's `mbid` for setlist requests. An empty result or a search HTTP 404 is shown as no matches.

- **Source.** [setlist.fm artist setlists endpoint](https://api.setlist.fm/docs/1.0/resource__1.0_artist__mbid__setlists.html). Authenticated access is verified. A live response contains concert records in `setlist[]` and pagination fields `page`, `itemsPerPage`, and `total`. The client uses the first response's `total` and `itemsPerPage` to fetch subsequent pages in order, supports an optional page limit, and deduplicates records. A usable record count and the project's initial artist selection are pending.
- **Fetch failures.** Missing credentials, rejected requests, and malformed responses raise `SetlistAPIError` with the requested page. HTTP failures include their status code. Connection failures, timeouts, and HTTP 429, 500, 502, 503, or 504 can retry the same page up to twice. Delays default to one and two seconds and honor a valid `Retry-After` of at most 30 seconds. A longer server-requested delay or a final page failure ends the fetch with an error and no partial result.
- **Concert identity.** Use `id` as the concert key. If the same ID appears more than once, keep its first returned record, including when the records have different `versionId` values. Retain the source `url` for attribution. See the [setlist data type](https://api.setlist.fm/docs/1.0/json_Setlist.html).
- **Planned fields.** Read `eventDate` as `dd-MM-yyyy`, artist identity from `artist.mbid` and `artist.name`, and venue, city, country, and tour details as available. In the verified live JSON, song titles appear at `sets.set[].song[].name` within each concert record. Read all sets, including encores.
- **Concert parsing.** Trim song titles, discard blank titles, and preserve order and repeated occurrences. The model keeps the source date string and separately records songs in encore sections. Missing set data yields an empty song list.
- **Planned analytical cleaning.** Keep one concert record per setlist ID, parse event dates, and use trimmed, case-folded song titles as lookup keys while retaining a display title. Require a valid date and at least one usable title for inclusion in the analytical dataset. Keep concerts with missing venue, city, or tour details and display available location information.
- **Completeness.** Setlists can be incomplete, missing, or revised. Results describe the available records. A usable record can still omit songs. Spelling variants, medleys, and covers may need a more precise rule after inspecting a sample.

## 3. Data structure and algorithm decision

Derive a set of distinct normalized song titles for each usable concert. Build an inverted index that maps each normalized title to the set of concert IDs where it appears, with a separate map from IDs to concert records. A usable concert for analysis has a nonempty source ID, a parseable date, and at least one normalized title. The linear scan baseline reads the source song lists on demand without the index.

Let `N` be the number of usable concerts, `P` the number of title entries before within-concert deduplication, `U` the number of distinct titles for the artist, `k` the number of concerts containing a queried title, and `a` and `b` the two selected concert lists' lengths. Bounds assume expected hash-table behavior and omit presentation sorting unless shown.

| Operation | Proposed sets and index | Straight scan |
| --- | --- | --- |
| Prepare records | O(P + N) time, with O(P + N) space for sets and mappings | O(P + N) to prepare and store concert lists |
| Look up concerts for one song | O(1 + k) to copy matching IDs through `search_indexed`. The `search` wrapper takes O(N + k) to return records in input order. | O(P + N) worst case to scan all concerts |
| Sort song history by date and ID | O(k log k) after lookup | O(k log k) after lookup |
| Rank songs by appearances | O(U log U) for an existing index. `song_frequency` also takes O(P + N) to build its index. | O(P + N + U log U) to deduplicate per concert, tally, and sort |
| Summarize loaded concerts by year | O(N + Y log Y) to count concerts and sort the Y observed years. | Same. |
| Compare two selected concerts | O(a + b) for the score from temporary sets. Sorting the title lists adds at most O((a + b) log(a + b)). | Same if it builds temporary sets and sorts the same outputs. |

The index is intended to help repeated song lookups and rankings. It incurs storage and construction costs and may give little benefit for a one-off query on a small dataset. To evaluate it, compare the indexed and scan results on the same records, then measure lookup times separately from index construction at different dataset sizes.

### Interfaces exercised by the tests

- `SetlistIndex(concerts).search_indexed(title)` and `search_linear(title)` return sets of matching IDs. The indexed search and the scan must agree.
- `song_frequency(concerts)` returns ranked `(title, count)` rows. `compare_concerts(first, second)` returns `(score, shared, only_first, only_second)`. `song_history(index, title)` returns the matching concerts in history order.
- Active Streamlit tests use fixture data to check the loader, frequency table, comparison percentage, and history ordering. Comparison uses the widget keys `comparison_first` and `comparison_second`; history uses `song_query`. The comparison selector values are concert IDs, and the history table includes a `Venue` column.

## 4. Falsification line

If a song lookup returns a concert ID whose normalized setlist lacks the queried title, omits a concert ID whose setlist contains it, or returns the same concert ID twice, the lookup violates its contract.
