#!/usr/bin/env python3
"""state_orders.py -- the governors' executive orders about AI, read from each state's own pages. A library for tools/orders.py (which owns data/executive-orders.js and runs this); it has no
command line of its own, and its tests run with `python3 tools/orders.py selftest`.

WHY STATE BY STATE. No official source lists the governors' orders the way the Federal Register lists the President's (the owner, 2026-12-04, after a sketch on real data: "yes and california
as well"). So each state is read from its own pages, by a reader of its own. Four were asked for first (Illinois, Missouri, New York, California: below, in this file), then, after a survey of the
other 46 states' pages ("Build the 16", the owner, 2026-12-04), fifteen more: Alabama, Alaska, Arizona, Arkansas, Louisiana, Maine, Maryland, Michigan, New Jersey, North Carolina, Utah,
Vermont, Virginia, Washington and Wisconsin (tools/state_readers.py, which registers them here with `register`; their tests are tools/state_readers_tests.py). The sixteenth, Pennsylvania, is not
built: its orders are PDFs, listed by a search page that a script draws from a search service's own API, so nothing about them (title, number, date) can be read without reading PDFs or asking that
API (docs/legislation-sources.md). Every other state is "not read yet", and the page says so (EXECUTIVE_ORDERS_READ.states names the states that are read). A state is added by writing another
reader, not by editing a list by hand.

THE SAME RULE AS THE PRESIDENT'S AND THE BILLS' (tools/orders.py: names_ai_in_title, count_mentions, is_listed, which this file is handed and never redefines): an order is LISTED when its title
names AI, or its text names it at least THRESHOLD times. The title is the state's own where it has one (Illinois, New York), Missouri's Secretary of State's one-line description of the order
(Missouri's orders have no title), for California the headline of the Governor's press release, and for the fifteen later states what each reader's docstring says (Alaska's orders have only a
number, so only their text counts; New Jersey's list gives a one-line description, which stands in for a title). An order is judged once, when it is first read, as the President's are; a `build --full`
judges them all again.

JUDGED BY TEXT, BY TITLE, OR BOTH (`judged`, in each state's record). Where an order's own page carries its text, the rule runs on the title and the text. Where the order is only a PDF (Alabama,
Louisiana, Maryland, New Jersey, Utah, Vermont, Washington, Wisconsin) this standard-library tool cannot count its mentions reliably (a PDF's text comes out garbled or doubled, and a scan has none), so
the rule runs on the TITLE alone: the order is listed when its title names AI, `mentions` is null (unknown, never 0) and the row's `what` ends with TITLE_ONLY, saying so. An order whose title does not name AI
but whose PDF names it ten times is therefore NOT listed for those states: that is the price of not reading PDFs, and the page says which states are judged that way. A state with both kinds (Arizona,
Maine, North Carolina, Virginia) is judged by text where the order has a page of text and by title where it has only a PDF.

THE FOUR FIRST SOURCES, and what each does not give:
  Illinois     the Governor's list at illinois.gov (one page, every year's orders) and each order's own page. The list names an order "Executive Order 2026-08" or, in the first years, "Executive
               Order Number 8" with the year only in its links, and it can link other orders' pages too (a COVID order names the ones it changes), so the order's own page is the link that
               carries its own number. The order's title, date and the day it was filed come from its page. The state publishes no status. Four orders of 2019 and 2020 (2019-12, 2019-13,
               2020-01, 2020-02) have no page, only a PDF, and are not read; a PDF-only order after 2020 stops the read instead, so it is read once its page is up.
  Missouri     the Secretary of State's list for each year (sos.mo.gov/library/reference/orders/<year>) and each order's own page. The list gives a one-line description and the date, and
               notes the orders that were terminated or rescinded ("Terminated by Executive Order 21-09"): that note is the status, as the state wrote it, and no note reads "No revocation
               recorded". The list is kept by hand at the Secretary of State's, and its numbers run 1, 2, 3 ... in every year, so a gap means this tool missed an order and the read stops.
  New York     the Governor's list (governor.ny.gov/executiveorders, ten to a page) and each order's own page. The list gives the number, title, date and the Governor's own summary. It
               starts in August 2021 (Governor Hochul's first order). No status is published.
  California   the Governor publishes no list of his orders, and the orders themselves are PDFs, some of them scans with no text, so California is read through the Governor's press releases
               about them: the site's WordPress API (www.gov.ca.gov/wp-json/wp/v2/posts) lists the releases filed under "Executive orders" and, separately, every release whose TITLE says
               "executive order" (the Governor's staff do not file all of them under the category: the 2023 order on generative AI is only in the second list). A release counts as an order
               when its title says the Governor signed or issued an executive order, or when it is filed under "Executive orders" and its text names one: that leaves out a statement on the
               President's order, a preview ("TOMORROW: ... to Sign"), a reaction roundup, a proclamation, a legislation roundup. The rule then runs on the release's title and text, with
               the site's "Recent news" sidebar cut off first (it names other news, so counting it would credit an order with AI mentions that belong to a headline). The row says it is a press
               release and links to it. The order's number is shown only when the release names exactly one (`N-9-26`).

WHAT A READ OF ONE STATE DOES. It reads the state's whole list every time (cheap: one to a few dozen requests), reads the TEXT only of orders it has not read, one request every `pause` seconds, and
keeps the rows it wrote before for the orders it has already judged. "Not read yet" is decided by the order's number (Illinois, Missouri) or its date and number (New York), against `latest`
in the state's record: an order after it is new. Two checks guard that: the list must not be shorter than the last read said (an order that disappeared), and the number of orders up to
`latest` must still be the number the last read counted (an order that came in out of sequence); in the second case every order is read again. California is read in full each day, because its
list already carries the text.

POLITENESS. Before the first request to a state's host its robots.txt is read (Fetcher): a page it asks not to be read is not read (Problem: that state fails closed), a Crawl-delay it asks for is waited out
(up to MAX_DELAY seconds, Arizona asks for ten), a robots.txt that is not there (any 4xx but 429) puts no limit on anything, and one that cannot be read at all stops that state until it can be (RFC 9309). The client
says what it is ("executive-orders-sync/1.0 (public data client)"), sends no cookie and runs no script; a state that answers it with a bot challenge or a 403 is not read, and nothing is done to get round
that. No PDF is ever read.

IT FAILS CLOSED, one state at a time. A state whose list or order page is not what this expects (a page that is not there, markup that has changed, a date that is not a date, an order whose
text cannot be found) raises Problem, and tools/orders.py keeps that state's last good read and reports the failure; the President's orders and the other states are written all the same.
"""
import datetime
import hashlib
import html as htmllib
import json
import os
import re
import time
import urllib.parse
import urllib.robotparser

ORDER = ['CA', 'IL', 'MO', 'NY']        # by the state's name: the order of EXECUTIVE_ORDERS_READ.states and of the state rows in the file; `register` adds the other states' codes and sorts it
FROM = '2019-01-01'                      # the same first day as the President's orders
NO_REVOCATION = 'No revocation recorded'
NO_STATUS = 'Status not published by the state'
ISO = re.compile(r'^\d{4}-\d{2}-\d{2}$')
STATE_KEYS = ['code', 'name', 'source', 'how', 'judged', 'unit', 'from', 'latest', 'orders']
JUDGED = ('text', 'title', 'both')      # what the rule ran on: each order's text, its title alone, or the text where there is one and the title where the order is only a PDF
TITLE_ONLY = 'Judged by its title alone: the order itself is a PDF, which this site does not read.'   # the end of the `what` of a row whose `mentions` is null
ROW_KEYS = ['id', 'kind', 'level', 'state', 'body', 'date', 'title', 'what', 'outcome', 'url', 'inTitle', 'mentions']
MONTHS = {m: i for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], 1)}
LONG_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
APOS = "['" + chr(0x2019) + "]"          # a straight or a curly apostrophe


class Problem(Exception):
    """One state cannot be read as it should be; the message says why. Nothing of that state has been written."""


# ───────────────────────────── what a reader may ask the network for ─────────────────────────────
class Fetcher:
    """`get(url)` is the caller's polite client (it waits out a 429 and gives up on anything else). A list is always read fresh; an order's own page is kept in `cache` (a folder) when there is one,
    so a second full read on the same machine reads nothing again. A pause of `pause` seconds follows every request that used the network, or the Crawl-delay the host's robots.txt asks for when that
    is longer (at most MAX_DELAY seconds). Before its first request to a host it reads that host's robots.txt, and a page the file asks not to be read is not read: Problem, so that state fails closed
    like any other. A robots.txt that is not there (any 4xx but 429) puts no limit on anything; one that cannot be read at all stops the state until it can be (RFC 9309). `robots=False` is for the
    tests that do not look at it."""
    AGENT = 'executive-orders-sync'          # the name robots.txt files know this client by (tools/orders.py sends "executive-orders-sync/1.0")
    MAX_DELAY = 20

    def __init__(self, get, cache=None, sleep=time.sleep, pause=1.5, robots=True):
        self.get, self.cache, self.sleep, self.pause, self.robots = get, cache, sleep, pause, robots
        self.rules = {}                      # host -> its parsed robots.txt (None when it has none)
        self.delay = {}                      # host -> the seconds to wait after each request to it, when its robots.txt asks for more than `pause`

    def _rules_of(self, scheme, host):
        if host in self.rules:
            return self.rules[host]
        url = f'{scheme}://{host}/robots.txt'
        try:
            raw = self.get(url)
        except Exception as e:               # the caller's `get` raises its own kind of error, which this file does not import
            if re.search(r'HTTP 4(?!29)\d\d', str(e)):
                self.rules[host] = None
                return None
            raise Problem(f'{url} cannot be read ({str(e)[:100]}), so nothing is read from {host} until it can be')
        self.sleep(self.pause)
        rp = urllib.robotparser.RobotFileParser()
        # Python's parser drops a group whose "User-agent" line is followed by an empty line, and does not know a byte-order mark: a file that has either would read as "everything allowed" while
        # its "Disallow" lines go unseen (the Wisconsin Legislature's robots.txt has both). RFC 9309's grammar allows empty lines inside a group, so they go, and so does the mark, before it is parsed.
        rp.parse([ln for ln in raw.decode('utf-8-sig', errors='replace').splitlines() if ln.strip()])
        self.rules[host] = rp
        wait = rp.crawl_delay(self.AGENT)
        if wait:
            self.delay[host] = min(self.MAX_DELAY, float(wait))
        return rp

    def allowed(self, url):
        """Raises Problem when the host's robots.txt asks that this page not be read."""
        if not self.robots:
            return
        p = urllib.parse.urlsplit(url)
        rp = self._rules_of(p.scheme, p.netloc)
        if rp is not None and not rp.can_fetch(self.AGENT, url):
            raise Problem(f'{p.netloc}\'s robots.txt asks that {url} not be read, so it is not')

    def fresh(self, url):
        self.allowed(url)
        body = self.get(url)
        self.sleep(max(self.pause, self.delay.get(urllib.parse.urlsplit(url).netloc, 0)))
        return body.decode('utf-8', errors='replace')

    def fresh_or_none(self, url):
        """The page, or None when the state says it is not there (a list for a year with no order yet)."""
        try:
            return self.fresh(url)
        except Problem:
            raise
        except Exception as e:           # the caller's `get` raises its own kind of error, which this file does not import
            if 'HTTP 404' in str(e):
                return None
            raise

    def page(self, url):
        path = os.path.join(self.cache, hashlib.sha1(url.encode('utf-8')).hexdigest() + '.html') if self.cache else None
        if path and os.path.exists(path) and os.path.getsize(path) > 0:
            with open(path, encoding='utf-8', errors='replace') as f:
                return f.read()
        text = self.fresh(url)
        if path:
            os.makedirs(self.cache, exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text)
        return text


# ───────────────────────────── small helpers ─────────────────────────────
INLINE = r'(?:a|span|strong|b|em|i|u|font|sup|sub|small|abbr|mark)'


def strip_tags(t):
    """Inline tags vanish, so a word that a <span> splits ("G<span>ov.</span>") stays one word; every other tag is a break."""
    t = re.sub(r'(?i)</?' + INLINE + r'\b[^>]*>', '', t)
    return re.sub(r'<[^>]+>', ' ', t)


def clean(fragment):
    """A fragment of HTML as one line of text."""
    t = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', fragment or '')
    t = strip_tags(re.sub(r'(?i)<br\s*/?>', ' ', t))
    return re.sub(r'\s+', ' ', htmllib.unescape(t).replace('\xa0', ' ')).strip()


def body_text(fragment):
    """Visible text, one line for each block, so an order's paragraphs stay apart."""
    t = re.sub(r'(?is)<(script|style|noscript)\b.*?</\1>', ' ', fragment or '')
    t = re.sub(r'(?is)<!--.*?-->', ' ', t)
    t = re.sub(r'(?i)</(p|div|li|h\d|tr|section|article)\s*>|<br\s*/?>', '\n', t)
    t = htmllib.unescape(strip_tags(t)).replace('\xa0', ' ')
    return '\n'.join(ln.strip() for ln in re.sub(r'[ \t]+', ' ', t).split('\n') if ln.strip())


def long_date(iso):
    y, m, d = (int(x) for x in iso.split('-'))
    return f'{LONG_MONTHS[m - 1]} {d}, {y}'


def iso_date(month_word, day, year):
    """"Sept." or "September", 3, 2026 as 2026-09-03; None when the first is not a month."""
    m = MONTHS.get(month_word[:3].lower())
    if not m:
        return None
    try:
        return datetime.date(int(year), m, int(day)).isoformat()
    except ValueError:
        return None


