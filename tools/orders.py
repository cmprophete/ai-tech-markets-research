#!/usr/bin/env python3
"""orders.py -- the executive orders about AI, read from the Federal Register and from the states' own pages (every state that has a reader: tools/state_orders.py, tools/state_readers.py).

    python3 tools/orders.py check                          # validate data/executive-orders.js (reads no network): safe anywhere
    python3 tools/orders.py selftest                       # the rules below, run against canned data (offline)
    python3 tools/orders.py build [--cache DIR] [--full]   # read the Federal Register and the states, and rewrite the file: what the daily sync runs; only in a scratch copy of the repo

WHAT THIS OWNS. All of data/executive-orders.js: the EXECUTIVE_ORDERS array that the Executive orders section of the Government action tab lists, and EXECUTIVE_ORDERS_READ, which
says how far each source has been read. Nothing is entered by hand and nothing comes from the Google Sheet (the owner, 2026-12-03: "it should be automatic and synced
from the data sources"). The daily sync (.github/workflows/research-sync.yml) is the only writer of the file, so a branch never commits it. `check` fails when it is not well formed.

THE SOURCES, and nothing else. The President's orders: the Federal Register (https://www.federalregister.gov, API: https://www.federalregister.gov/developers/documentation/api/v1), the Office
of the Federal Register's own record of every executive order: its title, the day it was signed, the day and page it was published, the President, and the Office's own notes on what a later order
did to it ("Revoked by: EO 14148, January 20, 2025"). U.S. Government work, public domain, no key. A governor's orders: each state's own pages, one reader for each state, Illinois, Missouri, New York
and California in tools/state_orders.py and fifteen more in tools/state_readers.py (what each source gives, and what it does not, is in those files and in docs/legislation-sources.md); the owner asked for the
first four on 2026-12-04 and, after a survey of the other 46 states, for sixteen ("Build the 16"): Pennsylvania's orders are on no page that can be read without reading PDFs, so fifteen were built. No
third party's list is used or compared with.

WHICH ORDERS. Every executive order signed since FROM (January 1, 2019, the year the first one about AI was signed) is read, and one is LISTED when it is about AI by the same terms the
bills use (CORE and RELATIVES in tools/congress_fetch.py, the owner's rule of 2026-11-16: artificial intelligence, AI, superintelligence, machine learning, large language models, and AI's
close relatives such as generative, chatbot, deepfake, digital replica, automated decision, frontier model and autonomous weapon; "algorithm" only in a title): its TITLE names AI, or its TEXT
names AI at least THRESHOLD times. An order that names AI only in passing (a list of topics, one mention in a long text) is not listed. THRESHOLD is a judgment, not a measurement: when it
was set (2026-12-03) the 47 orders that name AI at all fell into 14 that name it 17 to 492 times and 33 that name it 7 times or fewer, and nothing in between, so the line was not close for
any of them; a threshold change takes a `build --full`, which reads every order again. The states' orders are judged by the same rule (tools/state_orders.py hands it the same three
functions), on the state's own title where it has one, and on each order's text where the order has a page of it: where an order is only a PDF this tool does not read it, so the rule runs on
the title alone, `mentions` is null and the row says so (see "JUDGED BY TEXT, BY TITLE, OR BOTH" in tools/state_orders.py). Every other state is not read, and the page says so.

STATUS (the President's orders). An order's status is the Office of the Federal Register's own note of what a later order did to it: every line of the order's notes whose label ends in "by" ("Revoked by", "Amended by",
"Superseded in part by", "Rescinded by", "Suspended by", "Reinstated by", "Continued by"), in the Office's words with only the order numbers written out. With no such line the status reads
"No revocation recorded". It is a record, not a legal finding: whether a court has blocked an order is not in it (the Enforcement and cases section), nor is an order that ended by its own terms. The notes are
read again at every build, so a revocation shows the day after the Office records it. A state's status is only what that state publishes (Missouri's list notes an order that was terminated or
rescinded; Illinois, New York and California publish none), and the row says so.

HOW A BUILD IS KEPT SMALL AND POLITE. The listing (one request) carries every order's title, dates, link and notes; only the TEXT of an order has to be read to count its mentions, and the
Federal Register answers 429 (Too Many Requests) to a client that asks quickly. So the first build reads every order's text, one request every PAUSE seconds (at least fifteen minutes for 583 orders), and a later one
reads only the orders published on or after the day the last build ended (a handful: `latest` in EXECUTIVE_ORDERS_READ; an order's text never changes once it is published, and the day itself is read
again because an order can be published after the last build ran that day). Orders already read keep their count from the file; their status is read afresh from the listing. --cache DIR keeps each
text it reads (DIR/<number>.txt) and uses one that is there, so a second `build --full` on the same machine reads nothing again.

THE BUILD STOPS, writing nothing, when anything is off in the President's part: the Federal Register will not answer, a record lacks a field this reads, the listing has fewer orders than the
file says were read, or the result would not pass `check`. The file then stays as it was, and the sync reports it. A STATE is read on its own: when its site will not answer, or sends a page this
does not recognise, that state keeps its last good read, the others and the President's orders are written all the same, and the build ends with a message naming the state and exits 1, so the
sync still reports it (it has no read to keep when the state has never been read: then the state is simply not listed yet).
"""
import argparse
import datetime
import html
import http.client
import json
import os
import re
import sys
import tempfile
import time
import traceback
import types
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import congress_fetch  # noqa: E402  the one definition of "about AI" (CORE, RELATIVES), shared with the bills
import state_orders  # noqa: E402  the states' readers (it imports tools/state_readers.py); it is handed the rule below and never defines its own

DATA = os.path.join(ROOT, 'data', 'executive-orders.js')
API = 'https://www.federalregister.gov/api/v1/documents.json'
FIELDS = ['executive_order_number', 'title', 'signing_date', 'publication_date', 'citation', 'html_url', 'raw_text_url', 'executive_order_notes', 'president']
FROM = '2019-01-01'
THRESHOLD = 10            # how many times an order's text has to name AI for it to be listed when its title does not (see WHICH ORDERS)
UA = {'User-Agent': 'executive-orders-sync/1.0 (public data client)'}
PAUSE = 1.5               # seconds between two text requests: the Federal Register throttles a client that asks faster
TRIES = 6                 # attempts at one request before the build gives up
ROW_KEYS = ['id', 'kind', 'level', 'body', 'date', 'title', 'what', 'outcome', 'url', 'inTitle', 'mentions']
READ_KEYS = ['source', 'from', 'latest', 'orders', 'states']
NO_REVOCATION = state_orders.NO_REVOCATION      # one wording for "nothing recorded", the President's and Missouri's
ISO = re.compile(r'^\d{4}-\d{2}-\d{2}$')

