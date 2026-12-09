#!/usr/bin/env python3
"""
actions.py -- the key cases and the enforcement actions, curated in the Google Sheet.

    python3 tools/actions.py check                 validate the committed snapshot, and confirm that
                                                   data/legislation-actions.js is what it builds
    python3 tools/actions.py check --actions URL   validate the tab as the Sheet has it now
    python3 tools/actions.py build                 content/actions.csv -> data/legislation-actions.js
    python3 tools/actions.py build --actions URL   pull the published tab (CSV), snapshot it to content/,
                                                   then regenerate (what the daily sync runs)
    python3 tools/actions.py selftest              prove the rules and the round trip on in-memory sheets

    (--enforcement URL and --cases URL name the two tabs `actions` replaced, 2026-12-08. They are read the same
    way, alone (--cases needs one of the other two beside it) or together, so this code and the Sheet can
    change on different days.)

WHAT THIS OWNS. All of data/legislation-actions.js (the LEGISLATION_ACTIONS array the Enforcement and
cases section of the Government action tab lists) and its snapshot content/actions.csv. The Sheet is the
master: the daily sync is the only writer of these two files, so never edit them by hand and never commit
a local `build` (the same one-writer rule as the research list, tools/research.py). Add, change, approve
and archive rows in the Sheet.

THE SHEET. One tab, `actions`, holds a row for each thing an agency, an attorney general or a court did. Its
columns are read by header name, so their order in the Sheet does not matter. A row's kind is worked out from
`who acted`: a court (the name has "Court" or "Circuit" in it) decided a case, and the row is a key case;
anyone else acted, and it is an enforcement action. The page lists both in one section, Enforcement and cases,
and says in each row which it is (until 2026-12-09 it had a section for each). There is no column to fill in
for it. (Until 2026-12-08 the rows were kept on two tabs, `enforcement` and `cases`, with the same
columns.) The columns:
    status        under review | approved | archived. BLANK = under review. Only `approved` rows are
                  published, and only they must be complete, so a row can be typed over several days
                  and nothing half-finished reaches the site. Any other word stops the sync and names
                  the row. Archived rows are kept in the Sheet and not published.
    date          the date of the action or the ruling.
    who acted     "Federal Trade Commission", "Texas Attorney General", or the court,
                  "U.S. District Court, N.D. Cal.". Write a court's full name: a name with "Court" or
                  "Circuit" in it is what makes the row a key case.
    jurisdiction  "Federal", or the state (its name or its USPS code; also DC and Puerto Rico) whose
                  attorney general acted or whose court decided. It decides where the row is listed.
    matter        what to call it, on one line: "FTC and Rite Aid", "Mobley v. Workday".
    description   one or two sentences in our own words: what was alleged or decided, and what was
                  required. An allegation is "alleged", never "found": most enforcement actions are
                  settlements without an admission, and a ruling is only what that court held.
    outcome       how it ended or stands: "Consent order", "Lawsuit filed (pending)".   (optional)
    checked       the date the outcome was last checked against the source: a case moves, so an
                  outcome always says when it was looked at. Needed whenever there is an outcome.
    source        the agency's or the court's own page for it, never a news story or a tracker's
                  write-up (http or https).
    topics        the topics it bears on, as the labels of LEGISLATION_TOPICS in
                  data/legislation-data.js (or their ids), separated by semicolons or line breaks
                  (some labels have commas):  "Consumer protection and disclosure; Privacy and data".
                                                                                      (optional)
    notes         free text; never published.
Dates may be typed as 2026-06-01, 6/1/2026 or June 1, 2026 (cells formatted yyyy-mm-dd are best).

A row's id is made here, from its matter and its year (and a number when two would be alike), and the
page only needs it to be unique. Rows are listed newest first within each kind.

GOOGLE SHEETS. Publish the tab as CSV (File > Share > Publish to web > pick the tab > CSV) and give the
link to `build --actions URL`; the daily sync reads it from the repository variable ENFORCEMENT_SHEET_URL
(the variable keeps the name it had when this was the enforcement tab; CASES_SHEET_URL, while it is still
set, is the old `cases` tab, read too: see .github/workflows/research-sync.yml). The page never reads the
Sheet, only this build step does. A published tab is readable by anyone who has its link, rows under review
and `notes` included, as the research tab is. A title or banner row above a tab's header is fine: the header
is the first of the top 10 rows that has the `matter` and `who acted` columns, and the snapshot never keeps
the banner.

No dependencies beyond the Python standard library.
"""

import csv
import datetime
import io
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import research  # noqa: E402  (the JS reader and writer and the Sheet link normaliser are shared)

ROOT = research.ROOT
DATA = os.path.join(ROOT, "data", "legislation-actions.js")
TOPICS_DATA = os.path.join(ROOT, "data", "legislation-data.js")
MAP_DATA = os.path.join(ROOT, "data", "us-map.js")

# The two kinds of row, in the order the file lists them: the enforcement actions, then the key cases (the page lists
# both in its one Enforcement and cases section). A row's kind is worked out from `who acted` (kind_of), not from the tab it is on.
# `section` is the short name `check` and `build` print beside a row (the page had a section for each kind until 2026-12-09, and the
# key keeps its name); `heading` opens the kind's rows in the generated file.
KINDS = (
    {"kind": "enforcement", "section": "Enforcement", "heading": "Enforcement actions",
     "one": "enforcement action", "many": "enforcement actions"},
    {"kind": "case", "section": "Cases", "heading": "Key cases", "one": "key case", "many": "key cases"},
)

