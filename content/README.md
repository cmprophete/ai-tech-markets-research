# Curating the research database

The research shown on the site is curated in the **Google Sheet**, which is the
master. A GitHub Action (`.github/workflows/research-sync.yml`) pulls the Sheet
every day (about 13:00 UTC, or on demand from the Actions tab with "Run workflow")
and is the **only writer** of `research.csv` in this folder and of the
`RESEARCH_DATA` array in `data/tracker-data.js`: it saves a snapshot of the Sheet
here, rebuilds the array from it, and commits both to `main`.

So add, edit, approve and archive papers **in the Sheet**, never in this folder and
never on a branch. Do not edit `research.csv`, do not hand-edit `RESEARCH_DATA`, and do
not commit either from a branch: two writers changing the same rows is what
produces merge conflicts, and it did on 2026-11-16. If a merge ever conflicts in
them, take `main`'s copy. `data/tracker-data.js` is loaded by the page at runtime,
so once a sync has landed you just reload to see it.

The aim is to add new papers about once a month (the table in the [root README](../README.md)
says who does what, and how often, for every part of the site). The sync runs every day,
so whatever is set to `approved` reaches the site within a day.

The same Sheet has one more tab, `actions`, which feeds the key cases and the enforcement
actions the same way: see "The actions tab" below. The **executive orders** are not in the Sheet at
all: `tools/orders.py` reads the President's from the Federal Register, and the governors' of nineteen states
from those states' own pages (`tools/state_orders.py`, `tools/state_readers.py`), in the same daily sync (the owner,
2026-12-03: "it should be automatic and synced from the data sources"), so there is nothing to add, edit or approve by hand; see
[`docs/legislation-sources.md`](../docs/legislation-sources.md).

## Editing the Sheet

Work in the research tab of the Google Sheet, not in `research.csv`, which is only
the sync's snapshot. One row per study. These are the columns; go by the header
name, because the Sheet's columns are in a different order from the snapshot's:

| Column | What goes in it |
|---|---|
| `id` | A stable number. **Leave blank for a new study**: `build` assigns the next id and writes it back. Never renumber existing rows: policy cards reference studies by id. |
| `date` | Publication date, `YYYY-MM-DD`. |
| `added` | Intake date (when you added it), `YYYY-MM-DD`. **Leave blank for a new study**: `build` fills in today's date. |
| `status` | Where the study stands: `under review`, `approved` or `archived`, picked from the dropdown. **Blank means under review.** Only `approved` studies reach the site (see "What the status does" below). |
| `foundational` | Blank, or the word `foundational` (dropdown): classic background reading. On an approved study it is published as `foundational: true`, for a later page feature; nothing on the site uses it yet. It is **not** the Fact Bank's `foundational` flag, which marks a source with more facts than the one-to-three cap allows and lives on the facts in `data/fact-bank-data.js`. |
| `note` | Free text: why a study is archived, or anything you want to remember. Shown nowhere on the site. |
| `category` | One of the category ids. Run `python3 tools/research.py check` to see the list if unsure. |
| `geography` | `us` or `intl`. |
| `evidence` | One of `analysis`, `commentary`, `industry`, `official`, `peer-reviewed`, or blank. |
| `title` | The study's title. |
| `source` | `Authors — Organization` (an em-dash between the two, e.g. `Jane Doe & John Roe — Brookings`). |
| `sourceUrl` | Link to the study. |
| `keyFinding` | One paragraph: the headline finding. |
| `takeaways` | The bullet points. **One per line inside the cell** (Alt+Enter in Excel, Ctrl+Enter / a line break in Google Sheets). At least one. |
| `extra_json` | Machine-managed. A few featured studies carry extra data (e.g. a `highlight`) here as JSON. The Marquee research band that displayed `highlight` was removed 2026-11-11, so it is kept but no longer shown. **Leave it alone** unless you know what it is. |

**A title row above the header is fine.** Every tab of the Sheet has a banner on row 1 and its header on row 2 (since 2026-11-30). The sync takes the header from the first of the top ten rows that has the columns it needs (`title` and `sourceUrl` here; `matter` and `who acted` on the other two tabs), so keep the header within the first ten rows. The banner never reaches the snapshots, which stay header-first, and the run's log says how many rows it skipped.