def number_tuple(number):
    """"2026-08" -> (2026, 8); "26-02" -> (26, 2); "65.1" -> (65, 1); "66" -> (66,): the order a state numbers its orders in."""
    return tuple(int(x) for x in re.split(r'[-.]', number))


SMALL_WORDS = {'a', 'an', 'and', 'as', 'at', 'by', 'for', 'in', 'of', 'on', 'or', 'the', 'to', 'with'}
KEEP_CAPITALS = {'ai': 'AI', 'covid': 'COVID'}


def unshout(title):
    """A title a state writes entirely in capitals (Illinois does) in the capitals' ordinary form: each word capitalised, the short joining words not, AI and COVID as they are. Any other
    acronym comes out as a word, which is the price of not knowing which capitals mean something. A title with a lower-case letter in it is left exactly as the state wrote it."""
    if not re.search(r'[A-Z]', title) or re.search(r'[a-z]', title):
        return title
    seen = [0]

    def fix(m):
        w, first = m.group(0), seen[0] == 0
        seen[0] += 1
        if w in KEEP_CAPITALS:
            return KEEP_CAPITALS[w]
        if not first and w in SMALL_WORDS:
            return w
        return w[:1].upper() + w[1:]
    return re.sub(r'[a-z]+(?:' + APOS + r'[a-z]+)?', fix, title.lower())


def cut_at(lines, ends):
    """The lines up to (not including) the first that `ends` (a regex) matches; all of them when none does."""
    for i, ln in enumerate(lines):
        if re.search(ends, ln):
            return lines[:i]
    return lines


def need(text, n, what):
    if len(text) < n:
        raise Problem(f'{what}: only {len(text)} characters of text were found, so the page is not what this expects')
    return text


# ───────────────────────────── what a reader is ─────────────────────────────
class Reader:
    """What `read_state` and the file's own checks ask of a state's reader (`READERS[code]`). A reader keeps nothing between reads: it is handed a Fetcher and returns plain dicts ("stubs", one for each order).

    Attributes (the class sets them):
      code, name, source, unit   'AL', 'Alabama', 'governor.alabama.gov', 'orders' (California's unit is 'press releases')
      how                        the sentence the page shows for this state, "read from ...": the file's check wants the record to carry it as written here
      judged                     'text', 'title' or 'both': what the rule runs on (see the top of this file); 'title' readers never fetch an order's page, 'both' readers set s['text'] = None for an order that is only a PDF
      numbered                   True when the record's `latest` carries the newest order's number (False only for California, whose releases do not always name one)
      stateless                  True when the list alone is read every time and every order is judged again (nothing is kept between reads): the readers whose list already carries what the rule needs
      label                      how a row's title starts: "Executive Order" (Alaska's are "Administrative Order")
      has_status                 True only for a state whose own list says how an order ended (Missouri), so a row's `outcome` may be that note; every other state's reads NO_STATUS
      url_re, id_re              (state_readers only; the four first states are in URLS and IDS below) the links a row may carry, and its ids ("eo-al-746") with the order's number as the one group
    Methods (`fetch` is a Fetcher; `today` a date):
      list(fetch, today)         every order the state lists, signed on or after FROM, once each, as stubs: dicts with at least `number` (the state's own, a str) and `date` (ISO), and whatever else the rest needs; raises Problem
      key(s), key_of(number, date)  the order orders go in (a tuple that sorts oldest first): what `latest` in the record means; key_of rebuilds it from the record's number and date (not used when `stateless`)
      row_id(s)                  the row's id, "eo-<code>-<number>"
      read(s, fetch)             sets s['text'] to the order's text, or leaves it None when there is no text to read (an order that is only a PDF); the readers of `judged = 'title'` never fetch here
      rule_title(s)              the title the rule is run on
      row(s, in_title, mentions) the row (ROW_KEYS) for an order that is listed; `mentions` is None when the text was not read, and then `what` ends with TITLE_ONLY
      refresh(row, s)            a row kept from an earlier read, with whatever the list says now (its status); returns the row
      title_ok(row, m)           whether a row's title starts as this state's do; `m` is the match of id_re on the row's id
    """
    numbered, stateless, judged, label, has_status = True, False, 'text', 'Executive Order', False
    url_re = id_re = None

    def refresh(self, row, s):
        return row

    def title_ok(self, row, m):
        return row['title'].startswith(f'{self.label} {m.group(1)}')


# ───────────────────────────── Illinois ─────────────────────────────
class Illinois(Reader):
    code, name, source, unit, numbered = 'IL', 'Illinois', 'illinois.gov', 'orders', True
    how = "read from the Governor's list of executive orders on illinois.gov, each order from its own page (four orders of 2019 and 2020 that the list gives only as a PDF are not read)"
    stateless = False
    LIST = 'https://www.illinois.gov/government/executive-orders.html'
    ITEM = re.compile(r'<li class="cmp-exe-order-feed__item">(.*?)</li>\s*(?=<li class="cmp-exe-order-feed__item">|</ul>)', re.S)
    PDF_ONLY_THROUGH = 2020       # the last year with an order the state gives only as a PDF; a later one without a page is an order whose page is not up yet, which must wait, not be skipped

    @classmethod
    def entry(cls, item):
        """(year, number, the order's own page or None) for one entry of the list. An entry is titled "Executive Order 2026-08" or, in the first years, "Executive Order Number 8", whose year is
        only in its links. It can link other orders' pages as well (the COVID orders name the ones they change, and the link of an order they name comes first), so the order's own page is the
        link that carries its own number, in either of the two ways the state has spelled that link. An order with no page of its own has a PDF, whose folder names the year."""
        t = re.search(r'cmp-title__text">\s*(.*?)\s*</', item, re.S)
        title = clean(t.group(1)) if t else ''
        new = re.fullmatch(r'Executive Order\s+(\d{4})-(\d{1,3})', title)
        old = re.fullmatch(r'Executive Order\s+Number\s+(\d{1,3})', title)
        if new:
            year, n = int(new.group(1)), int(new.group(2))
            pages = set(re.findall(rf'href="(/government/executive-orders/executive-order\.executive-order-(?:number-0*{n}|{year}-0*{n})\.{year}\.html)"', item))
        elif old:
            n = int(old.group(1))
            pages = set(re.findall(rf'href="(/government/executive-orders/executive-order\.executive-order-number-0*{n}\.\d{{4}}\.html)"', item))
            years = {int(re.search(r'\.(\d{4})\.html$', p).group(1)) for p in pages} or {int(y) for y in re.findall(r'/executive-orders/(\d{4})/', item)}
            if len(years) != 1:
                raise Problem(f'Illinois: the list entry "{title}" has no one year this can read in its links')
            year = years.pop()
        else:
            raise Problem(f'Illinois: the list has an entry titled "{title[:60]}", which is not a title this reads ("Executive Order 2026-08" or "Executive Order Number 8")')
        if len(pages) > 1:
            raise Problem(f'Illinois Executive Order {year}-{n:02d}: the list links more than one page that carries its number')
        return year, n, (pages.pop() if pages else None)

    def list(self, fetch, today):
        """Every order since 2019 that has a page. The page holds every year's feed twice (and a feed of all the years), so an order is kept once."""
        src = fetch.fresh(self.LIST)
        stubs, seen = [], set()
        for item in self.ITEM.findall(src):
            year, n, page = self.entry(item)
            if year < int(FROM[:4]) or (year, n) in seen:
                continue
            seen.add((year, n))
            if not page:
                if year > self.PDF_ONLY_THROUGH:
                    raise Problem(f'Illinois Executive Order {year}-{n:02d}: the list gives no page for it, only a PDF, and this reads pages: not reading Illinois until its page is there')
                continue
            stubs.append({'number': f'{year}-{n:02d}', 'url': 'https://www.illinois.gov' + page, 'date': None, 'title': None})
        if not stubs:
            raise Problem(f'{self.LIST}: no executive order was found in the list, so the page is not what this expects')
        return stubs

    def key(self, s):
        return number_tuple(s['number'])

    def key_of(self, number, date):
        return number_tuple(number)

    def row_id(self, s):
        return f'eo-il-{s["number"]}'

    HEADING = re.compile(r'Executive Order(?:\s+Number)?\s+(?:(\d{4})-(\d{1,3})|(\d{2})-(\d{1,3})|(\d{1,3}))', re.I)

    def is_heading(self, line, year, n):
        """Whether `line` is the heading of Executive Order <year>-<n>. The state has headed its pages "Executive Order 2026-08", "Executive Order Number 19-1" and "Executive Order Number 18"."""
        m = self.HEADING.fullmatch(line)
        if not m:
            return False
        y4, n4, y2, n2, bare = m.groups()
        if y4:
            return (int(y4), int(n4)) == (year, n)
        if y2:
            return (2000 + int(y2), int(n2)) == (year, n)
        return int(bare) == n

    def read(self, s, fetch):
        """An order's own page: a heading line ("Executive Order 2026-08"), then the order's title in capitals (some repeat the number; the first years' pages have none there, and the COVID
        orders have a line in brackets, "(COVID-19 EXECUTIVE ORDER NO. 97)", which is not a title), then its date ("September 22, 2026"), then the order, which ends "Issued by the Governor:
        <date>" and "Filed with the Secretary of State: <date>" (the colon, and "by" for "with", are the state's from time to time); the page's footer follows."""
        n = s['number']
        year, k = (int(x) for x in n.split('-'))
        lines = [ln.strip() for ln in body_text(fetch.page(s['url'])).split('\n')]
        start = next((i for i, ln in enumerate(lines) if self.is_heading(ln, year, k)), None)
        if start is None:
            raise Problem(f'Illinois Executive Order {n}: its page has no heading for Executive Order {n}')
        rest = [ln for ln in lines[start + 1:] if ln]
        date, at = None, None
        for i, ln in enumerate(rest[:5]):
            d = re.fullmatch(r'([A-Z][a-z]+) (\d{1,2}), (\d{4})', ln)
            if d and iso_date(d.group(1), d.group(2), d.group(3)):
                date, at = iso_date(d.group(1), d.group(2), d.group(3)), i
                break
        if not date:
            raise Problem(f'Illinois Executive Order {n}: its page has no date where this looks for it')
        # What stands between the heading and the date is the title (in capitals, and some repeat the number); an order may have none (2021-26 starts with its date).
        title = re.sub(r'^EXECUTIVE ORDER(?:\s+NUMBER)?\s+(?:\d{4}-\d{1,3}|\d{2}-\d{1,3}|\d{1,3})\b\s*', '', ' '.join(ln for ln in rest[:at] if not re.fullmatch(r'\(.*\)', ln)), flags=re.I).strip()
        body, filed = [], None
        for ln in rest:
            if ln == 'Footer':
                break
            body.append(ln)
            f = re.fullmatch(r'Filed (?:with|by) the Secretary of State:?\s*([A-Z][a-z]+) (\d{1,2}), (\d{4})', ln)
            if f:
                filed = iso_date(f.group(1), f.group(2), f.group(3))
                break
        s.update(title=title, date=date, filed=filed, text=need('\n'.join(body), 200, f'Illinois Executive Order {n}'))

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        what = f'Filed with the Secretary of State on {long_date(s["filed"])}.' if s.get('filed') else f'Issued by the Governor on {long_date(s["date"])}.'
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'IL', 'body': 'Governor of Illinois', 'date': s['date'],
                'title': f'Executive Order {s["number"]}: {unshout(s["title"])}' if s['title'] else f'Executive Order {s["number"]}', 'what': what, 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': int(mentions)}

    def refresh(self, row, s):
        return row