# The tabs of the Sheet this can read, in the order their rows are joined. The rows live on `actions`. `enforcement`
# and `cases` are the two tabs it replaced (2026-12-08): they are read the same way, and still are while a Sheet has
# them, so this code and the Sheet can change on different days. A tab's command-line flag is its name (--cases URL).
TABS = ("actions", "enforcement", "cases")
MAIN_TABS = ("actions", "enforcement")   # one of these must be given: `cases` alone would silently drop every other row
# The one snapshot of the Sheet: every row of every tab read, as it was at the last sync.
SNAPSHOT = os.path.join(ROOT, "content", "actions.csv")

# The snapshot's columns, in this order. Rows are read from the Sheet by header name.
COLUMNS = ["status", "date", "who acted", "jurisdiction", "matter", "description", "outcome",
           "checked", "source", "topics", "notes"]
# A tab without one of these has not been set up yet; `topics` and `notes` may be missing.
NEEDED = ("status", "date", "who acted", "jurisdiction", "matter", "description", "outcome",
          "checked", "source")
# A tab's header row is the first of its top rows (research.HEADER_ROWS) that has both of these, so a
# title or banner may sit above it, as it does on every tab of the Sheet since 2026-11-30.
HEADER_NAMES = ("matter", "who acted")   # (HEADER, further down, is the generated file's header comment)

UNDER_REVIEW, APPROVED, ARCHIVED = "under review", "approved", "archived"
STATUSES = (UNDER_REVIEW, APPROVED, ARCHIVED)

# The places a row can be listed under: the same ones the page's Show menu has (the 50 states, DC,
# Puerto Rico). `selftest` compares this list with data/us-map.js.
STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois",
    "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "PR": "Puerto Rico", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont",
    "VA": "Virginia", "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}
PLACES = {"federal": ("federal", None)}
for _code, _name in STATES.items():
    PLACES[_name.lower()] = ("state", _code)
    PLACES[_code.lower()] = ("state", _code)

MONTHS = {name: i for i, name in enumerate(
    ("january", "february", "march", "april", "may", "june", "july", "august", "september",
     "october", "november", "december"), 1)}

URL = re.compile(r"^https?://\S+$", re.I)


# ── reading a tab ───────────────────────────────────────────────────────────

def norm(s):
    """A header or a status word: lower case, one space between words (an underscore counts as a space)."""
    return re.sub(r"\s+", " ", (s or "").replace("_", " ")).strip().lower()


def clean(s):
    """A text cell on one line: runs of white space (line breaks too) become one space."""
    return re.sub(r"\s+", " ", s or "").strip()