## What the status does

| `status` | Reaches the site? | What the sync checks |
|---|---|---|
| `under review`, or blank | No | Nothing. A bare link is fine: such a row is only counted and noted, never an error. If its link repeats another row's link, the sync names both rows in a warning and carries on. |
| `approved` | **Yes** | Everything: a date, title, source, link, category, geography, key finding and at least one takeaway. A missing one stops the whole sync. |
| `archived` | No | Nothing. The row and its `id` are kept; say why in `note`. |

Any other word in `status` (or in `foundational`) stops the sync and names the row; the dropdown keeps typos out. A row pasted into the Sheet with no status is under review, so nothing reaches the site until someone sets it to `approved`.

**A paper that is not approved takes its Fact Bank facts with it.** A fact belongs to one paper, and the page drops the facts of any paper that is not published, so archiving a paper (or sending it back to under review) also removes its facts from the Fact Bank, and `check` counts them. The paper's summary, in `data/paper-summaries.js`, is never shown either. Setting the paper back to `approved` brings both back.

To **add** a study: add a row in the Sheet and leave `id` and `added` blank. Leave `status` blank (under review) while you fill the row in, and set it to `approved` when it is complete.
To **edit** one: change the cell.
To **retire** one without losing it: set `status` to `archived` and say why in `note` (e.g. `superseded 2026-08`). It disappears from the site at the next sync but stays in the Sheet, and its `id` is preserved. Set it back to `approved` to bring it back.
To **delete** one permanently: remove the row.

Each of these reaches the site at the next sync (the Actions tab can run it right away). There is nothing to run or commit.

**An approved row that is not complete stops the whole sync.** If any approved row lacks a required field, the sync refuses to write and the site stays at the last good sync, so finish a row before approving it. Nothing reads a link to fill the rest in. A link that is already in the tracker should not be added again: the new row takes the old row's id. While the new row is under review (or blank) that is only a warning, which names both rows and does not stop the sync. Approve it, though, and two approved rows share an id, which does stop the sync, so delete the repeat first.

**Archive, don't delete, when you might want it back or a policy cites it.** Archiving is reversible and keeps the `id` reserved, so nothing gets reused or re-pointed. `check` notes every `{{cite}}` token and Fact Bank fact that points at a study which is not approved, and says whether that study is under review or archived. An id that is in no row of the Sheet at all, a typo or a row that was deleted, makes `check` fail and names the file and line (the page cannot tell it from an archived study, so `check` is where a mistyped id is caught). Archiving a row never makes it fail.

## How the sync works

The Sheet is published as CSV (**File > Share > Publish to web**, pick the research
tab, choose **CSV**), and that link is the repository variable `RESEARCH_SHEET_URL`.
The one-time setup is listed in the header comment of
`.github/workflows/research-sync.yml`. Each run executes:

```sh
python3 tools/research.py build --sheet "<published-csv-link>"
```

That downloads the Sheet, saves a snapshot to `content/research.csv` (the committed
history, every row with its `status`, `foundational` and `note`), and rebuilds
`RESEARCH_DATA` from the `approved` rows only. New rows can leave `id` blank: the
script gives each a stable id by matching its source URL to the last snapshot, so
re-pulling never reshuffles ids.
Keep the `extra_json` column in the Sheet; a few featured studies store data there. The
published site never reads the Sheet; only this build step does.

**If a run fails**, the site stays at the last good sync, and the workflow opens one GitHub
issue titled **Research sync failed**: it holds what the sync printed (the row it names, for a
Sheet problem) and a link to the run. A bad row in the `actions` tab is reported the same way; the issue then says that the research was synced and the key cases and enforcement actions were not. Each further failed run adds a comment to that issue, and
the first run that succeeds closes it. To clear it, fix the row in the Sheet and use "Run
workflow" in the Actions tab. For it to reach you, Issues must be switched on for the repo and
you must watch them (Watch > Custom > Issues); it needs no secrets and no other setup.