HEADER = """/* data/executive-orders.js: the executive orders about AI, listed by the Executive orders section of the Government action tab (src/js/55-enforcement.js).

   GENERATED by tools/orders.py from the Federal Register (https://www.federalregister.gov, through its public API: the Office of the Federal Register's own record of every executive
   order; U.S. Government work, public domain, no key) and, for each state in EXECUTIVE_ORDERS_READ.states, from that state's own pages (tools/state_orders.py and tools/state_readers.py, a
   reader for each state). The daily sync (.github/workflows/research-sync.yml) is
   the only writer of this file: DO NOT EDIT IT, and do not commit a local build. Nothing here is entered by hand and nothing comes from the Google Sheet: an order appears when its source
   publishes it, and the President's status changes when the Office of the Federal Register records what a later order did to it. The file loads at runtime, so a reload shows a change; no build.

   WHICH ORDERS. Every executive order signed since January 1, 2019 (the year the first one about AI was signed) is read, and one is listed when it is about AI by the same terms the bills
   use (tools/congress_fetch.py: artificial intelligence, AI, superintelligence, machine learning, large language models, and AI's close relatives such as generative, chatbot, deepfake,
   digital replica, automated decision, frontier model and autonomous weapon; "algorithm" counts only in a title): its TITLE names AI, or its TEXT names it at least 10 times (THRESHOLD in
   tools/orders.py). An order that names AI only in passing is not listed. The same rule judges a governor's order, on the state's own title where it has one (Missouri's orders have none, so the
   Secretary of State's one-line description stands in; for California the headline of the Governor's press release; Alaska's have only a number, so only their text counts) and on the text of
   each order that is a page. An order that is only a PDF is NOT read: the rule runs on its title alone, the state's record says so (`judged`), the row's `mentions` is null (nothing was
   counted, which is not the same as none) and its `what` ends "Judged by its title alone", so an order of that kind whose title does not name AI is not listed. Only the states in
   EXECUTIVE_ORDERS_READ.states are read; every other state is not read yet, and the page says so. California is read through the Governor's press releases about his orders, not the orders
   themselves: he publishes no list, and the orders are PDFs, some of them scans. Nothing here is legal advice.

   EXECUTIVE_ORDERS_READ says how far each source has been read. For the Federal Register: `from` is the first day read, `latest` the order it published last when the file was written (its
   number and the day it was published: the page says so under the list), and `orders` how many executive orders have been read in all, not only the ones listed. `states` has one record
   for each state that is read: its `code` and `name`; `source`, the site it is read from; `how`, in a sentence, how its orders are found and what is not read (a governor's earlier orders that the
   site does not hold, a series that is not executive orders); `judged`, what the rule ran on ("text", "title" or "both": the text where an order has a page of it, its title where it is only a
   PDF); `unit`, what `orders` counts there ("orders", or "press releases" for California); `from`, the date of the oldest read; `latest`, the number (none for California, and where a state does
   not number its orders) and date of the newest; and `orders`, how many were read in all, not only the ones listed.

   A federal row, as the page reads it:

     id        "eo-" and the order's number
     kind      always "order"
     level     always "federal"
     body      who signed it: "President" and the name the Federal Register gives
     date      the day it was signed
     title     "Executive Order 14110: " and the title the Federal Register gives it
     what      where and when it was published: the Federal Register's volume and page, and the day
     outcome   its status, in the Office of the Federal Register's own words: what that Office has recorded a later order doing to it ("Revoked by Executive Order 14148 (January 20, 2025)",
               "Amended by ..."), or "No revocation recorded" when it has recorded nothing. It is not a legal finding: whether a court has blocked an order is not in it (see Enforcement and cases), and nor
               is an order that ended by its own terms
     url       the order's entry on federalregister.gov
     inTitle   whether its title names AI
     mentions  how many times its text names AI (what the rule above counts); null for a state's order judged by its title alone

   A state row has the same keys with `state` (the state's code) after `level`, and: id "eo-", the code and the state's number ("eo-il-2026-07"; California's has the release's number on
   the Governor's site; where a state's numbering restarts with each governor the governor's name is in it, "eo-nj-murphy-346"; where an order has no number of its own, what the state's
   address gives); level "state"; body "Governor of" and the state; date the day the state dates the order (California: the day the release was published); title "Executive Order",
   the state's number and the state's own title (Illinois writes its titles in capitals, and they are given here in the capitals' ordinary form; Missouri has none, so its title is the number
   alone and `what` is the Secretary of State's description; California's is the release's headline, with the order's number in front when the release names exactly one); `what` where it
   was read, or what the state says of it; outcome the status the state publishes, as the state wrote it (only Missouri's list notes one, and reads "No revocation recorded" when it notes
   none), else "Status not published by the state"; url the order's own page on the state's site (California: the press release, which links the order as a PDF). */
"""


class Abort(Exception):
    """The build (or a read of the file) cannot go on; the message says why. Nothing has been written."""


# ───────────────────────────── the rule: is an order about AI? ─────────────────────────────
def names_ai_in_title(title):
    """Whether the title names AI or a close relative of it, by the bills' own terms (tools/congress_fetch.py): "algorithm" counts here, where a title says it."""
    return any(rx.search(title) for _, rx in congress_fetch.CORE) or any(rx.search(title) for _, rx, _title_only in congress_fetch.RELATIVES)


def count_mentions(text):
    """How many times the text names AI, by the same terms; "algorithm" is a word a text uses for many things, so only a title counts it."""
    return (sum(len(rx.findall(text)) for _, rx in congress_fetch.CORE)
            + sum(len(rx.findall(text)) for _, rx, title_only in congress_fetch.RELATIVES if not title_only))


def is_listed(in_title, mentions):
    return bool(in_title) or mentions >= THRESHOLD


def rule():
    """The rule as tools/state_orders.py is handed it: the same three functions the President's orders go through, and the line they draw. Made fresh each time, so a THRESHOLD that is changed is the one used."""
    return types.SimpleNamespace(in_title=names_ai_in_title, mentions=count_mentions, listed=is_listed, threshold=THRESHOLD)


# ───────────────────────────── status, from the Office of the Federal Register's own notes ─────────────────────────────
# A note line is "Label: what" (a label at the start of a line, or after "; " when the Office ran two on one line). The labels that end in "by" say what a later order did to THIS one.
LABEL = re.compile(r'(?:^|(?<=[\n;]))[ \t]*([A-Z][A-Za-z]*(?: [A-Za-z]+){0,3}):[ \t]*', re.M)


def _tidy(rest):
    rest = re.sub(r'\bEO (\d+),\s*([A-Z][a-z]+ \d{1,2}, \d{4})', r'Executive Order \1 (\2)', rest)
    rest = re.sub(r'\bEO (\d+)\b', r'Executive Order \1', rest)
    rest = re.sub(r'\s*\(in part\)', ', in part', rest)
    return re.sub(r'\s+', ' ', rest).strip(' ;')


def status_of(notes):
    """The status line for an order, from its `executive_order_notes`: the dispositions the Office recorded (the lines whose label ends in "by"), else "No revocation recorded"."""
    text = (notes or '').replace('\r', '')
    marks = list(LABEL.finditer(text))
    found = []
    for i, m in enumerate(marks):
        label = m.group(1)
        rest = text[m.end():marks[i + 1].start() if i + 1 < len(marks) else len(text)]
        if label.lower().endswith(' by') and _tidy(rest):
            found.append(f'{label} {_tidy(rest)}')
    return '; '.join(found) if found else NO_REVOCATION


# ───────────────────────────── the Federal Register ─────────────────────────────
def _retry_after(err):
    try:
        return int(err.headers.get('Retry-After') or 0)
    except (AttributeError, TypeError, ValueError):
        return 0


def http_get(url, sleep=time.sleep):
    """The body of a page, with patience: a client that asks quickly gets 429 (Too Many Requests), and a server sometimes 5xx. Anything else, or too many tries, stops the build."""
    last = ''
    for attempt in range(TRIES):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = f'HTTP {e.code}'
            if e.code not in (429, 500, 502, 503, 504):
                raise Abort(f'{url}: {last}')
            wait = _retry_after(e) or min(120, 8 * 2 ** attempt)
        except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
            # OSError and not only TimeoutError: on Python 3.9 a page that stalls while it is being read raises socket.timeout, an OSError that is neither a URLError nor a TimeoutError (3.10 made it one),
            # and a connection cut in the middle of a body is http.client.IncompleteRead. Both are the kind of failure that waiting and asking again mends.
            last = str(e)
            wait = min(60, 5 * 2 ** attempt)
        sleep(wait)
    raise Abort(f'{url}: gave up after {TRIES} tries ({last})')