# ───────────────────────────── Missouri ─────────────────────────────
class Missouri(Reader):
    code, name, source, unit, numbered = 'MO', 'Missouri', 'sos.mo.gov', 'orders', True
    has_status = True                # the list notes an order that was terminated or rescinded
    how = "read from the Secretary of State's yearly lists of the Governor's executive orders, each order from its own page"
    stateless = False

    @staticmethod
    def year_url(year):
        return f'https://www.sos.mo.gov/library/reference/orders/{year}'

    def year(self, src, year):
        """One year's list: a paragraph for each order, in many markups (<a><strong>, <strong><a>, a <span> splitting a word), "Executive Order 26-02" then a one-line description then the date
        "(Jan. 13)" (no year of its own, or "(Aug.10)" with no space), then sometimes a note on how the order ended ("- Rescinded by Executive Order 26-20")."""
        k = src.find('id="navcontainer"')
        if k < 0:
            raise Problem(f'{self.year_url(year)}: the list (id="navcontainer") is not on the page')
        stubs = []
        for p in re.findall(r'<p\b[^>]*>(.*?)</p>', src[k:], re.S):
            m = (re.search(r'<a\s+href="(https?://www\.sos\.mo\.gov/library/reference/orders/(\d{4})/eo(\d+))"[^>]*>(?:\s*<strong>)?\s*Executive Order\s+(\d{2}-\d{2})', p)
                 or re.search(r'<strong>\s*<a\s+href="(https?://www\.sos\.mo\.gov/library/reference/orders/(\d{4})/eo(\d+))"[^>]*>\s*Executive Order\s+(\d{2}-\d{2})', p))
            if not m or m.group(2) != str(year):
                continue
            rest = clean(p[p.index('</a>') + 4:])
            d = re.search(r'\(([A-Z][a-z]{2})[a-z]*\.?\s*(\d{1,2})(?:,\s*(\d{4}))?\)', rest)
            date = iso_date(d.group(1), d.group(2), d.group(3) or year) if d else None
            if not date:
                raise Problem(f'Missouri Executive Order {m.group(4)}: the list gives no date this can read ("{rest[-40:]}")')
            stubs.append({'number': m.group(4), 'date': date, 'url': m.group(1), 'summary': rest[:d.start()].strip(), 'note': rest[d.end():].strip(' -' + chr(0x2013)).strip(), 'title': None})
        return stubs

    def list(self, fetch, today):
        stubs = []
        for year in range(int(FROM[:4]), today.year + 1):
            src = fetch.fresh_or_none(self.year_url(year))
            if src is None:
                if year == today.year:      # January: the new year's list is not made until its first order
                    continue
                raise Problem(f'{self.year_url(year)}: the list for {year} is not there')
            got = self.year(src, year)
            if not got and year < today.year:
                raise Problem(f'{self.year_url(year)}: no executive order was found in the list for {year}, so the page is not what this expects')
            nums = sorted(int(s['number'].split('-')[1]) for s in got)
            missing = [i for i in range(1, (nums[-1] if nums else 0) + 1) if i not in nums]
            if missing:
                raise Problem(f'Missouri\'s list for {year} has no Executive Order {year % 100:02d}-{missing[0]:02d} (its numbers run in sequence, so this tool missed one): not reading Missouri until that is looked at')
            stubs += got
        if not stubs:
            raise Problem('Missouri: no executive order was found in any list')
        return stubs

    def key(self, s):
        return number_tuple(s['number'])

    def key_of(self, number, date):
        return number_tuple(number)

    def row_id(self, s):
        return f'eo-mo-{s["number"]}'

    def read(self, s, fetch):
        """An order's own page. It opens with the Secretary of State's site menu (under a first line "Governor's Executive Order 26-02"), then the order: a heading "EXECUTIVE ORDER 26-02" (the older
        pages put the number on a line of its own after "EXECUTIVE ORDER", and three say "EO 21-07"), the text, the Governor's and the Secretary of State's signatures, a line saying where the scan or the .pdf is, then the
        footer, which starts at the line "sos.mo.gov"."""
        n = s['number']
        lines = [ln.strip() for ln in body_text(fetch.page(s['url'])).split('\n')]
        num = r'(?:EO\s+)?' + re.escape(n)                # "25-30", or "EO 21-07" in three pages of 2021
        start = next((i for i, ln in enumerate(lines) if re.fullmatch(r'EXECUTIVE ORDER(?:\s+' + num + r')?', ln, re.I)
                      and (n in ln or (i + 1 < len(lines) and re.fullmatch(num, lines[i + 1], re.I)))), None)
        if start is None:
            raise Problem(f'Missouri Executive Order {n}: its page has no "EXECUTIVE ORDER {n}" heading')
        body = cut_at(lines[start:], r'^(?:Scan of Executive Order\b|\.pdf version$|sos\.mo\.gov$)')
        s['text'] = need('\n'.join(body), 100, f'Missouri Executive Order {n}')

    def rule_title(self, s):
        return s['summary']

    def row(self, s, in_title, mentions):
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'MO', 'body': 'Governor of Missouri', 'date': s['date'], 'title': f'Executive Order {s["number"]}',
                'what': s['summary'], 'outcome': s['note'] or NO_REVOCATION, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': int(mentions)}

    def refresh(self, row, s):
        """The list is read again every time and is edited by hand at the Secretary of State's: an order's description and its note on how it ended are the list's as of today."""
        return dict(row, what=s['summary'], outcome=s['note'] or NO_REVOCATION)


# ───────────────────────────── New York ─────────────────────────────
class NewYork(Reader):
    code, name, source, unit, numbered = 'NY', 'New York', 'governor.ny.gov', 'orders', True
    how = "read from the Governor's list of executive orders, each order from its own page"
    stateless = False
    LIST = 'https://www.governor.ny.gov/executiveorders?page={}'

    def page(self, src):
        """One page of the list, ten orders: the title ("No. 66: Declaring ..." or "No. 65.1: ..."), the date ("Nov 25, 2026 | 09:46 PM EST"), the Governor's own summary, the order's page."""
        stubs = []
        for blk in re.findall(r'<div class="views-row">(.*?)</article>', src, re.S):
            a = re.search(r'<h3 class="content-title">\s*<a href="([^"]+)"[^>]*>(.*?)</a>', blk, re.S)
            d = re.search(r'content-dates">\s*<span[^>]*>\s*([A-Z][a-z]{2}) (\d{1,2}), (\d{4})', blk)
            if not a or not d:
                raise Problem('New York: an order in the list has no title link or no date where this looks for them')
            title = clean(a.group(2))
            num = re.match(r'(?:No\.?|Executive Order)\s*(\d+(?:\.\d+)?)\s*:?\s*(.*)', title, re.S)
            date = iso_date(d.group(1), d.group(2), d.group(3))
            if not num or not num.group(2) or not date:
                raise Problem(f'New York: "{title[:80]}" in the list has no number, title or date this can read')
            s = re.search(r'field--name-field-eo-meta-description[^>]*>(.*?)</div>', blk, re.S)
            stubs.append({'number': num.group(1), 'date': date, 'title': num.group(2).strip(), 'summary': clean(s.group(1)) if s else '', 'url': 'https://www.governor.ny.gov' + a.group(1)})
        return stubs

    def list(self, fetch, today):
        stubs, seen = [], set()
        for n in range(60):
            got = self.page(fetch.fresh(self.LIST.format(n)))
            if not got:
                break
            for s in got:
                if s['number'] not in seen and s['date'] >= FROM:
                    seen.add(s['number'])
                    stubs.append(s)
        else:
            raise Problem('New York: the list has more pages than this expects (60)')
        if not stubs:
            raise Problem('New York: no executive order was found in the list')
        return stubs

    def key(self, s):
        return (s['date'], number_tuple(s['number']))

    def key_of(self, number, date):
        return (date, number_tuple(number))

    def row_id(self, s):
        return f'eo-ny-{s["number"]}'

    def read(self, s, fetch):
        """An order's own page: an "EXECUTIVE ORDER" heading (spaced out as "E X E C U T I V E O R D E R" on some pages, and missing on the extensions of an earlier order, which start at their
        first "WHEREAS"), the title in capitals, the order, then "G I V E N under my hand ..." and "BY THE GOVERNOR"; the site's menus and footer follow."""
        n = s['number']
        lines = [ln.strip() for ln in body_text(fetch.page(s['url'])).split('\n')]
        start = next((i for i, ln in enumerate(lines) if re.sub(r'\s+', '', ln).upper() == 'EXECUTIVEORDER'), None)
        if start is None:
            start = next((i for i, ln in enumerate(lines) if re.match(r'(?:WHEREAS|NOW,? THEREFORE)\b', ln, re.I)), None)
        if start is None:
            raise Problem(f'New York Executive Order {n}: its page has no "EXECUTIVE ORDER" heading and no "WHEREAS" where this looks for the start of the order')
        # The order ends where the signing begins: "G I V E N under my hand ..." (spaced out, with soft hyphens on some pages), or "BY THE GOVERNOR". Three pages of 2022 have only the first.
        end = next((i for i, ln in enumerate(lines) if i > start and re.match(r'(?:GIVENUNDERMYHAND|BYTHEGOVERNOR|SECRETARYTOTHEGOVERNOR)', re.sub(r'[\s\xad]+', '', ln).upper())), None)
        if end is None:
            raise Problem(f'New York Executive Order {n}: its page has no "G I V E N under my hand" or "BY THE GOVERNOR" where this looks for the end of the order')
        body = lines[start:end]
        s['text'] = need('\n'.join(body), 100, f'New York Executive Order {s["number"]}')

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'NY', 'body': 'Governor of New York', 'date': s['date'], 'title': f'Executive Order {s["number"]}: {s["title"]}',
                'what': s['summary'] or "On the Governor's list of executive orders.", 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': int(mentions)}

    def refresh(self, row, s):
        return row


# ───────────────────────────── California ─────────────────────────────
class California(Reader):
    # `numbered` is False: a release names its order's number only some of the time (and it is not what the read goes by), so the record never carries one
    code, name, source, unit, numbered = 'CA', 'California', 'gov.ca.gov', 'press releases', False
    how = ("read through the Governor's press releases about executive orders, because he publishes no list of his orders and the orders themselves are PDFs, some of them scans: "
           "a release counts when its title says he signed or issued an executive order, or when the site files it under Executive orders and its text names one")
    stateless = True
    API = 'https://www.gov.ca.gov/wp-json/wp/v2/posts'
    CATEGORY = '27'                  # "Executive orders" on the Governor's site
    PER_PAGE = 100
    # A title that says the Governor signed or issued an executive order: the verb, at most two words, then "executive order". "issues statement on President Trump's executive order",
    # "challenges President Trump to adopt model executive order", "TOMORROW: ... to Sign Executive Order" and "support Governor Newsom's executive order" are not that.
    SIGNS = re.compile(r'\b(?:signs|signed|issues|issued)\b\s+(?:[\w' + chr(0x2019) + r"'-]+\s+){0,2}?executive\s+orders?\b", re.I)
    NOT_AN_ORDER = re.compile(r'\b(?:statement|statements|letter)\b', re.I)
    SAYS = re.compile(r'executive\s+orders?', re.I)
    SIDEBAR = re.compile(r'<h2[^>]*>\s*Recent news\s*</h2>', re.I)
    NUMBER = re.compile(r'(?<![A-Za-z0-9])N-\d{1,2}-\d{2}(?!\d)')

    def url(self, which, page):
        q = {'per_page': str(self.PER_PAGE), 'page': str(page), 'orderby': 'date', 'order': 'asc', '_fields': 'id,date,link,title,content,categories'}
        if which == 'category':
            q['categories'] = self.CATEGORY
        else:
            q.update({'search': 'executive order', 'search_columns': 'post_title'})
        return self.API + '?' + urllib.parse.urlencode(q)

    def posts(self, fetch, which):
        out, page = [], 1
        while True:
            try:
                src = fetch.fresh(self.url(which, page))
            except Exception as e:           # a page past the last one is a 400 from WordPress
                if page > 1 and 'HTTP 400' in str(e):
                    return out
                raise
            try:
                got = json.loads(src)
            except ValueError as e:
                raise Problem(f'California: the Governor\'s site did not send JSON ({e})')
            if not isinstance(got, list):
                raise Problem('California: the Governor\'s site sent something other than a list of posts')
            out += got
            if len(got) < self.PER_PAGE:
                return out
            page += 1
            if page > 40:
                raise Problem('California: more pages of posts than this expects (40)')

    def text_of(self, post):
        """The release's own words: its content with the site's "Recent news" sidebar cut off. Posts in the Divi layout (2023 on) have the sidebar; the older ones are plain."""
        html = post['content']['rendered']
        m = self.SIDEBAR.search(html)
        if not m and 'et_pb_' in html:
            raise Problem(f'California post {post["id"]}: its layout has a sidebar that this cannot tell from the release, so it cannot be counted')
        return body_text(html[:m.start()] if m else html)

    def list(self, fetch, today):
        by_id = {}
        for which in ('category', 'title'):
            for p in self.posts(fetch, which):
                try:
                    pid, date, link, title, content, cats = p['id'], p['date'][:10], p['link'], clean(p['title']['rendered']), p['content']['rendered'], p['categories']
                except (KeyError, TypeError):
                    raise Problem('California: a post from the Governor\'s site lacks an id, a date, a link, a title, content or categories')
                if not (isinstance(pid, int) and ISO.match(date) and isinstance(link, str) and link.startswith('https://www.gov.ca.gov/') and isinstance(content, str) and isinstance(cats, list)):
                    raise Problem(f'California post {pid!r}: a field is not what this expects')
                if which == 'title' and not (re.search(r'executive', title, re.I) and re.search(r'order', title, re.I)):
                    raise Problem('California: the search for titles that say "executive order" returned a post whose title does not, so the site no longer limits the search to titles')
                if pid in by_id or date < FROM:
                    continue
                by_id[pid] = {'post': p, 'id': pid, 'date': date, 'url': link, 'title': title, 'in_category': int(self.CATEGORY) in cats}
        stubs = []
        for s in by_id.values():
            s['text'] = self.text_of(s['post'])
            if (self.SIGNS.search(s['title']) and not self.NOT_AN_ORDER.search(s['title'])) or (s['in_category'] and self.SAYS.search(s['text'])):
                html = s['post']['content']['rendered']
                nums = sorted(set(m.upper() for m in self.NUMBER.findall(html)))
                s['number'] = nums[0] if len(nums) == 1 else None
                s['pdf'] = bool(re.search(r'href="[^"]+\.pdf\b', html, re.I))
                del s['post']
                stubs.append(s)
        if not stubs:
            raise Problem('California: no press release about an executive order was found')
        return stubs

    def key(self, s):
        return (s['date'], s['id'])

    def key_of(self, number, date):
        return (date, 0)

    def row_id(self, s):
        return f'eo-ca-{s["id"]}'

    def read(self, s, fetch):
        return None                       # the list already carries the text

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        what = f'Press release of {long_date(s["date"])}' + (', with the order as a PDF' if s['pdf'] else '') + '.'
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'CA', 'body': 'Governor of California', 'date': s['date'],
                'title': (f'Executive Order {s["number"]}: ' if s['number'] else '') + s['title'], 'what': what, 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': int(mentions)}

    def title_ok(self, row, m):
        return True                       # the headline of a press release, with the order's number in front only when the release names one