## Commands

```sh
python3 tools/research.py check              # validate the sheet; writes nothing (safe anywhere)
python3 tools/research.py build              # regenerate the data file from research.csv
python3 tools/research.py build --sheet URL  # pull a published Google Sheet, snapshot it, rebuild (what the sync runs)
python3 tools/research.py export             # (rarely) re-seed research.csv FROM the data file
python3 tools/research.py selftest           # prove the round-trip is lossless and the status and reference rules behave
```

`build` and `export` write `content/research.csv` or `data/tracker-data.js`, and only
the sync may commit those. To try them, use a scratch copy of the repo, never the
working tree you commit from.

`check` and `build` refuse to proceed if an approved row is missing a required field,
has a bad date or an unknown category, if a `status` or `foundational` word is not one
of the allowed ones, or if two approved rows share an id (or two rows share an id but not
a link): they tell you which row (its number, its id and its title or link). `check` also
refuses if a policy card, `{{cite}}` token or Fact Bank fact points at an id that is in no
row of the Sheet.

## The actions tab (key cases and enforcement actions)

The same Sheet has one more tab, **`actions`**: a row for each thing an agency, an attorney general or a court
did about AI. It feeds the Enforcement and cases section of the Government action tab the same way the research
tab feeds Papers: the daily sync (`tools/actions.py`, the second step of `.github/workflows/research-sync.yml`)
is the **only writer** of `data/legislation-actions.js` and of its snapshot `content/actions.csv`. Add, change,
approve and archive rows **in the Sheet**; never edit those two files, and never commit a local `build`.
`python3 tools/actions.py check` (which CI runs) fails if the data file is not what the snapshot builds, so a
hand edit is caught. (Until 2026-12-08 the rows were on two tabs, `enforcement` and `cases`, with the same
columns and a snapshot each. The tool still reads those two tabs when it is given their links, so the code and
the Sheet can change on different days.)

**Which kind a row is worked out from `who acted`; there is no column for it.** A court (a name with
"Court" or "Circuit" in it: `U.S. District Court, N.D. Cal.`, `U.S. Court of Appeals, 9th Cir.`) decided a
case, and the row is a **key case**; anyone else (an agency, an attorney general) took an action, and
the row is an **enforcement action**. Both are listed together in the one Enforcement and cases section
(since 2026-12-09), each marked with its kind. Write a court's full name: a name with no such word (`9th Cir.` on its
own) is read as an agency and listed as an enforcement action. `python3 tools/actions.py check` prints every row with
its status and its kind (Cases or Enforcement), and so does each sync's log, so a row of the wrong kind is easy to see.

The columns are read by header name (their order does not matter, and a title row above the header is skipped, as on the research tab):

| Column | What goes in it |
|---|---|
| `status` | `under review`, `approved` or `archived`, from the dropdown. **Blank means under review.** Only `approved` rows are published, and only they are checked, so a row can be written over several days and nothing half-finished reaches the site. |
| `date` | The date of the action or the ruling, as on the source page. |
| `who acted` | The agency or attorney general, or the court: `Federal Trade Commission`, `Texas Attorney General`, `U.S. District Court, N.D. Cal.`. A court's full name is what makes the row a key case (above). |
| `jurisdiction` | `Federal`, or the state (also DC and Puerto Rico) whose attorney general acted or whose court decided. It decides where the row is listed. |
| `matter` | What to call it, on one line: `FTC and Rite Aid`, `Mobley v. Workday`. |
| `description` | One or two sentences in our own words: what was alleged or decided, and what was required. |
| `outcome` | How it ended or stands: `Consent order`, `Lawsuit filed (pending)`. Optional. |
| `checked` | The date the outcome was last checked against the source. A case moves, so an outcome always says when it was looked at; it is needed whenever there is an outcome. |
| `source` | The agency's or the court's own page (http or https). |
| `topics` | Optional. The topics it bears on, as the labels of `LEGISLATION_TOPICS` (`data/legislation-data.js`), separated by **semicolons** because some labels have commas: `Consumer protection and disclosure; Privacy and data`. |
| `notes` | Free text, never shown on the site. |