def listing_url(page):
    q = [('per_page', '1000'), ('page', str(page)), ('order', 'oldest'),
         ('conditions[presidential_document_type][]', 'executive_order'), ('conditions[signing_date][gte]', FROM)] + [('fields[]', f) for f in FIELDS]
    return API + '?' + urllib.parse.urlencode(q)


def fetch_listing(get):
    """Every executive order signed since FROM, as the Federal Register's list gives them (one request, a second only past a thousand orders)."""
    results, page = [], 1
    while True:
        try:
            d = json.loads(get(listing_url(page)).decode('utf-8'))
        except ValueError as e:
            raise Abort(f'the Federal Register\'s list is not JSON ({e})')
        results += d.get('results') or []
        if page >= int(d.get('total_pages') or 1):
            return results
        page += 1


def _clean(s):
    return re.sub(r'\s+', ' ', html.unescape(s or '')).strip()


def parse_listing(results):
    """The list as orders, one for each number, oldest first. An order the Office republished appears twice under one number: the later publication is the one kept."""
    by = {}
    for r in results:
        try:
            n = int(r.get('executive_order_number'))
        except (TypeError, ValueError):
            raise Abort(f'an executive order in the Federal Register\'s list has no number: {r.get("title")!r}')
        o = {'number': n, 'title': _clean(r.get('title')), 'signed': r.get('signing_date') or '', 'published': r.get('publication_date') or '', 'citation': _clean(r.get('citation')),
             'url': r.get('html_url') or '', 'text_url': r.get('raw_text_url') or '', 'notes': r.get('executive_order_notes') or '', 'president': _clean((r.get('president') or {}).get('name'))}
        for key in ('title', 'signed', 'published', 'citation', 'url', 'text_url'):
            if not o[key]:
                raise Abort(f'Executive Order {n} has no `{key}` in the Federal Register\'s list')
        if not (ISO.match(o['signed']) and ISO.match(o['published'])):
            raise Abort(f'Executive Order {n}: the dates are not dates ({o["signed"]!r}, {o["published"]!r})')
        if n not in by or o['published'] > by[n]['published']:
            by[n] = o
    return [by[n] for n in sorted(by)]


def read_text(o, cache, get, sleep=time.sleep, pause=PAUSE):
    """An order's text: from the cache folder when it has it, else from the Federal Register (and saved there, if there is a cache). Returns (text, whether the network was used)."""
    path = os.path.join(cache, f'{o["number"]}.txt') if cache else None
    if path and os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, encoding='utf-8', errors='replace') as f:
            return f.read(), False
    text = get(o['text_url']).decode('utf-8', errors='replace')
    if not text.strip():
        raise Abort(f'Executive Order {o["number"]}: the Federal Register gave no text')
    if path:
        os.makedirs(cache, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)
    sleep(pause)
    return text, True


# ───────────────────────────── rows, and the file ─────────────────────────────
def long_date(iso):
    y, m, d = (int(x) for x in iso.split('-'))
    return f'{["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][m - 1]} {d}, {y}'


def row_of(o, in_title, mentions):
    return {'id': f'eo-{o["number"]}', 'kind': 'order', 'level': 'federal', 'body': 'President ' + (o['president'] or 'unnamed in the Federal Register'),
            'date': o['signed'], 'title': f'Executive Order {o["number"]}: {o["title"]}',
            'what': f'Published in the Federal Register on {long_date(o["published"])} ({o["citation"]}).',
            'outcome': status_of(o['notes']), 'url': o['url'], 'inTitle': bool(in_title), 'mentions': int(mentions)}


def latest_of(listing):
    o = max(listing, key=lambda x: (x['published'], x['number']))
    return {'number': o['number'], 'published': o['published']}


def plan(listing, old, full=False):
    """The orders whose text has to be read, and why: all of them on a first build, with --full or when FROM moved; else those published on or after the day the last build ended."""
    if full:
        return list(listing), 'every order, as --full says'
    if old is None:
        return list(listing), 'every order: there is no file yet'
    if old[0]['from'] != FROM:
        return list(listing), f'every order: the file starts at {old[0]["from"]}, not {FROM}'
    since = old[0]['latest']['published']
    return [o for o in listing if o['published'] >= since], f'the orders published since {since}'


def assemble(listing, old, counted):
    """(read, rows) for the listing: the President's orders, with `states` still empty (build fills it). `counted` is {number: (in_title, mentions)} for the orders just read; any other order is listed only if the file already had it (it was read before and
    is about AI), with the count the file kept. Every row's status, title and link are the listing's own, so they are as fresh as the build."""
    kept = {r['id']: r for r in (old[1] if old else []) if r.get('level') == 'federal'}
    rows = []
    for o in sorted(listing, key=lambda x: x['number'], reverse=True):
        if o['number'] in counted:
            in_title, mentions = counted[o['number']]
        elif f'eo-{o["number"]}' in kept:
            in_title, mentions = kept[f'eo-{o["number"]}']['inTitle'], kept[f'eo-{o["number"]}']['mentions']
        else:
            continue
        if is_listed(in_title, mentions):
            rows.append(row_of(o, in_title, mentions))
    return {'source': 'Federal Register', 'from': FROM, 'latest': latest_of(listing), 'orders': len(listing), 'states': []}, rows


def serialize(read, rows):
    """The whole file. Every row is one line of JSON (ASCII only, so the file reads the same wherever it loads), which is also a JavaScript object literal: `check` parses it back."""
    lines = [HEADER, 'const EXECUTIVE_ORDERS_READ = ' + json.dumps({k: read[k] for k in READ_KEYS}, ensure_ascii=True) + ';\n',
             'const EXECUTIVE_ORDERS = [']
    lines += ['  ' + json.dumps({k: r[k] for k in (state_orders.ROW_KEYS if r['level'] == 'state' else ROW_KEYS)}, ensure_ascii=True) + ',' for r in rows]
    lines.append('];\n')
    return '\n'.join(lines)


def parse_file(text):
    """(read, rows) from the text of the file; Abort when it is not what serialize writes."""
    m = re.search(r'^const EXECUTIVE_ORDERS_READ = (\{.*\});$', text, re.M)
    a = re.search(r'^const EXECUTIVE_ORDERS = \[\n(.*?)^\];$', text, re.M | re.S)
    if not m or not a or not text.startswith('/* data/executive-orders.js'):
        raise Abort('the file is not what tools/orders.py writes (its header, EXECUTIVE_ORDERS_READ or EXECUTIVE_ORDERS is missing)')
    try:
        read = json.loads(m.group(1))
        rows = [json.loads(line.rstrip().rstrip(',')) for line in a.group(1).split('\n') if line.strip()]
    except ValueError as e:
        raise Abort(f'the file does not parse: {e}')
    if isinstance(read, dict):
        read.setdefault('states', [])           # the file as it was before the states were read
    return read, rows