READERS = {r.code: r for r in (California(), Illinois(), Missouri(), NewYork())}
assert sorted(READERS) == ORDER


def register(reader):
    """Adds a reader to READERS (and its links and ids to URLS and IDS), and puts ORDER, the order of the states in the file, by the states' names. tools/state_readers.py calls this for each of its readers."""
    assert reader.code not in READERS and reader.judged in JUDGED and reader.url_re and reader.id_re, reader.code
    READERS[reader.code] = reader
    URLS[reader.code], IDS[reader.code] = reader.url_re, reader.id_re
    ORDER[:] = sorted(READERS, key=lambda c: READERS[c].name)


# ───────────────────────────── one state's read ─────────────────────────────
def plan(reader, stubs, old, full):
    """The orders whose text has to be read, and why."""
    if full:
        return list(stubs), 'every order, as --full says'
    if old is None:
        return list(stubs), 'every order: this state has not been read before'
    if reader.stateless:
        # California's list carries the text of every release; the other readers that keep nothing between reads (the list holds all they need, or a state's order pages are cheap to read again) say it the same short way
        return list(stubs), ('every release: the list carries the text' if reader.code == 'CA' else f'every {reader.unit.rstrip("s")}: this state is read in full every day')
    latest = old['latest']
    lk = reader.key_of(latest['number'], latest['date'])
    seen = sum(1 for s in stubs if reader.key(s) <= lk)
    if seen != old['orders']:
        return list(stubs), f'every order: the list has {seen} up to Executive Order {latest["number"]}, where the last read counted {old["orders"]}'
    return [s for s in stubs if reader.key(s) > lk], f'the orders after Executive Order {latest["number"]}'


def read_state(code, old_rec, old_rows, rule, get, cache=None, full=False, sleep=time.sleep, pause=1.5, out=print, today=None):
    """(the state's record, its rows) after reading one state. `old_rec` and `old_rows` are what the file held for it (None and [] when it held nothing). Raises Problem, having kept nothing."""
    reader = READERS[code]
    today = today or datetime.date.today()
    fetch = Fetcher(get, cache, sleep, pause)
    stubs = sorted(reader.list(fetch, today), key=reader.key)
    if old_rec and len(stubs) < old_rec['orders']:
        raise Problem(f'{reader.name}: the list has {len(stubs)} {reader.unit}, fewer than the {old_rec["orders"]} the file says were read: not writing over it')
    todo, why = plan(reader, stubs, old_rec, full)
    # a state whose orders are all PDFs has no text to read and no request to make here: the log says what is really done, so a short run is not a puzzle
    out(f'  {reader.name}: {len(stubs)} {reader.unit} listed; {"judging the titles of" if reader.judged == "title" else "reading the text of"} {len(todo)} ({why})')
    counted = {}
    for i, s in enumerate(todo, 1):
        reader.read(s, fetch)
        # an order whose text was not read (it is only a PDF) has no count: None, never 0, and the rule then goes by its title alone
        counted[reader.row_id(s)] = (rule.in_title(reader.rule_title(s)), None if s.get('text') is None else rule.mentions(s['text']))
        if i % 25 == 0:
            out(f'    read {i} of {len(todo)}')
    kept = {r['id']: r for r in old_rows}
    rows = []
    for s in stubs:
        rid = reader.row_id(s)
        if rid in counted:
            if rule.listed(counted[rid][0], counted[rid][1] or 0):
                rows.append(reader.row(s, *counted[rid]))
        elif rid in kept:
            rows.append(reader.refresh(dict(kept[rid]), s))
    rows.sort(key=lambda r: (r['date'], r['id']), reverse=True)
    top = max(stubs, key=reader.key)
    top_date = top.get('date') or (old_rec['latest']['date'] if old_rec and reader.numbered and old_rec['latest']['number'] == top['number'] else None)
    if not top_date:
        raise Problem(f'{reader.name}: the newest order in the list has no date')
    dated = [s['date'] for s in stubs if s.get('date')] + ([old_rec['from']] if old_rec and not full else [])
    rec = {'code': code, 'name': reader.name, 'source': reader.source, 'how': reader.how, 'judged': reader.judged, 'unit': reader.unit, 'from': min(dated),
           'latest': {'number': top['number'] if reader.numbered else None, 'date': top_date}, 'orders': len(stubs)}
    return rec, rows


# ───────────────────────────── the file's own checks ─────────────────────────────
URLS = {
    'CA': re.compile(r'^https://www\.gov\.ca\.gov/\d{4}/\d{2}/\d{2}/\S+$'),
    'IL': re.compile(r'^https://www\.illinois\.gov/government/executive-orders/executive-order\.\S+\.html$'),
    'MO': re.compile(r'^https://www\.sos\.mo\.gov/library/reference/orders/\d{4}/eo\d+$'),
    'NY': re.compile(r'^https://www\.governor\.ny\.gov/executive-order/\S+$'),
}
IDS = {'CA': re.compile(r'^eo-ca-(\d+)$'), 'IL': re.compile(r'^eo-il-(\d{4}-\d{2,3})$'), 'MO': re.compile(r'^eo-mo-(\d{2}-\d{2})$'), 'NY': re.compile(r'^eo-ny-(\d+(?:\.\d+)?)$')}


def record_problems(rec, rule=None):
    """The problems with one state's record in EXECUTIVE_ORDERS_READ.states; an empty list means it is well formed."""
    where = rec.get('code', '?') if isinstance(rec, dict) else '?'
    if not isinstance(rec, dict) or list(rec) != STATE_KEYS:
        return [f'{where}: a state\'s record has the keys {list(rec) if isinstance(rec, dict) else rec!r}, not {STATE_KEYS}']
    bad = []
    reader = READERS.get(rec['code'])
    if not reader:
        return [f'{where}: this tool does not read a state with the code {rec["code"]!r}']
    for k, v in (('name', reader.name), ('source', reader.source), ('how', reader.how), ('judged', reader.judged), ('unit', reader.unit)):
        if rec[k] != v:
            bad.append(f'{where}: `{k}` is not what this tool writes ({v!r})')
    if not (isinstance(rec['from'], str) and ISO.match(rec['from'])):
        bad.append(f'{where}: `from` is not a date')
    latest = rec['latest']
    if not (isinstance(latest, dict) and list(latest) == ['number', 'date'] and isinstance(latest['date'], str) and ISO.match(latest['date'])
            and (isinstance(latest['number'], str) and latest['number'] if reader.numbered else latest['number'] is None)):
        bad.append(f'{where}: `latest` is not a number (a date for California) and a date')
    elif isinstance(rec['from'], str) and ISO.match(rec['from']) and latest['date'] < rec['from']:
        bad.append(f'{where}: `latest` is before `from`')
    if not (isinstance(rec['orders'], int) and not isinstance(rec['orders'], bool) and rec['orders'] > 0):
        bad.append(f'{where}: `orders` is not a count')
    return bad


def row_problems(row, rec, rule):
    """The problems with one state row, given its state's record; an empty list means it is well formed."""
    where = row.get('id', '?') if isinstance(row, dict) else '?'
    if not isinstance(row, dict) or list(row) != ROW_KEYS:
        return [f'{where}: a row has the keys {list(row) if isinstance(row, dict) else row!r}, not {ROW_KEYS}']
    code, bad = row['state'], []
    reader = READERS.get(code)
    if not reader:
        return [f'{where}: the state {code!r} is not one this tool reads']
    if row['kind'] != 'order' or row['level'] != 'state':
        bad.append(f'{where}: kind and level are always "order" and "state"')
    m = IDS[code].match(row['id']) if isinstance(row['id'], str) else None
    if not m:
        bad.append(f'{where}: the id is not what {reader.name}\'s ids look like')
    if not (isinstance(row['date'], str) and ISO.match(row['date']) and row['date'] >= FROM):
        bad.append(f'{where}: the date is not a date on or after {FROM}')
    elif rec and not (rec['from'] <= row['date'] <= rec['latest']['date']):
        bad.append(f'{where}: the date is outside the dates the state\'s record says were read')
    if row['body'] != f'Governor of {reader.name}':
        bad.append(f'{where}: who signed it is not "Governor of {reader.name}"')
    if not (isinstance(row['title'], str) and row['title'].strip()):
        bad.append(f'{where}: the title is empty')
    elif m and not reader.title_ok(row, m):
        bad.append(f'{where}: the title does not start the way {reader.name}\'s do ("{reader.label} {m.group(1)}")')
    if not (isinstance(row['what'], str) and row['what'].strip()):
        bad.append(f'{where}: `what` is empty')
    if not (isinstance(row['outcome'], str) and row['outcome'].strip()):
        bad.append(f'{where}: the status is empty')
    elif not reader.has_status and row['outcome'] != NO_STATUS:
        bad.append(f'{where}: {reader.name} publishes no status, so it reads "{NO_STATUS}"')
    if not (isinstance(row['url'], str) and URLS[code].match(row['url'])):
        bad.append(f'{where}: the link is not one of {reader.name}\'s order pages')
    m_ = row['mentions']
    if not isinstance(row['inTitle'], bool) or isinstance(m_, bool) or not (m_ is None or (isinstance(m_, int) and m_ >= 0)):
        bad.append(f'{where}: inTitle is not true or false, or mentions is not a count (or null, for an order whose text was not read)')
    elif m_ is None:
        if reader.judged == 'text' or not row['inTitle']:
            bad.append(f'{where}: mentions is null, which only a title that names AI can be, in a state that is judged by title')
        elif not (isinstance(row['what'], str) and row['what'].endswith(TITLE_ONLY)):
            bad.append(f'{where}: the text was not read (mentions is null), so `what` must end "{TITLE_ONLY}"')
    elif not rule.listed(row['inTitle'], m_):
        bad.append(f'{where}: its title does not name AI and its text names it {m_} times, under {rule.threshold}: it should not be listed')
    elif isinstance(row['what'], str) and row['what'].endswith(TITLE_ONLY):
        bad.append(f'{where}: `what` says the order was judged by its title alone, but its text was counted')
    return bad


def states_problems(states, rows, rule):
    """The problems with the states' records and rows together (the President's rows are checked by tools/orders.py)."""
    bad = []
    if not isinstance(states, list):
        return ['EXECUTIVE_ORDERS_READ.states is not a list']
    codes = [s.get('code') if isinstance(s, dict) else None for s in states]
    if codes != sorted(codes, key=lambda c: ORDER.index(c) if c in ORDER else 99) or len(set(codes)) != len(codes):
        bad.append(f'EXECUTIVE_ORDERS_READ.states are not each state once, in the order {ORDER}')
    recs = {}
    for s in states:
        bad += record_problems(s, rule)
        if isinstance(s, dict) and s.get('code') in READERS:
            recs[s['code']] = s
    by_state = {}
    seen = set()
    for r in rows:
        code = r.get('state') if isinstance(r, dict) else None
        if code not in recs:
            bad.append(f'{r.get("id", "?") if isinstance(r, dict) else "?"}: a row for {code!r}, a state EXECUTIVE_ORDERS_READ.states does not say was read')
            continue
        bad += row_problems(r, recs[code], rule)
        if r['id'] in seen:
            bad.append(f'{r["id"]}: the id appears twice')
        seen.add(r['id'])
        by_state.setdefault(code, []).append(r)
    for code, rs in by_state.items():
        if rs != sorted(rs, key=lambda r: (r['date'], r['id']), reverse=True):
            bad.append(f'{READERS[code].name}\'s rows are not in descending order of date')
        if len(rs) > recs[code]['orders']:
            bad.append(f'{READERS[code].name}: more rows ({len(rs)}) than orders the record says were read ({recs[code]["orders"]})')
    flat = [r for code in ORDER for r in by_state.get(code, [])]
    if [r['id'] for r in rows] != [r['id'] for r in flat]:
        bad.append('the state rows are not grouped by state in the order of EXECUTIVE_ORDERS_READ.states')
    return bad


# The fifteen readers added on 2026-12-04 live in tools/state_readers.py, which registers them here. It is imported HERE, after everything it needs (Reader, Problem, the helpers, register, URLS, IDS) is
# defined, and by no one else: it imports this module back, which Python allows while this one is still being read as long as it asks only for names that are already defined above this line.
import state_readers  # noqa: E402,F401


# ───────────────────────────── the tests: canned pages, no network ─────────────────────────────
FILL = 'The Governor directs the agencies of the State to review how they use technology and to report to him on what they find within ninety days. '


IL_DOCS = '/content/dam/soi/en/web/illinois/documents/government/executive-orders'


def _il_page(slug):
    return f'/government/executive-orders/executive-order.executive-order-{slug}.html'


def _il_item(title, page=None, pdf=None, others=()):
    """One entry of Illinois's list: its title, a summary paragraph (which links the orders it changes, as the COVID orders' do, and those links come before the order's own), then the order's own links."""
    summary = ''.join(f'<a href="{o}">an order this one changes</a> ' for o in others)
    links = (f'<li><a href="{page}">{title}(HTML)</a></li>' if page else '') + (f'<li><a href="{pdf}">English</a></li>' if pdf else '')
    return f'<li class="cmp-exe-order-feed__item"><div class="title"><div class="cmp-title"><h3 class="cmp-title__text">{title}</h3></div></div><p>{summary}</p><ul>{links}</ul></li>'