def parse_date(text):
    """2026-06-01, 6/1/2026 or June 1, 2026 -> a date; anything else (or a day that does not exist) -> None."""
    s = (text or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        y, mo, d = (int(g) for g in m.groups())
    else:
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
        if m:
            mo, d, y = (int(g) for g in m.groups())
        else:
            m = re.fullmatch(r"([A-Za-z]{3,9})\.? (\d{1,2}), (\d{4})", s)
            if not m:
                return None
            word = m.group(1).lower()
            mo = next((i for name, i in MONTHS.items() if name.startswith(word)), None)
            if mo is None:
                return None
            d, y = int(m.group(2)), int(m.group(3))
    try:
        return datetime.date(y, mo, d)
    except ValueError:
        return None


def read_tab(text, tab):
    """Parse a tab's CSV. Returns (rows, error): rows are dicts keyed by COLUMNS plus `_n`, the row's
    number in the Sheet (rows above the header count, so with a title banner on row 1 and the header on
    row 2 the first row of data is row 3); error is a sentence when the tab is not set up."""
    lines = list(csv.reader(io.StringIO(text)))
    at = research.header_at(lines, HEADER_NAMES, norm)
    if at is None:
        at = 0   # no top row names both: read the first one as the header, as before, so the message says what it found
    header = lines[at] if at < len(lines) else None
    if not header:
        return [], f"the `{tab}` tab came back with no header row"
    names = [norm(h) for h in header]
    missing = [c for c in NEEDED if c not in names]
    if missing:
        return [], (f"the `{tab}` tab has no column named " + ", ".join(f"`{c}`" for c in missing)
                    + " (headers found: " + ", ".join(h.strip() for h in header if h.strip()) + ")")
    rows = []
    for n, cells in enumerate(lines[at + 1:], start=at + 2):
        row = {c: "" for c in COLUMNS}
        seen = set()
        for name, value in zip(names, cells):
            if name in row and name not in seen:
                row[name] = value
                seen.add(name)
        if not any(v.strip() for v in row.values()):
            continue
        row["_n"] = n
        rows.append(row)
    return rows, None


def topic_lookup():
    """({label or id, lower case: id}, [ids]) from LEGISLATION_TOPICS in data/legislation-data.js."""
    with open(TOPICS_DATA, encoding="utf-8") as fh:
        text = fh.read()
    _, _, topics = research.find_array_span(text, "LEGISLATION_TOPICS")
    lookup, ids = {}, []
    for t in topics:
        if t.get("id"):
            ids.append(t["id"])
            lookup[t["id"].lower()] = t["id"]
            lookup[clean(t.get("label") or t["id"]).lower()] = t["id"]
    return lookup, ids


# ── the rules ───────────────────────────────────────────────────────────────

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")


# A court has "Court" or "Circuit" in its name ("U.S. District Court, N.D. Cal.", "U.S. Court of Appeals, 9th Cir.",
# "Superior Court of California"); an agency or an attorney general does not.
COURT = re.compile(r"\b(?:courts?|circuit)\b", re.I)


def kind_of(who):
    """Which kind a row is, worked out from `who acted`: a court decided a case; anyone else (an agency, an
    attorney general) took an enforcement action. A name with no word for a court is read as an agency, which is
    why a court is written in full."""
    return "case" if COURT.search(who or "") else "enforcement"


def row_label(row, tab):
    """How a message names a row: its tab, its number in the Sheet and what it is about."""
    return f'{tab} row {row["_n"]} ("{clean(row["matter"]) or clean(row["who acted"]) or "no matter yet"}")'


def check_row(row, tab, lookup, today):
    """Validate an APPROVED row. Returns (entry, errors): the entry as the page reads it, or None."""
    errs = []
    label = row_label(row, tab)

    def need(what, ok):
        if not ok:
            errs.append(f"{label}: {what}")

    body = clean(row["who acted"])
    need("`who acted` is empty", body)
    when = parse_date(row["date"])
    need(f'`date` "{row["date"].strip()}" is not a date (write it as 2026-06-01)' if row["date"].strip()
         else "`date` is empty", when)
    if when and when > today + datetime.timedelta(days=1):
        errs.append(f"{label}: `date` {when.isoformat()} is in the future")
        when = None
    matter = row["matter"].strip()
    need("`matter` is empty", matter)
    if matter and re.search(r"[\r\n]", matter):
        errs.append(f"{label}: `matter` must be one line: the sentences about it go in `description`")
    what = clean(row["description"])
    need("`description` is empty", what)
    url = row["source"].strip()
    need("`source` is empty" if not url else f'`source` "{url}" is not an http(s) link', URL.match(url))
    where = norm(row["jurisdiction"])
    place = PLACES.get(where)
    if not where:
        errs.append(f"{label}: `jurisdiction` is empty (Federal, or the state)")
    elif not place:
        errs.append(f'{label}: `jurisdiction` "{row["jurisdiction"].strip()}" is not Federal, a state, '
                    "DC or Puerto Rico")
    outcome = clean(row["outcome"])
    checked = None
    if row["checked"].strip():
        checked = parse_date(row["checked"])
        if not checked:
            errs.append(f'{label}: `checked` "{row["checked"].strip()}" is not a date (write it as 2026-11-17)')
        elif checked > today + datetime.timedelta(days=1):
            errs.append(f"{label}: `checked` {checked.isoformat()} is in the future")
            checked = None
        elif when and checked < when:
            errs.append(f"{label}: `checked` {checked.isoformat()} is before the `date` {when.isoformat()}")
    elif outcome:
        errs.append(f"{label}: there is an `outcome` but no `checked` date: say when it was last checked")
    uses = []
    for token in re.split(r"[;\n]", row["topics"]):
        token = clean(token)
        if not token:
            continue
        found = lookup.get(token.lower())
        if not found:
            errs.append(f'{label}: topic "{token}" is not one of the page\'s topics (see LEGISLATION_TOPICS in '
                        "data/legislation-data.js); separate topics with semicolons")
        elif found not in uses:
            uses.append(found)
    if errs:
        return None, errs
    entry = {"kind": kind_of(body), "level": place[0]}
    if place[1]:
        entry["state"] = place[1]
    entry.update({"body": body, "date": when.isoformat(), "title": clean(matter)})
    if uses:
        entry["uses"] = uses
    entry["what"] = what
    if outcome:
        entry["outcome"] = outcome
    if checked:
        entry["asOf"] = checked.isoformat()
    entry["url"] = url
    return entry, []


def compile_tabs(texts, lookup, today=None):
    """texts: {tab name: CSV text}, any of TABS; their rows are joined. Returns (entries, errors, rows): the
    approved rows as the page reads them (newest first within each kind, with ids), what is wrong, and every
    parsed row by tab."""
    today = today or datetime.date.today()
    errors, entries, parsed, seen = [], [], {}, {}
    for tab in TABS:
        if tab not in texts:
            continue
        rows, problem = read_tab(texts[tab], tab)
        parsed[tab] = rows
        if problem:
            errors.append(problem)
            continue
        for row in rows:
            status = norm(row["status"]) or UNDER_REVIEW
            if status not in STATUSES:
                errors.append(f'{row_label(row, tab)}: `status` "{row["status"].strip()}" is not one of: '
                              "under review, approved, archived (blank means under review)")
            elif status == APPROVED:
                entry, errs = check_row(row, tab, lookup, today)
                errors.extend(errs)
                if entry:
                    # The same matter, day and actor twice is one row typed twice (or copied to a second tab and left
                    # on the first), and would be listed twice: stop, and name both.
                    key = (entry["title"].lower(), entry["date"], entry["body"].lower())
                    if key in seen:
                        errors.append(f"{row_label(row, tab)}: the same matter, date and `who acted` as "
                                      f"{seen[key]}: a row listed twice? (If both are real, tell them apart in `matter`.)")
                    else:
                        seen[key] = row_label(row, tab)
                    entries.append(entry)
    if errors:
        return [], errors, parsed
    order = {k["kind"]: i for i, k in enumerate(KINDS)}
    entries.sort(key=lambda e: (order[e["kind"]], [-int(p) for p in e["date"].split("-")], e["title"].lower()))
    taken = set()
    for e in entries:
        base = f'{slug(e["title"]) or "row"}-{e["date"][:4]}'
        name, n = base, 1
        while name in taken:
            n += 1
            name = f"{base}-{n}"
        taken.add(name)
        e["id"] = name
    return entries, [], parsed


def counts(parsed):
    """{status: rows} across the tabs, for the one-line summary."""
    n = {s: 0 for s in STATUSES}
    for rows in parsed.values():
        for row in rows:
            s = norm(row["status"]) or UNDER_REVIEW
            if s in n:
                n[s] += 1
    return n


# ── the generated file ──────────────────────────────────────────────────────

HEADER = """\
/* data/legislation-actions.js: the enforcement actions and the key cases listed by the Enforcement and cases section of the Government action tab (src/js/55-enforcement.js).

   GENERATED by tools/actions.py from the `actions` tab of the Google Sheet (its snapshot is content/actions.csv). The daily sync is the
   only writer of this file: DO NOT EDIT IT, and do not commit a local build. Add, change, approve and archive rows in the Sheet; a row reaches this file only when its `status` is
   approved. How to fill in a row, and the rules for it, are in content/README.md. The file loads at runtime, so a reload shows a change; no build.

   Actions and cases are NEVER counted with the bills: their list has its own count, because an agency settlement or a court ruling is not a bill. WHERE a row is listed: `level` and
   `state` decide it. A federal row is listed under Federal (agencies and courts), a state attorney general's action or a state court's case under its state, and every row under All
   jurisdictions. A row, as the page reads it:

     id        a short unique key, made from the title and the year
     kind      "enforcement" (an agency or attorney general acted) or "case" (a court decided, or is deciding); the page lists both in Enforcement and cases and says in each row which it is; worked out from `who acted`, a court's name having Court or Circuit in it
     level     "federal" or "state"
     state     the USPS code, for a state attorney general's action or a state court's case; left out for a federal one
     body      who acted
     date      the date of the action or the ruling
     title     what to call it
     uses      the topics it bears on, as ids of LEGISLATION_TOPICS in data/legislation-data.js (left out when there are none)
     what      one or two sentences in our own words
     outcome   how it ended or stands (left out when there is none)
     asOf      the date the outcome was last checked, shown beside it
     url       the agency's or the court's own page for it

   Rules. Only the agency's or the court's own documents are a source: a tracker's or a law firm's description of a case is theirs, not ours to copy. Every entry is checked against that
   page before it goes in, and read by someone with legal training. Nothing here is legal advice, and the page says nothing like it. */
"""


def entry_js(e):
    q = research.js_string
    head = [f'id: {q(e["id"])}', f'kind: {q(e["kind"])}', f'level: {q(e["level"])}']
    if e.get("state"):
        head.append(f'state: {q(e["state"])}')
    head += [f'body: {q(e["body"])}', f'date: {q(e["date"])}', f'title: {q(e["title"])}']
    lines = ["  { " + ", ".join(head) + ","]
    if e.get("uses"):
        lines.append("    uses: [" + ", ".join(q(u) for u in e["uses"]) + "],")
    lines.append(f'    what: {q(e["what"])},')
    tail = []
    if e.get("outcome"):
        tail.append(f'outcome: {q(e["outcome"])}')
    if e.get("asOf"):
        tail.append(f'asOf: {q(e["asOf"])}')
    if tail:
        lines.append("    " + ", ".join(tail) + ",")
    lines.append(f'    url: {q(e["url"])} }},')
    return "\n".join(lines)


def serialize(entries):
    out = [HEADER, "const LEGISLATION_ACTIONS = ["]
    for k in KINDS:
        mine = [e for e in entries if e["kind"] == k["kind"]]
        if mine:
            out.append(f'  /* ── {k["heading"]} ── */')
            out.extend(entry_js(e) for e in mine)
    out.append("];\n")
    return "\n".join(out)


# ── snapshots and the Sheet ─────────────────────────────────────────────────

def snapshot_text(rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    for row in rows:
        w.writerow([row[c] for c in COLUMNS])
    return buf.getvalue()


def all_rows(parsed):
    """Every row read, tab by tab in TABS order: what the snapshot keeps."""
    return [row for tab in TABS for row in parsed.get(tab, [])]


def read_snapshot():
    """The snapshot's text, or None when there is none yet."""
    if not os.path.exists(SNAPSHOT):
        return None
    with open(SNAPSHOT, encoding="utf-8", newline="") as fh:
        return fh.read()


def fetch_tab(url, tab):
    """A published tab as CSV text, guarding against getting an HTML login or error page instead."""
    with urllib.request.urlopen(research.sheet_csv_url(url), timeout=30) as resp:
        text = resp.read().decode("utf-8")
    at = research.header_at(research.sheet_rows(text), HEADER_NAMES, norm)
    if at is None:
        raise SystemExit(
            f"actions: that URL did not return the `{tab}` tab as CSV.\n"
            "  In Google Sheets: File > Share > Publish to web > pick the tab > CSV, and use that link\n"
            "  (or a .../export?format=csv&gid=... link). The header row (the one with `matter` and\n"
            f"  `who acted`) has to be within the first {research.HEADER_ROWS} rows.")
    if at:
        print(f"  note: the `{tab}` tab has {at} row{'s' if at != 1 else ''} above its header (a title or banner row), skipped")
    return text


def load_texts(urls):
    """{tab name: its CSV}: each tab given a link, from the Sheet; with no link, the snapshot, as the `actions` tab."""
    if urls:
        return {tab: fetch_tab(urls[tab], tab) for tab in TABS if tab in urls}
    text = read_snapshot()
    if text is None:
        raise SystemExit(f"actions: {os.path.relpath(SNAPSHOT, ROOT)} does not exist. "
                         "Run `python3 tools/actions.py build --actions URL` once "
                         "(in a scratch copy of the repo) to make it.")
    return {"actions": text}


def emptied(parsed, old):
    """True when the Sheet came back with no data row on any tab while the committed snapshot (`old`, its text, or
    None) has some: almost certainly a bad export, not a decision to take every row off the site."""
    if old is None:
        return False
    old_rows, _ = read_tab(old, "actions")
    return bool(old_rows) and not any(parsed.values())


def current_file():
    try:
        with open(DATA, encoding="utf-8") as fh:
            return fh.read()
    except FileNotFoundError:
        return ""


def summary(entries, parsed):
    n = counts(parsed)
    others = ", ".join(f"{n[s]} {s}" for s in (UNDER_REVIEW, ARCHIVED) if n[s])
    by_kind = ", ".join(
        f'{c} {k["one"] if c == 1 else k["many"]}'
        for k in KINDS for c in [sum(1 for e in entries if e["kind"] == k["kind"])])
    return f"{len(entries)} approved rows ({by_kind})" + (f"; {others}, not published" if others else "")


def listing(parsed):
    """One line for every row, in the Sheet's order: its status, its kind by the short name in KINDS (worked out from
    `who acted`, so a court written without Court or Circuit in its name shows up here as Enforcement), its date,
    who acted and the matter."""
    sections = {k["kind"]: k["section"] for k in KINDS}
    lines = []
    for tab in TABS:
        for row in parsed.get(tab, []):
            who = clean(row["who acted"])
            when = parse_date(row["date"])
            lines.append("    {:<12} {:<11} {:<10}  {:<36}  {}".format(
                norm(row["status"]) or UNDER_REVIEW, sections[kind_of(who)] if who else "?",
                when.isoformat() if when else clean(row["date"]) or "no date",
                who[:36], clean(row["matter"]) or "(no matter yet)"))
    return lines


def report(errors, verb):
    print(f"{verb}: {len(errors)} problem(s):", file=sys.stderr)
    for e in errors:
        print("  - " + e, file=sys.stderr)


def cmd_check(urls, allow_empty=False):
    lookup, _ = topic_lookup()
    texts = load_texts(urls)
    entries, errors, parsed = compile_tabs(texts, lookup)
    if errors:
        report(errors, "check")
        return 1
    if urls and not allow_empty and emptied(parsed, read_snapshot()):
        print("check: the Sheet came back with no rows, while the committed snapshot has some. "
              "If that is meant, pass --allow-empty.", file=sys.stderr)
        return 1
    fresh = serialize(entries)
    if urls:
        if fresh != current_file():
            print("  note: the Sheet differs from data/legislation-actions.js; the next sync will change it")
    elif fresh != current_file():
        print("check: data/legislation-actions.js is not what content/actions.csv builds.\n"
              "  It was edited by hand, or the snapshot changed without a rebuild. The file has one writer, the\n"
              "  daily sync from the Sheet: take main's copy of both, or run\n"
              "  `python3 tools/actions.py build` in a scratch copy and compare.", file=sys.stderr)
        return 1
    print("  ok  " + summary(entries, parsed))
    for line in listing(parsed):
        print(line)
    return 0


def cmd_build(urls, allow_empty=False):
    lookup, _ = topic_lookup()
    texts = load_texts(urls)
    entries, errors, parsed = compile_tabs(texts, lookup)
    if errors:
        report(errors, "build: refusing to write")
        return 1
    if urls and not allow_empty and emptied(parsed, read_snapshot()):
        print("build: refusing to write: the Sheet came back with no rows, while the committed snapshot has some. "
              "If that is meant, pass --allow-empty.", file=sys.stderr)
        return 1
    if urls:
        rows = all_rows(parsed)
        with open(SNAPSHOT, "w", encoding="utf-8", newline="") as fh:
            fh.write(snapshot_text(rows))
        print(f"  wrote  {os.path.relpath(SNAPSHOT, ROOT)}  (snapshot of the Sheet, {len(rows)} rows)")
    with open(DATA, "w", encoding="utf-8") as fh:
        fh.write(serialize(entries))
    print(f"  wrote  data/legislation-actions.js  ({summary(entries, parsed)})")
    for line in listing(parsed):
        print(line)
    print("  Reload the page to see it; commit + push to publish.")
    return 0


# ── self-test ───────────────────────────────────────────────────────────────

def _csv(rows, header=None):
    """A tab's CSV text from dicts keyed by column (any column left out is blank)."""
    cols = header or COLUMNS
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)
    for r in rows:
        w.writerow([r.get(c, "") for c in cols])
    return buf.getvalue()


def _selftest():
    problems, done = [], [0]

    def expect(ok, what):
        done[0] += 1
        if not ok:
            problems.append(what)

    lookup, ids = topic_lookup()
    today = datetime.date(2026, 11, 18)
    good = {"status": "approved", "date": "2026-06-01", "who acted": "Texas Attorney General", "jurisdiction": "Texas",
            "matter": "Texas and Example Co", "description": "The state alleged a thing.", "outcome": "Settlement",
            "checked": "2026-11-17", "source": "https://example.org/a", "topics": "Consumer protection and disclosure"}

    court = dict(good, **{"who acted": "U.S. District Court, N.D. Cal.", "jurisdiction": "Federal", "matter": "Doe v. Example Co"})

    def run(rows=(), old_cases=(), header=None):
        """`rows` go on the `actions` tab; `old_cases`, if any, on the older `cases` tab, which is read and joined too."""
        texts = {"actions": _csv(list(rows), header), "cases": _csv(list(old_cases), header)}
        return compile_tabs(texts, lookup, today)

    def errs_of(**over):
        row = dict(good)
        row.update(over)
        return run(rows=[row])[1]

    # the page's own lists: topics, and the places
    expect(len(ids) >= 10 and "consumer" in ids and "privacy" in ids, "the topics are read from data/legislation-data.js")
    with open(MAP_DATA, encoding="utf-8") as fh:
        in_map = dict(re.findall(r'([A-Z]{2}): \{ name: "([^"]+)"', fh.read()))
    expect(all(STATES.get(c) == n for c, n in in_map.items()) and set(STATES) == set(in_map) | {"PR"},
           "STATES is the page's list (data/us-map.js) plus Puerto Rico")

    # a good row, and what it becomes
    entries, errs, parsed = run(rows=[good])
    e = entries[0] if entries else {}
    expect(not errs and len(entries) == 1 and e.get("kind") == "enforcement" and e.get("level") == "state" and e.get("state") == "TX"
           and e.get("body") == "Texas Attorney General" and e.get("date") == "2026-06-01" and e.get("title") == "Texas and Example Co"
           and e.get("uses") == ["consumer"] and e.get("what") == "The state alleged a thing." and e.get("outcome") == "Settlement"
           and e.get("asOf") == "2026-11-17" and e.get("url") == "https://example.org/a" and e.get("id") == "texas-and-example-co-2026",
           "an approved row becomes the page's row: place, topics (by label), outcome, checked date, id")
    entries, errs, _ = run(rows=[court])
    expect(not errs and entries[0]["kind"] == "case" and entries[0]["level"] == "federal" and "state" not in entries[0],
           "a row whose `who acted` is a court is a case, and a federal one has no state")

    # the status: blank means under review, and only approved rows are published or checked
    entries, errs, parsed = run(rows=[{"matter": "just a start"}, dict(good, status=""), dict(good, status="archived", source="")])
    expect(not errs and not entries and counts(parsed) == {UNDER_REVIEW: 2, APPROVED: 0, ARCHIVED: 1},
           "blank status is under review, and neither an under-review nor an archived row is published or checked")
    expect(any("status" in x and "Done" in x for x in errs_of(status="Done")), "an unknown status word stops the build and names the row")
    expect(not errs_of(status="  Approved "), "status matching ignores capitals and extra spaces")

    # what an approved row must have
    for col, label in (("who acted", "who acted"), ("date", "date"), ("matter", "matter"), ("description", "description"),
                       ("source", "source"), ("jurisdiction", "jurisdiction")):
        expect(any(f"`{label}`" in x for x in errs_of(**{col: ""})), f"an approved row without `{col}` is refused")
    expect(not errs_of(outcome="", checked=""), "outcome and checked may both be left out")
    expect(not errs_of(outcome="", checked="2026-11-17"), "a checked date without an outcome is fine")
    expect(any("`checked`" in x for x in errs_of(checked="")), "an outcome without a checked date is refused")
    expect(any("is not a date" in x for x in errs_of(date="soon")), "a date that is not one is refused")
    expect(any("is not a date" in x for x in errs_of(date="2026-02-30")), "a day that does not exist is refused")
    expect(any("future" in x for x in errs_of(date="2026-12-31")), "a date in the future is refused")
    expect(any("before the `date`" in x for x in errs_of(checked="2026-05-01")), "a checked date before the date is refused")
    expect(any("one line" in x for x in errs_of(matter="two\nlines")), "a matter on two lines is refused")
    for bad in ("example.org/a", "ftp://example.org/a", "javascript:alert(1)", "https://a b"):
        expect(any("`source`" in x for x in errs_of(source=bad)), f"a source that is not an http(s) link is refused: {bad}")
    for ok_date in ("2026-06-01", "6/1/2026", "June 1, 2026", "Jun 1, 2026", "2026-6-1"):
        entries, errs, _ = run(rows=[dict(good, date=ok_date)])
        expect(not errs and entries[0]["date"] == "2026-06-01", f"the date {ok_date} is read as 2026-06-01")

    # places
    for text, level, state in (("Federal", "federal", None), (" federal ", "federal", None), ("Texas", "state", "TX"), ("tx", "state", "TX"),
                               ("District of Columbia", "state", "DC"), ("dc", "state", "DC"), ("Puerto Rico", "state", "PR"),
                               ("new  york", "state", "NY")):
        entries, errs, _ = run(rows=[dict(good, jurisdiction=text)])
        expect(not errs and entries[0]["level"] == level and entries[0].get("state") == state, f"the jurisdiction {text!r} is read")
    expect(any("jurisdiction" in x and "Narnia" in x for x in errs_of(jurisdiction="Narnia")), "an unknown jurisdiction is refused")

    # topics: labels with commas, ids, line breaks, duplicates, unknown ones, none
    entries, errs, _ = run(rows=[dict(good, topics="Journalism, copyright and creative work; Privacy and data")])
    expect(not errs and entries[0]["uses"] == ["media", "privacy"], "topics are separated by semicolons, so a label with a comma stays whole")
    entries, errs, _ = run(rows=[dict(good, topics="privacy\nKids;  privacy ")])
    expect(not errs and entries[0]["uses"] == ["privacy", "kids"], "topics may be ids, in any case, on separate lines, and repeats collapse")
    expect(any("topic" in x and "Nonsense" in x for x in errs_of(topics="Consumer protection and disclosure; Nonsense")), "an unknown topic is refused")
    entries, errs, _ = run(rows=[dict(good, topics="")])
    expect(not errs and "uses" not in entries[0], "no topics leaves `uses` out")

    # a tab that is not set up
    entries, errs, _ = run(rows=[good], header=[c for c in COLUMNS if c != "status"])
    expect(entries == [] and any("no column named `status`" in x for x in errs), "a tab without a `status` column is refused, by name")
    entries, errs, _ = run(rows=[good], header=[c for c in COLUMNS if c not in ("topics", "notes")])
    expect(not errs and len(entries) == 1, "`topics` and `notes` may be missing from a tab")
    shuffled = ["Notes", "SOURCE", "who_acted", "Jurisdiction", "matter", " Description ", "outcome", "Checked", "date", "topics", "Status"]
    entries, errs, _ = run(rows=[dict(good, **{"notes": "n"})], header=[norm(c) for c in shuffled])
    expect(not errs and len(entries) == 1, "columns are found by name, in any order, whatever their capitals")
    entries, errs, _ = compile_tabs({"actions": ""}, lookup, today)
    expect(any("no header" in x for x in errs), "an empty export is refused")

    # a title or banner above the header (every tab of the Sheet has had one since 2026-11-30)
    banner_line = "AI Tracker: Research and Policy" + "," * (len(COLUMNS) - 1) + "\n"
    plain_tabs = {"actions": _csv([good]), "cases": _csv([dict(court, matter="A case")])}
    with_banner = {t: banner_line + x for t, x in plain_tabs.items()}
    a, ea, pa = compile_tabs(plain_tabs, lookup, today)
    b, eb, pb = compile_tabs(with_banner, lookup, today)
    expect(not ea and not eb and a == b and len(a) == 2, "a title banner above the header changes nothing: the same rows are published")
    expect([r["_n"] for r in pa["actions"]] == [2] and [r["_n"] for r in pb["actions"]] == [3],
           "a row's number is its number in the Sheet, so a banner pushes it down by one")
    expect(compile_tabs({t: banner_line + "\n" + x for t, x in plain_tabs.items()}, lookup, today)[0] == a,
           "a banner and a blank line above the header are skipped too")
    _, errs, _ = compile_tabs({"actions": banner_line + _csv([dict(good, source="")]), "cases": _csv([])}, lookup, today)
    expect(any("actions row 3" in x and "`source`" in x for x in errs),
           "a problem names the row as the Sheet numbers it, the banner counted")
    _, errs, _ = compile_tabs({"actions": banner_line, "cases": _csv([])}, lookup, today)
    expect(any("no column named" in x for x in errs), "a tab that is only a banner is refused")
    expect(snapshot_text(pb["actions"]) == snapshot_text(pa["actions"]) and "AI Tracker" not in snapshot_text(pb["actions"]),
           "the snapshot never keeps the banner")

    import contextlib, tempfile

    def fetched(text):
        """What fetch_tab makes of a tab served as a CSV file: (the text, what it printed), or (None, its message)."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tab.csv")
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(text)
            out = io.StringIO()
            try:
                with contextlib.redirect_stdout(out):
                    got = fetch_tab("file://" + path, "actions")
                return got, out.getvalue()
            except SystemExit as e:
                return None, str(e)

    got, said = fetched(plain_tabs["actions"])
    expect(got == plain_tabs["actions"] and said == "", "a tab with its header on row 1 is fetched as it was, and says nothing")
    got, said = fetched(with_banner["actions"])
    expect(got == with_banner["actions"] and "1 row above its header" in said, "a tab with a banner is fetched, and says it skipped one row")
    got, said = fetched("<html><body>Sign in to continue</body></html>")
    expect(got is None and "did not return the `actions` tab as CSV" in said, "an HTML page is refused")
    got, said = fetched(plain_tabs["actions"].split("\n", 1)[1])
    expect(got is None and f"first {research.HEADER_ROWS} rows" in said, "a tab with no header row is refused, saying how far down the tools look")

    # empty rows, ids and order
    entries, errs, parsed = run(rows=[good, {}, {"notes": ""}, dict(good, matter="Texas and Example Co", date="2026-07-01"),
                                      dict(good, matter="Texas and Example Co", date="2026-07-02")])
    expect(not errs and len(entries) == 3 and len(parsed["actions"]) == 3, "blank rows are skipped")
    expect([x["id"] for x in entries] == ["texas-and-example-co-2026", "texas-and-example-co-2026-2", "texas-and-example-co-2026-3"] and
           [x["date"] for x in entries] == ["2026-07-02", "2026-07-01", "2026-06-01"],
           "rows are listed newest first and two alike get different ids")
    entries, _, _ = run(rows=[dict(good, matter="B", date="2026-01-01"), dict(court, matter="C", date="2026-01-01"),
                              dict(good, matter="A", date="2026-01-01")])
    expect([x["title"] for x in entries] == ["A", "B", "C"] and entries[2]["kind"] == "case",
           "enforcement actions come before key cases, a tie on the date goes by title")

    # the generated file reads back as what was put in, and keeps what the tests and the page look for
    rows = [dict(good, matter='He said "no" \\ and left', description="A line\nbreak and an ’ apostrophe, – a dash.", topics=""),
            dict(good, matter="Second", outcome="", checked="")]
    entries, errs, _ = run(rows=rows, old_cases=[dict(court, matter="A case")])
    text = serialize(entries)
    _, _, back = research.find_array_span(text, "LEGISLATION_ACTIONS")
    expect(back == entries and len(back) == 3, "the generated file parses back, as the same rows (quotes, backslashes and unicode survive)")
    expect(text.count("const LEGISLATION_ACTIONS = [") == 1 and text.startswith("/* data/legislation-actions.js"),
           "the file declares the array once, after its header (the tests set the real rows aside by that line)")
    expect("DO NOT EDIT" in text.split("const LEGISLATION_ACTIONS")[0], "the header says the file is generated")
    expect(text.index("Enforcement actions") < text.index("Key cases"), "the enforcement actions are listed before the key cases")
    empty = serialize([])
    _, _, none = research.find_array_span(empty, "LEGISLATION_ACTIONS")
    expect(none == [], "a file with no row still declares an empty array")

    # snapshots
    snap = snapshot_text([dict({c: "" for c in COLUMNS}, **r) for r in rows])
    again, problem = read_tab(snap, "actions")
    expect(problem is None and [r["matter"] for r in again] == [r["matter"] for r in rows] and again[0]["description"] == rows[0]["description"],
           "a snapshot reads back, line breaks and quotes in a cell included")

    # which kind a row is: worked out from `who acted`, whichever tab the row is on (2026-12-08: one tab, `actions`)
    for who, kind in (("Federal Trade Commission", "enforcement"), ("Texas Attorney General", "enforcement"),
                      ("Department of Justice, Antitrust Division", "enforcement"), ("Securities and Exchange Commission", "enforcement"),
                      ("Equal Employment Opportunity Commission", "enforcement"), ("Courtney Office", "enforcement"), ("", "enforcement"),
                      ("U.S. District Court, N.D. Cal.", "case"), ("U.S. Court of Appeals, 9th Cir.", "case"),
                      ("Supreme Court of the United States", "case"), ("Superior Court of California, County of Alameda", "case"),
                      ("Ninth Circuit", "case"), ("district court", "case")):
        expect(kind_of(who) == kind, f"`who acted` {who!r} is listed under {kind}")
    for where, kw in (("the actions tab", dict(rows=[good, court])), ("the older cases tab", dict(rows=[good], old_cases=[court]))):
        entries, errs, _ = run(**kw)
        expect(not errs and [(x["kind"], x["title"]) for x in entries] == [("enforcement", "Texas and Example Co"), ("case", "Doe v. Example Co")],
               f"a court's row is a case and an agency's row an enforcement action, on {where}")
    entries, errs, _ = compile_tabs({"enforcement": _csv([good]), "cases": _csv([court])}, lookup, today)
    expect(not errs and len(entries) == 2, "the two older tabs, `enforcement` and `cases`, are still read as they were")
    one, _, _ = run(rows=[good, court])
    two, _, _ = run(rows=[good], old_cases=[court])
    expect(one == two and serialize(one) == serialize(two), "the same rows on one tab or on two build the same list")
    _, _, parsed = run(rows=[good, dict(court, status="", matter="Roe v. Other Co"), {"matter": "just a start"}])
    lines = listing(parsed)
    expect(len(lines) == 3 and "approved" in lines[0] and "Enforcement" in lines[0] and "under review" in lines[1] and "Cases" in lines[1]
           and "? " in lines[2] and "just a start" in lines[2],
           "the table lists every row with its status and its section (a ? while `who acted` is blank)")

    # the snapshot holds every tab's rows, and reads back as one tab
    entries, _, parsed = run(rows=[good], old_cases=[court])
    snap = snapshot_text(all_rows(parsed))
    again, _ = read_tab(snap, "actions")
    expect([r["matter"] for r in again] == ["Texas and Example Co", "Doe v. Example Co"], "the snapshot keeps the rows of the tabs, in order")
    back, errs, _ = compile_tabs({"actions": snap}, lookup, today)
    expect(not errs and back == entries, "the snapshot of two tabs, read back as the one tab, builds the same list")

    # a row listed twice (typed twice, or copied to another tab and left on the first) is one problem, naming both
    entries, errs, _ = run(rows=[good, dict(good)])
    expect(not entries and len(errs) == 1 and "actions row 3" in errs[0] and "actions row 2" in errs[0] and "twice" in errs[0],
           "the same matter, date and actor twice is refused, naming both rows")
    entries, errs, _ = run(rows=[court], old_cases=[dict(court)])
    expect(not entries and len(errs) == 1 and "cases row 2" in errs[0] and "actions row 2" in errs[0],
           "a row copied to another tab and left on the first is caught too")
    entries, errs, _ = run(rows=[good, dict(good, date="2026-06-02"), dict(good, **{"who acted": "Florida Attorney General", "jurisdiction": "Florida"})])
    expect(not errs and len(entries) == 3, "the same matter on another day, or by another actor, is a different row")
    entries, errs, _ = run(rows=[good, dict(good, status="under review"), dict(good, status="archived")])
    expect(not errs and len(entries) == 1, "a copy that is under review or archived is not a duplicate: it is not published")

    # the guard against an empty export: no row on ANY tab while the snapshot has some
    old = snapshot_text([dict({c: "" for c in COLUMNS}, **good)])
    expect(emptied({"actions": [], "cases": []}, old) is True, "a Sheet with no row on any tab, against a snapshot that has some, is refused")
    expect(emptied({"actions": [{"matter": "x"}], "cases": []}, old) is False,
           "rows on one tab are enough: the other may be empty (the older cases tab, once its rows have moved)")
    expect(emptied({"actions": []}, None) is False and emptied({"actions": []}, snapshot_text([])) is False,
           "with no snapshot, or a snapshot with no rows, nothing is refused")

    # the words after the command
    expect(parse_args([]) == ({}, False, None) and parse_args(["--actions", "u"]) == ({"actions": "u"}, False, None)
           and parse_args(["--cases", "c", "--enforcement", "e", "--allow-empty"]) == ({"cases": "c", "enforcement": "e"}, True, None),
           "the link is given for the actions tab, or for the two older tabs, in any order")
    expect(parse_args(["--cases", "c"])[2] and parse_args(["--bogus"])[2] and parse_args(["--actions"])[2],
           "--cases without the tab the rows live in, an unknown flag and a flag without its link are refused")

    return done[0], problems


def cmd_selftest():
    n, problems = _selftest()
    if problems:
        print(f"selftest: {len(problems)} of {n} checks failed:", file=sys.stderr)
        for p in problems:
            print("  - " + p, file=sys.stderr)
        return 1
    print(f"  ok  {n} checks")
    return 0


def parse_args(rest):
    """(urls, allow_empty, problem) from the words after the command: urls is {tab name: link}, problem a sentence
    when the words are not right."""
    flags = {"--" + t: t for t in TABS}
    urls, allow_empty, i = {}, False, 0
    while i < len(rest):
        a = rest[i]
        if a in flags and i + 1 < len(rest):
            urls[flags[a]] = rest[i + 1]
            i += 2
        elif a == "--allow-empty":
            allow_empty = True
            i += 1
        else:
            return {}, False, f"unexpected argument {a!r}"
    if urls and not any(t in urls for t in MAIN_TABS):
        return {}, False, ("give the tab the rows live in, --actions URL (or --enforcement URL, as the older layout "
                           "has it), alone or with --cases URL: --cases alone would drop every other row")
    return urls, allow_empty, None


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    urls, allow_empty, problem = parse_args(argv[1:])
    if problem:
        print(f"actions: {problem}", file=sys.stderr)
        if problem.startswith("unexpected"):
            print("\n" + __doc__)
        return 2
    if cmd == "check":
        return cmd_check(urls, allow_empty)
    if cmd == "build":
        return cmd_build(urls, allow_empty)
    if cmd == "selftest":
        return cmd_selftest()
    print(f"actions: unknown command {cmd!r}\n", file=sys.stderr)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