def validate(read, rows):
    """The problems with (read, rows); an empty list means the file is well formed. The President's rows are checked here, the states' (and their records) by tools/state_orders.py."""
    bad = []
    if list(read) != READ_KEYS:
        bad.append(f'EXECUTIVE_ORDERS_READ has the keys {list(read)}, not {READ_KEYS}')
        return bad
    latest = read['latest']
    if read['source'] != 'Federal Register':
        bad.append('EXECUTIVE_ORDERS_READ.source is not "Federal Register"')
    if not (isinstance(read['from'], str) and ISO.match(read['from'])):
        bad.append('EXECUTIVE_ORDERS_READ.from is not a date')
    if not (isinstance(latest, dict) and isinstance(latest.get('number'), int) and isinstance(latest.get('published'), str) and ISO.match(latest['published'])):
        bad.append('EXECUTIVE_ORDERS_READ.latest is not a number and a publication date')
        return bad
    federal = [r for r in rows if isinstance(r, dict) and r.get('level') == 'federal']
    states = [r for r in rows if isinstance(r, dict) and r.get('level') == 'state']
    for r in rows:
        if not (isinstance(r, dict) and r.get('level') in ('federal', 'state')):
            bad.append(f'{r.get("id", "?") if isinstance(r, dict) else "?"}: level is "federal" or "state"')
    levels = [r.get('level') for r in rows if isinstance(r, dict)]
    if 'state' in levels and 'federal' in levels[levels.index('state'):]:
        bad.append('the President\'s rows come first, then the states\'')
    if not (isinstance(read['orders'], int) and read['orders'] >= len(federal)):
        bad.append(f'EXECUTIVE_ORDERS_READ.orders ({read["orders"]!r}) is not a count of at least the {len(federal)} orders listed')
    seen, last_n = set(), None
    for r in federal:
        where = r.get('id', '?')
        if list(r) != ROW_KEYS:
            bad.append(f'{where}: a row has the keys {list(r)}, not {ROW_KEYS}')
            continue
        m = re.match(r'^eo-(\d+)$', r['id'])
        if not m:
            bad.append(f'{where}: the id is not eo- and a number')
            continue
        n = int(m.group(1))
        if r['id'] in seen:
            bad.append(f'{where}: the id appears twice')
        seen.add(r['id'])
        if last_n is not None and n >= last_n:
            bad.append(f'{where}: the rows are not in descending order of number')
        last_n = n
        if r['kind'] != 'order':
            bad.append(f'{where}: kind is always "order"')
        if not (isinstance(r['date'], str) and ISO.match(r['date']) and r['date'] >= read['from']):
            bad.append(f'{where}: the date is not a date on or after {read["from"]}')
        if not (isinstance(r['title'], str) and r['title'].startswith(f'Executive Order {n}: ') and len(r['title']) > len(f'Executive Order {n}: ')):
            bad.append(f'{where}: the title is not "Executive Order {n}: " and the order\'s title')
        if not (isinstance(r['body'], str) and r['body'].startswith('President ') and len(r['body']) > len('President ')):
            bad.append(f'{where}: who signed it is not "President" and a name')
        if not (isinstance(r['what'], str) and re.match(r'^Published in the Federal Register on [A-Z][a-z]+ \d{1,2}, \d{4} \(\d+ FR \d+\)\.$', r['what'])):
            bad.append(f'{where}: `what` is not where and when the order was published')
        if not (isinstance(r['outcome'], str) and r['outcome'].strip()):
            bad.append(f'{where}: the status is empty')
        if not (isinstance(r['url'], str) and re.match(r'^https://www\.federalregister\.gov/documents/\d{4}/\d{2}/\d{2}/\S+$', r['url'])):
            bad.append(f'{where}: the link is not the order\'s entry on federalregister.gov')
        if not isinstance(r['inTitle'], bool) or isinstance(r['mentions'], bool) or not isinstance(r['mentions'], int) or r['mentions'] < 0:
            bad.append(f'{where}: inTitle is not true or false, or mentions is not a count')
        elif not is_listed(r['inTitle'], r['mentions']):
            bad.append(f'{where}: its title does not name AI and its text names it {r["mentions"]} times, under {THRESHOLD}: it should not be listed')
    bad += state_orders.states_problems(read['states'], states, rule())
    return bad


# ───────────────────────────── the commands ─────────────────────────────
def _unexpected(e):
    """A failure nobody planned for (a state's new markup that a reader trips over, or a mistake in a reader) as one line: what it was and where, so the sync's report says which line to look at."""
    frame = traceback.extract_tb(e.__traceback__)[-1]
    return f'unexpected {type(e).__name__}: {e} (at {os.path.basename(frame.filename)}:{frame.lineno})'


def build(get=http_get, path=DATA, cache=None, full=False, sleep=time.sleep, pause=PAUSE, out=print, states=None, today=None):
    """Read the Federal Register and the states, and rewrite `path`. Returns 0 when the file is right (written or already so) and every source was read; 1 when it is written but a state could not be
    read (that state keeps its last good read); raises Abort, having written nothing, when the President's part cannot be done. `states` is the codes to read (all four by default)."""
    listing = parse_listing(fetch_listing(get))
    old = None
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            old_text = f.read()
        old = parse_file(old_text)
    else:
        old_text = None
    if not listing:
        raise Abort('the Federal Register\'s list has no executive orders at all')
    if old and len(listing) < old[0]['orders']:
        raise Abort(f'the Federal Register\'s list has {len(listing)} executive orders since {FROM}, fewer than the {old[0]["orders"]} the file says were read: not writing over it')
    if old and latest_of(listing)['published'] < old[0]['latest']['published']:
        raise Abort('the Federal Register\'s newest order is older than the one the file says was read last: not writing over it')
    todo, why = plan(listing, old, full)
    out(f'  {len(listing)} executive orders since {FROM}; reading the text of {len(todo)} ({why})')
    counted, fetched = {}, 0
    for i, o in enumerate(todo, 1):
        text, used_network = read_text(o, cache, get, sleep, pause)
        fetched += used_network
        counted[o['number']] = (names_ai_in_title(o['title']), count_mentions(text))
        if used_network and fetched % 25 == 0:
            out(f'    read {i} of {len(todo)}')
    read, rows = assemble(listing, old, counted)
    # The states, each on its own: a state whose site will not answer, or sends a page this does not recognise, keeps its last good read and does not hold back the others or the President's orders.
    codes = state_orders.ORDER if states is None else list(states)
    kept_recs = {s['code']: s for s in (old[0].get('states') or [])} if old else {}
    kept_rows = {code: [r for r in old[1] if r.get('state') == code] for code in kept_recs} if old else {}
    failed, recs, state_rows = [], [], []
    for code in state_orders.ORDER:
        if code in codes:
            try:
                rec, rws = state_orders.read_state(code, kept_recs.get(code), kept_rows.get(code, []), rule(), get, os.path.join(cache, 'states') if cache else None, full, sleep, pause, out, today)
                bad = state_orders.states_problems([rec], rws, rule())
                if bad:
                    raise state_orders.Problem('the result would not pass `check`:\n    ' + '\n    '.join(bad[:6]))
            except Exception as e:      # Abort and Problem are the failures a reader plans for; any other is a page it did not expect: either way this state is not read, and nothing else is held back
                failed.append((state_orders.READERS[code].name, str(e) if isinstance(e, (Abort, state_orders.Problem)) else _unexpected(e), kept_recs.get(code)))
                rec, rws = kept_recs.get(code), kept_rows.get(code, [])
        else:
            rec, rws = kept_recs.get(code), kept_rows.get(code, [])
        if rec:
            recs.append(rec)
            state_rows += rws
    read['states'] = recs
    rows = rows + state_rows
    problems = validate(read, rows)
    if problems:
        raise Abort('the result would not pass `check`:\n    ' + '\n    '.join(problems[:10]))
    for name, why_not, kept in failed:
        out(f'  NOT READ  {name}: {why_not}')
        out('            ' + (f'it keeps its last good read ({kept["orders"]} {kept["unit"]}, through {kept["latest"]["date"]})' if kept else 'it has not been read before, so it is not listed yet'))
    code_out = 1 if failed else 0
    text = serialize(read, rows)
    summary = f'{len(rows) - len(state_rows)} listed of {read["orders"]} read, through Executive Order {read["latest"]["number"]}' + ''.join(f'; {s["name"]} {sum(1 for r in state_rows if r["state"] == s["code"])} of {s["orders"]}' for s in recs)
    if text == old_text:
        out(f'  unchanged  data/executive-orders.js  ({summary})')
        return code_out
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix='.part')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(text)
    os.replace(tmp, path)
    out(f'  wrote  data/executive-orders.js  ({summary})')
    return code_out


