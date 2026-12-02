# Concert Setlist Explorer Specification

Status: design draft. The contract below describes intended behavior. The source and complexity assumptions need verification during implementation.

## 1. System claims

The first release will accept recorded setlists for one artist and offer three Streamlit interactions.

- **Song Frequency.** Count a song once per usable concert, including when its title appears multiple times in one setlist. Sort by descending count, breaking ties by normalized title.
- **Concert Comparison.** Compare two usable setlists using Jaccard similarity, the number of shared distinct titles divided by the number of distinct titles across both concerts. Return the shared titles and those unique to each concert.
- **Song History.** Normalize the queried title and find matching concerts through the inverted index. Return each concert's date and available venue and location, newest first, with setlist ID as the tie-breaker. An unknown title returns an empty result.

Yearly trends and tour comparisons are possible later features.

## 2. Data contract

- **Source.** [setlist.fm artist setlists endpoint](https://api.setlist.fm/docs/1.0/resource__1.0_artist__mbid__setlists.html). Authenticated access is verified. A live response contains concert records in `setlist[]` and pagination fields `page`, `itemsPerPage`, and `total`. A usable record count and the project's initial artist selection are pending.
- **Concert identity.** Use `id` as the concert key. The same `id` can appear with different `versionId` values when a setlist is edited. Retain the source `url` for attribution. See the [setlist data type](https://api.setlist.fm/docs/1.0/json_Setlist.html).
- **Planned fields.** Read `eventDate` as `dd-MM-yyyy`, artist identity from `artist.mbid` and `artist.name`, and venue, city, country, and tour details as available. In the verified live JSON, song titles appear at `sets.set[].song[].name` within each concert record. Read all sets, including encores.
- **Planned cleaning.** Keep one concert record per setlist ID, parse event dates, and use trimmed, case-folded song titles as lookup keys while retaining a display title. Require a valid date and at least one usable title for inclusion in the analytical dataset. Keep concerts with missing venue, city, or tour details and display available location information.
- **Completeness.** Setlists can be incomplete, missing, or revised. Results describe the available records. A usable record can still omit songs. Spelling variants, medleys, and covers may need a more precise rule after inspecting a sample.

## 3. Data structure and algorithm decision

Store each concert's distinct normalized song titles as a set. Build an inverted index that maps each normalized title to the set of concert IDs where it appears, with a separate map from IDs to concert records. The proposed `Concert` class holds the source ID, parsed date, available venue and location, optional tour, and song data. Its core invariants are a nonempty source ID, a valid date, and at least one unique normalized title. The linear scan baseline stores songs in each concert and reads those lists on demand without the index.

Let `N` be the number of usable concerts, `P` the number of title entries before within-concert deduplication, `U` the number of distinct titles for the artist, `k` the number of concerts containing a queried title, and `a` and `b` the two selected concert lists' lengths. Bounds assume expected hash-table behavior and omit presentation sorting unless shown.

| Operation | Proposed sets and index | Straight scan |
| --- | --- | --- |
| Prepare records | O(P + N) time, with O(P + N) space for sets and mappings | O(P + N) to prepare and store concert lists |
| Look up concerts for one song | O(1 + k) to retrieve matching records | O(P + N) worst case to scan all concerts |
| Sort song history by date and ID | O(k log k) after lookup | O(k log k) after lookup |
| Rank songs by appearances | O(U log U) to read posting sizes and sort | O(P + N + U log U) to deduplicate per concert, tally, and sort |
| Compare two selected concerts | O(a + b) using stored sets | O(a + b) if temporary sets are built from the lists on each comparison |

The index is intended to help repeated song lookups and rankings. It incurs storage and construction costs and may give little benefit for a one-off query on a small dataset. To evaluate it, compare the indexed and scan results on the same records, then measure lookup times separately from index construction at different dataset sizes.

## 4. Falsification line

If a song lookup returns a concert ID whose normalized setlist lacks the queried title, omits a concert ID whose setlist contains it, or returns the same concert ID twice, the lookup violates its contract.
