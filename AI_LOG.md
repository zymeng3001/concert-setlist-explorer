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
