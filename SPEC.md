# Concert Setlist Explorer Specification

Status: design draft. The contract below describes intended behavior. The source and complexity assumptions need verification during implementation.

## 1. System claims

The explorer will accept recorded setlists for one artist and let a user rank songs, compare two concerts, find concerts that include a song, view yearly trends, and compare songs across named tours. A song counts once per usable concert even when its title is listed more than once. The similarity score is Jaccard similarity, the number of shared titles divided by the number of distinct titles across the two concerts. The comparison also returns the shared titles and the titles unique to each concert.

Annual and tour appearance rates divide the number of usable concerts that list the song by the total number of usable concerts in that year or tour. A year with zero usable concerts has no rate. A song with zero appearances in a year with usable concerts has a rate of zero.

## 2. Data contract

- **Candidate source.** [setlist.fm API](https://api.setlist.fm/docs/1.0/index.html). The artist setlists endpoint is documented. A live sample, usable record count, and artist selection are pending.
- **Planned fields.** Setlist ID, event date, artist ID and name, venue name, optional tour name, and song titles from the recorded sets and encores.
- **Planned cleaning.** Keep one concert record per setlist ID, parse event dates, and use trimmed, case-folded song titles as lookup keys while retaining a display title. Require a valid date and at least one usable title for inclusion in the analytical dataset. Concerts with missing tour labels still count in artist-wide and yearly analyses.
- **Completeness.** Setlists can be incomplete, missing, or revised. Results describe the available records. A usable record can still omit songs. Spelling variants, medleys, and covers may need a more precise rule after inspecting a sample.

## 3. Data structure and algorithm decision

Proposed design: store each concert's distinct song titles as a set and build a dictionary mapping each normalized song title to the set of concert IDs where it appears. A proposed `Concert` class would hold the source ID, parsed date, optional tour, and song set. Its core invariants would be a nonempty source ID, a valid date, and at least one unique normalized title. The straight scan alternative stores songs in each concert and reads those lists on demand without the index.

Let `N` be the number of usable concerts, `P` the number of title entries before within-concert deduplication, `U` the number of distinct titles for the artist, `k` the number of concerts containing a queried title, and `a` and `b` the two selected concert lists' lengths. Bounds assume expected hash-table behavior and omit presentation sorting unless shown.

| Operation | Proposed sets and index | Straight scan |
| --- | --- | --- |
| Prepare records | O(P + N) time, with O(P + N) space for sets and mappings | O(P + N) to prepare and store concert lists |
| Look up concerts for one song | O(1 + k) to read the matching IDs | O(P + N) worst case to scan all concerts |
| Rank songs by appearances | O(U log U) to read posting sizes and sort | O(P + N + U log U) to deduplicate per concert, tally, and sort |
| Compare two selected concerts | O(a + b) using stored sets | O(a + b) if temporary sets are built from the lists on each comparison |
| Compute annual counts and rates for one song | O(N + k) to tally year denominators and matching IDs | O(N + P) to scan the concerts and lists |
| Compare full song distributions for selected tours | O(N + P + R) to scan concerts and tally selected songs, with R output rows | O(N + P + R) with per-concert deduplication |

The index is intended to help repeated song lookups and rankings. It incurs storage and construction costs and may give little benefit for a one-off query on a small dataset. To evaluate it, compare the indexed and scan results on the same records, then measure lookup times separately from index construction at different dataset sizes.

## 4. Falsification line

If a song lookup returns a concert ID whose normalized setlist lacks the queried title, omits a concert ID whose setlist contains it, or returns the same concert ID twice, the lookup violates its contract.