The rules are strict (they came with the first batch, 2026-11-17): only the agency's or the court's own page
is a source, never a news story, a law firm's note or a tracker's write-up; every entry is checked against
that page before it is approved, and read by someone with legal training; the words are ours, and an
allegation is "alleged", never "found" (most actions are settlements without an admission, and a ruling is
only what that court held). Nothing here is legal advice, and the page says nothing like it. The `status`
column is how that read is enforced: leave a row under review until it has been read, then approve it.

To **add** a row: add it to the tab and leave `status` blank while you write it; set it to `approved`
when it is complete and has been read. To **update** one (a case moves): change `outcome` and `checked`. To
**retire** one without losing it: set `status` to `archived` and say why in `notes`. Each of these reaches
the site at the next sync (the Actions tab can run it at once); there is nothing to run or commit. A row's id
is made by the tool from its matter and its year, and the page only needs it to be unique.

**An approved row that is incomplete stops the pull** (a missing source, a date that is not a date, a
jurisdiction that is not Federal or a state, an outcome with no `checked` date, a topic that is not one of
the page's, the same matter, date and `who acted` on two approved rows): nothing is written, the lists stay as
they were, and the run ends red with the row's number and what is wrong. The research is still synced and
committed, because the two steps are separate.

**How the sync reads the tab.** The tab is published as CSV (**File > Share > Publish to web**, pick the tab,
choose **CSV**), and its link is the repository variable `ENFORCEMENT_SHEET_URL` (it keeps the name it had when
this was the enforcement tab; the one-time setup is in the header comment of the workflow). `CASES_SHEET_URL`,
the old `cases` tab's link, is not needed: while it is set that tab is read too (it is empty once its rows have
moved), and it can be deleted. Until `ENFORCEMENT_SHEET_URL` is set the step prints a notice and leaves the
lists as they are. A published tab is readable by anyone who has its link, rows under review and `notes`
included, as the research tab is. If the Sheet comes back with no rows at all while the snapshot has some, the
build refuses to write (a bad export is far likelier than a decision to take every row off the site);
`--allow-empty` overrides that.

```sh
python3 tools/actions.py check                          # validate the snapshot and that the data file is what it builds, and list each row's section; writes nothing
python3 tools/actions.py check --actions <url>          # the same, on the tab as the Sheet has it now
python3 tools/actions.py build --actions <url>          # what the sync runs (scratch copy only)
python3 tools/actions.py selftest                       # the rules, on tiny in-memory sheets
```

## Scope

`tools/research.py` owns only the **research list** (`RESEARCH_DATA`), `tools/actions.py` the cases and the
enforcement actions (above), and `tools/orders.py` the executive orders (from the Federal Register and nineteen states' own pages, not the Sheet). Everything else is outside the Sheet:
the policy cards (`POLICY_DATA`) and the category list in `data/tracker-data.js`, the Fact Bank
(`data/fact-bank-data.js`), the paper summaries (`data/paper-summaries.js`) and the legislation data are
edited by hand or written by a tool of their own (the table in the [root README](../README.md) says which). The Government action section of each policy card's dialog is not curated here either: the page works it out from the card's own words and the lists, so there is nothing to fill in (see [`docs/adr/0011-policy-cards-point-at-government-action.md`](../docs/adr/0011-policy-cards-point-at-government-action.md)).
The summaries are kept out of the Sheet on purpose: the sync rebuilds `RESEARCH_DATA` from the Sheet, so
anything kept only in the repo's copy of a paper would be wiped at the next sync
([`docs/paper-summaries.md`](../docs/paper-summaries.md)).

## Also in this folder

`actions.csv` is the snapshot of the Sheet's `actions` tab (above), written only by the sync.
`legislation-state-summaries.json` is not part of the research pipeline. It holds the legislatures' own
summaries for some state bills (Illinois, New Jersey and Maryland), read from their sites by
`tools/state_summaries.py`, and is never edited by hand; see
[`docs/legislation-sources.md`](../docs/legislation-sources.md).