JUDGED_WORDS = {'text': 'text', 'title': 'title alone', 'both': 'text, or title alone for an order that is only a PDF'}   # what `check` prints for a state's `judged`


def cmd_check(path=DATA):
    if not os.path.exists(path):
        print(f'check: {path} does not exist', file=sys.stderr)
        return 1
    try:
        with open(path, encoding='utf-8') as f:
            read, rows = parse_file(f.read())
    except Abort as e:
        print(f'check: {e}', file=sys.stderr)
        return 1
    problems = validate(read, rows)
    if problems:
        print(f'check: data/executive-orders.js has {len(problems)} problem(s):', file=sys.stderr)
        for p in problems:
            print('  - ' + p, file=sys.stderr)
        return 1
    mine = [r for r in rows if r.get('level') == 'federal']
    print(f'  ok  data/executive-orders.js: {len(mine)} executive orders listed of {read["orders"]} read, through Executive Order {read["latest"]["number"]} (published {read["latest"]["published"]})')
    for s in read['states']:
        print(f'      {s["name"]}: {sum(1 for r in rows if r.get("state") == s["code"])} listed of {s["orders"]} {s["unit"]} read, {s["from"]} to {s["latest"]["date"]}, judged by {JUDGED_WORDS.get(s.get("judged"), "?")}')
    return 0


def cmd_build(cache, full):
    try:
        code = build(cache=os.path.expanduser(cache) if cache else None, full=full)
    except Abort as e:
        print(f'ABORT: {e}', file=sys.stderr)
        return 1
    if code:
        print('PARTLY: the file is written, but at least one state could not be read (above); each keeps its last good read.', file=sys.stderr)
    return code


