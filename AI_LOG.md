# AI Assistance Log

Record one entry per AI-assisted session with the date, the request, what was kept, what changed, and why.

## 2026-12-01 — Repository setup with Codex

- **Request.** Review all four SI 507 capstone handouts and set up a basic Git repository for a concert setlist analysis project. Prepare documentation and dependencies. Defer project code.
- **Kept in the scaffold.** The five project questions, root README and spec draft, this log, Git ignore rules, and the course-required pytest dependency.
- **Changed or deferred.** The general idea became five proposed interactions with draft definitions. After a follow-up about the README, the assignment checklist was removed to keep the README focused on the project and setup. The setlist.fm API and a song-to-concert index are candidates. Artist selection, data access verification, interface choice, implementation, and tests remain open.
- **Why.** The scaffold captures the course contract and gives the project a starting design that can be revised after inspecting real records.

## 2026-12-01 — Repository workflow with Codex

- **Request.** Save project rules for keeping the AI log, README, and specification current, committing and pushing when appropriate, and asking when instructions are unclear. Use WSL for terminal instructions.
- **Kept and changed.** Added the rules to `AGENTS.md` and updated the README's setup commands for Bash in WSL. The existing project contract still applies.
- **Why.** The workflow keeps submitted documentation aligned with the project, and the setup commands match the environment used for development.

## 2026-12-01 — First-release design with Codex

- **Request.** Build the capstone together in stages, starting with Song Frequency, Concert Comparison, and Song History, and use the proposed five Python modules and Streamlit interface.
- **Kept and changed.** Recorded the module responsibilities and the three-feature scope in the README and draft spec. Kept Jaccard similarity and the inverted index with a linear scan baseline. Added proposed counting, tie-breaking, location, and search behavior. Moved year and tour comparisons to possible follow-up work.
- **Why.** The draft defines the initial scope and the outputs to verify as each module is built.

## 2026-12-01 — File scaffold with Codex

- **Request.** Create the five planned Python files and a test folder without writing code.
- **Kept and changed.** Created empty Python modules and added a Git placeholder in `tests/`. Updated the README to show the layout and its current status.
- **Why.** The scaffold gives each implementation step a location and lets Git track the test folder before tests are added.

## 2026-12-01 — API access and JSON structure with Codex

- **Request.** Add a setlist.fm connection test. The user then verified API access and shared the API's data types.
- **Kept and changed.** Added and ran an opt-in pytest smoke test in WSL, documented how to run it, and recorded the pagination fields, song nesting, and setlist revision IDs in the spec.
- **Why.** This verifies access and gives the client and parser an observed JSON structure to work from. The default pytest run stays offline.

## 2026-12-01 — Offline test suite with Codex

- **Request.** Write tests for the concert model, inverted index, analyzer, and Streamlit app.
- **Kept and changed.** Added local model fixtures, index and analyzer contract tests, and a Streamlit check that exercises all three views with fixture concerts. Documented the proposed interfaces and added Streamlit to the dependencies.
- **Why.** The fixtures target duplicate counts, incorrect lookup results, similarity errors, and date ordering without an API call. WSL verification passed three model tests and skipped the nine tests for empty modules and the opt-in live API test.

## 2026-12-02 — API pagination with Codex

- **Request.** Extend the client to fetch multiple pages of artist setlists.
- **Kept and changed.** Reused the existing single-page request, added pagination and an optional page limit, and documented the WSL fetch command. Added offline checks for request order, page limits, and a later-page failure.
- **Why.** The client can gather a larger sample while callers can limit API requests during development. In WSL, the local suite passed and a live two-page request returned 40 records.

## 2026-12-02 — API error handling with Codex

- **Request.** Handle common setlist.fm request and response failures.
- **Kept and changed.** Preserved first-record deduplication and added page-specific errors, response validation, and bounded retries for temporary failures. Added mock tests and documented the behavior.
- **Why.** A failed page needs a useful error so the caller can avoid analyzing partial data. All 29 API-client tests passed in WSL. The full local run had five failures tied to the in-progress analyzer and index interfaces.

## 2026-12-02 — Streamlit foundation with Codex

- **Request.** Build the initial Streamlit app with a setlist loader and Song Frequency.
- **Kept and changed.** Connected the existing model and analyzer to a form, preserved loaded concerts in session state, and added offline tests. Left placeholder tabs for comparison and history.
- **Why.** This lets us check the full loading and ranking flow before wiring the other views. The WSL suite reported 42 passing tests and two skips. A live two-page UI check rendered rankings from 40 usable concerts.

## 2026-12-02 — Artist-name search with Codex

- **Request.** Let the user search by artist name.
- **Kept and changed.** Added an artist search and match selector, reusing the client's request handling. The app uses the chosen artist's ID internally. Updated the tests and setup docs.
- **Why.** Users can find the intended artist without looking up an identifier. All 46 active tests passed in WSL, and searching for The Beatles and loading two pages returned 40 usable concerts.
- **Follow-up.** Reset the artist selection, ranking filter, and dashboard when a new search starts. Show the dashboard after a successful load so the previous artist's results cannot be mistaken for the new match. Added a WSL test for the full switch between artists.

## 2026-12-02 — Song Frequency dashboard with Codex

- **Request.** Add summary charts beside the ranking and let users search for a song and see its chance of appearing.
- **Kept and changed.** Added top-song and yearly charts in a wide layout, plus partial title search and an appearance rate based on all loaded usable concerts.
- **Why.** The charts summarize the sample, and the filter helps users find individual titles. Chrome rendered both charts with live Beatles data. The WSL suite passed 48 tests, including checks that search preserves the rates and chart data.

## 2026-12-02 — Capstone review and fixes with Codex

- **Request.** Review the repo against the capstone requirements and apply the fixes in order.
- **Kept and changed.** Published the completed comparison and history views, excluded tape tracks, reused the index across searches, and aligned the dependencies and docs with the app. Added checks for tape parsing and index reuse, plus a small timing comparison.
- **Why.** The changes keep recorded playback out of live appearance counts and let repeated searches benefit from the inverted index. A clean WSL clone passed 51 tests and rendered all three views with 40 usable Beatles concerts. The live connection test remains opt-in.

## 2026-12-02 — First run onboarding with Codex

- **Request.** Check whether a new user can download and run the repo smoothly.
- **Kept and changed.** Verified public GitHub access, added a quick start for cloning or downloading the ZIP, and added an in-app message for users who need to configure an API key.
- **Why.** A first-time user can locate the setup steps and understand that live data requires their own setlist.fm key before trying a search.

## 2026-12-10 — Capstone hardening with Codex

- **Request.** Fix the model invariants, pin dependencies, add a standalone benchmark, remove scaffold test skips, disambiguate duplicate artist labels, consolidate analyzer logic, and handle malformed nested API data.
- **Kept and changed.** Validated concert fields, added ID fallbacks for identical artist labels, reused the ranking and comparison algorithms, pinned direct dependencies, and added regression tests and a reproducible benchmark.
- **Why.** Malformed data now identifies the field that failed, artist choices remain distinct, and reviewers can repeat the installation, tests, and index timings. A live load of two Beatles pages passed the nested validation.

## 2026-12-11 — Welcome screen and WSL startup with Codex

- **Request.** Investigate the slow local experience and the blank first screen.
- **Kept and changed.** Added a welcome message before the first search and preserved the dashboard reset when changing artists. Measured local imports and live artist searches, and documented the WSL-native environment option.
- **Why.** The first screen now tells users how to start. In this check, artist API calls took under a quarter second each, and moving Python dependencies off the Windows-mounted drive reduced the app import time.