def _il_list_page(years):
    """An Illinois list page as the state builds it: a "Calendar Year" heading and a feed for each year, the whole thing twice. An entry is an order's number (the 2026-08 kind of title and link) or a finished
    entry from _il_item."""
    def block():
        out = []
        for y, entries in years.items():
            out.append(f'<h3 class="cmp-title__text">Calendar Year {y}</h3><ul>')
            for e in entries:
                out.append(e if e.startswith('<li') else _il_item(f'Executive Order {e}', _il_page(f'{e}.{y}'), f'/content/dam/{e}.pdf'))
            out.append('</ul>')
        return ''.join(out)
    return '<html><body>' + block() + block() + '</body></html>'


def _il_order_page(n, title, date_line, paragraphs, filed=None, footer_ai=4, heading=None, bracket=None, filed_by=False):
    """An Illinois order's page. `heading` is how the page names the order (the state has used three forms), `bracket` the line in brackets the COVID orders have under it, `filed_by` the wording
    "Filed by the Secretary of State <date>" of 2021 and 2022 (the newer is "Filed with the Secretary of State: <date>")."""
    p = ['<html><body><nav><a href="/">Menu</a></nav><p>Executive &amp; Administrative Orders</p><h2>Executive Order</h2>', f'<p>{heading or f"Executive Order {n}"}</p>']
    if bracket:
        p.append(f'<p>{bracket}</p>')
    if title:
        p.append(f'<p>EXECUTIVE ORDER {n} {title}</p>')
    p.append(f'<p>{date_line}</p>')
    p += [f'<p>{x}</p>' for x in paragraphs]
    p.append(f'<p>_____________________</p><p>JB Pritzker</p><p>Governor</p><p>Issued by the Governor: {date_line}</p>')
    if filed:
        p.append(f'<p>Filed by the Secretary of State {filed}</p>' if filed_by else f'<p>Filed with the Secretary of State: {filed}</p>')
    p.append('<div>Footer</div><p>Back to top</p><p>' + 'AI ' * footer_ai + '</p></body></html>')
    return ''.join(p)


def _mo_year_page(entries):
    return '<html><body><div id="nav">menu</div><div id="navcontainer">' + ''.join(entries) + '</div><p>footer</p></body></html>'


def _mo_entry(year, n, text, when, variant='a', note=''):
    link = f'https://www.sos.mo.gov/library/reference/orders/{year}/eo{int(n.split("-")[1])}'
    head = f'<a href="{link}"><strong>Executive Order {n}</strong></a>' if variant == 'a' else f'<strong><a href="{link}">Executive Order {n}</a></strong>'
    return f'<p class="MsoNormal">{head}<br>G<span style="color: black;">ov. Mike Kehoe {text}</span> ({when}){" - " + note if note else ""}</p>'


def _mo_order_page(n, paragraphs, layout='one'):
    head = {'one': f'<p>EXECUTIVE ORDER {n}</p>', 'two': f'<p>EXECUTIVE ORDER</p><p>{n}</p>', 'eo': f'<p>EXECUTIVE ORDER</p><p>EO {n}</p>', 'none': '<p>Executive Orders</p>'}[layout]
    return (f"<html><body><h1>Governor's Executive Order {n}</h1><nav><p>Elections</p><p>MENU</p></nav>" + head + ''.join(f'<p>{x}</p>' for x in paragraphs)
            + f'<p>IN WITNESS WHEREOF, I have hereunto set my hand.</p><p>MIKE KEHOE</p><p>GOVERNOR</p><p>ATTEST:</p><p>SECRETARY OF STATE</p><p>Scan of Executive Order {n}</p>'
              '<p>sos.mo.gov</p><p>Internet Privacy Policy</p><p>AI AI AI AI</p></body></html>')


def _ny_list_page(rows):
    out = ''
    for slug, title, when, summary in rows:
        out += (f'<div class="views-row"><article class="node"><div class="content-wrapper"><h3 class="content-title"><a href="/executive-order/{slug}" rel="bookmark"> <span class="field">{title}</span></a></h3>'
                f'<div class="content-dates"><span class="text-proxima"> {when} </span><span> | 09:46 PM EST </span></div><div class="content-description">'
                f'<div class="field field--name-field-eo-meta-description field__item">{summary}</div></div></div></article></div>')
    return '<html><body>' + out + '</body></html>'


def _ny_order_page(paragraphs, heading='EXECUTIVE ORDER', ending='<p>G I V E N under my hand and the Privy Seal</p><p>BY THE GOVERNOR</p><p>Secretary to the Governor</p>'):
    return ('<html><body><nav>menu</nav><p>Download</p>' + (f'<p>{heading}</p><p>TITLE IN CAPITALS</p>' if heading else '') + ''.join(f'<p>{x}</p>' for x in paragraphs) + ending
            + '<p>Download</p><p>AI AI AI AI</p></body></html>')


def _ca_post(pid, when, title, body, cats, divi=False, sidebar='AI ' * 12):
    content = f'<div class="et_pb_section">{body}<h2>Recent news</h2><p>{sidebar}</p></div>' if divi else body
    return {'id': pid, 'date': when + 'T10:00:00', 'link': f'https://www.gov.ca.gov/{when[:4]}/{when[5:7]}/{when[8:]}/post-{pid}/', 'title': {'rendered': title}, 'content': {'rendered': content}, 'categories': cats}


class _Site:
    """A canned set of pages, `get`-shaped: url -> text (or an Exception to raise). Counts what was asked for. A host's robots.txt is a 404 (no rules) unless the pages hold one, and is counted in `robots`,
    not in `hits`, so a test counts the pages a read asked for and not the courtesy before them."""

    def __init__(self, pages=None):
        self.pages, self.hits, self.robots = dict(pages or {}), [], []

    def __call__(self, url):
        if url.endswith('/robots.txt'):
            self.robots.append(url)
            if url not in self.pages:
                raise Exception(f'{url}: HTTP 404')
        else:
            self.hits.append(url)
        v = self.pages.get(url)
        if v is None:
            raise Exception(f'{url}: HTTP 404')
        if isinstance(v, Exception):
            raise v
        return v.encode('utf-8') if isinstance(v, str) else v

    def asked(self, needle):
        return [h for h in self.hits if needle in h]


def _ca_site(category, titles, per_page=100):
    """The Governor's API, canned: the two queries (by category, by title), paged as WordPress pages them; a page past the end is a 400."""
    site = _Site()
    for which, posts in (('category', category), ('title', titles)):
        pages = [posts[i:i + per_page] for i in range(0, len(posts), per_page)] or [[]]
        for n, chunk in enumerate(pages, 1):
            site.pages[California().url(which, n)] = json.dumps(chunk)
        site.pages[California().url(which, len(pages) + 1)] = Exception('HTTP 400')
    return site


def _states_site(il=None, mo=None, ny=None, ca=None):
    """All four states' pages in one canned site; each argument is a dict of url -> text for that state."""
    site = _Site()
    for part in (il, mo, ny, ca):
        site.pages.update(part or {})
    return site