# ───────────────────────────── the tool's own tests: canned data, no network ─────────────────────────────
def _selftest():
    results = []

    def expect(ok, what):
        results.append((bool(ok), what))

    # ---- the rule
    expect(names_ai_in_title('Removing Barriers to American Leadership in Artificial Intelligence'), 'a title that says artificial intelligence names AI')
    expect(names_ai_in_title('Preventing Woke AI in the Federal Government') and names_ai_in_title('Promoting the Export of the American AI Technology Stack'), 'a title that says AI, in capitals, names AI')
    expect(names_ai_in_title('Inaugurating the Era of Super Intelligence'), 'a title that says super intelligence names AI')
    expect(names_ai_in_title('Protecting Americans From Deepfakes') and names_ai_in_title('Ordering an Algorithm Audit'), 'a close relative in a title counts, and so does "algorithm"')
    expect(not names_ai_in_title('Launching the Genesis Mission') and not names_ai_in_title('Said and Maintained: A Paid Daily Mail Service'), 'a title without AI does not, and "ai" inside a word is not AI')
    expect(count_mentions('Artificial intelligence (AI) and AI systems; machine learning; deepfake and chatbots.') == 6, 'mentions count each of the terms: artificial intelligence, AI twice, machine learning, deepfake, chatbots')
    expect(count_mentions('An algorithm decides, and algorithmic tools help.') == 0, 'a text that says "algorithm" is not counted: only a title counts that word')
    expect(is_listed(True, 0) and is_listed(False, THRESHOLD) and not is_listed(False, THRESHOLD - 1), f'listed when the title names AI, or when the text names it {THRESHOLD} times, and not at {THRESHOLD - 1}')

    # ---- the status, in the Office's own notes
    expect(status_of(None) == NO_REVOCATION and status_of('') == NO_REVOCATION, 'no notes: "No revocation recorded"')
    expect(status_of('See: EO 12250, November 2, 1980; EO 12333, December 4, 1981\r\nRevoked by: EO 14148, January 20, 2025') == 'Revoked by Executive Order 14148 (January 20, 2025)', 'a revocation is the status, with the order number written out and the date in brackets')
    expect(status_of('Amends: EO 13694, April 1, 2015\r\nSee: EO 13757, December 28, 2016\r\nAmended by: EO 14306, June 6, 2025') == 'Amended by Executive Order 14306 (June 6, 2025)', 'an amendment is the status when nothing revokes the order')
    expect(status_of('Revokes: EO 14141, January 14, 2025') == NO_REVOCATION and status_of('See: EO 14365, December 11, 2025') == NO_REVOCATION, 'what an order does to others ("Revokes", "Amends", "See") is not its status')
    expect(status_of('Revokes: EO 13539, April 21, 2010; See: EO 12968, August 2, 1995; Revoked by: EO 14007, January 27, 2021') == 'Revoked by Executive Order 14007 (January 27, 2021)', 'two labels on one line are two notes')
    expect(status_of('Amended by: EO 14388, February 20, 2026\r\nSuperseded by: EO 14324, July 30, 2025 (in part)') == 'Amended by Executive Order 14388 (February 20, 2026); Superseded by Executive Order 14324 (July 30, 2025), in part', 'several dispositions are all kept, in the Office\'s order, and "(in part)" reads as words')
    expect(status_of('Revoked in part by: EO 14146, January 19, 2025') == 'Revoked in part by Executive Order 14146 (January 19, 2025)' and status_of('Rescinded by: EO 14168, January 20, 2025').startswith('Rescinded by Executive Order 14168'), 'the Office\'s other wordings (revoked in part, rescinded) are kept as it wrote them')
    expect(status_of('Continued by: Notice of March 24, 2026 (91 FR 15511)') == 'Continued by Notice of March 24, 2026 (91 FR 15511)', 'a notice that continues an order is kept as written')
    expect(status_of('Extended by: EO 15000, May 1, 2027').startswith('Extended by Executive Order 15000'), 'a label the Office has not used before but that ends in "by" is a status as well')

    # ---- the listing
    def rec(n, title, signed, published, notes='', president='Donald Trump'):
        return {'executive_order_number': str(n), 'title': title, 'signing_date': signed, 'publication_date': published, 'citation': f'90 FR {n}',
                'html_url': f'https://www.federalregister.gov/documents/{published[:4]}/{published[5:7]}/{published[8:]}/2025-{n}/slug', 'raw_text_url': f'https://example.test/text/{n}.txt',
                'executive_order_notes': notes, 'president': {'identifier': 'x', 'name': president}}
    base = [rec(100, 'Advancing Artificial Intelligence Education', '2025-04-23', '2025-04-28'),
            rec(101, 'Launching the Genesis Mission', '2025-11-24', '2025-11-26'),
            rec(102, 'Promoting Access to Mortgage Credit', '2025-12-01', '2025-12-04'),
            rec(103, 'Protecting Federal Property', '2025-12-02', '2025-12-05', 'Revoked by: EO 104, December 9, 2025'),
            rec(104, 'Rescinding Several Orders', '2025-12-09', '2025-12-12', 'Revokes: EO 103, December 2, 2025', 'Joseph R. Biden Jr.'),
            rec(104, 'Rescinding Several Orders (republished)', '2025-12-09', '2025-12-15', 'Revokes: EO 103, December 2, 2025; Republished at: 90 FR 999, December 15, 2025', 'Joseph R. Biden Jr.')]
    listing = parse_listing(base)
    expect([o['number'] for o in listing] == [100, 101, 102, 103, 104] and listing[-1]['title'] == 'Rescinding Several Orders (republished)', 'the listing has one entry for each number, oldest first, and an order the Office republished is the later publication')
    for broken, why in ((dict(base[0], executive_order_number=None), 'a number'), (dict(base[0], title=''), 'a title'), (dict(base[0], signing_date='soon'), 'a date')):
        try:
            parse_listing([broken])
            expect(False, f'a record without {why} stops the build')
        except Abort:
            expect(True, f'a record without {why} stops the build')
    texts = {100: 'Artificial intelligence. ' * 3 + 'AI ' * 4, 101: 'AI ' * THRESHOLD, 102: 'AI ' * (THRESHOLD - 1), 103: 'Nothing here.', 104: 'Nothing either.'}
    counted = {o['number']: (names_ai_in_title(o['title']), count_mentions(texts[o['number']])) for o in listing}
    read, rows = assemble(listing, None, counted)
    expect([r['id'] for r in rows] == ['eo-101', 'eo-100'], 'the orders listed are the one whose title names AI and the one whose text names it ten times, newest number first; the one with nine and the ones with none are not')
    expect(read == {'source': 'Federal Register', 'from': FROM, 'latest': {'number': 104, 'published': '2025-12-15'}, 'orders': 5, 'states': []}, '`read` says where the Federal Register was read to (the order published last) and how many orders were read, not only the listed ones, and no state is in it until one is read')
    expect(rows[1]['title'] == 'Executive Order 100: Advancing Artificial Intelligence Education' and rows[1]['body'] == 'President Donald Trump' and rows[1]['what'] == 'Published in the Federal Register on April 28, 2025 (90 FR 100).' and rows[1]['outcome'] == NO_REVOCATION,
           'a row is the title with its number, who signed it, where and when it was published, and its status')
    expect(validate(read, rows) == [], 'a file built this way passes check')

    # ---- what a later build does
    again = parse_listing([dict(r) for r in base] + [rec(105, 'Safeguarding Machine Learning Systems', '2025-12-16', '2025-12-18')])
    old = (read, rows)
    todo, why = plan(again, old)
    expect([o['number'] for o in todo] == [104, 105], 'a later build reads the text of the orders published on or after the day the last one ended, and no other')
    expect([o['number'] for o in plan(again, old, full=True)[0]] == [100, 101, 102, 103, 104, 105] and [o['number'] for o in plan(again, None)[0]] == [100, 101, 102, 103, 104, 105], 'a first build, or --full, reads every order')
    expect(len(plan(again, (dict(read, **{'from': '2018-01-01'}), rows))[0]) == 6, 'a file that starts earlier or later than FROM is read again in full')
    changed = [dict(r) for r in base]
    changed[0]['executive_order_notes'] = 'Revoked by: EO 105, December 18, 2025'
    changed.append(rec(105, 'Safeguarding Machine Learning Systems', '2025-12-16', '2025-12-18'))
    nl = parse_listing(changed)
    read2, rows2 = assemble(nl, old, {105: (names_ai_in_title(nl[-1]['title']), 0)})
    expect([r['id'] for r in rows2] == ['eo-105', 'eo-101', 'eo-100'], 'a new order about AI is listed, and the orders read before keep their place without being read again')
    expect(rows2[-1]['outcome'] == 'Revoked by Executive Order 105 (December 18, 2025)' and rows2[-1]['mentions'] == rows[1]['mentions'], 'an old order\'s status is read afresh from the listing and its count is the file\'s own')
    expect(read2['latest'] == {'number': 105, 'published': '2025-12-18'} and read2['orders'] == 6, '`read` moves on with the listing')
    expect(serialize(read2, rows2) != serialize(read, rows), 'a new order or a new status changes the file')

    # ---- the file: written, read back, and checked
    text = serialize(read2, rows2)
    back = parse_file(text)
    expect(back == (read2, rows2) and serialize(*back) == text, 'the file reads back as the same rows, and writing them again gives the same text')
    expect(text.startswith('/* data/executive-orders.js') and text.count('const EXECUTIVE_ORDERS = [') == 1 and all(ord(c) < 128 for c in text), 'the file starts with its header, declares the array once and is plain ASCII')
    expect(validate(read2, rows2) == [], 'a good file passes check')
    expect(any('descending' in p for p in validate(read, list(reversed(rows)))), 'rows out of order fail check')
    expect(any('twice' in p for p in validate(read, [rows[0], dict(rows[0])])), 'a row twice fails check')
    expect(any('should not be listed' in p for p in validate(read, [dict(rows[1], inTitle=False, mentions=THRESHOLD - 1)])), 'a row that the rule would not list fails check')
    expect(any('federalregister.gov' in p for p in validate(read, [dict(rows[0], url='https://example.org/eo')])), 'a link that is not federalregister.gov fails check')
    expect(any('keys' in p for p in validate(read, [dict(rows[0], extra='x')])), 'a row with a key of its own (a hand edit) fails check')
    expect(any('status' in p for p in validate(read, [dict(rows[0], outcome='')])), 'a row with no status fails check')
    expect(any('title' in p for p in validate(read, [dict(rows[0], title='Advancing AI Education')])), 'a title that does not start "Executive Order N: " fails check')
    expect(any('READ' in p for p in validate(dict(read, orders=0), rows)), 'a count of orders read smaller than the orders listed fails check')
    for broken in (text.replace('const EXECUTIVE_ORDERS = [', 'const EXECUTIVE_ORDERS_X = ['), text.replace('/* data/executive-orders.js', '/* something else'), text.replace('"eo-105"', '"eo-105')):
        try:
            parse_file(broken)
            expect(False, 'a file that is not what the tool writes stops the read')
        except Abort:
            expect(True, 'a file that is not what the tool writes stops the read')

    # ---- a whole build, with a Federal Register of canned pages
    import contextlib
    import io
    served, hits = {}, []
    def canned(url):
        hits.append(url)
        if url.startswith(API):
            return json.dumps({'count': len(served['list']), 'total_pages': 1, 'results': served['list']}).encode()
        if url in served['text']:
            return served['text'][url].encode()
        raise Abort(f'{url}: HTTP 404')
    with tempfile.TemporaryDirectory() as tmp:
        path, cache = os.path.join(tmp, 'data', 'executive-orders.js'), os.path.join(tmp, 'cache')
        served['list'] = [dict(r) for r in base]
        served['text'] = {f'https://example.test/text/{n}.txt': t for n, t in texts.items()}
        quiet, nap = io.StringIO(), []
        build(get=canned, path=path, cache=cache, sleep=nap.append, pause=0.25, out=lambda s: quiet.write(s + '\n'), states=[])
        first = open(path, encoding='utf-8').read()
        expect([h for h in hits if h.startswith('https://example.test')] and len([h for h in hits if h.startswith('https://example.test')]) == 5 and nap == [0.25] * 5,
               'a first build reads the text of every order, with a pause after each request')
        expect(parse_file(first)[1] and [r['id'] for r in parse_file(first)[1]] == ['eo-101', 'eo-100'] and sorted(os.listdir(cache)) == ['100.txt', '101.txt', '102.txt', '103.txt', '104.txt'], 'it wrote the listed orders and kept every text it read in the cache')
        hits.clear()
        nap.clear()
        build(get=canned, path=path, cache=None, sleep=nap.append, out=lambda s: None, states=[])
        expect(len([h for h in hits if h.startswith('https://example.test')]) == 1 and open(path, encoding='utf-8').read() == first, 'a second build the same day reads only the one order published on the last day, and leaves the file as it was, byte for byte')
        served['list'][0]['executive_order_notes'] = 'Revoked by: EO 105, December 18, 2025'
        served['list'].append(rec(105, 'Safeguarding Machine Learning Systems', '2025-12-16', '2025-12-18'))
        served['text']['https://example.test/text/105.txt'] = 'ok'
        hits.clear()
        build(get=canned, path=path, sleep=lambda s: None, out=lambda s: None, states=[])
        now = parse_file(open(path, encoding='utf-8').read())
        expect([h for h in hits if h.startswith('https://example.test')] == ['https://example.test/text/104.txt', 'https://example.test/text/105.txt'] and [r['id'] for r in now[1]] == ['eo-105', 'eo-101', 'eo-100']
               and now[1][2]['outcome'].startswith('Revoked by Executive Order 105'), 'a build after a new order reads that order and the last day\'s, lists the new one, and brings an old order\'s status up to date from the listing alone')
        before = open(path, encoding='utf-8').read()
        served['list'] = served['list'][:3]
        try:
            build(get=canned, path=path, sleep=lambda s: None, out=lambda s: None, states=[])
            expect(False, 'a listing with fewer orders than were read stops the build')
        except Abort as e:
            expect('fewer' in str(e) and open(path, encoding='utf-8').read() == before, 'a listing with fewer orders than were read stops the build, and the file is as it was')
        served['list'] = [dict(r) for r in base] + [rec(105, 'Safeguarding Machine Learning Systems', '2025-12-16', '2025-12-18'), rec(106, 'Training Machine Learning Models', '2025-12-20', '2025-12-22')]
        try:
            build(get=canned, path=path, sleep=lambda s: None, out=lambda s: None, states=[])
            expect(False, 'a text the Federal Register will not give stops the build')
        except Abort as e:
            expect('404' in str(e) and open(path, encoding='utf-8').read() == before, 'a text the Federal Register will not give stops the build, and the file is as it was')
        empty = os.path.join(tmp, 'empty.js')
        served['list'] = []
        try:
            build(get=canned, path=empty, sleep=lambda s: None, out=lambda s: None, states=[])
            expect(False, 'an empty listing stops the build')
        except Abort:
            expect(not os.path.exists(empty), 'an empty listing stops the build, and no file is written')
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            passed, missing = cmd_check(path), cmd_check(os.path.join(tmp, 'nope.js'))
        expect(passed == 0 and missing == 1, 'check passes the file the build wrote and fails a file that is not there')

    # ---- a whole build with the four states, from canned pages (the same pages for every kind of failure, so each test changes one thing)
    fed = [rec(100, 'Advancing Artificial Intelligence Education', '2025-04-23', '2025-04-28')]
    site = state_orders._Site(dict(state_orders.canned_world(), **{'https://example.test/text/100.txt': 'ok'}))
    today = datetime.date(2026, 12, 4)

    def world(url):
        if url.startswith(API):
            return json.dumps({'count': len(fed), 'total_pages': 1, 'results': fed}).encode()
        try:
            return site(url)
        except Exception as e:           # http_get gives up with an Abort whatever the trouble was
            raise Abort(str(e))

    FIRST_FOUR = ['CA', 'IL', 'MO', 'NY']        # the states the canned world has pages for; the others have their own tests (tools/state_readers_tests.py)

    def run(path, **kw):
        said = []
        code = build(get=world, path=path, sleep=lambda s: None, out=said.append, today=today, **dict({'states': FIRST_FOUR}, **kw))
        return code, said

    def order_pages():
        return {'IL': site.asked('executive-order.executive-order-20'), 'MO': [h for h in site.hits if re.search(r'/orders/\d{4}/eo\d+$', h)], 'NY': site.asked('governor.ny.gov/executive-order/')}

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'data', 'executive-orders.js')
        code, said = run(path)
        sread, srows = parse_file(open(path, encoding='utf-8').read())
        expect(code == 0 and [t['code'] for t in sread['states']] == ['CA', 'IL', 'MO', 'NY'] and sread['states'][0]['latest']['number'] is None, 'a first build reads the President and all four states, in the order of their names (California has no order number)')
        expect([r['id'] for r in srows] == ['eo-100', 'eo-ca-1', 'eo-ca-5', 'eo-il-2026-02', 'eo-mo-26-01'], 'the President\'s rows come first, then each state\'s in the order of the states, the newest first in each')
        expect(validate(sread, srows) == [] and all(r['state'] == r['id'].split('-')[1].upper() for r in srows[1:]), 'a file built this way passes check, and every state row carries its state')
        first = open(path, encoding='utf-8').read()
        expect(first.startswith('/* data/executive-orders.js') and all(ord(c) < 128 for c in first) and parse_file(first) == (sread, srows) and serialize(sread, srows) == first, 'the file reads back as the same rows, and writing them again gives the same text')
        site.hits.clear()
        code, said = run(path)
        expect(code == 0 and open(path, encoding='utf-8').read() == first and any('unchanged' in x for x in said), 'a second build the same day leaves the file as it was, byte for byte')
        expect(not any(order_pages().values()), 'and reads no state order\'s own page again (only each state\'s list, and California\'s releases, which the list carries)')

        # a new President's order, and a new Illinois order, arrive; Missouri's site is down that day
        fed.append(rec(101, 'Training Machine Learning Models', '2025-12-20', '2025-12-22'))
        site.pages['https://example.test/text/101.txt'] = 'ok'
        site.pages[state_orders.Illinois.LIST] = state_orders._il_list_page({2026: ['2026-03', '2026-02', '2026-01']})
        site.pages['https://www.illinois.gov/government/executive-orders/executive-order.executive-order-2026-03.2026.html'] = state_orders._il_order_page('2026-03', 'ARTIFICIAL INTELLIGENCE PROCUREMENT', 'April 2, 2026', [state_orders.FILL * 2])
        down = state_orders.Missouri.year_url(2026)
        site.pages[down] = Exception(f'{down}: gave up after 6 tries (HTTP 503)')
        site.hits.clear()
        code, said = run(path)
        now = parse_file(open(path, encoding='utf-8').read())
        expect(code == 1 and any(x.startswith('  NOT READ  Missouri') for x in said) and any('last good read' in x for x in said), 'a state whose site will not answer is named, with what it keeps, and the build ends with exit 1')
        expect([r for r in now[1] if r.get('state') == 'MO'] == [r for r in srows if r.get('state') == 'MO'] and [t for t in now[0]['states'] if t['code'] == 'MO'] == [t for t in sread['states'] if t['code'] == 'MO'], 'that state keeps its last good rows and its record, exactly')
        expect([r['id'] for r in now[1] if r['level'] == 'federal'] == ['eo-101', 'eo-100'] and 'eo-il-2026-03' in [r['id'] for r in now[1]] and validate(*now) == [], 'the President\'s new order and the other states\' news are written all the same, and the file passes check')
        expect(len(order_pages()['IL']) == 1 and not order_pages()['NY'], 'only the one new Illinois order was read; New York\'s orders were not read again')
        site.pages[down] = state_orders._mo_year_page([state_orders._mo_entry(2026, '26-01', 'orders a framework for Artificial Intelligence in state government.', 'Jan. 13'), state_orders._mo_entry(2026, '26-02', 'orders a thing.', 'Feb. 2', variant='b')])
        code, said = run(path)
        expect(code == 0 and not any('NOT READ' in x for x in said), 'the next build, with Missouri back, is clean again')

        # one state at a time
        site.hits.clear()
        code, said = run(path, states=['IL'], full=True)
        expect(code == 0 and len(order_pages()['IL']) == 3 and not site.asked('sos.mo.gov') and not site.asked('governor.ny.gov') and not site.asked('gov.ca.gov'), '`states` limits a build to those states, and --full reads each of their orders again')
        expect([t['code'] for t in parse_file(open(path, encoding='utf-8').read())[0]['states']] == ['CA', 'IL', 'MO', 'NY'], 'the states not read keep their records')

        # a reader that trips over a page it did not expect is a failed state, not a failed build
        ny = state_orders.READERS['NY']
        ny.list = lambda fetch, today: {}['no such key']
        try:
            before = open(path, encoding='utf-8').read()
            code, said = run(path)
            expect(code == 1 and any('NOT READ  New York: unexpected KeyError' in x for x in said) and open(path, encoding='utf-8').read() == before, 'a reader that fails on a page nobody planned for is named as that state\'s failure, and the file is as it was')
        finally:
            del ny.list

        # a state that has never been read, and cannot be
        site.pages[state_orders.NewYork.LIST.format(0)] = Exception('gave up after 6 tries (HTTP 503)')
        fresh = os.path.join(tmp, 'fresh', 'executive-orders.js')
        code, said = run(fresh)
        got = parse_file(open(fresh, encoding='utf-8').read())
        expect(code == 1 and [t['code'] for t in got[0]['states']] == ['CA', 'IL', 'MO'] and any('has not been read before' in x for x in said) and validate(*got) == [], 'a state that has never been read and cannot be is not listed yet, the others are, and the build says so')
        site.pages[state_orders.NewYork.LIST.format(0)] = state_orders._ny_list_page([('no-66-x', 'No. 66: Declaring a Disaster Emergency', 'Nov 25, 2026', 'Declares an emergency.'), ('no-1-x', 'No. 1: First Order', 'Aug 24, 2021', 'The first order.')])

        # the President's part still stops everything, whatever the states did
        before = open(path, encoding='utf-8').read()
        saved, fed[:] = list(fed), []
        try:
            run(path)
            expect(False, 'a Federal Register with no orders stops the build even when every state is fine')
        except Abort:
            expect(open(path, encoding='utf-8').read() == before, 'a Federal Register with no orders stops the build even when every state is fine, and the file is as it was')
        fed[:] = saved

        # the file's own check, state by state
        import contextlib
        import io
        loud = io.StringIO()
        with contextlib.redirect_stdout(loud):
            ok = cmd_check(path)
        expect(ok == 0 and 'California: 2 listed of 3 press releases read, 2023-09-06 to 2026-09-18' in loud.getvalue() and 'Illinois: 2 listed of 3 orders read' in loud.getvalue(), '`check` says, for each state, how many it listed of how many it read, and from when to when')
        good = parse_file(open(path, encoding='utf-8').read())
        feds = [r for r in good[1] if r['level'] == 'federal']
        states_rows = [r for r in good[1] if r['level'] == 'state']
        expect(any('come first' in p for p in validate(good[0], states_rows + feds)), 'a federal row after a state row fails check')
        expect(any('does not say was read' in p for p in validate(dict(good[0], states=good[0]['states'][1:]), good[1])), 'a state row for a state the file does not say was read fails check')
        expect(any('level is' in p for p in validate(good[0], feds + [dict(states_rows[0], level='county')])), 'a level that is not federal or state fails check')
        expect(validate(good[0], [dict(feds[0], extra='x')] + states_rows) != [] and validate(good[0], feds + [dict(states_rows[0], extra='x')] + states_rows[1:]) != [], 'a row with a key of its own, federal or state, fails check')

        # a failing build, said out loud
        real_build = globals()['build']
        globals()['build'] = lambda **kw: 1
        try:
            quiet_err = io.StringIO()
            with contextlib.redirect_stderr(quiet_err):
                partly = cmd_build(None, False)
            expect(partly == 1 and 'PARTLY' in quiet_err.getvalue(), 'a build that wrote the file but could not read a state exits 1 and says PARTLY on stderr')
        finally:
            globals()['build'] = real_build

    # ---- patience with a client the Federal Register slows down
    class Fake429(urllib.error.HTTPError):
        def __init__(self, code, retry=None):
            super().__init__('u', code, 'x', {'Retry-After': retry} if retry else {}, None)
    calls, naps = [], []
    real_open = urllib.request.urlopen
    try:
        script = [Fake429(429, '7'), Fake429(503), 'ok']
        class Resp:
            def __enter__(self_): return self_
            def __exit__(self_, *a): return False
            def read(self_): return b'body'
        def fake_open(req, timeout=0):
            calls.append(req.full_url)
            step = script.pop(0)
            if isinstance(step, Exception):
                raise step
            return Resp()
        urllib.request.urlopen = fake_open
        body = http_get('https://www.federalregister.gov/x', sleep=naps.append)
        expect(body == b'body' and len(calls) == 3 and naps == [7, 16], 'a 429 is waited out for as long as the Federal Register says (Retry-After), a 503 by a doubling pause, and the third try gets the page')
        script[:] = [Fake429(404)]
        try:
            http_get('https://www.federalregister.gov/y', sleep=naps.append)
            expect(False, 'a 404 stops the build at once')
        except Abort as e:
            expect('404' in str(e), 'a 404 stops the build at once, without waiting')
        import socket
        script[:] = [socket.timeout('The read operation timed out'), http.client.IncompleteRead(b'par'), 'ok']
        naps.clear()
        body = http_get('https://www.federalregister.gov/t', sleep=naps.append)
        expect(body == b'body' and naps == [5, 10], 'a page that stalls while it is read (socket.timeout, which on Python 3.9 is neither a URLError nor a TimeoutError) or is cut in the middle (IncompleteRead) is asked for again after a pause')
        script[:] = [Fake429(429)] * TRIES
        naps.clear()
        try:
            http_get('https://www.federalregister.gov/z', sleep=naps.append)
            expect(False, 'a Federal Register that keeps saying 429 stops the build')
        except Abort as e:
            expect('gave up' in str(e) and len(naps) == TRIES, 'a Federal Register that keeps saying 429 stops the build after the tries it allows')
    finally:
        urllib.request.urlopen = real_open

    states_n, states_failed = state_orders.selftest(rule())       # the four readers' own checks, with their own canned pages
    return len(results) + states_n, [what for ok, what in results if not ok] + ['tools/state_orders.py: ' + what for what in states_failed]


def cmd_selftest():
    n, problems = _selftest()
    if problems:
        print(f'selftest: {len(problems)} of {n} checks failed:', file=sys.stderr)
        for p in problems:
            print('  - ' + p, file=sys.stderr)
        return 1
    print(f'  ok  {n} checks')
    return 0


def main(argv):
    ap = argparse.ArgumentParser(prog='orders.py', description=__doc__.split('\n\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    sub.add_parser('check', help='validate data/executive-orders.js (no network)')
    sub.add_parser('selftest', help="the tool's own tests (no network)")
    b = sub.add_parser('build', help='read the Federal Register and the states, and rewrite data/executive-orders.js (the sync runs this; scratch copies only)')
    b.add_argument('--cache', help='a folder that keeps each order\'s text (DIR/<number>.txt, and DIR/states/ for the states), so a second --full build reads nothing again')
    b.add_argument('--full', action='store_true', help='read every order\'s text again, not only the new ones')
    args = ap.parse_args(argv)
    if args.cmd == 'check':
        return cmd_check()
    if args.cmd == 'selftest':
        return cmd_selftest()
    if args.cmd == 'build':
        return cmd_build(args.cache, args.full)
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