def selftest(rule):
    """(how many checks, the ones that failed) for this file, against canned pages. `rule` is what tools/orders.py hands to read_state."""
    import tempfile
    results = []

    def expect(ok, what):
        results.append((bool(ok), what))

    def raises(fn, text, what):
        try:
            fn()
            expect(False, what)
        except Problem as e:
            expect(text in str(e), what + f' (it says: {str(e)[:90]})')

    ai_body = [FILL, 'Artificial intelligence (AI) is changing how the State works, and the AI task force shall report on AI. ' * 2]
    plain = [FILL * 2]
    nap = lambda s: None
    today = datetime.date(2026, 12, 4)

    # ---- small helpers
    expect(clean('G<span style="x">ov.</span> Kehoe &amp; <b>staff</b>') == 'Gov. Kehoe & staff', 'an inline tag does not split a word, and an entity is read')
    expect(body_text('<p>One</p><p>Two<br>three</p><script>x()</script>') == 'One\nTwo\nthree', 'a block of text is a line, and a script is not text')
    expect(unshout('EXECUTIVE ORDER TO CREATE ILLINOIS ARTIFICIAL INTELLIGENCE CABINET') == 'Executive Order to Create Illinois Artificial Intelligence Cabinet', 'a title in capitals comes out in the capitals\' ordinary form, "to" small')
    expect(unshout("CREATING AN AI TASK FORCE FOR COVID-19 RECOVERY, THE GOVERNOR'S PLAN") == "Creating an AI Task Force for COVID-19 Recovery, the Governor's Plan", 'AI and COVID stay in capitals, digits stay, an apostrophe stays in its word')
    expect(unshout("Governor's Order on AI") == "Governor's Order on AI", 'a title with lower-case letters is left exactly as the state wrote it')
    expect(iso_date('Sept.', 3, 2026) == '2026-09-03' and iso_date('Aug', '10', '2021') == '2021-08-10' and iso_date('Foo', 1, 2026) is None and iso_date('Feb', 30, 2026) is None, 'a month word and a day are a date, and a word or a day that is not one is not')
    expect(sorted(['66', '65.1', '47.25', '65', '4.21'], key=number_tuple) == ['4.21', '47.25', '65', '65.1', '66'], 'numbers are ordered as numbers: 65 before 65.1 before 66, and 4.21 before 47.25')
    expect(cut_at(['a', 'b', 'END', 'c'], r'^END$') == ['a', 'b'] and cut_at(['a'], r'^END$') == ['a'], 'a text is cut at its end marker, or kept whole when there is none')
    with tempfile.TemporaryDirectory() as tmp:
        site = _Site({'https://x.test/a': 'AAA', 'https://x.test/gone': Exception('https://x.test/gone: HTTP 404'), 'https://x.test/boom': Exception('https://x.test/boom: HTTP 500')})
        naps = []
        f = Fetcher(site, os.path.join(tmp, 'c'), naps.append, 0.5)
        expect(f.page('https://x.test/a') == 'AAA' and f.page('https://x.test/a') == 'AAA' and len(site.asked('/a')) == 1 and naps == [0.5], 'a page is kept in the cache folder: the second read asks for nothing and the first waits once')
        expect(f.fresh('https://x.test/a') == 'AAA' and len(site.asked('/a')) == 2, 'a list is never taken from the cache')
        expect(f.fresh_or_none('https://x.test/gone') is None, 'a page the state says is not there (a 404) is None')
        try:
            f.fresh_or_none('https://x.test/boom')
            expect(False, 'any other failure is not swallowed')
        except Exception as e:
            expect('500' in str(e), 'any other failure is not swallowed')

    # ---- Illinois
    il = Illinois()
    page = _il_list_page({2026: ['2026-02', '2026-01'], 2025: ['2025-01']})
    stubs = il.list(Fetcher(_Site({il.LIST: page}), None, nap, 0), today)
    expect([s['number'] for s in stubs] == ['2026-02', '2026-01', '2025-01'] and stubs[0]['url'] == 'https://www.illinois.gov/government/executive-orders/executive-order.executive-order-2026-02.2026.html',
           'Illinois\' list is read once for an order the page lists twice, with each order\'s own link')
    raises(lambda: il.list(Fetcher(_Site({il.LIST: '<html>no list</html>'}), None, nap, 0), today), 'no executive order was found', 'an Illinois page with no list stops the read')
    s = {'number': '2026-02', 'url': stubs[0]['url']}
    pages = {s['url']: _il_order_page('2026-02', 'CREATING THE AI TASK FORCE', 'March 3, 2026', ai_body, filed='March 4, 2026')}
    il.read(s, Fetcher(_Site(pages), None, nap, 0))
    expect(s['title'] == 'CREATING THE AI TASK FORCE' and s['date'] == '2026-03-03' and s['filed'] == '2026-03-04', 'an Illinois order\'s page gives its title, the day it was dated and the day it was filed')
    expect('Footer' not in s['text'] and 'Filed with the Secretary of State' in s['text'] and rule.mentions(s['text']) == rule.mentions('\n'.join(ai_body)) + 1,
           'the text is the title and the order, signatures included, and not the page\'s footer (which names AI too, in this canned page): the title\'s one AI is counted, the footer\'s four are not')
    row = il.row(s, rule.in_title(il.rule_title(s)), rule.mentions(s['text']))
    expect(row['title'] == 'Executive Order 2026-02: Creating the AI Task Force' and row['what'] == 'Filed with the Secretary of State on March 4, 2026.' and row['outcome'] == NO_STATUS and row['body'] == 'Governor of Illinois'
           and row['id'] == 'eo-il-2026-02' and row['state'] == 'IL' and list(row) == ROW_KEYS, 'an Illinois row: the title in capitals\' ordinary form, where it was filed, no status published, the Governor of Illinois')
    s2 = {'number': '2026-01', 'url': 'https://www.illinois.gov/government/executive-orders/executive-order.executive-order-2026-01.2026.html'}
    il.read(s2, Fetcher(_Site({s2['url']: _il_order_page('2026-01', '', 'January 5, 2026', plain)}), None, nap, 0))
    expect(s2['title'] == '' and s2['date'] == '2026-01-05' and il.row(s2, False, 0)['title'] == 'Executive Order 2026-01' and il.row(s2, False, 0)['what'] == 'Issued by the Governor on January 5, 2026.', 'an Illinois order with no title (2021-26 is one) is read, and its row is just its number')
    for html, why in ((_il_order_page('2026-02', 'X', 'March 3, 2026', plain).replace('Executive Order 2026-02</p>', 'Order</p>', 1), 'no heading'), (_il_order_page('2026-02', 'X', 'sometime in March', plain), 'no date'), (_il_order_page('2026-02', 'X', 'March 3, 2026', ['short']), 'almost no text')):
        raises(lambda html=html: il.read({'number': '2026-02', 'url': 'u'}, Fetcher(_Site({'u': html}), None, nap, 0)), 'Illinois Executive Order 2026-02', f'an Illinois order page with {why} stops the read')
    # the first years: an entry titled "Executive Order Number 8" has its year only in its links; a COVID entry's summary links the order it changes, and that link comes first; an order may have only a PDF
    pdf = lambda y, n: f'{IL_DOCS}/{y}/executiveorder-{y}-{n:02d}.pdf'
    old_items = [_il_item('Executive Order Number 70', _il_page('number-70.2020'), pdf(2020, 70), others=[_il_page('number-43.2020')]),
                 _il_item('Executive Order Number 5', _il_page('number-5.2020'), pdf(2020, 5)),
                 _il_item('Executive Order Number 2', None, pdf(2020, 2)),
                 _il_item('Executive Order Number 5', _il_page('number-05.2019'), f'{IL_DOCS}/2019/executiveorder-05-2019.pdf'),
                 _il_item('Executive Order Number 7', _il_page('number-7.2018')),
                 _il_item('Executive Order 2022-24', _il_page('number-24.2022'))]
    got = il.list(Fetcher(_Site({il.LIST: _il_list_page({2020: old_items[:3], 2019: old_items[3:4], 2018: old_items[4:5], 2022: old_items[5:]})}), None, nap, 0), today)
    expect([s['number'] for s in got] == ['2020-70', '2020-05', '2019-05', '2022-24'], 'an entry titled "Executive Order Number 5" gets its year from its links (an order of the same number in two years stays two), one before 2019 and one with only a PDF (2020) are left out')
    expect([s['url'] for s in got] == ['https://www.illinois.gov' + _il_page(x) for x in ('number-70.2020', 'number-5.2020', 'number-05.2019', 'number-24.2022')],
           'the page read is the one that carries the order\'s own number, not the order a COVID entry names first, whether the slug is zero-padded or not and whichever way the title is written')
    one = lambda item: il.list(Fetcher(_Site({il.LIST: _il_list_page({2026: [item]})}), None, nap, 0), today)
    raises(lambda: one(_il_item('Executive Order 2026-05', None, pdf(2026, 5))), 'only a PDF', 'an order after 2020 with only a PDF in the list stops the read, so it is read once its page is up')
    raises(lambda: one(_il_item('Executive Order Number 9', _il_page('number-9'))), 'no one year', 'an old-style entry whose links give no year stops the read')
    raises(lambda: one(_il_item('Order of the Governor', _il_page('x.2026'))), 'not a title this reads', 'an entry with another kind of title stops the read')
    raises(lambda: one(_il_item('Executive Order 2026-05', _il_page('2026-05.2026'), None, others=[_il_page('number-05.2026')])), 'more than one page', 'an entry with two pages that carry its number stops the read')
    expect(all(il.is_heading(h, y, n) for h, y, n in (('Executive Order 2026-08', 2026, 8), ('Executive Order Number 19-1', 2019, 1), ('Executive Order Number 18', 2020, 18), ('EXECUTIVE ORDER NUMBER 2020-03', 2020, 3)))
           and not any(il.is_heading(h, y, n) for h, y, n in (('Executive Order 2026-08', 2026, 9), ('Executive Order Number 19-1', 2020, 1), ('Executive Order 2026-08 is amended', 2026, 8), ('Executive Order', 2026, 8), ('Executive Order Number 8', 2026, 18))),
           'a page may be headed "Executive Order 2026-08", "Executive Order Number 19-1" or "Executive Order Number 18", and only for the order it is')
    def read_il(n, when, title='', **kw):
        s = {'number': n, 'url': 'u'}
        il.read(s, Fetcher(_Site({'u': _il_order_page(n, title, when, plain, **kw)}), None, nap, 0))
        return s
    a, b, c = (read_il('2019-01', 'January 15, 2019', heading='Executive Order Number 19-1'), read_il('2020-18', 'April 1, 2020', heading='Executive Order Number 18'),
               read_il('2022-01', 'January 07, 2022', bracket='(COVID-19 EXECUTIVE ORDER NO. 97)', filed='January 7, 2022', filed_by=True))
    expect((a['date'], a['title']) == ('2019-01-15', '') and (b['date'], b['title']) == ('2020-04-01', '') and (c['date'], c['title'], c['filed']) == ('2022-01-07', '', '2022-01-07'),
           'the first years\' pages are read: the heading "Executive Order Number 19-1", a bare "Executive Order Number 18", a date with a zero in it, the bracketed line of a COVID order (no title) and "Filed by the Secretary of State <date>"')
    expect(read_il('2022-02', 'January 07, 2022', 'A REAL TITLE', bracket='(COVID-19 EXECUTIVE ORDER NO. 98)')['title'] == 'A REAL TITLE', 'a title next to the bracketed line is still the title')
    raises(lambda: read_il('2019-01', 'January 15, 2019', heading='Executive Order Number 19-2'), 'Illinois Executive Order 2019-01', 'a page headed for another order stops the read (the list pointed at the wrong page)')

    # ---- Missouri
    mo = Missouri()
    y26 = _mo_year_page([_mo_entry(2026, '26-01', 'establishes a grade card system.', 'Jan. 13'),
                         _mo_entry(2026, '26-02', 'orders a framework for Artificial Intelligence in state government.', 'Jan. 13', variant='b'),
                         _mo_entry(2026, '26-03', 'extends a state of emergency.', 'Aug.10', note='Rescinded by Executive Order 26-04'),
                         _mo_entry(2026, '26-04', 'rescinds an order.', 'Feb. 2, 2026')])
    got = mo.year(y26, 2026)
    expect([s['number'] for s in got] == ['26-01', '26-02', '26-03', '26-04'] and got[1]['summary'] == 'Gov. Mike Kehoe orders a framework for Artificial Intelligence in state government.',
           'Missouri\'s list is read whichever way a paragraph is marked up, and a <span> that splits "Gov." does not split the word')
    expect([s['date'] for s in got] == ['2026-01-13', '2026-01-13', '2026-08-10', '2026-02-02'] and got[2]['note'] == 'Rescinded by Executive Order 26-04' and got[0]['note'] == '', 'its dates ("Jan. 13", "Aug.10", "Feb. 2, 2026") and its note on how an order ended are read')
    y19 = _mo_year_page([_mo_entry(2019, '19-01', 'transfers a division.', 'Jan. 17')])
    pages = {Missouri.year_url(2019): y19, **{Missouri.year_url(y): _mo_year_page([_mo_entry(y, f'{y % 100}-01', 'orders something.', 'Mar. 1')]) for y in range(2020, 2026)}, Missouri.year_url(2026): y26}
    stubs = mo.list(Fetcher(_Site(pages), None, nap, 0), today)
    expect(len(stubs) == 1 + 6 + 4 and stubs[0]['number'] == '19-01', 'Missouri is read year by year, from 2019 to the year of today')
    no26 = dict(pages)
    del no26[Missouri.year_url(2026)]
    expect(len(mo.list(Fetcher(_Site(no26), None, nap, 0), today)) == 7, 'the current year\'s list not being there yet (January) is not a problem')
    no22 = dict(pages)
    del no22[Missouri.year_url(2022)]
    raises(lambda: mo.list(Fetcher(_Site(no22), None, nap, 0), today), 'is not there', 'an earlier year\'s list missing stops the read')
    gap = dict(pages, **{Missouri.year_url(2026): _mo_year_page([_mo_entry(2026, '26-01', 'a.', 'Jan. 13'), _mo_entry(2026, '26-03', 'b.', 'Jan. 14')])})
    raises(lambda: mo.list(Fetcher(_Site(gap), None, nap, 0), today), 'no Executive Order 26-02', 'a gap in Missouri\'s numbers (this tool missed an order) stops the read')
    raises(lambda: mo.year(_mo_year_page([_mo_entry(2026, '26-01', 'a.', 'Jan. 13').replace('(Jan. 13)', '(sometime)')]), 2026), 'gives no date', 'a Missouri entry with no date stops the read')
    raises(lambda: mo.year('<html>nothing</html>', 2026), 'navcontainer', 'a Missouri page without its list stops the read')
    for layout in ('one', 'two', 'eo'):
        s = {'number': '26-02', 'url': 'u'}
        mo.read(s, Fetcher(_Site({'u': _mo_order_page('26-02', ai_body, layout)}), None, nap, 0))
        expect(rule.mentions(s['text']) == rule.mentions('\n'.join(ai_body)) and 'sos.mo.gov' not in s['text'] and 'ATTEST' in s['text'], f'a Missouri order page ("{layout}" heading) is the order up to its signatures, and not the menu before it or the footer after it')
    raises(lambda: mo.read({'number': '26-02', 'url': 'u'}, Fetcher(_Site({'u': _mo_order_page('26-02', ai_body, 'none')}), None, nap, 0)), 'no "EXECUTIVE ORDER 26-02" heading', 'a Missouri order page with no heading stops the read')
    row = mo.row(got[2], False, 0)
    expect(row['outcome'] == 'Rescinded by Executive Order 26-04' and mo.row(got[0], False, 0)['outcome'] == NO_REVOCATION and row['title'] == 'Executive Order 26-03' and row['what'] == got[2]['summary'],
           'a Missouri row: the number as its title, the Secretary of State\'s description, and the status as the state\'s list notes it ("No revocation recorded" when it notes none)')

    # ---- New York
    ny = NewYork()
    lp = _ny_list_page([('no-66-x', 'No. 66: Declaring a Disaster Emergency', 'Nov 25, 2026', 'Declares an emergency.'), ('no-651-x', 'No. 65.1: Extending the Emergency', 'Nov 4, 2026', ''),
                        ('no-47-25-x', 'Executive Order 47.25: Continuing a Disaster Emergency', 'Dec 3, 2026', 'Continues it.')])
    got = ny.page(lp)
    expect([(s['number'], s['date'], s['title']) for s in got] == [('66', '2026-11-25', 'Declaring a Disaster Emergency'), ('65.1', '2026-11-04', 'Extending the Emergency'), ('47.25', '2026-12-03', 'Continuing a Disaster Emergency')]
           and got[0]['url'] == 'https://www.governor.ny.gov/executive-order/no-66-x', 'New York\'s list gives each order\'s number (65.1 and 47.25 are extensions), title, date and link')
    expect(got[0]['summary'] == 'Declares an emergency.' and got[1]['summary'] == '', 'and the Governor\'s own summary when there is one')
    raises(lambda: ny.page(lp.replace('Nov 25, 2026', 'sometime')), 'no title link or no date', 'a New York order with a date that is not one stops the read')
    raises(lambda: ny.page(lp.replace('No. 66: Declaring a Disaster Emergency', 'Something else')), 'no number, title or date', 'a New York title with no number stops the read')
    pages = {NewYork.LIST.format(0): lp, NewYork.LIST.format(1): _ny_list_page([('no-1-x', 'No. 1: First', 'Aug 24, 2021', 'First.')]), NewYork.LIST.format(2): _ny_list_page([])}
    stubs = ny.list(Fetcher(_Site(pages), None, nap, 0), today)
    expect(len(stubs) == 4 and max(stubs, key=ny.key)['number'] == '47.25', 'New York\'s pages are read until one is empty, and the newest order is the newest by date (an extension, 47.25), not the highest number')
    for heading, ending, why in (('E X E C U T I V E O R D E R', None, 'a spaced-out heading'), ('', None, 'no heading (it starts at its first WHEREAS)'), ('EXECUTIVE ORDER', '<p>G I V E N\xad\xad under my hand</p>', 'a signing line only')):
        paragraphs = (['WHEREAS, the State has a need.'] if not heading else []) + ai_body
        kw = {'heading': heading}
        if ending:
            kw['ending'] = ending
        s = {'number': '66', 'url': 'u'}
        ny.read(s, Fetcher(_Site({'u': _ny_order_page(paragraphs, **kw)}), None, nap, 0))
        expect(rule.mentions(s['text']) == rule.mentions('\n'.join(ai_body)) and 'BY THE GOVERNOR' not in s['text'], f'a New York order page with {why} is read up to where the signing begins, and not the footer')
    raises(lambda: ny.read({'number': '66', 'url': 'u'}, Fetcher(_Site({'u': _ny_order_page(plain, ending='')}), None, nap, 0)), 'no "G I V E N', 'a New York order page with no end to find stops the read')
    raises(lambda: ny.read({'number': '66', 'url': 'u'}, Fetcher(_Site({'u': '<html><p>nothing</p></html>'}), None, nap, 0)), 'no "EXECUTIVE ORDER" heading', 'a New York order page with no start to find stops the read')
    row = ny.row(got[1], False, 0)
    expect(row['title'] == 'Executive Order 65.1: Extending the Emergency' and row['what'] == "On the Governor's list of executive orders." and ny.row(got[0], False, 0)['what'] == 'Declares an emergency.' and row['outcome'] == NO_STATUS, 'a New York row: number and title, the Governor\'s summary (or where it is listed), no status published')

    # ---- California
    ca = California()
    ai_html = '<p>Governor Newsom signed an executive order on artificial intelligence (AI). The AI order sets up AI safeguards.</p><a href="https://www.gov.ca.gov/wp-content/uploads/2026/09/FINAL-N-9-26-AI-EO.pdf">order</a>'
    posts_c = [_ca_post(1, '2026-09-18', 'Governor Newsom issues executive order on artificial intelligence and the future of work', ai_html, [17, 27], divi=True),
               _ca_post(2, '2026-08-01', 'Governor Newsom signs executive order to support fire recovery', '<p>An executive order for wildfire recovery.</p><a href="a.pdf">x</a><a href="b.pdf">y</a>', [27]),
               _ca_post(3, '2026-07-01', 'Governor Newsom signs legislation 7.1.2026', '<p>Bills about AI and AI and AI were signed.</p>', [27]),
               _ca_post(4, '2026-06-01', 'Governor Newsom proclaims a state of emergency', '<p>He also signed an executive order.</p>', [27])]
    posts_t = [posts_c[0], posts_c[1],
               _ca_post(5, '2023-09-06', 'Governor Newsom Signs Executive Order to Prepare California for the Progress of Artificial Intelligence', '<p>Governor Newsom issued an executive order.</p>', [17, 188]),
               _ca_post(6, '2025-12-11', 'Trump' + chr(0x2019) + 's AI executive order advances corruption, not innovation', '<p>' + 'AI ' * 30 + '</p>', [184, 17]),
               _ca_post(7, '2025-01-20', "Governor Newsom issues statement on President Trump's executive order", '<p>A statement.</p>', [17]),
               _ca_post(8, '2023-08-30', 'TOMORROW: In Yolo County, Governor Newsom to Sign Executive Order to prepare students', '<p>A preview.</p>', [22]),
               _ca_post(9, '2026-09-23', 'Governor Newsom announces experts to deliver on his AI executive order', '<p>' + 'AI ' * 30 + '</p>', [17, 188])]
    site = _ca_site(posts_c, posts_t)
    stubs = ca.list(Fetcher(site, None, nap, 0), today)
    got = {s['id']: s for s in stubs}
    expect(sorted(got) == [1, 2, 4, 5], 'California: a release counts when its title says the Governor signed or issued an executive order, or when it is filed under Executive orders and its text names one; a statement on the President\'s order, a preview, a follow-up and a legislation roundup do not')
    expect(got[5]['in_category'] is False, 'and a release found only by its title (the 2023 order on AI is one) counts')
    expect(rule.mentions(got[1]['text']) == rule.mentions('Governor Newsom signed an executive order on artificial intelligence (AI). The AI order sets up AI safeguards.') and rule.mentions(got[1]['text']) < 12,
           'the "Recent news" sidebar of the 2023-on layout is cut off before AI is counted (it names AI twelve times in this canned page)')
    expect(got[1]['number'] == 'N-9-26' and got[2]['number'] is None and got[2]['pdf'] and not got[5]['pdf'], 'the order\'s number is the one the release links, only when there is exactly one; whether the order is linked as a PDF is noted')
    row = ca.row(got[1], True, 8)
    expect(row['title'] == 'Executive Order N-9-26: Governor Newsom issues executive order on artificial intelligence and the future of work' and row['what'] == 'Press release of September 18, 2026, with the order as a PDF.' and row['id'] == 'eo-ca-1' and row['outcome'] == NO_STATUS
           and ca.row(got[5], True, 17)['title'].startswith('Governor Newsom Signs') and ca.row(got[5], True, 17)['what'] == 'Press release of September 6, 2023.', 'a California row says it is a press release, and links to it')
    two = _ca_post(10, '2026-05-01', 'Governor Newsom signs executive order on X', '<a href="N-1-26.pdf">a</a><a href="N-2-26.pdf">b</a>', [27])
    expect(ca.list(Fetcher(_ca_site([two], []), None, nap, 0), today)[0]['number'] is None, 'a release that links two orders has no number')
    raises(lambda: ca.list(Fetcher(_ca_site([_ca_post(11, '2026-05-01', 'Governor Newsom signs executive order on X', '<div class="et_pb_section"><p>no sidebar marker</p></div>', [27])], []), None, nap, 0), today), 'sidebar', 'a release in the Divi layout with no "Recent news" marker stops the read')
    raises(lambda: ca.list(Fetcher(_ca_site([], [_ca_post(12, '2026-05-01', 'Governor Newsom announces a plan', '<p>x</p>', [17])]), None, nap, 0), today), 'limits the search to titles', 'a title search that returns a title without "executive order" in it stops the read')
    raises(lambda: ca.list(Fetcher(_Site({ca.url('category', 1): 'not json'}), None, nap, 0), today), 'did not send JSON', 'a reply that is not JSON stops the read')
    saved = California.PER_PAGE
    try:
        California.PER_PAGE = 2
        paged = _ca_site([_ca_post(20 + i, f'2026-0{i + 1}-01', 'Governor Newsom signs executive order number ' + str(i), '<p>x</p>', [27]) for i in range(4)], [], per_page=2)
        expect(len(California().list(Fetcher(paged, None, nap, 0), today)) == 4 and len(paged.asked('categories=27')) == 3, 'a long list is read page by page until a short page, and a page past the end (a 400) ends it')
    finally:
        California.PER_PAGE = saved

    # ---- reading a state over time
    def il_site(orders, extra=None):
        years = {}
        for n in sorted(orders, reverse=True):
            years.setdefault(int(n[:4]), []).append(n)
        pages = {il.LIST: _il_list_page(years)}
        for n, (title, when, body) in orders.items():
            pages[f'https://www.illinois.gov/government/executive-orders/executive-order.executive-order-{n}.{n[:4]}.html'] = _il_order_page(n, title, when, body)
        pages.update(extra or {})
        return _Site(pages)
    first = {'2026-01': ('', 'January 5, 2026', plain), '2026-02': ('CREATING THE AI TASK FORCE', 'March 3, 2026', ai_body)}
    site = il_site(first)
    rec, rows = read_state('IL', None, [], rule, site, sleep=nap, pause=0, out=lambda s: None, today=today)
    expect(rec['orders'] == 2 and rec['from'] == '2026-01-05' and rec['latest'] == {'number': '2026-02', 'date': '2026-03-03'} and [r['id'] for r in rows] == ['eo-il-2026-02'] and len(site.hits) == 3,
           'a first read of a state reads its list and every order, and keeps the rows of the orders the rule lists, with how far it read')
    second = dict(first, **{'2026-03': ('', 'April 7, 2026', plain), '2026-04': ('AI IN THE STATE', 'May 1, 2026', plain)})
    site = il_site(second)
    rec2, rows2 = read_state('IL', rec, rows, rule, site, sleep=nap, pause=0, out=lambda s: None, today=today)
    expect(len(site.hits) == 3 and len(site.asked('2026-03')) == 1 and len(site.asked('2026-04')) == 1 and not site.asked('2026-01.2026') and rec2['orders'] == 4 and rec2['latest'] == {'number': '2026-04', 'date': '2026-05-01'}
           and [r['id'] for r in rows2] == ['eo-il-2026-04', 'eo-il-2026-02'], 'a later read asks for the list and only the two new orders\' pages, keeps the row it already had, and adds the new one that the rule lists')
    site = il_site(second)
    rec3, rows3 = read_state('IL', rec2, rows2, rule, site, sleep=nap, pause=0, out=lambda s: None, today=today)
    expect(len(site.hits) == 1 and (rec3, rows3) == (rec2, rows2), 'a read with nothing new asks for the list alone, and changes nothing')
    partial = {k: v for k, v in second.items() if k != '2026-03'}
    recp, rowsp = read_state('IL', rec, rows, rule, il_site(partial), sleep=nap, pause=0, out=lambda s: None, today=today)
    site = il_site(second)
    recq, rowsq = read_state('IL', recp, rowsp, rule, site, sleep=nap, pause=0, out=lambda s: None, today=today)
    expect(recp['orders'] == 3 and recq['orders'] == 4 and len(site.hits) == 1 + 4 and [r['id'] for r in rowsq] == ['eo-il-2026-04', 'eo-il-2026-02'],
           'an order that appears in the list below the newest one the last read counted (an earlier number it had missed) makes the read start again from the beginning')
    raises(lambda: read_state('IL', rec2, rows2, rule, il_site(first), sleep=nap, pause=0, out=lambda s: None, today=today), 'fewer than the 4', 'a list shorter than the last read counted (an order vanished) stops the read, keeping what the file had')
    site = il_site(second)
    expect(read_state('IL', rec2, rows2, rule, site, full=True, sleep=nap, pause=0, out=lambda s: None, today=today) == (rec2, rows2) and len(site.hits) == 1 + 4, '--full reads every order again, and finds the same')
    raises(lambda: read_state('IL', None, [], rule, il_site(second, {il.LIST: '<html></html>'}), sleep=nap, pause=0, out=lambda s: None, today=today), 'no executive order was found', 'a state whose list has changed shape stops its read')
    with tempfile.TemporaryDirectory() as tmp:
        site = il_site(first)
        read_state('IL', None, [], rule, site, cache=tmp, sleep=nap, pause=0, out=lambda s: None, today=today)
        site = il_site(first)
        read_state('IL', None, [], rule, site, cache=tmp, full=True, sleep=nap, pause=0, out=lambda s: None, today=today)
        expect(len(site.hits) == 1, 'with a cache folder a second full read asks for the list alone')
    # Missouri: its list is the status, and is read afresh each time
    mo_pages = {Missouri.year_url(y): _mo_year_page([_mo_entry(y, f'{y % 100}-01', 'orders something.', 'Mar. 1')]) for y in range(2019, 2026)}
    mo_pages[Missouri.year_url(2026)] = _mo_year_page([_mo_entry(2026, '26-01', 'orders a framework for Artificial Intelligence in state government.', 'Jan. 13'), _mo_entry(2026, '26-02', 'orders a thing.', 'Jan. 20')])
    for y in range(2019, 2027):
        for n in range(1, 3):
            nn = f'{y % 100}-{n:02d}'
            mo_pages[f'https://www.sos.mo.gov/library/reference/orders/{y}/eo{n}'] = _mo_order_page(nn, ai_body if nn == '26-01' else plain)
    site = _Site(mo_pages)
    mrec, mrows = read_state('MO', None, [], rule, site, sleep=nap, pause=0, out=lambda s: None, today=today)
    expect(mrec['orders'] == 9 and [r['id'] for r in mrows] == ['eo-mo-26-01'] and len(site.hits) == 8 + 9 and mrec['from'] == '2019-03-01' and mrec['latest'] == {'number': '26-02', 'date': '2026-01-20'},
           'a first read of Missouri reads each year\'s list and every order, and lists the one that names AI in its description')
    mo_pages2 = dict(mo_pages)
    mo_pages2[Missouri.year_url(2026)] = _mo_year_page([_mo_entry(2026, '26-01', 'orders a framework for Artificial Intelligence in state government.', 'Jan. 13', note='Rescinded by Executive Order 26-02'), _mo_entry(2026, '26-02', 'orders a thing.', 'Jan. 20')])
    site = _Site(mo_pages2)
    mrec2, mrows2 = read_state('MO', mrec, mrows, rule, site, sleep=nap, pause=0, out=lambda s: None, today=today)
    expect(mrows[0]['outcome'] == NO_REVOCATION and mrows2[0]['outcome'] == 'Rescinded by Executive Order 26-02' and len(site.hits) == 8 and mrows2[0]['mentions'] == mrows[0]['mentions'],
           'Missouri\'s lists are read again every time, so a note that an order ended shows at once without reading the order again, and the count the first read made is kept')
    # New York: by date, so an extension dated later is new
    ny_rows = [('no-66-x', 'No. 66: Declaring a Disaster Emergency', 'Nov 25, 2026', 'Declares.'), ('no-1-x', 'No. 1: First Order', 'Aug 24, 2021', 'First.')]
    def ny_site(rows):
        pages = {NewYork.LIST.format(0): _ny_list_page(rows), NewYork.LIST.format(1): _ny_list_page([])}
        for slug, title, when, summary in rows:
            pages[f'https://www.governor.ny.gov/executive-order/{slug}'] = _ny_order_page(plain)
        return _Site(pages)
    nrec, nrows = read_state('NY', None, [], rule, ny_site(ny_rows), sleep=nap, pause=0, out=lambda s: None, today=today)
    ny_rows2 = [('no-47-26-x', 'No. 47.26: Continuing a Disaster Emergency', 'Dec 10, 2026', 'Continues.')] + ny_rows
    site = ny_site(ny_rows2)
    nrec2, nrows2 = read_state('NY', nrec, nrows, rule, site, sleep=nap, pause=0, out=lambda s: None, today=today)
    expect(nrec['latest'] == {'number': '66', 'date': '2026-11-25'} and nrec2['latest'] == {'number': '47.26', 'date': '2026-12-10'} and len(site.hits) == 3 and nrec2['orders'] == 3,
           'an extension order dated after the last one read is new, though its number (47.26) is lower than the last order\'s (66)')
    # California: nothing is kept between reads, because the list carries the text
    crec, crows = read_state('CA', None, [], rule, _ca_site(posts_c, posts_t), sleep=nap, pause=0, out=lambda s: None, today=today)
    expect(crec['orders'] == 4 and crec['latest'] == {'number': None, 'date': '2026-09-18'} and crec['from'] == '2023-09-06' and [r['id'] for r in crows] == ['eo-ca-1', 'eo-ca-5'], 'California is read in full each time, and the rule lists the two releases about AI')

    # ---- the file's own checks
    states = [crec, rec2, mrec, nrec]
    rows_all = crows + rows2 + mrows + nrows
    expect(states_problems(states, rows_all, rule) == [], 'the records and rows these reads wrote pass the checks')
    expect(any('keys' in p for p in states_problems([dict(crec, extra=1)] + states[1:], rows_all, rule)), 'a state record with a key of its own fails')
    expect(any('`how`' in p for p in states_problems([dict(crec, how='something else')] + states[1:], rows_all, rule)), 'a state record whose wording is not what this tool writes (a hand edit) fails')
    expect(any('order' in p and 'states' in p for p in states_problems(states[::-1], rows_all, rule)), 'the states out of order fail')
    expect(any('does not say was read' in p for p in states_problems(states[1:], rows_all, rule)), 'a row for a state the record does not list fails')
    expect(any('keys' in p for p in states_problems(states, [dict(rows_all[0], extra=1)] + rows_all[1:], rule)), 'a row with a key of its own fails')
    expect(any('should not be listed' in p for p in states_problems(states, [dict(rows_all[0], inTitle=False, mentions=rule.threshold - 1)] + rows_all[1:], rule)), 'a row the rule would not list fails')
    expect(any('publishes no status' in p for p in states_problems(states, [dict(rows_all[0], outcome='In effect')] + rows_all[1:], rule)), 'a status Illinois, New York or California do not publish fails')
    expect(any('link' in p for p in states_problems(states, [dict(rows_all[0], url='https://example.org/x')] + rows_all[1:], rule)), 'a link that is not the state\'s own fails')
    expect(any('descending' in p for p in states_problems(states, [crows[1], crows[0]] + rows_all[2:], rule)), 'rows out of date order fail')
    expect(any('twice' in p or 'group' in p for p in states_problems(states, rows_all + [dict(rows_all[0])], rule)), 'a row twice fails')
    expect(any('on or after' in p for p in states_problems(states, [dict(rows_all[0], date='2018-01-01')] + rows_all[1:], rule)), 'a row dated before 2019 fails')
    expect(any('outside' in p for p in states_problems(states, [dict(rows_all[0], date='2020-01-01')] + rows_all[1:], rule)), 'a row dated before the state\'s first read fails')
    expect(any('latest' in p for p in states_problems([dict(crec, latest={'number': 'N-1-26', 'date': '2026-09-18'})] + states[1:], rows_all, rule)), 'a California record with an order number as its latest fails (it has none)')
    expect(any('latest' in p for p in states_problems([crec] + [dict(rec2, latest={'number': None, 'date': '2026-05-01'})] + states[2:], rows_all, rule)), 'an Illinois record without an order number as its latest fails')
    expect(all(r['judged'] == 'text' for r in states) and list(crec) == STATE_KEYS, 'the four first states are judged by text, and the record says so')
    expect(any('judged' in p for p in states_problems([dict(crec, judged='title')] + states[1:], rows_all, rule)), 'a record that says it was judged some other way than the reader judges it fails')

    # ---- what a host's robots.txt asks of the client: refuse, wait, and fail closed
    def robots_site(txt=None, error=None):
        pages = {'https://example.test/robots.txt': txt if error is None else Exception(error), 'https://example.test/list': 'the list', 'https://example.test/private/x': 'secret'}
        return _Site({k: v for k, v in pages.items() if v is not None})
    site = robots_site('User-agent: *\nDisallow: /private/\nCrawl-delay: 7\n')
    naps = []
    f = Fetcher(site, sleep=naps.append, pause=1.5)
    expect(f.fresh('https://example.test/list') == 'the list' and f.fresh('https://example.test/list') == 'the list' and site.robots == ['https://example.test/robots.txt'], 'a host\'s robots.txt is read once, before the first page')
    expect(naps == [1.5, 7.0, 7.0], 'and a Crawl-delay longer than the pause is what is waited after each page (the robots.txt itself is followed by the ordinary pause)')
    raises(lambda: f.fresh('https://example.test/private/x'), 'robots.txt asks that', 'a page the robots.txt asks not to be read is not read')
    expect(site.asked('private') == [], 'and is not even asked for')
    slow = Fetcher(robots_site('User-agent: *\nCrawl-delay: 600\n'), sleep=naps.append)
    slow.fresh('https://example.test/list')
    expect(slow.delay == {'example.test': Fetcher.MAX_DELAY}, 'a Crawl-delay is waited out only up to MAX_DELAY seconds')
    raises(lambda: Fetcher(robots_site('User-agent: executive-orders-sync\nDisallow: /\n'), sleep=naps.append).fresh('https://example.test/list'), 'robots.txt asks that', 'a robots.txt that closes the site to this client closes it')
    raises(lambda: Fetcher(robots_site('User-agent: executive-orders-sync\nDisallow: /\n'), sleep=naps.append).fresh_or_none('https://example.test/list'), 'robots.txt asks that', 'a robots.txt that closes the site to this client closes it, and fresh_or_none does not take that for a missing page')
    expect(Fetcher(robots_site(error='https://example.test/robots.txt: HTTP 403'), sleep=naps.append).fresh('https://example.test/list') == 'the list', 'a robots.txt that answers 403 puts no limit on the site (RFC 9309: unavailable)')
    expect(Fetcher(robots_site(None), sleep=naps.append).fresh('https://example.test/list') == 'the list', 'a robots.txt that is not there puts no limit on the site')
    raises(lambda: Fetcher(robots_site(error='gave up after 6 tries (HTTP 503)'), sleep=naps.append).fresh('https://example.test/list'), 'cannot be read', 'a robots.txt that cannot be read at all stops the state until it can be')
    raises(lambda: Fetcher(robots_site(error='https://example.test/robots.txt: HTTP 429'), sleep=naps.append).fresh('https://example.test/list'), 'cannot be read', 'a robots.txt that keeps saying 429 is not a missing one')
    expect(Fetcher(robots_site('User-agent: *\nDisallow: /\n'), sleep=naps.append, robots=False).fresh('https://example.test/list') == 'the list', 'robots=False is for the tests that do not look at it')
    quirky = robots_site('﻿# a byte-order mark first, and an empty line after the User-agent line\nUser-agent: *\n\nDisallow: /private/\n\nUser-agent: other-bot\nDisallow: /list\n')
    raises(lambda: Fetcher(quirky, sleep=naps.append).fresh('https://example.test/private/x'), 'robots.txt asks that', 'a robots.txt with a byte-order mark and an empty line after its User-agent line still closes what it says (Python\'s parser alone would read it as open)')
    expect(Fetcher(quirky, sleep=naps.append).fresh('https://example.test/list') == 'the list' and quirky.asked('private') == [], 'and leaves open what it does not, and another bot\'s group does not bind this client')

    # ---- a state judged by title: no count, said so, and the checks know
    class Fake(Reader):
        code, name, source, unit, judged = 'ZZ', 'Zedland', 'governor.zedland.test', 'orders', 'title'
        how, stateless = 'read from a canned list; the orders are PDFs, so each is judged by its title alone', True
        url_re, id_re = re.compile(r'^https://governor\.zedland\.test/\S+\.pdf$'), re.compile(r'^eo-zz-(\d+)$')

        def list(self, fetch, today):
            return [{'number': '2', 'date': '2026-02-02', 'title': 'Responsible Use of Artificial Intelligence', 'url': 'https://governor.zedland.test/eo2.pdf'},
                    {'number': '1', 'date': '2026-01-05', 'title': 'Snow Emergency', 'url': 'https://governor.zedland.test/eo1.pdf'}]

        def key(self, s):
            return (s['date'], int(s['number']))

        def row_id(self, s):
            return f'eo-zz-{s["number"]}'

        def read(self, s, fetch):
            s['text'] = None

        def rule_title(self, s):
            return s['title']

        def row(self, s, in_title, mentions):
            return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'ZZ', 'body': 'Governor of Zedland', 'date': s['date'], 'title': f'Executive Order {s["number"]}: {s["title"]}',
                    'what': ('On the Governor\'s list. ' + TITLE_ONLY) if mentions is None else 'On the Governor\'s list.', 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': mentions}
    saved = (dict(READERS), dict(URLS), dict(IDS), list(ORDER))
    try:
        register(Fake())
        expect(ORDER == sorted(ORDER, key=lambda c: READERS[c].name) and 'ZZ' in ORDER and ORDER[-1] == 'ZZ', 'a registered reader is in ORDER, which stays by the states\' names')
        zrec, zrows = read_state('ZZ', None, [], rule, _Site(), sleep=nap, pause=0, out=lambda s: None, today=today)
        expect([r['id'] for r in zrows] == ['eo-zz-2'] and zrows[0]['mentions'] is None and zrows[0]['inTitle'] is True and zrows[0]['what'].endswith(TITLE_ONLY), 'a title that names AI lists the order with no count, and the row says it was judged by title alone')
        expect(zrec['judged'] == 'title' and zrec['orders'] == 2 and zrec['latest'] == {'number': '2', 'date': '2026-02-02'} and zrec['from'] == '2026-01-05', 'the record says how the state was judged, and counts every order, listed or not')
        expect(states_problems([zrec], zrows, rule) == [], 'a state judged by title, with a row with no count, passes the checks')
        expect(any('null' in p for p in states_problems([zrec], [dict(zrows[0], inTitle=False)], rule)), 'a row with no count whose title does not name AI fails: it would not be listed')
        expect(any('must end' in p for p in states_problems([zrec], [dict(zrows[0], what='On the Governor\'s list.')], rule)), 'a row with no count that does not say so fails')
        expect(any('title alone' in p for p in states_problems([zrec], [dict(zrows[0], mentions=12)], rule)), 'a row that says it was judged by title alone but has a count fails')
        expect(any('null' in p for p in states_problems([dict(crec)], [dict(crows[0], mentions=None, what='x ' + TITLE_ONLY)], rule)), 'a state judged by text has no row with a null count')
        expect(any('link' in p for p in states_problems([zrec], [dict(zrows[0], url='https://example.org/eo2.pdf')], rule)), 'a link that is not the state\'s own fails, for a registered reader as for the first four')
        expect(any('descending' in p or 'order' in p for p in states_problems([zrec, crec], zrows + crows, rule)), 'states out of the order of their names fail, a registered reader included')
    finally:
        READERS.clear(); READERS.update(saved[0]); URLS.clear(); URLS.update(saved[1]); IDS.clear(); IDS.update(saved[2]); ORDER[:] = saved[3]

    # ---- the fifteen readers added later, each against its own canned pages (tools/state_readers_tests.py)
    import state_readers_tests
    n_more, bad_more = state_readers_tests.selftest(rule)
    return len(results) + n_more, [what for ok, what in results if not ok] + bad_more


def canned_world():
    """A small, consistent world of canned pages for all four states, for tools/orders.py's test of a whole build: {url: text}. Illinois 2026-02 and Missouri 26-01 are about AI, so each lists a row;
    California's list has the two releases about AI (one found only by its title) and one about fires; New York's two orders are not about AI. Dated for `today` = December 4, 2026."""
    ai = ['Artificial intelligence (AI) is changing how the State works, and the AI task force shall report on AI. ' * 2, FILL]
    pages = {Illinois.LIST: _il_list_page({2026: ['2026-02', '2026-01']})}
    pages['https://www.illinois.gov/government/executive-orders/executive-order.executive-order-2026-02.2026.html'] = _il_order_page('2026-02', 'CREATING THE AI TASK FORCE', 'March 3, 2026', ai, filed='March 4, 2026')
    pages['https://www.illinois.gov/government/executive-orders/executive-order.executive-order-2026-01.2026.html'] = _il_order_page('2026-01', 'A PLAIN ORDER', 'January 5, 2026', [FILL * 2])
    for y in range(2019, 2027):
        entries = [_mo_entry(y, f'{y % 100}-01', 'orders a framework for Artificial Intelligence in state government.' if y == 2026 else 'orders something.', 'Jan. 13')]
        if y == 2026:
            entries.append(_mo_entry(y, '26-02', 'orders a thing.', 'Feb. 2', variant='b'))
        pages[Missouri.year_url(y)] = _mo_year_page(entries)
        for i in range(1, len(entries) + 1):
            pages[f'https://www.sos.mo.gov/library/reference/orders/{y}/eo{i}'] = _mo_order_page(f'{y % 100}-{i:02d}', ai if (y, i) == (2026, 1) else [FILL * 2])
    rows = [('no-66-x', 'No. 66: Declaring a Disaster Emergency', 'Nov 25, 2026', 'Declares an emergency.'), ('no-1-x', 'No. 1: First Order', 'Aug 24, 2021', 'The first order.')]
    pages[NewYork.LIST.format(0)] = _ny_list_page(rows)
    pages[NewYork.LIST.format(1)] = _ny_list_page([])
    for slug, _, _, _ in rows:
        pages[f'https://www.governor.ny.gov/executive-order/{slug}'] = _ny_order_page([FILL * 2])
    fire = _ca_post(2, '2026-08-01', 'Governor Newsom signs executive order to support fire recovery', '<p>An executive order for wildfire recovery.</p>', [27])
    ai_post = _ca_post(1, '2026-09-18', 'Governor Newsom issues executive order on artificial intelligence', '<p>An executive order on AI.</p><a href="N-9-26.pdf">order</a>', [17, 27], divi=True)
    old_post = _ca_post(5, '2023-09-06', 'Governor Newsom Signs Executive Order to Prepare California for the Progress of Artificial Intelligence', '<p>Governor Newsom issued an executive order.</p>', [17, 188])
    pages.update(_ca_site([ai_post, fire], [ai_post, fire, old_post]).pages)
    return pages
