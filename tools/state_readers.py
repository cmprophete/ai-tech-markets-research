#!/usr/bin/env python3
"""state_readers.py -- the readers added to tools/state_orders.py on 2026-12-04 (the owner: "Build the 16", after a survey of the other 46 states' pages): Alabama, Alaska, Arizona, Arkansas, Louisiana, Maine, Maryland, Michigan, New Jersey, North Carolina, Utah, Vermont, Virginia, Washington and Wisconsin.
A library with no command line of its own: tools/state_orders.py imports it, once, after everything it needs is defined, and each reader registers itself there with `register`. Import
tools/state_orders.py, never this file.

Every reader follows the contract in the docstring of `Reader` in tools/state_orders.py, is read by the same `read_state`, is checked by the same `states_problems`, and fails closed the same way: a page
it does not recognise raises Problem, and tools/orders.py keeps that state's last good read. What each state's pages give, and what they do not, is in the docstring of its reader. No reader reads a PDF:
where an order is only a PDF the rule runs on its title alone (`judged` is 'title', or 'both' for a state with some orders that have a page of text), `mentions` is null, and the row says so.
"""
import datetime  # noqa: F401
import html as htmllib  # noqa: F401
import json  # noqa: F401
import re  # noqa: F401
import urllib.parse  # noqa: F401
import urllib  # noqa: F401

from state_orders import (FROM, ISO, NO_STATUS, TITLE_ONLY, Problem, Reader, body_text, clean, cut_at, iso_date, long_date, need, number_tuple, register, strip_tags, unshout)  # noqa: F401

# ───────────────────────────── Alabama ─────────────────────────────
class Alabama(Reader):
    """Alabama: the Governor's "Executive Orders" category on governor.alabama.gov, a WordPress archive of ten entries to a page ("Page 1 of 5"). Each order is only a PDF and its own page is a stub (a
    number, a date, a link to the PDF), so no order page is ever fetched and the rule runs on the short title the LIST gives each order. That is why the list is read as HTML and not through the site's
    open WordPress API, which would be one request instead of five: the API's title is only "Executive Order 738" and its excerpt "Download", the short title is not in it, and the PDF's file name
    ("EO 741 - RHTAG") is no stand-in. Governor Ivey has served since April 2017, so this one list holds every order since 2019 (32 of its 48 entries; the older ones are not read).
    An entry's title is the order's number ("Executive Order 746", "EXECUTIVE ORDER NO. 718", "Amendment No. 1 to Executive Order 709"). Under it the first <p class="excerpt"> is the short title; the
    second is a label ("Download", "Link"), or nothing in the older entries, or, for Executive Order 735 alone, where the first is empty, the short title run into a label the theme cut short.
    An amendment is an entry of its own and a row of its own. One entry (2021-01-19) is titled "Executive Order 583" but its short title starts "Amendment 4:": it amends an older order, so it
    is read as Amendment 4 to Order 583, which keeps the number the state shows and cannot share an id with another amendment posted the same way. The date is the day the entry was posted (the site's own
    day, whatever the hour), which the survey found equal to the day signed for the two orders it opened (738 and 746) and did not check for the others: the order's own date is inside its PDF.
    No status is published. An order whose short title the list does not give whole stops the read, because the rule cannot be run on part of a title."""
    code, name, source, unit, numbered = 'AL', 'Alabama', 'governor.alabama.gov', 'orders', True
    how = "read from the Governor's list of executive orders on governor.alabama.gov, each judged by the short title the list gives it, because the orders themselves are PDFs"
    judged, stateless = 'title', True
    url_re = re.compile(r'^https://governor\.alabama\.gov/newsroom/\d{4}/\d{2}/\S+/$')
    id_re = re.compile(r'^eo-al-(\d+(?:-amendment-\d+)?)$')
    LIST = 'https://governor.alabama.gov/newsroom/category/executive-orders/'
    MAX_PAGES = 40
    ELLIPSIS = chr(0x2026)
    ARTICLE = re.compile(r'<article\b([^>]*)>(.*?)</article>', re.S)
    TIME = re.compile(r'<time\b[^>]*\bdatetime="([^"]+)"[^>]*>', re.S)
    TITLE = re.compile(r'<h2 class="story-title">\s*<a href="([^"]+)"[^>]*>(.*?)</a>', re.S)
    EXCERPT = re.compile(r'<p class="excerpt">(.*?)</p>', re.S)
    PAGES = re.compile(r"<span class='pages'>Page (\d+) of (\d+)</span>")
    NO = r'(?:(?:No\.?|Number)\s*)?'
    PLAIN = re.compile(r'^Executive\s+Order\s+' + NO + r'(\d+)$', re.I)
    AMENDMENT = re.compile(r'^Amendment\s+' + NO + r'(\d+)\s+to\s+Executive\s+Order\s+' + NO + r'(\d+)$', re.I)
    AMENDS = re.compile(r'^Amendment\s+' + NO + r'(\d+)\s*:', re.I)
    LABELS = ('download', 'link')         # what the second excerpt says when it is only a label ("Link" is the one on Executive Order 746)
    CUT = re.compile(r'^(.+?)\s+(\w+?)(?:' + ELLIPSIS + r'|\.\.\.)$')
    RUN_ON = re.compile(r'^(.+?)\s+(?:Download|Link)$', re.I)

    def url(self, page):
        return self.LIST if page == 1 else f'{self.LIST}page/{page}/'

    def entries_of(self, src, url):
        """The entries of one page of the list: post id, day posted, link, the number title and the excerpts. Only an <article> filed under the category counts, so an <article> in a sidebar or a
        footer does not. The day is the first ten characters of the entry's own time stamp ("2024-02-08T13:42:22-06:00"): the site's own day, which is the day the order shows, where a conversion to
        UTC would move an evening post to the next day."""
        out = []
        for attrs, body in self.ARTICLE.findall(src):
            pid = re.search(r'\bid="post-(\d+)"', attrs)
            if not pid or 'category-executive-orders' not in attrs:
                continue
            t, h = self.TIME.search(body), self.TITLE.search(body)
            d = re.match(r'(\d{4}-\d{2}-\d{2})T\d{2}:\d{2}', t.group(1)) if t else None
            try:
                if not (h and d):
                    raise ValueError
                datetime.date.fromisoformat(d.group(1))
            except ValueError:
                raise Problem(f'Alabama: post {pid.group(1)} in {url} has no date or no title link where this looks for them')
            out.append({'post': int(pid.group(1)), 'date': d.group(1), 'url': h.group(1), 'name': clean(h.group(2)), 'excerpts': [clean(x) for x in self.EXCERPT.findall(body)]})
        return out

    def short_title(self, e):
        """The order's short title, or '' when the list has none whole. It is the first excerpt. Where that is empty (Executive Order 735, whose title the Governor's staff put in the body of the post),
        the second excerpt is the title run into the label ("Download", or "Link"), cut off by the theme at a length ("... regulatory burdens Do..."): the title is what comes before the label, cut
        or whole. A second excerpt cut anywhere else has lost part of the title, and the title is then not whole. A first excerpt that ends in an ellipsis is a title the theme cut, not a title,
        and stops the read: the rule is never run on part of a title."""
        first, second = (e['excerpts'] + ['', ''])[:2]
        if first:
            if first.endswith((self.ELLIPSIS, '...')):
                raise Problem(f'Alabama: the list cuts the short title of {e["name"]} short (it ends "{first[-40:]}"), so it cannot be judged whole: not reading Alabama until that is looked at')
            return first
        cut, whole = self.CUT.match(second), self.RUN_ON.match(second)
        if cut and any(w.startswith(cut.group(2).lower()) for w in self.LABELS):
            return cut.group(1)
        return whole.group(1) if whole else ''

    def stub(self, e):
        """The stub for one entry dated on or after FROM: its number (the one the state shows), the head of its title and its short title."""
        name, short = e['name'], self.short_title(e)
        plain, amend = self.PLAIN.match(name), self.AMENDMENT.match(name)
        if amend:
            n, a = int(amend.group(2)), int(amend.group(1))
            head = f'Amendment No. {a} to Executive Order {n}'
        elif plain:
            n, a = int(plain.group(1)), 0
            head = f'Executive Order {n}'
            m = self.AMENDS.match(short)
            if m:                         # posted under the number of the order it amends, as the 2021 "Executive Order 583" is; "Amendment 4:" says which amendment
                a = int(m.group(1))
        else:
            raise Problem(f'Alabama: "{name[:70]}" (post {e["post"]}) is not an order title this reads ("Executive Order 746", "EXECUTIVE ORDER NO. 718", "Amendment No. 1 to Executive Order 709")')
        if not short:
            raise Problem(f'Alabama: the list gives no short title for {head} that is whole (its excerpts are {[x[:80] for x in e["excerpts"][:2]]}), and the rule runs on that title alone, so it cannot be judged: not reading Alabama until it has one')
        if not self.url_re.match(e['url']):
            raise Problem(f'Alabama: {head} links {e["url"][:80]}, which is not one of the Governor\'s order pages')
        return {'post': e['post'], 'number': f'{n} Amendment {a}' if a else str(n), 'n': n, 'a': a, 'date': e['date'], 'head': head, 'title': short, 'url': e['url']}

    def list(self, fetch, today):
        entries, seen, page, total = [], set(), 1, None
        while True:
            url = self.url(page)
            src = fetch.fresh(url) if page == 1 else fetch.fresh_or_none(url)
            if src is None:               # WordPress answers 404 for a page past the last one; a page the list says is there but is not is a different matter
                if total is not None:
                    raise Problem(f'Alabama: the list says it has {total} pages but {url} is not there')
                break
            got, at = self.entries_of(src, url), self.PAGES.search(src)
            if at:
                if int(at.group(1)) != page or total not in (None, int(at.group(2))):
                    raise Problem(f'Alabama: {url} says it is page {at.group(1)} of {at.group(2)} where this expected page {page} of {total or "the same number"}: the list moved while it was read, or its page numbers are not what this expects')
                total = int(at.group(2))
            if not got:
                raise Problem(f'Alabama: {url} has no executive orders on it, so the list is not what this expects')
            new = [e for e in got if e['post'] not in seen]
            if not new:                   # a page that only repeats earlier ones: a list that does not end where it says
                raise Problem(f'Alabama: {url} repeats entries already read, so the list does not end where this expects')
            seen.update(e['post'] for e in new)
            entries += new
            if total is not None and page >= total:
                break
            page += 1
            if page > self.MAX_PAGES:
                raise Problem(f'Alabama: more pages of orders than this expects ({self.MAX_PAGES})')
        stubs = [self.stub(e) for e in entries if e['date'] >= FROM]
        ids = [self.row_id(s) for s in stubs]
        twice = sorted({i for i in ids if ids.count(i) > 1})
        if twice:
            raise Problem(f'Alabama: two entries of the list carry the number {twice[0][6:]}: not reading Alabama until that is looked at')
        if not stubs:
            raise Problem('Alabama: no order since 2019 was found in the Governor\'s list')
        return stubs

    def key(self, s):
        return (s['date'], s['n'], s['a'])

    def row_id(self, s):
        return 'eo-al-' + s['number'].lower().replace(' ', '-')

    def read(self, s, fetch):
        s['text'] = None                  # the order is a PDF, which is never read: the rule runs on the short title alone
        return None

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'AL', 'body': 'Governor of Alabama', 'date': s['date'], 'title': f'{s["head"]}: {s["title"]}',
                'what': f'Posted on the Governor\'s site on {long_date(s["date"])}; the order\'s own date is inside its PDF. {TITLE_ONLY}', 'outcome': NO_STATUS, 'url': s['url'],
                'inTitle': bool(in_title), 'mentions': None if mentions is None else int(mentions)}

    def title_ok(self, row, m):
        n, _, a = m.group(1).partition('-amendment-')
        if not a:
            return row['title'].startswith(f'Executive Order {n}: ')
        return row['title'].startswith((f'Amendment No. {a} to Executive Order {n}: ', f'Executive Order {n}: Amendment {a}'))

# ───────────────────────────── Alaska ─────────────────────────────
class Alaska(Reader):
    """Alaska: the Governor's ADMINISTRATIVE orders, his own numbered series (gov.alaska.gov/administrative-orders), through the site's open WordPress API, which sends every order's whole text with its
    list (63 orders since 2019 in one request), so nothing is kept between reads. The separate series the state calls "Executive Orders" (a department's reorganization, filed with the Legislature as a PDF
    at akleg.gov) is not read: none of its titles is about AI, and a PDF is never read. An order has no title of its own, only its number ("Administrative Order No. 364"), so the rule can only list one by the
    mentions in its text. The date is the day the order was posted, which the order's own "DATED" line can precede by days or weeks, and a later order revokes an earlier one only in its own words, so no
    status is read. "Administrative Order No. 345 Amended" is a post of its own, listed as 345 Amended."""
    code, name, source, unit = 'AK', 'Alaska', 'gov.alaska.gov', 'orders'
    how = "read from the Governor's administrative orders on gov.alaska.gov (his own numbered series: the reorganization orders filed with the Legislature are not read), each with its whole text"
    judged, stateless, label = 'text', True, 'Administrative Order'
    url_re = re.compile(r'^https://gov\.alaska\.gov/admin-orders/\S+/$')
    id_re = re.compile(r'^eo-ak-(\d+(?:-amended)?)$')
    API = 'https://gov.alaska.gov/wp-json/wp/v2/admin-orders'
    PER_PAGE = 100
    NUMBER = re.compile(r'^Administrative Order No\.?\s*(\d+)\s*(Amended)?\s*$', re.I)

    def url(self, page):
        q = {'after': f'{FROM}T00:00:00', 'per_page': str(self.PER_PAGE), 'page': str(page), 'orderby': 'date', 'order': 'asc', '_fields': 'id,date,link,title,content'}
        return self.API + '?' + urllib.parse.urlencode(q)

    def list(self, fetch, today):
        stubs, seen, page = [], set(), 1
        while True:
            try:
                src = fetch.fresh(self.url(page))
            except Exception as e:           # a page past the last one is a 400 from WordPress
                if page > 1 and 'HTTP 400' in str(e):
                    break
                raise
            try:
                got = json.loads(src)
            except ValueError as e:
                raise Problem(f'Alaska: the Governor\'s site did not send JSON ({e})')
            if not isinstance(got, list):
                raise Problem('Alaska: the Governor\'s site sent something other than a list of orders')
            for p in got:
                try:
                    pid, date, link, title, content = p['id'], p['date'][:10], p['link'], clean(p['title']['rendered']), p['content']['rendered']
                except (KeyError, TypeError):
                    raise Problem('Alaska: an order from the Governor\'s site lacks an id, a date, a link, a title or content')
                m = self.NUMBER.match(title)
                if not (isinstance(pid, int) and ISO.match(date) and isinstance(link, str) and isinstance(content, str) and m):
                    raise Problem(f'Alaska: "{title[:60]}" (post {pid!r}) is not an administrative order this can read')
                if date < FROM or pid in seen:
                    continue
                seen.add(pid)
                number = m.group(1) + (' Amended' if m.group(2) else '')
                text = need(body_text(content), 60, f'Alaska {title}')
                stubs.append({'id': pid, 'number': number, 'date': date, 'title': f'Administrative Order No. {number}', 'url': link, 'text': text})
            if len(got) < self.PER_PAGE:
                break
            page += 1
            if page > 10:
                raise Problem('Alaska: more pages of orders than this expects (10)')
        stubs = self.one_post_each(stubs)
        if not stubs:
            raise Problem('Alaska: no administrative order was found')
        return stubs

    @staticmethod
    def one_post_each(stubs):
        """One order can be posted twice: on 2026-12-08 the Governor's site held two posts for Administrative Order No. 342, both dated 2023-01-09, the second (post 22660) the first's text
        without its heading line and its signature, and the check for a repeated number stopped the whole state's read. Posts with one number, one day and one text (ignoring spaces, the
        shorter inside the longer) are that one order, and it is listed once, as the fuller copy (the longer text, then the lower post id). Two posts that share a number but not a day, or not a
        text, still stop the read, because then nothing says which of them is the order."""
        def squash(s):
            return re.sub(r'\s+', '', s['text'])
        kept = {}
        for s in sorted(stubs, key=lambda s: (-len(squash(s)), s['id'])):
            first = kept.get(s['number'])
            if first is None:
                kept[s['number']] = s
            elif first['date'] != s['date'] or squash(s) not in squash(first):
                raise Problem('Alaska: two orders carry the same number')
        return [s for s in stubs if kept[s['number']] is s]

    def key(self, s):
        n = int(s['number'].split()[0])
        return (s['date'], n, s['number'].endswith('Amended'))

    def row_id(self, s):
        return 'eo-ak-' + s['number'].lower().replace(' ', '-')

    def read(self, s, fetch):
        return None                       # the list already carries the text

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        opening = ' '.join(s['text'].split())[:240].rsplit(' ', 1)[0]
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'AK', 'body': 'Governor of Alaska', 'date': s['date'], 'title': s['title'],
                'what': f'Posted on the Governor\'s site on {long_date(s["date"])}; its text opens: "{opening}..."', 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': int(mentions)}

    def title_ok(self, row, m):
        return row['title'] == f'Administrative Order No. {m.group(1).replace("-", " ").title()}'

# ───────────────────────────── Arizona ─────────────────────────────
class Arizona(Reader):
    """Arizona: the Governor's list of executive orders (azgovernor.gov/executive-orders), a Drupal view with eleven orders to a page, newest first (?page=1, ?page=2, ... and no "next" link on the last), and each
    order's own page. The site holds only Governor Hobbs's orders, from January 2023: Governor Ducey's earlier ones are not on it (their pages answer 403 or 404), and the Arizona Memory Project that holds them is
    behind a Cloudflare challenge, which a plain client does not get round, so nothing is read from there. The site's robots.txt asks for ten seconds between requests, which the Fetcher keeps, so a read costs ten
    seconds a request: the list (five pages) is read every day and the order pages only for the orders after the newest one the file has (not `stateless`), and a first read is some fifty-five requests.

    Judged by the order's text where its page has one and by its title where it has only the PDF (on 2026-12-04 the sixteen orders 2023-12 to 2023-27 had only the PDF and the other 34 had a text, the shortest 1,500 characters): an order
    page is a column of panes, and the order's words are in the one that holds the "body" field, which has no pane at all when there is no text. The page repeats the site's menus around it, so the text is cut to
    that field (the next pane, the PDF download, ends it): a menu or a sidebar that named AI would otherwise credit an order with mentions that are not its own. The tokenised "Download" link of the list is not
    used (its token changes), and slugs are irregular ("2026-03", "15", "3-2", "1-0", "executive-order-2023-10"), so every link is the one the list gives, never built.

    The list labels an order three ways: "Executive Order: 2026-03", "Executive Order: 15" (a bare sequence number: orders 1 to 9, 14 and 15 of 2023) and "Executive Order: Executive Order 2023-10" (doubled).
    The number is the year and the sequence, and a bare sequence number takes the year of the order's date. No status is published: a later order rescinds an earlier one only in its own words."""
    code, name, source, unit = 'AZ', 'Arizona', 'azgovernor.gov', 'orders'
    how = ("read from the Governor's list of executive orders on azgovernor.gov, which holds Governor Hobbs's orders from January 2023 on (Governor Ducey's earlier orders are not on it and are not read), "
           "each order from its own page, or by its title alone where it is only a PDF")
    judged, stateless = 'both', False
    url_re = re.compile(r'^https://azgovernor\.gov/office-arizona-governor/executive-order/\S+$')
    id_re = re.compile(r'^eo-az-(\d{4}-\d{2,3})$')
    LIST = 'https://azgovernor.gov/executive-orders'
    ITEM = re.compile(r'<div class="item-box-desc">(.*?)</section>', re.S)
    LABEL = re.compile(r'^Executive Order:?\s*(?:Executive Order\s+)?(?:(\d{4})\s*-\s*)?(\d{1,3})$', re.I)
    DATE = re.compile(r'^([A-Z][a-z]+) (\d{1,2}), (\d{4})$')
    MAX_PAGES = 30

    def items(self, src, page):
        """One page of the list: for each order, in a block that ends with its section, the title (a link to the order's page), the label ("Executive Order: 2026-03"), the date ("October 13, 2026")."""
        stubs = []
        for blk in self.ITEM.findall(src):
            a = re.search(r'<h4 class="wrap">\s*<a\b([^>]*)>(.*?)</a>', blk, re.S)
            c = re.search(r'<h3 class="category[^"]*">(.*?)</h3>', blk, re.S)
            d = re.search(r'<div class="date[^"]*">(.*?)</div>', blk, re.S)
            href = re.search(r'\bhref="([^"]+)"', a.group(1)) if a else None
            if not (a and c and d and href):
                raise Problem(f'Arizona: an order on page {page + 1} of the Governor\'s list has no title link, label or date where this looks for them')
            title, label, when = clean(a.group(2)), clean(c.group(1)), clean(d.group(1))
            m, dm = self.LABEL.match(label), self.DATE.match(when)
            date = iso_date(dm.group(1), dm.group(2), dm.group(3)) if dm else None
            url = urllib.parse.urljoin(self.LIST, href.group(1))
            if not (m and date and title):
                raise Problem(f'Arizona: "{title[:60]}" in the Governor\'s list has a label ("{label[:40]}"), a date ("{when[:30]}") or a title that this cannot read')
            if not self.url_re.match(url):
                raise Problem(f'Arizona: "{title[:60]}" in the Governor\'s list links {url[:80]}, which is not one of the Governor\'s order pages')
            # the year of a printed number is the number's; a bare sequence number takes the year of the date
            stubs.append({'number': f'{int(m.group(1) or date[:4])}-{int(m.group(2)):02d}', 'date': date, 'title': title, 'url': url})
        return stubs

    def list(self, fetch, today):
        stubs, seen, page = [], {}, 0
        while True:
            src = fetch.fresh(self.LIST if page == 0 else f'{self.LIST}?page={page}')
            got = self.items(src, page)
            if not got:
                raise Problem(f'Arizona: page {page + 1} of the Governor\'s list has no executive order' + (', though the page before it says there is another' if page else ', so the page is not what this expects'))
            for s in got:
                if seen.setdefault(s['number'], s) is not s:
                    if seen[s['number']] != s:
                        raise Problem(f'Arizona: two different orders carry the number {s["number"]} in the Governor\'s list')
                    continue                 # an order that moved to the next page while the list was being read: kept once
                stubs.append(s)
            if 'class="pager-next"' not in src:
                return stubs
            page += 1
            if page >= self.MAX_PAGES:
                raise Problem(f'Arizona: the Governor\'s list has more pages than this expects ({self.MAX_PAGES})')

    def key(self, s):
        return (s['date'], number_tuple(s['number']))

    def key_of(self, number, date):
        return (date, number_tuple(number))

    def row_id(self, s):
        return 'eo-az-' + s['number']

    def read(self, s, fetch):
        """An order's page. The order is in the "body" field; a page with no such field and a "Download Executive Order" pane has only the PDF, so its text stays None and the title alone is judged."""
        n = s['number']
        src = fetch.page(s['url'])
        if 'node-executive-order' not in src:
            raise Problem(f'Arizona Executive Order {n}: {s["url"]} is not an executive order page where this looks for one')
        k = src.find('field-name-body')
        if k < 0:
            if 'pane-node-field-eo-document' not in src:
                raise Problem(f'Arizona Executive Order {n}: its page has neither the order\'s text nor its PDF where this looks for them')
            s['text'] = None
            return
        ends = [p for p in (src.find('<div class="panel-pane', k), src.find('radix-layouts-sidebar', k), src.find('</main>', k)) if p > 0]
        if not ends:
            raise Problem(f'Arizona Executive Order {n}: this cannot tell where the order\'s text ends on its page')
        s['text'] = need(body_text(src[src.index('>', k) + 1:min(ends)]), 100, f'Arizona Executive Order {n}')

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        what = f"On the Governor's list of executive orders, issued {long_date(s['date'])}."
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'AZ', 'body': 'Governor of Arizona', 'date': s['date'], 'title': f'Executive Order {s["number"]}: {s["title"]}',
                'what': what + (' ' + TITLE_ONLY if mentions is None else ''), 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': None if mentions is None else int(mentions)}

# ───────────────────────────── Arkansas ─────────────────────────────
class Arkansas(Reader):
    """Arkansas: the Governor's list of executive orders (governor.arkansas.gov, a WordPress post type of its own, "executive_orders") through the site's open WordPress API, which sends every item's whole
    text with the list (76 items in one request), so nothing is kept between reads and every order is judged again each day. The site holds only Governor Sanders's orders, from January 2023 on: Governor
    Hutchinson's orders of 2019 to 2022 are not on it, and no other official list of them was found, so the record's `from` is simply what the list gives. An item has no order number of its own, and
    a third of the real titles carry none, so the number is taken only from where an order states its OWN number (the start of the post's title, or the heading line under the greeting in the text:
    "EO 26-16: AMENDING EO 26-15 ..."), never from a number the text merely names, and it is left out when neither says it or the two disagree; that is why ids come from the WordPress post id. The same
    post type also holds items that are not executive orders: proclamations, a flag order, and disaster declarations ("DR 26-02": the state's own texts call these "Proclamation DR 24-03"). An item
    that says it is one of those, and does not also carry an executive order's number or say "executive order" in its title, is left out of the count; an item that says neither is kept, because the
    state files it in its list of executive orders and leaving a real order out is the worse mistake. The date is the day the item was posted, which the order's own "this 12th day of June" line can
    precede by a few days (the survey found 25 of 74 orders differing by 1 to 5 days), and no status is published."""
    code, name, source, unit, numbered = 'AR', 'Arkansas', 'governor.arkansas.gov', 'orders', False
    how = ("read from the Governor's list of executive orders on governor.arkansas.gov, each with its whole text (the list holds only Governor Sanders's orders, from January 2023 on, so Governor "
           "Hutchinson's orders of 2019 to 2022 are not read; the proclamations, flag orders and disaster declarations it also holds are not counted)")
    judged, stateless = 'text', True
    url_re = re.compile(r'^https://governor\.arkansas\.gov/executive_orders/\S+/$')
    id_re = re.compile(r'^eo-ar-(\d+)$')
    API = 'https://governor.arkansas.gov/wp-json/wp/v2/executive_orders'
    PER_PAGE = 100
    # Characters that take no room but split a word for a regular expression: the editor leaves U+200B after almost every colon ("EO 25-12:" and a zero-width space), and "artificial" + U+200B +
    # " intelligence" would not be found by the rule. Soft hyphens and the byte-order mark are the same kind of thing.
    ZERO_WIDTH = ''.join(chr(c) for c in (0x200b, 0x200c, 0x200d, 0x2060, 0xfeff, 0xad))
    # "TO ALL TO WHOM THESE PRESENTS COME - GREETINGS:" (an en dash, an em dash in some 2024 items; "SHALL COME" in 2025; "TO ALL WHOM" once). What follows it on the same line, if anything, is the heading.
    GREETING = re.compile(r'^TO ALL (?:TO )?WHOM THESE PRESENTS (?:SHALL )?COME\W+GREETINGS?\W*(.*)$', re.I)
    # An order's own number: "EO 26-16", "E.O. 24-18", then usually a colon and the title. "DR 26-02" is a disaster declaration, not this.
    NUMBER = re.compile(r'^(?:EO|E\.O\.)\s*(\d{2}-\d{2})\b\s*:?\s*(.*)$', re.I)
    DECLARATION = re.compile(r'^DR\s*\d{2}-\d{2}\s*:', re.I)
    PROCLAMATION = re.compile(r'\bproclaim\w*|\bproclamations?\b', re.I)
    FLAG_ORDER = re.compile(r'\bflags?\b.*\bhalf[\s-]?(?:staff|mast)\b', re.I)
    SAYS_ORDER = re.compile(r'executive\s+order', re.I)
    # Where an order's own words end: the "###" line that closes a press release and, in the 2023 posts, the link to the order's PDF after it ("Click here to view the executive order"; one post has
    # that link right after the signing line and no ###). The link is not the order and is never followed.
    ENDS = r'^(?:#{3,}$|Click\b.*\bto view\b.*\bexecutive order)'

    def url(self, page):
        q = {'after': f'{FROM}T00:00:00', 'per_page': str(self.PER_PAGE), 'page': str(page), 'orderby': 'date', 'order': 'asc', '_fields': 'id,date,link,title,content'}
        return self.API + '?' + urllib.parse.urlencode(q)

    @classmethod
    def title_line(cls, fragment):
        """A title as one line, without the zero-width characters."""
        return re.sub('[' + cls.ZERO_WIDTH + ']', '', clean(fragment))

    @classmethod
    def body_lines(cls, content):
        """The order's own words, a line to a paragraph: the post's content with the zero-width characters out, cut at the end marker (see ENDS)."""
        got = [ln.strip() for ln in re.sub('[' + cls.ZERO_WIDTH + ']', '', body_text(content)).split('\n')]
        return cut_at([ln for ln in got if ln], cls.ENDS)

    @staticmethod
    def real_date(iso):
        try:
            datetime.date.fromisoformat(iso)
            return bool(ISO.match(iso))
        except (ValueError, TypeError):
            return False

    @classmethod
    def sort_out(cls, title, lines):
        """(is it an executive order, its own number or None, the order's own heading or None). The heading is the line right under the greeting when that line is not the first WHEREAS: the items whose
        title is a press headline carry one, and the 2023 posts have no greeting at all (their title is the order's own). The number counts only when the title and the heading do not disagree."""
        g = next((i for i, ln in enumerate(lines[:5]) if cls.GREETING.match(ln)), None)
        head = None
        if g is not None:
            rest = cls.GREETING.match(lines[g]).group(1).strip() or (lines[g + 1] if g + 1 < len(lines) else '')
            head = rest if rest and not re.match(r'WHEREAS\b', rest, re.I) else None
        tm, hm = cls.NUMBER.match(title), cls.NUMBER.match(head or '')
        nums = {m.group(1) for m in (tm, hm) if m}
        number = nums.pop() if len(nums) == 1 else None
        own = None if (head and cls.DECLARATION.match(head)) else ((hm.group(2).strip() if hm else head) or None)
        says = bool(tm or hm or cls.SAYS_ORDER.search(title) or (head and re.match(r'(?:AN?\s+)?EXECUTIVE\s+ORDER\b', head, re.I)))
        other = bool(cls.PROCLAMATION.search(title) or cls.FLAG_ORDER.search(title) or (head and (cls.DECLARATION.match(head) or re.match(r'(?:AN?\s+)?PROCLAMATION\b', head, re.I))))
        return (says or not other), number, own

    def list(self, fetch, today):
        stubs, seen, page = [], set(), 1
        while True:
            try:
                src = fetch.fresh(self.url(page))
            except Exception as e:           # a page past the last one is a 400 from WordPress
                if page > 1 and 'HTTP 400' in str(e):
                    break
                raise
            try:
                got = json.loads(src)
            except ValueError as e:
                raise Problem(f'Arkansas: the Governor\'s site did not send JSON ({e})')
            if not isinstance(got, list):
                raise Problem('Arkansas: the Governor\'s site sent something other than a list of items')
            for p in got:
                try:
                    pid, date, link, title, content = p['id'], p['date'][:10], p['link'], self.title_line(p['title']['rendered']), p['content']['rendered']
                except (KeyError, TypeError):
                    raise Problem('Arkansas: an item from the Governor\'s site lacks an id, a date, a link, a title or content')
                if not (isinstance(pid, int) and not isinstance(pid, bool) and self.real_date(date) and isinstance(link, str) and self.url_re.match(link) and isinstance(content, str) and title):
                    raise Problem(f'Arkansas: "{title[:60]}" (post {pid!r}) is not an item this can read')
                if date < FROM or pid in seen:
                    continue
                seen.add(pid)
                lines = self.body_lines(content)
                is_order, number, own = self.sort_out(title, lines)
                if not is_order:
                    continue
                stubs.append({'id': pid, 'number': number, 'date': date, 'title': title, 'own': own, 'url': link,
                              'text': need('\n'.join(lines), 100, f'Arkansas post {pid} ("{title[:50]}")')})
            if len(got) < self.PER_PAGE:
                break
            page += 1
            if page > 10:
                raise Problem('Arkansas: more pages of items than this expects (10)')
        if not stubs:
            raise Problem('Arkansas: no executive order was found in the Governor\'s list')
        return stubs

    def key(self, s):
        return (s['date'], s['id'])

    def key_of(self, number, date):
        return (date, 0)                  # not used: the list is read whole every time

    def row_id(self, s):
        return f'eo-ar-{s["id"]}'

    def read(self, s, fetch):
        return None                       # the list already carries the text

    def rule_title(self, s):
        """The post's title, and the order's own heading too when there is one: where the post's title is a press headline the order's own title is in the text, and either naming AI is a title naming AI."""
        return s['title'] + (' | ' + s['own'] if s['own'] else '')

    @staticmethod
    def caps(title):
        """A title written (nearly) entirely in capitals, as the 2023 and 2024 ones are, in the capitals' ordinary form, with the few things the core's unshout gets wrong in Arkansas's titles put back: "EO"
        and "DR" before a number, FEMA, ordinals ("April 2ND"), initials with periods ("L.E.A.R.N.S.") and "et seq." (some capitals titles have that in lower case, so "nearly" is four letters in five). A title
        that is mostly lower case, as the press headlines are, is left exactly as the state wrote it."""
        letters = [c for c in title if c.isalpha()]
        if not letters or sum(c.isupper() for c in letters) < 0.8 * len(letters):
            return title
        t = unshout(title.upper())
        t = re.sub(r'\b(?:Eo|Dr)(?= \d)|\bFema\b|\bEt\.? Seq\b', lambda m: m.group(0).lower() if m.group(0).startswith('Et') else m.group(0).upper(), t)
        t = re.sub(r'(?<=\d)(St|Nd|Rd|Th)\b', lambda m: m.group(1).lower(), t)
        return re.sub(r'(?:\b[A-Za-z]\.){2,}', lambda m: m.group(0).upper(), t)

    def shown(self, s):
        """The title as the row shows it: the number the order states in front, then the post's own title without that number twice."""
        title = s['title']
        if s['number']:
            title = self.NUMBER.sub(lambda m: m.group(2), title, count=1).strip() or title
        return (f'Executive Order {s["number"]}: ' if s['number'] else '') + self.caps(title)

    def row(self, s, in_title, mentions):
        what = f'Posted on the Governor\'s site on {long_date(s["date"])}; the order\'s own date line can be a few days earlier.'
        own = self.caps(s['own'] or '')
        if own and re.sub(r'\W+', '', own).lower() not in re.sub(r'\W+', '', self.shown(s)).lower():
            if len(own) > 240:
                own = own[:240].rsplit(' ', 1)[0] + '...'
            what += f' Its own heading reads: "{own}".'
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'AR', 'body': 'Governor of Arkansas', 'date': s['date'], 'title': self.shown(s),
                'what': what, 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': int(mentions)}

    def title_ok(self, row, m):
        """The title is the post's, with "Executive Order 26-16: " in front only when the order states its number: a title that starts with a number starts with one of that shape."""
        t = row['title']
        return not re.match(r'Executive Order \d', t) or bool(re.match(r'Executive Order \d{2}-\d{2}: \S', t))

# ───────────────────────────── Louisiana ─────────────────────────────
class Louisiana(Reader):
    """Louisiana: Governor Landry's executive orders (his own "JML" series), joined from two lists that each lack what the other has. Nothing is kept between reads: every order is judged again each day by its title alone,
    because the orders are PDFs or Word files. A daily read is the two State Register pages plus about 36 pages of the Governor's list (the feed has no bigger page), about a minute at the polite pace.

    THE GOVERNOR'S LIST (gov.louisiana.gov/news, filtered to Executive Orders) gives each order's date, title and PDF. Its page is an empty shell that a script fills with one plain GET of its own, which is what is read here:
    /?action=newsroom._articles.snip&pn=<page>&cat=11&y=&q= (12 items a page, newest first; the page past the last answers HTTP 200 with an empty body; its robots.txt closes only /admin). Traps: it LEAVES OUT about one order in eleven
    (JML 25-009, 25-010 and 26-096 "Prohibited Technology on State Devices and Networks" are on the State Register's list and not on this one), so it cannot be the list of orders; it files two press releases under Executive Orders (their
    link is /news/<number>: skipped); it spaces one heading "JML 24- 94"; it pads 2025's and 2026's numbers to three digits and 2024's to two; it headed the Foster Care order "JML 25-120", the number of an emergency order of two weeks
    before (its PDF and the State Register call it 25-130), so an item whose number is already another's goes to the State Register's entry that has its title, or stays an order of its own (the count of orders must not shrink the day
    the Governor's office corrects the heading, which the core would refuse to write over); the date is the day the item was posted, not always the day the order was signed (25-45 is dated before 25-44); and a file's name is not
    its number (four 2026 items link "25-05x" files), so the HEADING is the number.

    THE STATE REGISTER'S LISTS (doa.louisiana.gov/doa/osr/executive-orders/ for the current year, /archives/ for the years before) hold every order, in sequence with no gap, but no date: an accordion for each year ("2026 JML Executive
    Orders"), each entry a link typed by hand whose text is the number and the title ("JML 26-01 - Title", "JML 26-003- Title", "JML 25-7- Title", "JML 24-01 Title", "JML 24-12<em dash>Title"), some entries with stray empty links
    beside them, and the footer's links swallowed by the last accordion of a page. An order that only this list has is counted and has no date; if its title names AI the read stops (row), because an order is listed with its date
    or not at all, and it is listed once the Governor's list has it (that list has been days behind: JML 26-116 was not on it yet). The accordions before 2024 are the previous Governor's "JBE" orders (2016 to 2023), with no date
    and no link anywhere a script can read, so they are not read; the "Louisiana Register" accordions are not orders and are ignored."""
    code, name, source, unit = 'LA', 'Louisiana', 'gov.louisiana.gov', 'orders'
    how = ("read from the Governor's list of executive orders on gov.louisiana.gov (Governor Landry's, from January 2024 on, with their dates) and the State Register's lists on doa.louisiana.gov (which add orders the Governor's list "
           "leaves out, but give no dates); the previous Governor's orders (2019 to 2023) are not read, and the orders are PDFs, so each is judged by its title alone")
    judged, stateless = 'title', True
    url_re = re.compile(r'^https://(?:gov|doa)\.louisiana\.gov/\S+$')
    id_re = re.compile(r'^eo-la-([a-z]{3}-\d{2}-\d{3}(?:-\d)?)$')
    FEED = 'https://gov.louisiana.gov/?action=newsroom._articles.snip&pn={}&cat=11&y=&q='
    OSR = ('https://doa.louisiana.gov/doa/osr/executive-orders/', 'https://doa.louisiana.gov/doa/osr/archives/')
    FIRST_YEAR = 2024                 # Governor Landry took office in January 2024: his list starts then, and the State Register's earlier years have no dates
    MAX_PAGES = 80
    COVERAGE = 0.6                    # of the orders the Governor's list has, at least this share must be on the State Register's lists, or one of the two pages is not what this expects (all of them are today)
    ITEM = re.compile(r'<li class="news-pod">(.*?)</li>', re.S)
    HEADING = re.compile(r'^EXECUTIVE ORDER NO\.?\s*([A-Z]{3})\s+(\d{2})\s*-\s*(\d{1,3})$', re.I)
    ACCORDION = re.compile(r'<div id="ch\d+" class="accordion-item">\s*<button[^>]*>\s*<span class="accordion-title">(.*?)</span>', re.S)
    ENTRY = re.compile(r'^([A-Z]{3})[\s-]*(\d{2})\s*[-\u2013\u2014]\s*(\d{1,3})\b[\s\-\u2013\u2014:.]*(.*)$')

    @staticmethod
    def norm(title):
        return re.sub(r'[^a-z0-9]+', ' ', title.lower()).strip()

    def items(self, src):
        """The executive orders on one page of the Governor's list, each {gov, yy, seq, number, date, title, url}. The page's other items (press releases filed under Executive Orders) are skipped."""
        blocks, out = self.ITEM.findall(src), []
        if not blocks:
            raise Problem('Louisiana: a page of the Governor\'s list has no item in the markup this looks for (<li class="news-pod">)')
        for blk in blocks:
            h, p, d = (re.search(rx, blk, re.S) for rx in (r'<h2>(.*?)</h2>', r'<p>(.*?)</p>', r'<time\b[^>]*class="date"[^>]*>(.*?)</time>'))
            a = re.search(r'<a\b[^>]*\bhref="([^"]*)"', blk)
            if not (h and p and d and a):
                raise Problem('Louisiana: an item of the Governor\'s list has no heading, title, date or link where this looks for them')
            heading, title, href = clean(h.group(1)), clean(p.group(1)), htmllib.unescape(a.group(1)).strip().replace(' ', '%20')
            m = self.HEADING.match(heading)
            if not m:
                if re.match(r'(?:https://gov\.louisiana\.gov)?/news/\d+/?$', href):
                    continue              # a press release filed under Executive Orders
                raise Problem(f'Louisiana: an item of the Governor\'s list is headed "{heading[:60]}" and links {href[:50]}, which is not an executive order this reads')
            dm = re.match(r'([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})$', clean(d.group(1)))
            date = iso_date(dm.group(1), dm.group(2), dm.group(3)) if dm else None
            if not (date and title and href):
                raise Problem(f'Louisiana: {heading} on the Governor\'s list has no date, title or link this can read ("{clean(d.group(1))[:30]}", "{title[:30]}")')
            out.append({'gov': m.group(1).upper(), 'yy': int(m.group(2)), 'seq': int(m.group(3)), 'number': f'{m.group(1).upper()} {m.group(2)}-{m.group(3)}', 'date': date, 'title': title,
                        'url': urllib.parse.urljoin('https://gov.louisiana.gov/', href)})
        return out

    def register(self, src, page):
        """The orders of one State Register page, {(gov, yy, seq): {title, url}}, from its "<year> <GOV> Executive Orders" accordions of FIRST_YEAR on."""
        marks, out = list(self.ACCORDION.finditer(src)), {}
        for i, mk in enumerate(marks):
            head = clean(mk.group(1))
            t = re.match(r'(\d{4}) ([A-Z]{3}) Executive Orders$', head)
            if not t:
                y = re.search(r'\b(20\d\d)\b', head)
                if y and int(y.group(1)) >= self.FIRST_YEAR and 'executive order' in head.lower():
                    raise Problem(f'Louisiana: the State Register has an accordion "{head[:60]}", which is not a year of executive orders this reads')
                continue                  # the "Louisiana Register" volumes
            if int(t.group(1)) < self.FIRST_YEAR:
                continue
            for a in re.finditer(r'<a\b([^>]*)>(.*?)</a>', src[mk.end():marks[i + 1].start() if i + 1 < len(marks) else len(src)], re.S):
                text = clean(a.group(2))
                if not re.match(t.group(2) + r'[\s-]*\d', text):
                    continue              # a stray empty link, or the footer's links that the last accordion of a page swallows
                m = self.ENTRY.match(text)
                if not m:
                    raise Problem(f'Louisiana: the State Register\'s list has the entry "{text[:60]}", which is not an order number this reads')
                href = re.search(r'href="([^"]*)"', a.group(1))
                out.setdefault((m.group(1), int(m.group(2)), int(m.group(3))), {'title': m.group(4).strip(), 'url': urllib.parse.urljoin(page, htmllib.unescape(href.group(1)).strip().replace(' ', '%20')) if href and href.group(1) else None})
        return out

    def list(self, fetch, today):
        osr = {}
        for page in self.OSR:             # first: the page that enumerates; a Problem here costs no feed pages
            for k, v in self.register(fetch.fresh(page), page).items():
                osr.setdefault(k, v)
        if not osr:
            raise Problem('Louisiana: no order was found on the State Register\'s lists, so the pages are not what this expects')
        got, pn = [], 1
        while True:
            src = fetch.fresh(self.FEED.format(pn))
            if not src.strip():
                break                     # the page past the last: HTTP 200 and nothing in it (a page with something else in it is not the end, and items() stops the read)
            got += [it for it in self.items(src) if it['date'] >= FROM]
            pn += 1
            if pn > self.MAX_PAGES:
                raise Problem(f'Louisiana: more than {self.MAX_PAGES} pages on the Governor\'s list, more than this expects')
        if not got:
            raise Problem('Louisiana: no executive order was found on the Governor\'s list, so the page is not what this expects')
        by = {}
        for it in got:
            same = by.setdefault((it['gov'], it['yy'], it['seq']), [])
            if it not in same:
                same.append(it)           # the same item twice: an order was added while the pages were read, which moves every later item down one place
        if sum(1 for k in by if k in osr) < self.COVERAGE * len(by):
            raise Problem(f'Louisiana: only {sum(1 for k in by if k in osr)} of the {len(by)} orders on the Governor\'s list are on the State Register\'s lists, so one of the two is not what this expects')
        stubs, extra, dups = [], [], {}
        for k, group in by.items():
            group.sort(key=lambda it, k=k: (k not in osr or self.norm(it['title']) != self.norm(osr[k]['title']), it['date'], it['title']))
            stubs.append(dict(group[0], dup=0))       # of two items with one number, the one with the State Register's title is that order
            extra += [(k, it) for it in group[1:]]
        free = {}
        for k, v in osr.items():
            if k not in by:
                free.setdefault(self.norm(v['title']), []).append(k)
        for k, it in extra:
            home = free.get(self.norm(it['title']), [])
            if len(home) == 1:
                free.pop(self.norm(it['title']))
                stubs.append(dict(it, gov=home[0][0], yy=home[0][1], seq=home[0][2], number=f'{home[0][0]} {home[0][1]:02d}-{home[0][2]:03d}', dup=0))
            else:
                dups[k] = dups.get(k, 1) + 1
                stubs.append(dict(it, dup=dups[k]))
        taken = {(s['gov'], s['yy'], s['seq']) for s in stubs}
        for k, v in osr.items():
            if k not in taken:
                stubs.append({'gov': k[0], 'yy': k[1], 'seq': k[2], 'number': f'{k[0]} {k[1]:02d}-{k[2]:03d}', 'date': None, 'title': v['title'], 'url': v['url'], 'dup': 0})
        return stubs

    def key(self, s):
        return (s['date'] or '', s['yy'], s['seq'], s['dup'])      # an order with no date sorts first, so the newest order, whose date `latest` needs, is one that has one

    def key_of(self, number, date):
        m = re.match(r'^[A-Z]{3} (\d{2})-(\d{1,3})$', number)
        return (date, int(m.group(1)), int(m.group(2)), 0)

    def row_id(self, s):
        return f'eo-la-{s["gov"].lower()}-{s["yy"]:02d}-{s["seq"]:03d}' + (f'-{s["dup"]}' if s['dup'] else '')

    def read(self, s, fetch):
        s['text'] = None                  # the orders are PDFs and Word files, which are never read

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        if not s['date']:
            raise Problem(f'Louisiana Executive Order {s["number"]} ("{s["title"][:70]}"): the State Register lists it but the Governor\'s list does not (yet), and only the Governor\'s list gives an order a date, so it cannot be listed until it does')
        what = f'On the Governor\'s list of executive orders, under the date {long_date(s["date"])} (the day it was posted there, which is not always the day it was signed).' + (' ' + TITLE_ONLY if mentions is None else '')
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'LA', 'body': 'Governor of Louisiana', 'date': s['date'], 'title': f'Executive Order {s["number"]}: {s["title"]}',
                'what': what, 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': mentions}

    def title_ok(self, row, m):
        t, i = re.match(r'^Executive Order ([A-Z]{3}) (\d{2})-(\d{1,3}): ', row['title']), re.match(r'^([a-z]{3})-(\d{2})-(\d{3})', m.group(1))
        return bool(t and i and (t.group(1).lower(), int(t.group(2)), int(t.group(3))) == (i.group(1), int(i.group(2)), int(i.group(3))))

# ───────────────────────────── Maine ─────────────────────────────
class Maine(Reader):
    """Maine: Governor Mills's executive orders, from TWO official pages, because neither is enough alone. (1) The Law Library's table of every Governor's orders
    (legislature.maine.gov/lawlib/lldl/execorders/eomaster.html): the only place that gives every order a number, a date and a title in plain columns, but it is updated only now and then (its footer
    read 2/3/2026 in December 2026, so it lacked the orders of April and June 2026) and it links PDFs only. (2) The Governor's own list (www1.maine.gov/governor/mills/official_documents): current, and the
    only place that links a page of TEXT for an order (most orders since April 2022), but a hand-edited mess for the older ones (dates as "3-23-2022" or "3/31/" with no year, "Executive Order : ..." with no
    number, an FY 21/22 order above the first heading), so only its Drupal block "Executive Orders" is read, never the hand-written PDF lists under it. The table is the list of orders; the Governor's block
    adds each order's page (its text) and any order newer than the table.

    Maine numbers its orders afresh every FISCAL year (July to June; Mills's first, FY 19/20, runs from January 2019 to June 2020), so the same number comes back every year and an order is cited "Executive
    Order 41 FY 19/20". The stub's `number` is that citation without the words ("2 FY 24/25"), the id is eo-me-2024-25-2. An amendment keeps its letters ("41-A", "28-A-2", "22-R-1"; the table zero-pads some,
    "07-A", and the Governor's list writes some "7A": all are read as "7-A"). The fiscal year is the one in the PDF's file name (the library's own naming of the order's number), else its folder, else the
    neighbouring rows', else the date's: an amendment signed in 2023 of an FY 19/20 order is filed in a 2022-23 folder but named eo_2019-20no04-A, and an order signed on 5 July 2022 is still No. 4 of FY 21/22.
    The Governor's title does not always carry its number (the 2024 order on AI does not), so the number is the Governor's when its title has one, else the table's, found by fiscal year and title; an order that
    has neither is a Problem (the table has to catch up), never a guess. The date is the one the Governor's list prints for an order that has a page of its own (it differs from the table's by two to five days
    for three of the seventeen orders both lists hold), the table's otherwise; neither says which day of signing, posting or filing it is. A later order revokes an earlier one only in its own words, so no status is read."""
    code, name, source, unit = 'ME', 'Maine', 'maine.gov', 'orders'
    how = ("read from the Maine Law Library's table of the Governor's executive orders (each order's number, date and title) and from the Governor's own list, which links a page of text for most orders "
           "since April 2022 (an order that is only a PDF is judged by its title alone); only Governor Mills's orders are read, the table is updated only now and then so the newest orders come "
           "from the Governor's list, and one 2020 amendment that only the Governor's older list holds is not read")
    judged, stateless = 'both', False
    LAW = 'https://legislature.maine.gov/lawlib/lldl/execorders/eomaster.html'
    HOST = 'https://www1.maine.gov'                  # the host the pages' own canonical links name: www.maine.gov answers a plain script with a CloudFront 403
    GOV = HOST + '/governor/mills/official_documents'
    ORDER_PAGE = r'www1\.maine\.gov/governor/mills/official_documents/executive-orders/[A-Za-z0-9_.%~-]+'
    PDF = r'lldc\.mainelegislature\.org/Open/Exec/ExecutiveOrders/74_Mills/\d{4}-\d{2}/eo_[A-Za-z0-9._-]+\.pdf'
    url_re = re.compile(r'^https://(?:' + ORDER_PAGE + '|' + PDF + r'|legislature\.maine\.gov/lawlib/lldl/execorders/eomaster\.html)$')
    id_re = re.compile(r'^eo-me-(\d{4}-\d{2}-\d+(?:-[a-z]+|-\d+)*)$')
    BLOCK = 'id="block-views-block-executive-orders-block-block-1"'     # the Drupal view; the next block on the page ("block-governor-content") holds the hand-written PDF lists
    NUMBER_FY = re.compile(r'^(\S+) FY (\d{2})/(\d{2})$')
    # Maine's next Governor takes office on the first Wednesday of January 2027 and this reads only Mills's pages. Her pages and the table will then go quiet, which would look like "no new orders": a
    # Problem from six weeks later on says instead that nobody has taught this reader the new Governor's pages (her last orders have been posted by then).
    TERM_ENDS, GRACE_DAYS = '2027-01-06', 45

    # ---- numbers, fiscal years, titles
    @staticmethod
    def norm_number(n):
        """"07-A", "7A", "36a" and "28-A-2" as "7-A", "7-A", "36-A" and "28-A-2": one order is spelled all of those ways between the table, the Governor's list and the PDFs' file names."""
        parts = [p for p in re.split(r'[\s-]+', re.sub(r'(?<=\d)(?=[A-Za-z])|(?<=[A-Za-z])(?=\d)', '-', n.strip())) if p]
        if not parts or not parts[0].isdigit() or not all(p.isdigit() or p.isalpha() for p in parts):
            raise Problem(f'Maine: "{n}" is not an order number this reads (digits, then letters or digits after hyphens, as in 41-A or 28-A-2)')
        return '-'.join(str(int(p)) if p.isdigit() else p.upper() for p in parts)

    @staticmethod
    def numkey(num):
        return tuple((0, int(p), '') if p.isdigit() else (1, 0, p) for p in num.split('-'))

    @staticmethod
    def fy_ok(y1, y2):
        return int(y2) == (int(y1) + 1) % 100

    @staticmethod
    def fy_of_date(date):
        """The fiscal year a date falls in, "2024-25" for July 2024 to June 2025; Mills's first year (FY 19/20) starts with her term, in January 2019, not in July 2018. Only a last resort: an order signed on
        5 July 2022 is still No. 4 of FY 21/22, so the PDF's own name, then its folder, are asked first."""
        y = max(int(date[:4]) - (0 if int(date[5:7]) >= 7 else 1), 2019)
        return f'{y}-{(y + 1) % 100:02d}'

    @staticmethod
    def title_words(t):
        """A title as bare words, for telling whether the two pages mean one order: the Governor's list and the table differ in capitals, in curly or straight apostrophes, and once in a typo ("the The")."""
        return re.sub(r'\b(\w+) \1\b', r'\1', re.sub(r'[^a-z0-9]+', ' ', t.replace(chr(0x2019), "'").lower()).strip())

    @staticmethod
    def days(a, b):
        return abs((datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days)

    # ---- the Law Library's table
    def law_rows(self, src):
        """Every Mills row of the table (a <tr> of four cells: Governor, No., Date, Title with the PDF's link) as a stub. The table is ASCII with entities, though its header says iso-8859-1. Rows of another Governor
        are not looked at at all, so a bad row among the 1,300 older ones cannot stop the read. The traps, all on real rows: a number zero-padded ("07-A"); a date as "3/15/2019", "08/2/2023" or
        "&nbsp;11/18/2020"; a row with no link (No. 13 of FY 19/20); a link to another order's PDF (No. 29 of FY 19/20 points at no28); a link through a getPDF.asp wrapper (No. 44); the same number twice in one
        year (No. 36 of FY 20/21 is listed again for the order whose file is no36a); and an FY that the date cannot give (see fy_of_date)."""
        k = src.find('id="eotable"')
        if k < 0:
            raise Problem(f'{self.LAW}: the table of orders (id="eotable") is not on the page')
        rows = []
        for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr>', src[k:], re.S | re.I):
            cells = re.findall(r'<td\b[^>]*>(.*?)</td>', tr, re.S | re.I)
            if not cells or clean(cells[0]) != 'Mills':
                continue
            if len(cells) != 4:
                raise Problem(f'{self.LAW}: a row of Mills\'s has {len(cells)} cells, not the four (Governor, number, date, title) this reads')
            raw_num, raw_date = clean(cells[1]), clean(cells[2])
            d = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})', raw_date)
            try:
                date = datetime.date(int(d.group(3)), int(d.group(1)), int(d.group(2))).isoformat() if d else None
            except ValueError:
                date = None
            a = re.search(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', cells[3], re.S | re.I)
            title = clean(a.group(2) if a else cells[3])
            if not date or not title:
                raise Problem(f'{self.LAW}: Mills\'s order "{raw_num}" has a date that is not one ("{raw_date}") or no title')
            if date < FROM:
                continue
            href = htmllib.unescape(a.group(1)).strip() if a else ''
            wrapped = re.match(r'^https?://www\.mainelegislature\.org/legis/bills/getPDF\.asp\?(https?://\S+)$', href)
            href = wrapped.group(1) if wrapped else href
            name = re.search(r'/eo_(\d{4})-(\d{2})no(\d[0-9A-Za-z-]*)\.pdf$', href, re.I)
            folder = re.search(r'/74_Mills/(\d{4})-(\d{2})/', href)
            fy = next((f'{m.group(1)}-{m.group(2)}' for m in (name, folder) if m and self.fy_ok(m.group(1), m.group(2))), None)
            rows.append({'num': self.norm_number(raw_num), 'stem': self.norm_number(name.group(3)) if name else None, 'fy': fy, 'date': date, 'title': title, 'href': href})
        if not rows:
            raise Problem(f'{self.LAW}: no row of Mills\'s was found in the table, so the page is not what this expects')
        for i, r in enumerate(rows):                 # no link, no file name: the rows around it say which year it is in (the table is grouped by year), and only when they differ its date does
            if r['fy'] is None:
                around = {rows[j]['fy'] for j in (i - 1, i + 1) if 0 <= j < len(rows) and rows[j]['fy']}
                r['fy'] = around.pop() if len(around) == 1 else self.fy_of_date(r['date'])
        counts = {}
        for r in rows:
            counts[(r['fy'], r['num'])] = counts.get((r['fy'], r['num']), 0) + 1
        for r in rows:
            if counts[(r['fy'], r['num'])] > 1 and r['stem'] and r['stem'] != r['num']:
                r['num'] = r['stem']                 # the file name says which of two rows with one number this is
        stubs, seen = [], set()
        for r in rows:
            if (r['fy'], r['num']) in seen:
                raise Problem(f'Maine: the Law Library\'s table has two orders numbered {r["num"]} in FY {r["fy"][2:4]}/{r["fy"][5:]} that its file names do not tell apart')
            seen.add((r['fy'], r['num']))
            # a link is the order's PDF only when its file name carries the order's own number and it is on the library's own host; else the table's page is the link
            pdf = r['href'].replace('http://', 'https://', 1)
            pdf = pdf if r['stem'] == r['num'] and re.match('^https://' + self.PDF + '$', pdf) else self.LAW
            stubs.append({'fy': r['fy'], 'num': r['num'], 'date': r['date'], 'title': r['title'], 'url': pdf, 'page': None})
        return stubs

    # ---- the Governor's list: the Drupal block only
    def gov_rows(self, src):
        """The orders the Governor's "Executive Orders" block lists, newest first under a "FY 25/26" heading each: a link to the order's own page and a <time> with the date. The block ends where the next block of
        the page begins. Its markup is regular; the hand-written lists below it are not read (see the class note). The <time>'s datetime is UTC, so an order signed after 8 pm Eastern carries the next day
        there; the date printed beside it is the Governor's own, and the two may differ by one day, not more. A title that starts "Executive Order 6:" carries its number; one that does not (three of
        nineteen, among them the order on AI) has num None."""
        k = src.find(self.BLOCK)
        if k < 0:
            raise Problem(f'{self.GOV}: the "Executive Orders" block is not on the page')
        end = src.find('id="block-', k + len(self.BLOCK))
        region = src[k:end if end > 0 else len(src)]
        fy, out = None, []
        for m in re.finditer(r'<h3\b[^>]*>(.*?)</h3>|<li\b[^>]*>(.*?)</li>', region, re.S | re.I):
            if m.group(1) is not None:
                h = re.fullmatch(r'FY\s*(\d{2})\s*/\s*(\d{2})', clean(m.group(1)))
                if not h or not self.fy_ok(h.group(1), h.group(2)):
                    raise Problem(f'{self.GOV}: the Executive Orders block has a heading "{clean(m.group(1))[:40]}" that is not a fiscal year (FY 25/26)')
                fy = f'20{h.group(1)}-{h.group(2)}'
                continue
            li = m.group(2)
            a = re.search(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', li, re.S | re.I)
            t = re.search(r'<time\b[^>]*\bdatetime="(\d{4}-\d{2}-\d{2})(?:T[^"]*)?"[^>]*>(.*?)</time>', li, re.S | re.I)
            if fy is None or not a or not t:
                raise Problem(f'{self.GOV}: a row of the Executive Orders block has no fiscal-year heading above it, no link or no date: "{clean(li)[:70]}"')
            path = htmllib.unescape(a.group(1)).strip()
            if not re.fullmatch(r'/governor/mills/official_documents/executive-orders/[A-Za-z0-9_.%~-]+', path):
                raise Problem(f'{self.GOV}: "{clean(a.group(2))[:60]}" links {path[:80]}, which is not an order page of the Governor\'s')
            d = re.fullmatch(r'([A-Z][a-z]+)\.? (\d{1,2}), (\d{4})', clean(t.group(2)))
            date = iso_date(d.group(1), d.group(2), d.group(3)) if d else None
            if not date or self.days(date, t.group(1)) > 1:
                raise Problem(f'{self.GOV}: "{clean(a.group(2))[:60]}" has a date ("{clean(t.group(2))}", {t.group(1)}) that is not one, or the two differ by more than a day')
            title = clean(a.group(2))
            n = re.match(r'Executive Order\s+(?:No\.\s*)?(\d[0-9A-Za-z-]*)\s*:\s*(.+)$', title)
            num, title = (self.norm_number(n.group(1)), n.group(2).strip()) if n else (None, title)
            if date >= FROM:
                out.append({'fy': fy, 'num': num, 'date': date, 'title': title, 'page': self.HOST + path})
        if not out:
            raise Problem(f'{self.GOV}: no order was found in the Executive Orders block, so the page is not what this expects')
        return out

    @staticmethod
    def take_page(s, g):
        s.update(page=g['page'], url=g['page'], date=g['date'], title=g['title'])

    def list(self, fetch, today):
        if today > datetime.date.fromisoformat(self.TERM_ENDS) + datetime.timedelta(days=self.GRACE_DAYS):
            raise Problem('Maine: Governor Mills left office on January 6, 2027, and this reads only her orders: not reading Maine until it is pointed at the new Governor\'s pages')
        stubs = self.law_rows(fetch.fresh(self.LAW))
        by = {(s['fy'], s['num']): s for s in stubs}
        gov = self.gov_rows(fetch.fresh(self.GOV))
        claimed, numberless = set(), []
        for g in gov:
            if g['num'] is None:
                numberless.append(g)
                continue
            key = (g['fy'], g['num'])
            if key in claimed:
                raise Problem(f'Maine: the Governor\'s list has two orders numbered {g["num"]} in FY {g["fy"][2:4]}/{g["fy"][5:]}')
            claimed.add(key)
            if key in by:
                l = by[key]
                # one number, two orders: the table's order would vanish under the Governor's page. A retitled order or a one-sided typo still shows the same words or a date within a week.
                if self.title_words(l['title']) != self.title_words(g['title']) and self.days(l['date'], g['date']) > 7:
                    raise Problem(f'Maine: the Governor\'s list and the table give different orders as No. {g["num"]} of FY {g["fy"][2:4]}/{g["fy"][5:]}: "{g["title"][:50]}" ({g["date"]}) and "{l["title"][:50]}" '
                                  f'({l["date"]}); not reading Maine until they agree')
                self.take_page(l, g)
                continue
            # not in the table under that number: newer than the table, or the same order under another number, which would be listed twice (and a later fix of the table would shrink the count)
            twin = [s for s in stubs if s['fy'] == g['fy'] and not s['page'] and self.title_words(s['title']) == self.title_words(g['title']) and self.days(s['date'], g['date']) <= 7]
            if twin:
                raise Problem(f'Maine: the Governor\'s list numbers "{g["title"][:60]}" {g["num"]} in FY {g["fy"][2:4]}/{g["fy"][5:]}, but the table numbers it {twin[0]["num"]}: not reading Maine until they agree')
            s = {'fy': g['fy'], 'num': g['num'], 'url': g['page']}
            self.take_page(s, g)
            stubs.append(s)
            by[key] = s
        # An order whose title has no number takes the table's number: the table's order of its fiscal year that has the same title (and, when two have, the one within a week of its date) and no page yet.
        for g in numberless:
            found = [s for s in stubs if s['fy'] == g['fy'] and not s['page'] and self.title_words(s['title']) == self.title_words(g['title'])]
            if len(found) > 1:
                found = [s for s in found if self.days(s['date'], g['date']) <= 7]
            if len(found) != 1:
                raise Problem(f'Maine: the Governor\'s order "{g["title"][:70]}" (FY {g["fy"][2:4]}/{g["fy"][5:]}, {g["date"]}) has no number in its title and the Law Library\'s table does not hold it yet, '
                              'so its number is not known: not reading Maine until the table lists it')
            self.take_page(found[0], g)
        for s in stubs:
            s['number'] = f'{s["num"]} FY {s["fy"][2:4]}/{s["fy"][5:]}'
        if len({self.row_id(s) for s in stubs}) != len(stubs):
            raise Problem('Maine: two orders came out with one number and fiscal year')
        return stubs

    # ---- the order of orders: by DATE, so `latest` is the newest signed (an amendment can be signed after the next number, and the 2023 amendment of an FY 19/20 order after the FY 21/22 ones)
    def key(self, s):
        return (s['date'], s['fy'], self.numkey(s['num']))

    def key_of(self, number, date):
        m = self.NUMBER_FY.match(number)
        if not m:
            raise Problem(f'Maine: the last read\'s latest order "{number}" is not a number this reads ("6 FY 25/26")')
        return (date, f'20{m.group(2)}-{m.group(3)}', self.numkey(m.group(1)))

    def row_id(self, s):
        return f'eo-me-{s["fy"]}-{s["num"].lower()}'

    def read(self, s, fetch):
        """An order with no page of its own is a PDF: no text, judged by its title. Otherwise the page's <article> is the order (the fiscal year, then WHEREAS ... to the last numbered section; the Governor's
        signature is in a block after it; the shortest real one has 1,072 characters). Everything else on the page, the <title>, the <h1>, the breadcrumb, a menu, a footer, can name AI and is not the order: a
        whole-page count of the order on AI gives 22 or 23, the order's own words name it 19 times."""
        if not s['page']:
            s['text'] = None
            return
        m = re.search(r'<article\b[^>]*\babout="([^"]*)"[^>]*>(.*?)</article>', fetch.page(s['page']), re.S | re.I)
        if not m or self.HOST + m.group(1) != s['page']:
            raise Problem(f'Maine Executive Order {s["number"]}: its page has no <article> for this order where this looks for the order\'s text')
        s['text'] = need(body_text(m.group(2)), 100, f'Maine Executive Order {s["number"]}')

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        where = "the Governor's list of executive orders" if s['page'] else "the Law Library's table of the Governor's executive orders"
        what = f"On {where}, dated {long_date(s['date'])}." + (' ' + TITLE_ONLY if mentions is None else '')
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'ME', 'body': 'Governor of Maine', 'date': s['date'], 'title': f'Executive Order {s["number"]}: {s["title"]}',
                'what': what, 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': None if mentions is None else int(mentions)}

    def title_ok(self, row, m):
        g = m.group(1)                               # "2024-25-2" or "2019-20-28-a-2": the fiscal year, then the number
        return row['title'].startswith(f'Executive Order {g[8:].upper()} FY {g[2:4]}/{g[5:7]}:')

# ───────────────────────────── Maryland ─────────────────────────────
class Maryland(Reader):
    """Maryland: the Governor's list of executive orders (governor.maryland.gov/official-actions/executive-orders), a server-rendered Drupal list of 50 rows a page (?page=0, 1, 2 ...), newest first. Every row links its order as a PDF
    (/media/<id>), so no order is ever opened and each is judged by its title alone; the list carries everything the reader needs, so nothing is kept between reads. The list holds Governor Moore's orders from January 2023 on and
    three legacy rows of 2007 and 2012, so the Hogan years (2019 to 2022) are not on it. Not read at all: regs.maryland.gov, which holds the text of some orders, because its pages ask scrapers to use its bulk download instead.

    Traps on the real list: an order's number is not a field but part of its title, in three styles ("EO 01.01.2026.22 Title", "Title (EO# 01.01.2023.05)", "EO 01.01.2026.16_Title") and sometimes two of them at once, and a title that renews or
    rescinds another order names that order's number as well, so only the number in the leading "EO ..." or the trailing "(EO# ...)" is the order's own. Three rows have no number (a clemency order, and the procurement order of 2024 twice,
    once as "(Clean Copy)"). A number can be listed twice (two files for one order, or an order listed again months later), so an order is kept once, as the first date it was listed. Because a row may have no number, the record's `latest`
    carries none (numbered = False), as California's does."""
    code, name, source, unit, numbered = 'MD', 'Maryland', 'governor.maryland.gov', 'orders', False
    how = ("read from the Governor's list of executive orders on governor.maryland.gov, which holds Governor Moore's orders from January 2023 on (the earlier Governor's are not on it); "
           "the orders are PDFs, so each is judged by its title alone")
    judged, stateless = 'title', True
    url_re = re.compile(r'^https://governor\.maryland\.gov/media/\d+$')
    id_re = re.compile(r'^eo-md-(\d{2}\.\d{2}\.\d{4}\.\d{1,3}|media-\d+)$')
    LIST = 'https://governor.maryland.gov/official-actions/executive-orders?page={}'
    MAX_PAGES = 20
    SUMMARY = re.compile(r'Displaying\s+(\d+)\s*-\s*(\d+)\s+of\s+(\d+)\s+results')
    ITEM = re.compile(r'<li class="maryland-listing-item">(.*?)</li>', re.S)
    NUM = r'\d{2}\.\d{2}\.\d{4}\.\d{1,3}'
    # the order's own number: at the start ("EO 01.01.2026.22 - Title", "EO 01.01.2026.14 <en dash> Title", "EO 01.01.2026.16_Title") or at the end in parentheses ("(EO# 01.01.2023.05)", and "(EO 01.01.2026.10)" once)
    LEAD = re.compile(r'^EO#?\s*(' + NUM + r')(?![\d.])[\s\-\u2013\u2014_:]*')
    TRAIL = re.compile(r'[\s\-\u2013\u2014]*\(\s*EO#?\s*(' + NUM + r')\s*\)\s*$')
    COPY = re.compile(r'\s*\(\s*Clean Copy\s*\)\s*$', re.I)

    def items(self, src):
        """The rows of one page: (the order's number or None, its title, its date, its PDF's link, that link's media id)."""
        out = []
        for blk in self.ITEM.findall(src):
            a = re.search(r'<a\b[^>]*class="maryland-listing-item__title"[^>]*>', blk)
            href = re.search(r'href="(/media/(\d+))"', a.group(0)) if a else None
            t = re.search(r'class="maryland-link__document-title">(.*?)</span>', blk, re.S)
            d = re.search(r'class="maryland-listing-item__date">\s*(.*?)\s*</div>', blk, re.S)
            e = re.search(r'class="maryland-listing-item__eyebrow">(.*?)</div>', blk, re.S)
            if not (href and t and d):
                raise Problem('Maryland: a row of the Governor\'s list has no link to a /media file, title or date where this looks for them')
            raw = clean(t.group(1))
            if not re.search(r'executive order', clean(e.group(1)) if e else '', re.I):
                raise Problem(f'Maryland: "{raw[:60]}" is not marked as an executive order on the Governor\'s list')
            dm = re.match(r'([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})$', clean(d.group(1)))
            date = iso_date(dm.group(1), dm.group(2), dm.group(3)) if dm else None
            if not date:
                raise Problem(f'Maryland: "{raw[:60]}" has the date "{clean(d.group(1))[:30]}", which is not a date this reads')
            lead, trail = self.LEAD.match(raw), self.TRAIL.search(raw)
            if lead and trail and lead.group(1) != trail.group(1):
                raise Problem(f'Maryland: "{raw[:60]}" names two order numbers of its own ({lead.group(1)} at the start, {trail.group(1)} at the end)')
            title = raw[lead.end():] if lead else raw
            title = self.TRAIL.sub('', title) if self.TRAIL.search(title) else title
            title = title.strip()
            number = (lead or trail).group(1) if (lead or trail) else None
            if number is None and re.search(r'\bEO\b|' + self.NUM, raw):
                raise Problem(f'Maryland: "{raw[:60]}" has an order number in a place this does not read (the start, "EO ...", or the end, "(EO# ...)")')
            if not title:
                raise Problem(f'Maryland: the row for {number or raw[:30]} has no title')
            out.append({'number': number, 'title': title, 'date': date, 'url': 'https://governor.maryland.gov' + href.group(1), 'media': int(href.group(2))})
        return out

    def list(self, fetch, today):
        rows, total, page = [], None, 0
        while True:
            src = fetch.fresh(self.LIST.format(page))
            m = self.SUMMARY.search(src)
            if not m:
                raise Problem('Maryland: the Governor\'s list has no "Displaying 1 - 50 of 118 results" line, so the page is not what this expects')
            first, last, n = (int(x) for x in m.groups())
            got = self.items(src)
            if first != len(rows) + 1 or len(got) != last - first + 1 or last > n or (total is not None and n != total):
                raise Problem(f'Maryland: page {page} says "Displaying {first} - {last} of {n}" but holds {len(got)} rows after {len(rows)} read (or the list changed while it was read): not reading Maryland until that is looked at')
            total = n
            rows += got
            if last >= total:
                break
            page += 1
            if page >= self.MAX_PAGES:
                raise Problem(f'Maryland: more than {self.MAX_PAGES} pages of orders, more than this expects')
        by, copies = {}, {}
        for r in rows:
            if r['date'] < FROM:
                continue
            if r['number']:
                by.setdefault(r['number'], []).append(r)
            else:
                by_title = self.COPY.sub('', r['title']).lower()
                copies.setdefault((r['date'], by_title), []).append(r)
        # An order listed twice is one order: the earliest date (then the fuller title, then the older file) is the one kept. "(Clean Copy)" is a second file of the unnumbered procurement order of 2024.
        stubs = [min(g, key=lambda r: (r['date'], -len(r['title']), r['media'])) for g in by.values()]
        stubs += [min(g, key=lambda r: (bool(self.COPY.search(r['title'])), r['media'])) for g in copies.values()]
        for s in stubs:
            s['seq'] = int(s['number'].split('.')[-1]) if s['number'] else 0
        if not stubs:
            raise Problem('Maryland: no executive order since 2019 was found on the Governor\'s list')
        return stubs

    def key(self, s):
        return (s['date'], s['seq'], s['media'])

    def key_of(self, number, date):
        return (date, 0, 0)

    def row_id(self, s):
        return f'eo-md-{s["number"]}' if s['number'] else f'eo-md-media-{s["media"]}'

    def read(self, s, fetch):
        s['text'] = None                  # the orders are PDFs, which are never read

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        title = f'Executive Order {s["number"]}: {s["title"]}' if s['number'] else s['title']
        what = f'On the Governor\'s list of executive orders, dated {long_date(s["date"])}.' + (' ' + TITLE_ONLY if mentions is None else '')
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'MD', 'body': 'Governor of Maryland', 'date': s['date'], 'title': title,
                'what': what, 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': mentions}

    def title_ok(self, row, m):
        return m.group(1).startswith('media-') or row['title'].startswith(f'Executive Order {m.group(1)}: ')

# ───────────────────────────── Michigan ─────────────────────────────
class Michigan(Reader):
    """Michigan: the Governor's executive orders on michigan.gov/whitmer, read from the search that the list page itself runs. The page "State Orders and Directives" is an empty shell until its
    JavaScript calls the site's own search (a Sitecore SXA endpoint that answers an ordinary GET with JSON): one item for every order and every directive since 2019 (354 of them, 276 of them executive
    orders), each with its title, its link and the date the page shows. The search's three identifiers (s, v, itemid) are read from the settings the list page carries for it on every run and are not
    written down here, so a rebuilt site is followed and a changed one fails closed. The alternative was the sitemap (one request for every address), and it was passed over on purpose: it has no titles
    and no displayed dates (one address's date is not the displayed one), so the kind, number and date of all 354 pages would have to be read from the pages themselves every day, because nothing is
    kept between reads about the orders that are not listed. The search gives all of that in 8 requests, and its own count says whether the read is complete.

    What the list holds and what is done with it. Executive directives (78 of them) share the list and are not executive orders: they are left out, and the kind is taken from the title, because the
    address is no marker (7 of 354 addresses start with neither word, and the slug of an order can name a different order's subject). Titles come in many spellings ("Executive Order 2022-11: Title",
    "EXECUTIVE ORDER No. 2026-13 Title" with no colon, "Executive Order 2019-04 - Title", "Executive Order 2021-4 Title", and seven orders of 2019 whose title is only the number), and the number is
    written 2019-07 on some pages and 2019-1 on others, so it is read as numbers and kept without a leading zero: one order, one id. Executive Order 2019-1 is on the list twice, and the second page
    carries a placeholder date (January 1, 2019, the day Governor Whitmer took office, where the order itself is dated January 28): one row, the later date. In 2020 the state marks 170 orders in
    their titles " - RESCINDED": that is the only status its list publishes, and it is read as the row's status (and left out of the title). The date is the one the list shows, which for one order
    (2025-9) is not the date in its address. Eight orders of 2020 (2020-2, -3, -4, -6, -87, -155, -164, -191) are on neither the list nor the sitemap, so they are not read.

    An order's own page holds its whole text in HTML, between the menu (about 4,300 characters that name no AI) and a block of tags, the contact block and a "Related News" footer that names other news.
    The text is cut at the first of those three markers rather than by counting </div>s, so that an unbalanced tag inside a pasted order cannot move the cut and a headline in the footer cannot credit an
    order with mentions that belong to something else. The incremental read goes by the order's number (year, then number) and not by its date: the date is a field an editor can change."""
    code, name, source, unit = 'MI', 'Michigan', 'michigan.gov', 'orders'
    how = ("read from the Governor's list of state orders and directives on michigan.gov, each executive order from its own page "
           "(the executive directives on that list are a different kind of document and are left out, and a few orders of 2020 are not on the list)")
    judged, stateless, has_status = 'text', False, True
    url_re = re.compile(r'^https://www\.michigan\.gov/whitmer/news/state-orders-and-directives/\d{4}/\d{2}/\d{2}/\S+$')
    id_re = re.compile(r'^eo-mi-(\d{4}-\d{1,3})$')
    HOST = 'https://www.michigan.gov'
    FOLDER = '/whitmer/news/state-orders-and-directives/'
    LIST = HOST + '/whitmer/news/state-orders-and-directives'
    PAGE = 50                         # items asked for at a time: 100 timed out for the survey, and 50 sometimes does (the client tries again); the read goes by what the search sends, not by this number
    SORT = 'Article Date,Descending'  # what the page's own search asks for, used only when its settings do not say
    MAX_REQUESTS = 40                 # 354 items are 8 requests of 50; this allows a search that sends only 10 at a time
    PAUSE = 5                         # seconds the Fetcher waits after each request (the core's own is 1.5): michigan.gov stalled a client that asked that fast, see list()
    DASH = '\\-' + chr(0x2013) + chr(0x2014)
    PROPS = re.compile(r'''\bdata-properties=(["'])(.*?)\1''', re.S)
    TITLE = re.compile(r'^Executive\s+(Order|Directive)\s+(?:No\.?\s*)?(\d{4})\s*-\s*(\d{1,3})\b(.*)$', re.I | re.S)
    BODY = re.compile(r'<div\b[^>]*\bclass="[^"]*\bnews-item__section-content\b[^"]*"[^>]*>')
    BODY_ENDS = re.compile(r'news-item__section-tags|news-item__section-header|section__pagefooter')

    def properties(self, shell):
        """The settings of the component that shows the results, on the list page. Its markup is `data-properties='{&quot;endpoint&quot;:...}'` (single quotes round entity-escaped JSON), and the other
        components carry the same attribute: the search box has the same endpoint and the same s and itemid, but an empty v (it is not the one that shows the results, and asking with its v gets nothing),
        so the component picked is the one that names the endpoint and has all of s, v and itemid."""
        for m in self.PROPS.finditer(shell):
            try:
                p = json.loads(htmllib.unescape(m.group(2)))
            except ValueError:
                continue
            if isinstance(p, dict) and '/sxa/search/results' in str(p.get('endpoint', '')) and all(isinstance(p.get(k), str) and p[k] for k in ('s', 'v', 'itemid')):
                break
        else:
            raise Problem(f'Michigan: {self.LIST} has no search component (a data-properties setting with the search endpoint and its s, v and itemid), so the page is not what this expects')
        if not urllib.parse.urljoin(self.LIST, p['endpoint']).startswith(self.HOST + '/'):
            raise Problem(f'Michigan: the search component points at {p["endpoint"][:60]}, which is not on {self.HOST}')
        return p

    def search_url(self, props, offset):
        q = [('s', props['s']), ('itemid', props['itemid']), ('sig', props.get('sig') or ''), ('autoFireSearch', 'true'), ('v', props['v']), ('p', str(self.PAGE)),
             ('o', props.get('defaultSortOrder') or self.SORT), ('e', str(offset))]
        return urllib.parse.urljoin(self.LIST, props['endpoint']) + '?' + urllib.parse.urlencode(q)

    def parse_title(self, title):
        """(kind, number, subject, rescinded) for "Executive Order 2022-11: Title" in any of its spellings, or None. The number has no leading zero ("2019-07" is "2019-7") and the subject has neither
        the separator after the number (a colon, a hyphen or nothing) nor the state's " - RESCINDED" mark, which is returned as the last item."""
        m = self.TITLE.match(title)
        if not m:
            return None
        subject = re.sub(r'^[\s:' + self.DASH + r']+', '', m.group(4)).strip()
        mark = re.search(r'(?:^|\s)[' + self.DASH + r']\s*RESCINDED$', subject, re.I)
        if mark:
            subject = subject[:mark.start()].strip()
        return m.group(1).lower(), f'{m.group(2)}-{int(m.group(3))}', subject, bool(mark)

    def entry(self, r):
        """One item of the search: its Id, its address and an Html fragment with the title in an <h3> and the displayed date in a hidden <strong class="upcoming-event-location">."""
        try:
            rid, path, frag = r['Id'], r['Url'], r['Html']
        except (KeyError, TypeError):
            raise Problem('Michigan: an item of the search lacks its Id, Url or Html')
        if not (isinstance(rid, str) and isinstance(path, str) and isinstance(frag, str)) or not path.startswith(self.FOLDER):
            raise Problem(f'Michigan: an item of the search ({str(path)[:70]}) is not a page under {self.FOLDER}, so the search is not what this expects')
        h3 = re.search(r'<h3\b[^>]*>(.*?)</h3>', frag, re.S)
        title = clean(h3.group(1)) if h3 else ''
        parsed = self.parse_title(title)
        if not parsed:
            raise Problem(f'Michigan: the item "{title[:70]}" does not start "Executive Order" or "Executive Directive" followed by its number, which is all this reads')
        when = re.search(r'upcoming-event-location[^>]*>\s*([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})\s*</strong>', frag)
        date = iso_date(*when.groups()) if when else None
        if not date:
            raise Problem(f'Michigan: the item "{title[:70]}" has no date this can read')
        kind, number, subject, rescinded = parsed
        return {'id': rid, 'kind': kind, 'number': number, 'date': date, 'subject': subject, 'rescinded': rescinded, 'url': self.HOST + path}

    def list(self, fetch, today):
        # michigan.gov is slow and stalls a client that asks quickly: two live reads on 2026-12-04 (1.5 s between requests) each hung for 60 s on one order page after a burst of about ten requests in twenty
        # seconds, and the 23 requests before the first hang had three waits of 30 to 40 s, while one request for the page that had hung was answered at once a minute later. A rate limit is the likely
        # cause and was not confirmed. The Fetcher waits `pause` seconds after every request that used the network, so a longer pause spreads this state's requests out (a daily read is 10 requests and a
        # few pages, the first read of 275 pages takes about half an hour); the Fetcher is this state's own, so no other state waits longer.
        fetch.pause = max(fetch.pause, self.PAUSE)
        props = self.properties(fetch.fresh(self.LIST))
        found, offset = {}, 0
        for _ in range(self.MAX_REQUESTS):
            try:
                got = json.loads(fetch.fresh(self.search_url(props, offset)))
            except ValueError as e:
                raise Problem(f'Michigan: the search did not send JSON ({e})')
            results, count = (got.get('Results'), got.get('Count')) if isinstance(got, dict) else (None, None)
            if not isinstance(results, list) or not isinstance(count, int) or isinstance(count, bool):
                raise Problem('Michigan: the search did not send a list of items with a count of them')
            if count < 1:
                raise Problem('Michigan: the search counts no items')
            if not results:
                raise Problem(f'Michigan: the search counts {count} items but sent none from the {offset}th')
            for r in results:
                it = self.entry(r)
                found.setdefault(it['id'], it)          # a page that overlaps the last one (the list grew while it was read) repeats an item
            offset += len(results)
            if offset >= count:
                break
        else:
            raise Problem(f'Michigan: the search needed more than {self.MAX_REQUESTS} requests to send its items, which is more than this expects')
        if len(found) != count:
            raise Problem(f'Michigan: the search counts {count} items but sent {len(found)} different ones: the list changed while it was read, or its pages do not line up (the next read tries again)')
        by_number = {}
        for it in found.values():
            if it['kind'] == 'order' and it['date'] >= FROM:
                by_number.setdefault(it['number'], []).append(it)
        stubs = []
        for number, group in by_number.items():
            if len(group) > 1:
                if len({re.sub(r'\W+', '', g['subject']).casefold() for g in group}) > 1:
                    raise Problem(f'Michigan: the list has more than one executive order numbered {number}, and they are not about the same thing: look at the list')
                group.sort(key=lambda g: g['date'], reverse=True)       # the sort is stable: equal dates keep the list's order
            stubs.append(group[0])
        if not stubs:
            raise Problem('Michigan: the list has no executive order')
        return stubs

    def key(self, s):
        return number_tuple(s['number'])

    def key_of(self, number, date):
        return number_tuple(number)

    def row_id(self, s):
        return f'eo-mi-{s["number"]}'

    def read(self, s, fetch):
        """An order's own page: the order's text is inside <div class="news-item__section-content">, and the page's <h1> is the same title as the list's (a page headed as another order is not read)."""
        n = s['number']
        src = fetch.page(s['url'])
        h1 = re.search(r'<h1\b[^>]*>(.*?)</h1>', src, re.S)
        seen = self.parse_title(clean(h1.group(1))) if h1 else None
        if seen and seen[:2] != ('order', n):
            raise Problem(f'Michigan Executive Order {n}: its page is headed "{clean(h1.group(1))[:60]}", which is another order')
        start = self.BODY.search(src)
        if not start:
            raise Problem(f'Michigan Executive Order {n}: its page has no news-item__section-content where this looks for the order\'s text')
        end = self.BODY_ENDS.search(src, start.end())
        if not end:
            raise Problem(f'Michigan Executive Order {n}: its page has no tags, contact block or footer after the text, so this cannot tell where the order ends')
        cut = src.rfind('<', start.end(), end.start())          # the start of the tag that holds the marker, so that no half tag is left in the text
        s['text'] = need(body_text(src[start.end():cut if cut >= 0 else end.start()]), 100, f'Michigan Executive Order {n}')

    def rule_title(self, s):
        return s['subject']

    def outcome(self, s):
        return "Rescinded, as the Governor's list marks it" if s['rescinded'] else NO_STATUS

    def row(self, s, in_title, mentions):
        title = f'Executive Order {s["number"]}' + (f': {unshout(s["subject"])}' if s['subject'] else '')
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'MI', 'body': 'Governor of Michigan', 'date': s['date'], 'title': title,
                'what': f"On the Governor's list of state orders and directives, which dates it {long_date(s['date'])}.", 'outcome': self.outcome(s), 'url': s['url'],
                'inTitle': bool(in_title), 'mentions': int(mentions)}

    def refresh(self, row, s):
        """The list is read again every time and its editors change a title, a date or a mark: a row kept from an earlier read is the list's as of today, with the judgement it was given when it was first read."""
        return self.row(s, row['inTitle'], row['mentions'])

# ───────────────────────────── New Jersey ─────────────────────────────
class NewJersey(Reader):
    """New Jersey: the Governors' lists in the State's Infobank (nj.gov/infobank/eo), each Governor's orders in one static HTML table (Number, Description, Date Issued), the order itself a PDF that is
    never read. The Infobank gives an order no title, only a one-line description that is sometimes the order's own operative sentence and sometimes a press-release headline ("Governor Murphy Signs
    Executive Order to establish the Artificial Intelligence Task Force ..."); the PDF starts "EXECUTIVE ORDER NO. 346 WHEREAS ..." with no title either, so that description is the title, the rule runs
    on it, and every order is judged by it alone. Numbering restarts with each Governor (Murphy's 346 of 2023, Sherrill's 1 of 2026), so a row's id carries the Governor's name and no two orders share one.
    The Governors are found from the Infobank's front page (one card each, a folder numbered 056murphy, 057sherrill), so the next Governor is read when the Infobank adds one. The Governor's folder
    itself answers 200 with a page that only redirects by JavaScript, so the list is asked for at approved/eo_archive.shtml. Traps in the tables: the two Governors' dates are written differently
    (Murphy's "2023/10/10", Sherrill's "10/10/2023"); an appendix is a row of its own ("2A", "3 App. A", and a second row numbered 281 whose description is "EO 281 Appendix") and is not an order, so it is
    skipped; one order's row appears twice, exactly alike (282), and is kept once; four descriptions end with a link to the order's appendix ("... Across State Government - Appendix To Executive Order No.
    275"), cut off before the link; one of Sherrill's starts with a fragment the state left ("Governor Sherrill declares State of EmergeThe State of Emergency ...") and is kept as the state wrote it. The
    one date is the list's "Date Issued" (an order can take effect later: Sherrill's 14 is issued on February 21, 2026 and takes effect on the 22nd). No status is published (an order that ends an
    emergency is another order)."""
    code, name, source, unit = 'NJ', 'New Jersey', 'nj.gov', 'orders'
    how = ("read from the Governors' lists of executive orders in the State's Infobank (Governor Murphy's from 2019 and Governor Sherrill's), each order judged by the one-line description its list gives, "
           "because the orders themselves are PDFs, which this site does not read (an appendix that the list gives a row of its own is not counted as an order)")
    judged, stateless = 'title', True
    url_re = re.compile(r'^https://(?:www\.)?nj\.gov/infobank/eo/\d{3}[a-z]+/pdf/\S+\.(?i:pdf)$')
    id_re = re.compile(r'^eo-nj-([a-z]+-\d+)$')
    HOME = 'https://nj.gov/infobank/eo/'
    LIST = 'https://nj.gov/infobank/eo/{}/approved/eo_archive.shtml'
    FIRST = 56                   # the Infobank numbers its Governors' folders; 056 (Murphy, from January 2018) is the first whose orders reach 2019 (055, Christie, ended in January 2018)
    FOLDER = re.compile(r'href="(?:https?://(?:www\.)?nj\.gov)?/infobank/eo/(\d{3})([a-z]+)(?=[/"#?])', re.I)
    LINK = re.compile(r'^(?:https?://(?:www\.)?nj\.gov)?(/infobank/eo/\d{3}[a-z]+/pdf/([^/?#]+))$', re.I)
    COLUMNS = ['Number', 'Description', 'Date Issued']

    def governors(self, fetch):
        """[(folder number, name)] of every Governor from FIRST on, read off the Infobank's front page (the cards and the footer name each one; commented-out template code is not a link)."""
        src = re.sub(r'(?s)<!--.*?-->', '', fetch.fresh(self.HOME))
        found = sorted({(int(n), slug.lower()) for n, slug in self.FOLDER.findall(src) if int(n) >= self.FIRST})
        if not found:
            raise Problem(f'New Jersey: no Governor from folder {self.FIRST:03d} on is linked on {self.HOME}, so the front page is not what this expects')
        return found

    @staticmethod
    def day(text):
        """ISO date from Murphy's "yyyy/mm/dd" or Sherrill's "mm/dd/yyyy"; None for anything else."""
        m = re.fullmatch(r'(\d{4})/(\d{2})/(\d{2})', text)
        if m:
            y, mo, d = m.group(1), m.group(2), m.group(3)
        else:
            m = re.fullmatch(r'(\d{2})/(\d{2})/(\d{4})', text)
            if not m:
                return None
            y, mo, d = m.group(3), m.group(1), m.group(2)
        try:
            return datetime.date(int(y), int(mo), int(d)).isoformat()
        except ValueError:
            return None

    def rows(self, src, folder, slug, limit):
        """The orders signed on or after FROM in one Governor's table, as stubs; appendices are skipped, and a row this cannot read stops the read."""
        who = slug.title()
        tbl = re.search(r'<table\b[^>]*\bid="eo"[^>]*>(.*?)</table>', re.sub(r'(?s)<!--.*?-->', '', src), re.S)
        if not tbl or '</thead>' not in tbl.group(1):
            raise Problem(f'New Jersey: Governor {who}\'s page has no table of orders (id="eo") with a header where this looks for it')
        head, body = tbl.group(1).split('</thead>', 1)
        cols = [clean(h) for h in re.findall(r'<th\b[^>]*>(.*?)</th>', head, re.S)]
        if cols != self.COLUMNS:
            raise Problem(f'New Jersey: Governor {who}\'s table has the columns {cols}, not {self.COLUMNS}, so this cannot tell which cell is the number, the description and the date')
        trs = re.findall(r'<tr\b[^>]*>(.*?)</tr>', body, re.S)
        if len(trs) != len(re.findall(r'<tr\b', body)):
            raise Problem(f'New Jersey: a row of Governor {who}\'s table is not closed, so the table is not what this expects')
        out = []
        for tr in trs:
            cells = re.findall(r'<td\b[^>]*>(.*?)</td>', tr, re.S)
            a = re.fullmatch(r'\s*<a\b[^>]*?\bhref="([^"]+)"[^>]*>(.*?)</a>\s*', cells[0], re.S) if len(cells) == 3 else None
            if not a:
                raise Problem(f'New Jersey: a row of Governor {who}\'s table is not a number with a link, a description and a date: "{clean(tr)[:60]}"')
            href, num = htmllib.unescape(a.group(1)).strip(), clean(a.group(2))
            if re.search(r'appendix', href, re.I) or re.search(r'\bapp\b', num, re.I) or re.fullmatch(r'\d+[A-Za-z]', num):
                continue                                  # an appendix has a row of its own ("2A", "3 App. A", "EO-281-APPENDIX.pdf") and is not an order
            link = self.LINK.match(href)
            order = re.fullmatch(r'EO-(\d+)\.pdf', urllib.parse.unquote(link.group(2)), re.I) if link else None
            if not (order and order.group(1) == num):
                raise Problem(f'New Jersey: Governor {who}\'s list has a row numbered "{num}" linked to "{href[:70]}", which is neither an order\'s PDF (EO-{num}.pdf) nor an appendix')
            when = clean(cells[2])
            date = self.day(when)
            if not date:
                raise Problem(f'New Jersey Executive Order {num} ({who}): the list gives the date "{when[:20]}", which is not a date this reads (yyyy/mm/dd or mm/dd/yyyy)')
            if date > limit:
                raise Problem(f'New Jersey Executive Order {num} ({who}): the list dates it {date}, after today')
            if date < FROM:
                continue
            raw = cells[1]
            cut = re.search(r'<a\b[^>]*href="[^"]*appendix[^"]*"', raw, re.I)      # four descriptions end with a link to the appendix: " - Appendix To Executive Order No. 275"
            desc = clean(raw[:cut.start()] if cut else raw).rstrip(' -')
            if not desc:
                raise Problem(f'New Jersey Executive Order {num} ({who}): the list gives it no description')
            out.append({'number': num, 'gov': slug, 'folder': folder, 'date': date, 'title': desc, 'url': 'https://nj.gov' + link.group(1)})
        if not out and not trs:
            raise Problem(f'New Jersey: Governor {who}\'s table has no row')
        return out

    def list(self, fetch, today):
        limit = (today + datetime.timedelta(days=1)).isoformat()      # a day of slack: the state dates an order in its own day
        stubs = {}
        for folder, slug in self.governors(fetch):
            for s in self.rows(fetch.fresh(self.LIST.format(f'{folder:03d}{slug}')), folder, slug, limit):
                k = (folder, s['number'])
                if k in stubs and stubs[k] != s:
                    raise Problem(f'New Jersey: Governor {slug.title()}\'s list has two different rows for Executive Order {s["number"]}')
                stubs[k] = s                              # an exact repeat (Murphy's 282 is listed twice) is one order
        if not stubs:
            raise Problem('New Jersey: no executive order was found')
        return list(stubs.values())

    def key(self, s):
        return (s['date'], s['folder'], int(s['number']))

    def row_id(self, s):
        return f'eo-nj-{s["gov"]}-{s["number"]}'

    def read(self, s, fetch):
        s['text'] = None                                  # the order is a PDF, which is never read

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        who = s['gov'].title()
        what = f'On Governor {who}\'s list of executive orders in the State\'s Infobank, issued on {long_date(s["date"])}; the list gives a one-line description of the order, used here as its title.'
        if mentions is None:
            what += ' ' + TITLE_ONLY
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'NJ', 'body': 'Governor of New Jersey', 'date': s['date'], 'title': f'Executive Order {s["number"]} ({who}): {s["title"]}',
                'what': what, 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': None if mentions is None else int(mentions)}

    def title_ok(self, row, m):
        gov, number = m.group(1).rsplit('-', 1)
        return row['title'].startswith(f'Executive Order {number} ({gov.title()}): ')

# ───────────────────────────── North Carolina ─────────────────────────────
class NorthCarolina(Reader):
    """North Carolina: the Governor's list of executive orders (governor.nc.gov/news/executive-orders) and each order's own page. Judged by text where the page carries the order as HTML (every one of
    Governor Stein's, from January 2025) and by title where it does not (most of Governor Cooper's, 2019 to 2024, whose pages hold only a PDF).

    THE LIST IS A LIST OF DOCUMENTS, NOT OF ORDERS. A Drupal table, twenty rows to a page, newest first by a "Last Updated" date, 433 rows in 22 pages in December 2026. Besides the order itself it holds
    the Council of State's concurrence ("Council of State Concurrence for Executive Order No. 31", "... COS Concurrence Record"), FAQ sheets, Spanish translations ("Executive Order No. 274 Spanish"), a stray
    vote ("COSVotePTCSixteen9.22.23"), and a COVID-era run of file names ("EO121 Stay at Home Order text"). A row is an order when its title opens with the number in one of the forms the site has used
    (ORDER); the rows that are about an order (SUPPLEMENT) are dropped; a row that says "executive order" and is neither stops the read, so a new form is looked at and not silently skipped.

    THE NUMBERS RESTART WITH THE GOVERNOR. Cooper's ran 1 to 331 (2017 to 2024), Stein's start again at 1 on 2025-01-01, so "Executive Order No. 24" is two orders (Cooper's, 2017, is before 2019 and not read). An
    order's identity is (governor, number), the governor being told by the date, and the id carries it: eo-nc-stein-24, eo-nc-cooper-275. Where the site lists one number twice under two links (113, 194, 203,
    230, 236 are in the list, with a "-0" or "-2" at the end of the second link), the earliest is the order.

    THE PAGING IS NOT STABLE, SO THE READ ASKS THE LIST'S OWN SEARCH FOR WHAT THE PAGES MISS. The rows are sorted by a date that many rows share, and Drupal does not break the tie the same way for two page requests:
    a row at the end of one page can open the next (231 and 214 do), and the row that should have been there is then in neither. Proof, in December 2026: orders 215 and 232 are on the site and in none of its pages
    (the list holds their Spanish translations and FAQs and not them), and the list's own filter, which matches a title ("?combine=215"), finds both. A Governor numbers consecutively, so the read lists the pages (19
    of the 22: it stops at the first page with nothing since 2019), finds the numbers missing from each Governor's run (11 in December 2026), and asks the search for each (a short number is in many titles,
    so its pages are followed until the order turns up, SEARCH_PAGES at most). It found 215 and 232; for the other nine (98, 99, 104 to 106, 110, 226, 233, 287) it finds no order, and an answer that
    is neither rows nor its own "no results" message (view-empty) stops the read. A row is kept once whatever page or search gave it; more than MAX_GAPS gaps stop the read. What this cannot see is an order
    missing at the end of a run (the newest of a Governor's has no later number to show a gap): the next day's list moves the page edges and shows it, and the core's checks cover the rest (a count that falls
    stops the read and the last good one is kept, a count that rises reads every order again).

    THE DATE is the list's "Last Updated" date, a day the Governor's staff enter by hand (noon UTC, so it cannot slip a day). For every order whose page was read in December 2026 it is the same day as
    the page's "First Published" and the date in the order's own heading, but the site does not say it is the day of signing, so the row says whose date it is.

    THE TEXT. An order's page has an article (class "file": the title, a link to the PDF) and then, for Stein's orders, a field with the order itself as HTML (pasted from Word: a word can be split in a dozen
    <span>s). The menus and the footer name AI too, so the text is cut to that field, from its start to the next field of the page (the page's terms and dates), and an order whose page has no such field
    is title-only. A Cooper-era page has the article and no field, its text being in a PDF at ".../open". Nothing is read from the PDF.

    NOT COVERED: Governor Cooper's orders of 2017 and 2018 (before 2019), an order the site does not list, and the text of any order the site gives only as a PDF. 160 orders of 2019 to 2024 and two of 2025
    are listed by number alone, so no title can name AI for them. No status is published: a termination is an order of its own ("Notice of Termination of Executive Order 26")."""
    code, name, source, unit = 'NC', 'North Carolina', 'governor.nc.gov', 'orders'
    how = ("read from the Governor's list of executive orders on governor.nc.gov (the date is the list's Last Updated date), each order from its own page where the page carries its text, as Governor Stein's "
           "orders from 2025 do; most of Governor Cooper's, from 2019 to 2024, are only a PDF and often listed by number alone, so each of those is judged by its title alone")
    judged, stateless = 'both', False
    url_re = re.compile(r'^https://governor\.nc\.gov/\S+$')
    id_re = re.compile(r'^eo-nc-(?:cooper|stein)-(\d+)$')
    HOST = 'https://governor.nc.gov'
    LIST = HOST + '/news/executive-orders'
    STEIN_FROM = '2025-01-01'        # Governor Stein's term began on 1 January 2025: from this day an order's number counts from 1 again
    MAX_PAGES = 40                   # the list has 22 pages; this only stops a pager that never ends
    MIN_TEXT = 300                   # a body shorter than this is not an order (the shortest real one, a notice of termination, runs to a thousand)
    MAX_GAPS = 30                    # numbers missing from a Governor's run that the list's own search is asked for (11 in December 2026); more than this is a list this does not understand
    SEARCH_PAGES = 5                 # pages of one search's results looked through for its number: a small number is in many titles ("7" is also in 17, 27, 37 and 327), and the page that has it can be the second
    ROW = re.compile(r'<tr class="nc-doc-row">(.*?)</tr>', re.S)
    LINK = re.compile(r'<a href="([^"]+)"[^>]*>(.*?)</a>', re.S)
    WHEN = re.compile(r'<time datetime="([^"]*)"[^>]*>(.*?)</time>', re.S)
    # "Executive Order No. 24: Title", "Executive Order 13: Title", "Executive Order No.36: Title", "Executive Order No. 23 Title" (no colon), "Executive Order. No. 285", "Executive Order No 3",
    # "Gov. Stein Executive Order 10" (a bare number), and the file names of 2020 and 2021: "EO221 Title", "EO 153 Title", "EO120". A number followed by a letter or by ".1" is not one this reads.
    ORDER = re.compile(r'^(?:Gov(?:ernor|\.)?\s+(?:Josh\s+)?(?:Stein|Cooper)\s+)?(?:Executive\s+Order|EO)\.?\s*(?:No\.?\s*|Number\s+)?(\d{1,4})(?!\w|\.\d)\s*(?:[:' + chr(0x2013) + r'-]\s*)?(.*)$', re.I | re.S)
    # The rows that are about an order and are not the order: the Council of State's concurrence, FAQs, guidance, and the Spanish translation ("Spanish" last, so a title that says it is dropped only when it is one).
    SUPPLEMENT = re.compile(r'^council of state\b|\bCOS\b|\bconcurrence\b|\bFAQs?\b|\badditional guid[ae]nce\b|\bspanish\s*$', re.I)
    ABOUT_AN_ORDER = re.compile(r'executive\s+order|\bEO\s*\d', re.I)
    # After the order's own field the page goes on with others (its terms, its dates), then closes the content section: the first of them ends the order. A page with neither is one this cannot cut.
    BODY = re.compile(r'<div[^>]*\bfield--name-field-document-entity-body\b[^>]*>')
    END = re.compile(r'<div class="field field--name-field-(?!document-entity-body)|</section>')
    ARTICLE = re.compile(r'<article\s+class="file"[^>]*>\s*<h1[^>]*>(.*?)</h1>', re.S)

    def list_url(self, n):
        return self.LIST if n == 0 else f'{self.LIST}?page={n}'

    def page(self, src):
        """One page of the list as (link, title, ISO date) for each row. The date is the `datetime` of the row's <time>; the day printed beside it must be the same one when this can read it."""
        out = []
        for blk in self.ROW.findall(src):
            a, w = self.LINK.search(blk), self.WHEN.search(blk)
            if not a or not w:
                raise Problem('North Carolina: a row of the list has no link or no date where this looks for them')
            title, iso = clean(a.group(2)), w.group(1)[:10]
            try:
                datetime.date.fromisoformat(iso)
            except ValueError:
                raise Problem(f'North Carolina: "{title[:60]}" in the list has a date this cannot read ({w.group(1)[:30]!r})')
            shown = re.fullmatch(r'([A-Z][a-z]+)\.?\s+(\d{1,2}),\s*(\d{4})', clean(w.group(2)))
            if shown and iso_date(*shown.groups()) not in (None, iso):
                raise Problem(f'North Carolina: "{title[:60]}" in the list is dated {iso} in the page\'s data and {clean(w.group(2))} on the screen')
            out.append((htmllib.unescape(a.group(1)).strip(), title, iso))
        return out

    def item(self, link, title, iso):
        """The stub for one row, or None when the row is not an order itself."""
        if self.SUPPLEMENT.search(title):
            return None
        m = self.ORDER.match(title)
        if not m:
            if self.ABOUT_AN_ORDER.search(title):
                raise Problem(f'North Carolina: the list has a row titled "{title[:80]}", which is not a title this reads as an order or as a document about one: not reading North Carolina until that is looked at')
            return None
        url = urllib.parse.urljoin(self.LIST, link)
        if not url.startswith(self.HOST + '/'):
            raise Problem(f'North Carolina Executive Order {m.group(1)}: the list links it to {url[:80]}, which is not governor.nc.gov')
        return {'number': str(int(m.group(1))), 'date': iso, 'era': 'stein' if iso >= self.STEIN_FROM else 'cooper', 'title': unshout(m.group(2).strip(' :.' + chr(0x2013) + '-')), 'url': url, 'text': None}

    def collect(self, rows, best, only=None):
        """Adds the orders among `rows` to `best` (one for each Governor and number: the earliest row, which is the order itself and not a later copy), the ones numbered `only` when that is given."""
        for link, title, iso in rows:
            if iso < FROM:
                continue
            s = self.item(link, title, iso)
            if s and (only is None or int(s['number']) == only):
                k = (s['era'], s['number'])
                if k not in best or (s['date'], s['url']) < (best[k]['date'], best[k]['url']):
                    best[k] = s

    def search(self, fetch, n):
        """The rows the list's own search finds for a number (a filter on the title, `?combine=215`; it pages as the list does, newest first), as many pages of them as it takes to find the number. The few rows of
        a long number cannot be hidden by the paging, but a short one is in many titles and Governor Stein's order, the newest, can be after twenty others."""
        rows = []
        for p in range(self.SEARCH_PAGES):
            src = fetch.fresh(f'{self.LIST}?combine={n}' + (f'&page={p}' if p else ''))
            got = self.page(src)
            if not got:
                if not p and 'view-empty' in src:
                    break                               # the site's own "no results": there is no such order
                what = 'neither rows nor its message for none' if not p else 'no rows on a page its pager offered'
                raise Problem(f'North Carolina: the list\'s own search for {n} gave {what}, so the page is not what this expects')
            rows += got
            found = {}
            self.collect(got, found, only=n)
            if found or 'rel="next"' not in src:
                break
        return rows

    def list(self, fetch, today):
        rows, last = [], None
        for n in range(self.MAX_PAGES):
            src = fetch.fresh(self.list_url(n))
            got = self.page(src)
            if not got:
                raise Problem(f'North Carolina: page {n} of the Governor\'s list has no rows, so the page is not what this expects')
            for link, title, iso in got:
                if last is not None and iso > last:
                    raise Problem(f'North Carolina: "{title[:60]}" ({iso}) comes after a row dated {last}: the list is no longer sorted by date, which reading it page by page relies on')
                last = iso
                rows.append((link, title, iso))      # a row at the edge of a page can be given twice (see the docstring); the one-row-per-order rule in collect() keeps it once
            # Newest first, so a page with nothing since FROM is the last one that matters; else the pager's "next" link says whether there is more
            if all(iso < FROM for _, _, iso in got) or 'rel="next"' not in src:
                break
        else:
            raise Problem(f'North Carolina: the list has more than {self.MAX_PAGES} pages, which is not what this expects')
        best = {}
        self.collect(rows, best)
        if not best:
            raise Problem('North Carolina: no executive order was found in the Governor\'s list, so the page is not what this expects')
        # Each Governor numbers his orders one after another, so a number missing from the run between his first and his last is a row the paging hid (or an order the site never listed): ask the search for it
        gaps = []
        for era in ('cooper', 'stein'):
            have = {int(n) for e, n in best if e == era}
            gaps += [n for n in range(min(have), max(have) + 1) if n not in have] if have else []
        if len(gaps) > self.MAX_GAPS:
            raise Problem(f'North Carolina: {len(gaps)} order numbers are missing from the Governors\' runs of numbers, more than the {self.MAX_GAPS} this expects, so the list is not what this expects')
        for n in gaps:
            self.collect(self.search(fetch, n), best, only=n)
        return list(best.values())

    def key(self, s):
        return (s['date'], int(s['number']))

    def key_of(self, number, date):
        return (date, int(number))

    def row_id(self, s):
        return f'eo-nc-{s["era"]}-{s["number"]}'

    def read(self, s, fetch):
        """An order's own page. Leaves s['text'] None when the page has no text of the order: only a PDF is linked, or the body is too short to be the order."""
        s['text'] = None
        n = s['number']
        if re.search(r'\.pdf(?:[?#]|$)', s['url'], re.I):
            return
        try:
            src = fetch.page(s['url'])
        except Problem:
            raise
        except Exception as e:
            if 'HTTP 404' in str(e):
                raise Problem(f'North Carolina Executive Order {n}: the list links {s["url"]}, which the site says is not there')
            raise
        h1 = self.ARTICLE.search(src)
        if not h1:
            raise Problem(f'North Carolina Executive Order {n}: its page has no article with a title heading where this looks for one, so it is not the page this expects')
        if s['title'].endswith(chr(0x2026)):      # the list shortens a long file-name title to sixty characters and an ellipsis; the page gives all of it
            t = self.ORDER.match(clean(h1.group(1)))
            if t and str(int(t.group(1))) == n and t.group(2).strip():
                s['title'] = unshout(t.group(2).strip(' :.' + chr(0x2013) + '-'))
        m = self.BODY.search(src)
        if not m:
            return
        end = self.END.search(src, m.end())
        if not end:
            raise Problem(f'North Carolina Executive Order {n}: its page has the order\'s text but nothing after it to tell where it ends, so the menus and the footer could be counted with it')
        text = body_text(src[m.end():end.start()])
        if len(text) >= self.MIN_TEXT:
            s['text'] = text

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        what = "On the Governor's list of executive orders, under the date the list gives it (its Last Updated column)."
        if mentions is None:
            what += ' ' + TITLE_ONLY
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'NC', 'body': 'Governor of North Carolina', 'date': s['date'],
                'title': f'Executive Order {s["number"]}: {s["title"]}' if s['title'] else f'Executive Order {s["number"]}', 'what': what, 'outcome': NO_STATUS, 'url': s['url'],
                'inTitle': bool(in_title), 'mentions': None if mentions is None else int(mentions)}

# ───────────────────────────── Utah ─────────────────────────────
class Utah(Reader):
    """Utah: Governor Cox's executive orders from the Governor's own list (governor.utah.gov/executive-orders/), one page with a section for each year from 2021, and Governor Herbert's last two years of
    orders (2019 to January 2021) from the Office of Administrative Rules' page of his executive documents on rules.utah.gov, which is where the state publishes them. Every order is a PDF (some are scans
    with no text, and a Word PDF gives a plain script nothing either), so each is judged by its TITLE alone and nothing is kept between reads. The office's own register of Governor Cox's orders
    (rules.utah.gov/publications/executive-documents/) is NOT read: it numbers every order but is weeks behind (the 2026-10-06 order on AI is not in it yet), so it would add a second list to
    reconcile and nothing the Governor's list lacks, except the numbers it fails to print.

    THE GOVERNOR'S LIST is the trap. Its sections are written by hand, year by year, in different shapes: the number is in the link ("Executive Order 2025-05: Title"), or before the link, or missing
    (all of 2021 and five of 2026's nine); the date has no year after June 2026 ("July 22:"); a title can end ".pdf"; the 2022 section prints its orders as 2023-01 to 2023-07 (the office's register has
    them as 2022-001 to 2022-007); and the link is a Google Drive viewer for 2021 to 2024, which is not the state's own host, so those rows link the list instead. An order is numbered by its section's
    year and the sequence number the list prints (its printed year is NOT trusted), and an order with no printed number by its place among the year's orders (which is how the office's register
    numbers them, checked for every year on 2026-12-04), and the row says so. A second link in an entry (a "Modified" copy of 2026-09, a report on 2025-03) is not another order. The numbering forms
    differ (2025-6, 2022-007, 2019-7, 2019-01, 2020-76), so the id uses two digits at least, and the title keeps the form the state wrote.

    Governor Herbert's page has an entry for each executive document in a year's accordion, proclamations and "directives" among them: only the ones whose link says Executive Order are read. His
    "2020-76" is dated 2021-01-03 (the day before Governor Cox's first order), so the number's year, not the date's, is the number's. No status is read: the office's register notes when an order
    rescinds another, on the new order, not on the one that ended."""
    code, name, source, unit = 'UT', 'Utah', 'governor.utah.gov and rules.utah.gov', 'orders'
    how = ("read from the Governor's list of executive orders on governor.utah.gov (Governor Cox's, from January 2021) and, for Governor Herbert's orders from 2019 to January 2021, from the Office of "
           "Administrative Rules' list on rules.utah.gov, each judged by its title alone because the orders are PDFs")
    judged, stateless = 'title', True
    url_re = re.compile(r'^https://(?:governor|rules)\.utah\.gov/\S+$')
    id_re = re.compile(r'^eo-ut-(\d{4}-\d{2,3})$')
    GOVERNOR = 'https://governor.utah.gov/executive-orders/'
    HERBERT = 'https://rules.utah.gov/publications/executive-documents/executive-documents-of-gary-r-herbert/'
    YEAR = re.compile(r'<h2[^>]*>\s*(20\d\d)\s*</h2>', re.I)
    LINK = re.compile(r'<a\b[^>]*?\bhref="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
    # "May 15, 2026:", "Jan. 7, 2025:", "Sept. 9, 2021:", "July 22:" (the year is only in the section's heading) and, run together with the link, "Aug. 23, 2024:Executive Order ..."
    DATE = re.compile(r'^([A-Z][a-z]{2,8})\.?\s+(\d{1,2})(?:,\s*(\d{4}))?\s*:\s*')
    # "Executive Order 2026-01 ...", "EO 2023-07 ...", "Executive Order 2025-6: ...", "Executive Order 2023-05 - ..." (the dash there is an en dash, built with chr below)
    NUMBER = re.compile(r'^(?:Executive\s+Order|EO)\s*(?:No\.?\s*)?(\d{4})\s*-\s*(\d{1,3})\b\s*[:' + chr(0x2013) + chr(0x2014) + r'-]?\s*', re.I)
    LABEL = re.compile(r'^(?:Executive\s+Order|EO)\b', re.I)
    DATEISH = re.compile(r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}\b')
    MODIFIED = re.compile(r'\(\s*Modified\s+([A-Z][a-z]+)\s+(\d{1,2}),\s*(\d{4})')
    # Herbert's page: "11/12/2020: Title, " then a link "Utah Executive Order No. 2020-75," ("Utah Exec. Order. 2019-01" for the first of 2019)
    ENTRY = re.compile(r'<(li|p)\b[^>]*>(.*?)</\1>', re.S | re.I)
    HERBERT_DATE = re.compile(r'^(\d{2})/(\d{2})/(\d{4})\s*:?\s*')
    HERBERT_NUMBER = re.compile(r'Exec(?:utive|\.)?\s*Order\.?\s*(?:No\.?\s*)?(\d{4})\s*-\s*(\d{1,3})\b', re.I)

    @staticmethod
    def canonical(year, seq):
        return f'{int(year)}-{int(seq):02d}'

    def entry(self, li, year):
        """One <li> of a section of the Governor's list: (date, the number as printed or None, title, link, the date of a modified copy or None). The order's link is the FIRST link of the entry: a later one is
        a modified copy or a report, not another order. The date and the number may be before the link or inside it, so the text before the link and the link's own are read together."""
        a = self.LINK.search(li)
        if not a:
            raise Problem(f'Utah: an entry of the Governor\'s list for {year} has no link ("{clean(li)[:60]}")')
        text = (clean(li[:a.start()]) + ' ' + clean(a.group(2))).strip()
        d = self.DATE.match(text)
        if not d:
            raise Problem(f'Utah: an entry of the Governor\'s list for {year} does not start with a date this can read ("{text[:60]}")')
        if d.group(3) and int(d.group(3)) != year:
            raise Problem(f'Utah: an entry in the {year} section of the Governor\'s list is dated {d.group(3)} ("{text[:60]}"), which this does not expect')
        date = iso_date(d.group(1), d.group(2), d.group(3) or year)
        if not date:
            raise Problem(f'Utah: "{text[:60]}" in the Governor\'s list has a date that is not a date')
        rest = text[d.end():]
        n = self.NUMBER.match(rest)
        if n:
            rest = rest[n.end():]
        elif self.LABEL.match(rest):
            raise Problem(f'Utah: "{text[:70]}" in the Governor\'s list has an order number in a form this does not read')
        title = re.sub(r'(?i)\.pdf\s*$', '', rest).strip(' ' + chr(0xa0))
        if len(title) < 8:
            raise Problem(f'Utah: the entry dated {date} in the Governor\'s list has no title this can read ("{text[:60]}")')
        m = self.MODIFIED.search(clean(li))
        return date, (n.group(1) + '-' + n.group(2) if n else None), title, a.group(1), (iso_date(m.group(1), m.group(2), m.group(3)) if m else None)

    def cox(self, src, today):
        """The Governor's list: a heading with the year, then a bulleted list, for each year, newest year first and each year's orders oldest first (checked: the numbers of an order that prints none depend on it)."""
        heads = list(self.YEAR.finditer(src))
        if not heads:
            raise Problem(f'{self.GOVERNOR}: no section for a year was found, so the page is not what this expects')
        years = [int(h.group(1)) for h in heads]
        if len(set(years)) != len(years):
            raise Problem('Utah: the Governor\'s list has two sections for one year')
        stubs = []
        for i, h in enumerate(heads):
            year = int(h.group(1))
            stop = [p for p in (heads[i + 1].start() if i + 1 < len(heads) else -1, src.find('</article>', h.end())) if p > 0]
            seg = src[h.end():min(stop) if stop else len(src)]
            ul = re.search(r'<ul\b[^>]*>(.*?)</ul>', seg, re.S)
            items = re.findall(r'<li\b[^>]*>(.*?)</li>', ul.group(1), re.S) if ul else []
            if not items:
                # a new year's heading may be up before its first order is, but a section that has dates in it and no list this can read is a page that has changed
                if year >= today.year and not self.DATEISH.search(clean(seg)):
                    continue
                raise Problem(f'Utah: the Governor\'s list has no orders under {year} that this can read, so the page is not what this expects')
            last, counter, mine = None, 0, []
            for li in items:
                date, printed, title, link, modified = self.entry(li, year)
                if last and date < last:
                    raise Problem(f'Utah: the Governor\'s list for {year} is not in date order, which the numbers of the orders that print none depend on')
                last = date
                if printed:
                    seq = int(printed.split('-')[1])
                    if seq <= counter:
                        raise Problem(f'Utah: the Governor\'s list for {year} prints "{printed}" where its numbers have already reached {counter}')
                    counter = seq
                else:
                    counter += 1
                # the printed year is not trusted: the 2022 section prints 2023-01 to 2023-07. The state's own form stays in the title only when its year is the section's.
                own = printed if printed and int(printed.split('-')[0]) == year else None
                mine.append({'number': self.canonical(year, counter), 'printed': own, 'derived': not printed, 'misprint': printed if printed and not own else None, 'date': date, 'title': title,
                             'modified': modified, 'url': link if link.startswith('https://governor.utah.gov/') else self.GOVERNOR, 'source': 'governor'})
            stubs += mine
        if not stubs:
            raise Problem('Utah: no order was found on the Governor\'s list')
        return stubs

    def herbert(self, src):
        stubs = []
        for _tag, inner in self.ENTRY.findall(src):
            d = self.HERBERT_DATE.match(clean(inner))
            if not d or int(d.group(3)) < int(FROM[:4]):
                continue
            a = self.LINK.search(inner)
            if not a:
                raise Problem(f'Utah: an entry of Governor Herbert\'s page dated {d.group(0).strip(" :")} has no link')
            lt = clean(a.group(2))
            if not re.search(r'Exec(?:utive|\.)?\s*Order', lt, re.I):
                continue                    # a proclamation or a directive
            date = None
            try:
                date = datetime.date(int(d.group(3)), int(d.group(1)), int(d.group(2))).isoformat()
            except ValueError:
                pass
            n = self.HERBERT_NUMBER.search(lt)
            title = re.sub(r'^\d{2}/\d{2}/\d{4}\s*:?\s*', '', clean(inner[:a.start()])).strip(' ,' + chr(0xa0))
            if not date or date < FROM or not n or not title:
                raise Problem(f'Utah: "{clean(inner)[:70]}" on Governor Herbert\'s page has no date, number or title this can read')
            stubs.append({'number': self.canonical(n.group(1), n.group(2)), 'printed': n.group(1) + '-' + n.group(2), 'derived': False, 'misprint': None, 'date': date, 'title': title,
                          'modified': None, 'url': urllib.parse.urljoin(self.HERBERT, a.group(1)), 'source': 'herbert'})
        if not stubs:
            raise Problem(f'{self.HERBERT}: no executive order was found, so the page is not what this expects')
        return stubs

    def list(self, fetch, today):
        stubs = self.cox(fetch.fresh(self.GOVERNOR), today) + self.herbert(fetch.fresh(self.HERBERT))
        if len({s['number'] for s in stubs}) != len(stubs):
            raise Problem('Utah: two orders carry the same number')
        return stubs

    def key(self, s):
        return (s['date'], number_tuple(s['number']))

    def key_of(self, number, date):
        return (date, number_tuple(number))

    def row_id(self, s):
        return 'eo-ut-' + s['number']

    def read(self, s, fetch):
        s['text'] = None                  # a PDF is never read: the rule runs on the title

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        from_ = "On the Governor's list of executive orders" if s['source'] == 'governor' else "On the Office of Administrative Rules' list of Governor Herbert's executive orders"
        what = f'{from_}, dated {long_date(s["date"])}.'
        if s['derived']:
            what += ' The list does not print its number: this is its place among that year\'s orders.'
        if s['misprint']:
            what += f' The list prints its number as {s["misprint"]}, a year that does not fit its date, so the year here is the date\'s.'
        if s['modified']:
            what += f' The list also links a copy modified on {long_date(s["modified"])}.'
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'UT', 'body': 'Governor of Utah', 'date': s['date'], 'title': f'Executive Order {s["printed"] or s["number"]}: {s["title"]}',
                'what': what + ' ' + TITLE_ONLY, 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': None}

    def title_ok(self, row, m):
        t = re.match(r'Executive Order (\d{4})-(\d{1,3})\b', row['title'])
        return bool(t) and self.canonical(t.group(1), t.group(2)) == m.group(1)

# ───────────────────────────── Vermont ─────────────────────────────
class Vermont(Reader):
    """Vermont: the Governor's list of executive orders (governor.vermont.gov/document-types/executive-orders), whose orders are PDFs, so each is judged by its title alone and nothing is kept between reads.

    THE LIST holds more than the numbered orders: Governor Scott's orders ("EXECUTIVE ORDER NO. 04-26": the number is NN-YY and starts again each year), their addenda and amendments ("ADDENDUM 5 to AMENDED
    and RESTATED EXECUTIVE ORDER NO. 03-23", "AMENDMENT TO ADDENDUM 6 TO EXECUTIVE ORDER 01-20"), the orders restated whole, and the Governor's directives. The site files all of them under "Executive Orders", each as
    an item of its own, so each is read as an order of its own: 111 of them since 2019 in December 2026, of which 45 are numbered orders. Ten items to a page, newest first, 14 pages; a page whose items are all older
    than 2019 ends the read (13 pages are asked for in December 2026). (The RSS feed holds the newest ten only, and the site's search is disallowed by its robots.txt: neither is used.)

    THE TITLE is not the heading. The heading of a recent order is only its number, and the order's real title ("Establishing the Vermont AI Economic Taskforce") is the item's summary line, which is what the rule runs
    on. An addendum is judged by its heading and its summary (the heading says which order it amends). The orders of 2019 and 2020 put the title first and the number last in parentheses ("Racial Equity Task Force
    (Executive Order 02-20)", and "Excutive Order" misspelt in four of 2019), and their summary is a sentence about the order, not its title. Where an order has no summary at all, which is how the two newest looked in
    December 2026 (05-26 and 06-26), its page is read for the name of its PDF, which is the title the office gave the file ("EO 06-26 - Local Media Considerations in ... Purchasing.pdf"): only the page (HTML), never the
    PDF, and only for a numbered order, so two requests a read today. A number-only addendum (a dozen of 2020 and 2021, to the COVID-19 emergency order) is judged by its heading, which cannot name AI. `PAGE_TITLES`
    turns the page reading off.

    THE IDS. A numbered order is eo-vt-NN-YY. Everything else (an addendum, a restatement, a directive, a heading in a form not known) is the last part of the item's own address, because addenda reuse their parent's number
    and two of 2020 are headed alike ("ADDENDUM 8 TO AMENDED AND RESTATED EXECUTIVE ORDER 01-20", one of them at an address ending "-"). The address is the one thing no two items share. The number shown as the latest is the
    order's ("06-26") or, for an addendum, its parent's with "Addendum n". No status is published: nothing on the list says an order was rescinded or ended.

    THE PAGING IS NOT STABLE IN PRINCIPLE: the items are sorted by a date that some share, and where a day's items fall across a page's edge the one that opens the next page can be the one that ended the
    last, with another in neither. None did in December 2026. An item given twice is kept once; one that is hidden is not in that day's read, and a count that falls below the last read's stops the read until the list
    changes (the core's check, and the right one: the last good read is kept). Nothing here can find a hidden item, since the only other way to the list's items is the site's search, which robots.txt disallows. The dates are not strictly in order either (two
    of 2017 are), so the list's order is not checked.

    NOT COVERED: an order's text (a PDF is never read), the orders of Governor Scott's term before 2019, and the orders of earlier Governors (the list links the Legislature's Appendix to Title 3 for those)."""
    code, name, source, unit = 'VT', 'Vermont', 'governor.vermont.gov', 'orders'
    how = ("read from the Governor's list of executive orders on governor.vermont.gov, which holds the orders and also their addenda, amendments and the Governor's directives, each counted on its own and judged by its title "
           "(the summary line the list gives it, or the name of its PDF for a new order with none) because the orders themselves are PDFs")
    judged, stateless = 'title', True
    url_re = re.compile(r'^https://governor\.vermont\.gov/\S+$')
    id_re = re.compile(r'^eo-vt-(\d{2}-\d{2}|[a-z0-9][a-z0-9.-]*)$')
    HOST = 'https://governor.vermont.gov'
    LIST = HOST + '/document-types/executive-orders'
    MAX_PAGES = 40                   # the list has 14 pages; this only stops a pager that never ends
    PAGE_TITLES = True               # read the page of a numbered order that has no summary, for the name of its PDF
    ITEM = re.compile(r'<div class="views-row">\s*<article\b[^>]*>(.*?)</article>', re.S)
    HEAD = re.compile(r'<h2\b[^>]*>\s*<a href="([^"]+)"[^>]*>\s*<span>(.*?)</span>', re.S)
    DATE = re.compile(r'field--name-field-date(?=[\s"])[^>]*>(.*?)</div>', re.S)
    SUMMARY = re.compile(r'field--name-field-summary(?=[\s"])[^>]*>(.*?)</div>', re.S)
    ARTICLE = re.compile(r'<article\b[^>]*>(.*?)</article>', re.S)
    PDF = re.compile(r'<a\b([^>]*\btype="application/pdf"[^>]*)>(.*?)</a>', re.S)
    # The forms of heading the list has: "EXECUTIVE ORDER NO. 04-26" and "Amended and Restated Executive Order No. 01-20"; "ADDENDUM 5 to AMENDED and RESTATED EXECUTIVE ORDER NO. 03-23" (a number or none, "No." or none);
    # "DIRECTIVE NO. 1" and "Directive 3 - ... (Pursuant to EO 01-20)"; and the title first with the number last: "Title (Executive Order 02-20)", "(EO 10-19)", "(Excutive Order 07-19)".
    PROPER = re.compile(r'^(AMENDED\s+and\s+RESTATED\s+)?EXECUTIVE\s+ORDER\s*(?:NO\.?)?\s*(\d{2}-\d{2})$', re.I)
    ADDENDUM = re.compile(r'^ADDENDUM(?:\s+(\d+))?\s+TO\s+(?:AMENDED\s+and\s+RESTATED\s+)?EXECUTIVE\s+ORDER\s*(?:NO\.?)?\s*(\d{2}-\d{2})$', re.I)
    DIRECTIVE = re.compile(r'^DIRECTIVE(?:\s+NO\.?)?\s*(\d+)?\b', re.I)
    TITLE_FIRST = re.compile(r'^(.*\S)\s*\(\s*(?:E\.?\s?O\.?|Ex[a-z]*utive\s+Order)\s*(?:No\.?\s*)?(\d{2}-\d{2})\s*\)$', re.I)

    def list_url(self, n):
        return self.LIST if n == 0 else f'{self.LIST}?page={n}'

    def item(self, block):
        """One item of the list as a dict (its address, heading, ISO date and summary line); the date is only text on this site ("May 18, 2026"), so one that cannot be read is a problem."""
        h, d = self.HEAD.search(block), self.DATE.search(block)
        if not h or not d:
            raise Problem('Vermont: an item of the list has no heading link or no date where this looks for them')
        heading, day = clean(h.group(2)), clean(d.group(1))
        shown = re.fullmatch(r'([A-Z][a-z]+)\.?\s+(\d{1,2}),\s*(\d{4})', day)
        iso = iso_date(*shown.groups()) if shown else None
        if not heading or not iso:
            raise Problem(f'Vermont: the item "{heading[:60]}" in the list has no heading or a date this cannot read ({day[:30]!r})')
        s = self.SUMMARY.search(block)
        return {'href': htmllib.unescape(h.group(1)).strip(), 'heading': heading, 'date': iso, 'summary': clean(s.group(1)) if s else ''}

    def stub(self, it):
        """The order for one item: what kind of heading it has decides its number and its title (see the docstring); `rank` is what sorts a numbered order above the rest of its day."""
        heading, summary = it['heading'], it['summary']
        url = urllib.parse.urljoin(self.LIST, it['href'])
        if not url.startswith(self.HOST + '/'):
            raise Problem(f'Vermont: the list links "{heading[:60]}" to {url[:80]}, which is not governor.vermont.gov')
        s = dict(it, url=url, text=None, nn=None, rank=0, kind='other', basis='both' if summary else 'heading')
        cased = unshout(heading)
        s['title'] = f'{cased}: {summary}' if summary else cased
        s['number'] = cased[:40]
        m = self.PROPER.match(heading)
        if m and not m.group(1):
            s.update(kind='order', nn=m.group(2), rank=4, title=summary, number=m.group(2), basis='summary' if summary else 'heading')
            return s
        if m:
            s.update(kind='restated', nn=m.group(2), rank=3, number=f'{m.group(2)} Restated')
            return s
        m = self.ADDENDUM.match(heading)
        if m:
            s.update(kind='addendum', nn=m.group(2), rank=2, number=f'{m.group(2)} Addendum' + (f' {m.group(1)}' if m.group(1) else ''))
            return s
        m = self.DIRECTIVE.match(heading)
        if m:
            s.update(kind='directive', rank=1, number='Directive' + (f' {m.group(1)}' if m.group(1) else ''))
            return s
        m = self.TITLE_FIRST.match(heading)
        if m:
            s.update(kind='order', nn=m.group(2), rank=4, title=m.group(1), basis='heading', number=m.group(2))
        return s

    def list(self, fetch, today):
        items, seen = [], set()
        for n in range(self.MAX_PAGES):
            src = fetch.fresh(self.list_url(n))
            got = [self.item(b) for b in self.ITEM.findall(src)]
            if not got:
                raise Problem(f'Vermont: page {n} of the Governor\'s list has no items, so the page is not what this expects')
            for it in got:
                if it['href'] not in seen:       # an item at the edge of a page can be given twice (see the docstring)
                    seen.add(it['href'])
                    items.append(it)
            # Newest first, so a page with nothing since FROM is the last that matters; else the pager's "Next" link (or a link to a later page) says whether there is more
            more = 'usa-pagination__next-page' in src or any(int(p) > n for p in re.findall(r'\?page=(\d+)', src))
            if not more or all(it['date'] < FROM for it in got):
                break
        else:
            raise Problem(f'Vermont: the list has more than {self.MAX_PAGES} pages, which is not what this expects')
        stubs = [self.stub(it) for it in items if it['date'] >= FROM]
        if not stubs:
            raise Problem('Vermont: no executive order since 2019 was found in the Governor\'s list, so the page is not what this expects')
        used = set()
        for s in sorted(stubs, key=lambda s: (s['date'], s['href'])):
            slug = re.sub(r'[^a-z0-9.]+', '-', urllib.parse.urlsplit(s['url']).path.rstrip('/').rsplit('/', 1)[-1].lower()).lstrip('-')
            if not slug:
                raise Problem(f'Vermont: the list links "{s["heading"][:60]}" to {s["url"][:80]}, which has no last part this can name it by')
            rid = f'eo-vt-{s["nn"]}' if s['kind'] == 'order' and f'eo-vt-{s["nn"]}' not in used else f'eo-vt-{slug}'
            while rid in used:                   # two items with one address but for the end of it: the second is told apart by a number
                rid += '-2'
            used.add(rid)
            s['id'] = rid
        return stubs

    def key(self, s):
        yy, nn = (int(s['nn'][3:]), int(s['nn'][:2])) if s['nn'] else (0, 0)
        return (s['date'], s['rank'], yy, nn, s['id'])

    def row_id(self, s):
        return s['id']

    def read(self, s, fetch):
        """Never the PDF. Only where a numbered order has no summary: its page is read for the name its PDF is linked under, which is a title."""
        s['text'] = None
        if self.PAGE_TITLES and not s['title']:        # only a numbered order can have no title (an addendum, a directive or any other item has at least its heading)
            src = fetch.fresh_or_none(s['url'])          # a page that is gone is no title, and not a reason to stop
            art = self.ARTICLE.search(src) if src else None
            link = self.PDF.search(art.group(1)) if art else None
            if link:
                named = re.search(r'\btitle="([^"]*)"', link.group(1))
                for name in (clean(link.group(2)), htmllib.unescape(named.group(1)) if named else ''):
                    t = self.file_title(name)
                    if t:
                        s['title'], s['basis'] = t, 'pdf'
                        break

    @staticmethod
    def file_title(name):
        """A PDF's name as a title: without ".pdf", without the "(1)" a second download adds, and without the order's number ("EO 06-26 - " in front, " - EO 04-26" behind)."""
        t = re.sub(r'\s*\(\d+\)\s*$', '', re.sub(r'(?i)\.pdf\s*$', '', name.strip()))
        t = re.sub(r'(?i)(?:^|\s*[-:]\s*|\s+)(?:EO|E\.O\.|Executive Order)\s*(?:No\.?\s*)?\d{2}-\d{2}\s*(?:[-:]\s*|$)', ' ', t)
        return re.sub(r'\s+', ' ', t).strip(' -:')

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        how = {'summary': 'the summary line the list gives it', 'heading': 'the title in its heading', 'both': 'its heading and the summary line the list gives it', 'pdf': 'the name of its PDF'}[s['basis']]
        title = (f'Executive Order {s["nn"]}: {s["title"]}' if s['title'] else f'Executive Order {s["nn"]}') if s['kind'] == 'order' else s['title']
        return {'id': s['id'], 'kind': 'order', 'level': 'state', 'state': 'VT', 'body': 'Governor of Vermont', 'date': s['date'], 'title': title,
                'what': f'On the Governor\'s list of executive orders, dated as the list dates it; its title is {how}. {TITLE_ONLY}', 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': None}

    def title_ok(self, row, m):
        if re.fullmatch(r'\d{2}-\d{2}', m.group(1)):          # an order's id is its number, and its title starts with it
            return row['title'].startswith(f'{self.label} {m.group(1)}')
        return bool(row['title'].strip())                      # any other id is an address: an addendum, a directive, and the second item to carry an order's number

# ───────────────────────────── Virginia ─────────────────────────────
class Virginia(Reader):
    """Virginia: two official sources, put together. (1) The Governor's own list (governor.virginia.gov/executive-actions) holds only the CURRENT Governor's orders (since January 2026), each a PDF, so
    those are judged by their titles; executive directives ("ED-6") are not orders and are not read. (2) The Virginia Register of Regulations (register.dls.virginia.gov) prints every Governor's
    executive orders as HTML, usually about a month after they are signed (six of 2024 were five months late), one biweekly issue at a time; Governor Northam's orders (2019 to 2022) and Governor
    Youngkin's (2022 to 2026) are only there. The Register's archive page lists every issue and an issue's "Governor (Exec. Order)" page holds from none to eleven orders, so a read is: the Governor's
    list, the archive, then one request for each issue since January 2019: 211 requests with the two robots.txt files, about six minutes at the 1.5 s pause. A page that is not new (an issue more than
    four weeks old does not change) is kept in the cache folder when there is one, so with one a read the day after is 6 requests; without one (the daily sync has none today) every read is the 211.
    An order that is on both sources is one row, matched by the day it was signed and by its number when several were signed that day: the Governor's PDF link and title, the Register's text for
    the rule. Numbers restart with each Governor, so an id carries the Governor's name; the Register prints one order without its number (EO 30 of 2024), which is named by its date. The Register
    does not carry every order (Northam's number 30, of 2019, is in none of its Governor sections), and an order it prints twice is one order."""
    code, name, source, unit = 'VA', 'Virginia', 'governor.virginia.gov and register.dls.virginia.gov', 'orders'
    how = ("read from the Governor's list of executive orders (the current Governor's, which are PDFs judged by their titles) and from the Virginia Register of Regulations, which prints every Governor's "
           "orders in full about a month after they are signed (judged by their text); executive directives are not read, and an earlier Governor's order that the Register did not print is missing")
    judged, stateless, label = 'both', True, 'Executive Order'
    url_re = re.compile(r'^https://(?:www\.governor\.virginia\.gov/media/\S+\.pdf|register\.dls\.virginia\.gov/issue\.aspx\?voliss=\d+:\d+&type=7)$')
    id_re = re.compile(r'^eo-va-([a-z]+-(?:\d{1,3}(?:-amended(?:-\d)?)?|\d{8}))$')
    GOV = 'https://www.governor.virginia.gov'
    LIST = GOV + '/executive-actions/'
    REGISTER = 'https://register.dls.virginia.gov/'
    ARCHIVE = REGISTER + 'archive.aspx'
    RECENT = 28            # days: an issue this new is read afresh, an older one comes from the cache folder when there is one (a printed issue does not change)
    ONES = {w: i for i, w in enumerate('ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE THIRTEEN FOURTEEN FIFTEEN SIXTEEN SEVENTEEN EIGHTEEN NINETEEN'.split(), 1)}
    TENS = {w: 10 * i for i, w in enumerate('TWENTY THIRTY FORTY FIFTY SIXTY SEVENTY EIGHTY NINETY'.split(), 2)}
    # The Governor's page repeats its list in two tab panes (#orders, then #directives); a script on the page then removes the directives from the first. Class eoselect is an order, edselect a directive.
    PANE = re.compile(r'<div id="orders"[^>]*>(.*?)<div id="directives"', re.S)
    ITEM = re.compile(r'<p class="(eoselect|edselect)"><a href="([^"]*)"[^>]*>(.*?)</a>(?:&nbsp;|\s)*~\s*<em>(.*?)</em></p>', re.S)
    ARCHIVED = re.compile(r"<a href='toc\.aspx\?voliss=(\d+):(\d+)'>([A-Z][a-z]{2}) (\d{2}), (\d{4}) \(Issue (\d+)\)</a>")
    PAGE_TITLE = re.compile(r'<title>\s*Governor \(Exec\. Order\), Vol\. (\d+) Iss\. (\d+) ([A-Z][a-z]{2}) (\d{2}), (\d{4})\s*</title>')
    SECTION = re.compile(r'<div id="ContentPlaceHolder1_divMisc"[^>]*>(.*?)<div id="ContentPlaceHolder1_divGenNotices"', re.S)
    # "EXECUTIVE ORDER NUMBER FORTY-FIVE (2025)", "EXECUTIVE ORDER 21 (2026)", "... FORTY-EIGHT(2025)" (no space), "... TWENTY NINE (2023) - Amended", the same in ordinary capitals ("Number
    # Thirty-One (2024)", which the Register sometimes breaks after "Executive Order", with or without the word "Number": lines_of joins the two lines), and Governor Northam's amended and joint orders: "AMENDED EXECUTIVE ORDER NUMBER SIXTY-FIVE (2020)", "SECOND AMENDED ...",
    # "EXECUTIVE ORDER AMENDED NUMBER FIFTY-ONE (2020)", "... (2020) AND ORDER OF PUBLIC HEALTH EMERGENCY THREE" (the part after "AND" is the Health Commissioner's order, printed with it; when
    # it is "AND AMENDED ORDER ..." the order is printed again with its amendment, on a later day, so it is an amended order too)
    HEADING = re.compile(r'^(?i:(?:(SECOND|THIRD|FOURTH|FIFTH) )?(AMENDED )?EXECUTIVE ORDER(?: (AMENDED))?(?: NUMBER| NO\.?)? ([A-Z0-9][A-Z0-9 -]*?)\s*\((\d{4})\)(?:\s*-\s*(AMENDED))?)(?: AND ([A-Z].+))?$')
    BROKEN = re.compile(r'^(?i:(?:(?:SECOND|THIRD|FOURTH|FIFTH) )?(?:AMENDED )?EXECUTIVE ORDER(?: AMENDED)?)$')
    BROKEN_NEXT = re.compile(r'^(?i:(?:(?:NUMBER|NO\.?) )?[A-Z0-9][A-Z0-9 -]*?\s*\(\d{4}\)(?:\s*-\s*AMENDED)?)(?: AND [A-Z].+)?$')
    # Numbers restart with each Governor, so a Governor is named in an id. The Register's signatures vary ("/s/ Glenn Youngkin, Governor", "Ralph S. Northam Governor") and one order has none, so
    # the signature is read when there is one and the date says whose order it is when there is not. An order dated outside the terms known here is a Problem, which is the reminder to add the next
    # Governor before the read goes on (a Virginia Governor takes office on the Saturday after the second Wednesday of January: the next is 2030-01-12).
    TERMS = (('northam', '2018-01-13'), ('youngkin', '2022-01-15'), ('spanberger', '2026-01-17'))
    KNOWN_THROUGH = '2030-01-11'
    # "this 15th day of January 2022", "this fourth day of June, 2019" (in words), "this 6 day of December, 2022", "this 6th August 2024" (no "day of"), "this Ist day of November, 2023" (a typo for 1st)
    GIVEN = re.compile(r'Given\s+under\s+my\s+hand', re.I)
    SIGNED = re.compile(r'Given\s+under\s+my\s+hand\b.{0,320}?\bthis\s+(\d{1,2}|[A-Za-z]+(?:-[A-Za-z]+)?)(?:st|nd|rd|th)?\s+(?:day\s+of\s+)?'
                        r'(January|February|March|April|May|June|July|August|September|October|November|December)\b\.?,?\s+(\d{4})', re.I | re.S)
    DAY_WORDS = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5, 'sixth': 6, 'seventh': 7, 'eighth': 8, 'ninth': 9, 'tenth': 10, 'eleventh': 11, 'twelfth': 12, 'thirteenth': 13,
                 'fourteenth': 14, 'fifteenth': 15, 'sixteenth': 16, 'seventeenth': 17, 'eighteenth': 18, 'nineteenth': 19, 'twentieth': 20, 'twenty-first': 21, 'twenty-second': 22,
                 'twenty-third': 23, 'twenty-fourth': 24, 'twenty-fifth': 25, 'twenty-sixth': 26, 'twenty-seventh': 27, 'twenty-eighth': 28, 'twenty-ninth': 29, 'thirtieth': 30,
                 'thirty-first': 31, 'ist': 1}
    MIN_PRINTED = 100      # the Register's orders since 2019 are 137 (December 2026) and only grow: far fewer means a change to its pages that empties the Governor section
    LAG = 366              # days: an order printed longer than this after its signing date has a date this does not trust (the Register prints in about a month, but printed six orders of 2024 between two and five months late)
    JOINT = re.compile(r'^(?i:AND (?:(?:SECOND|THIRD) )?(?:AMENDED )?ORDER OF PUBLIC HEALTH EMERGENCY\b.*)$')       # a second heading line, the Health Commissioner's order: not the title

    def issue_url(self, vol, iss):
        return f'{self.REGISTER}issue.aspx?voliss={vol}:{iss}&type=7'

    def count_words(self, words, where):
        """"FORTY-FIVE" or "FORTY FIVE" as 45, "12" as 12 (the Register spells the numbers in words, and in digits in some headings)."""
        if words.isdigit():
            return int(words)
        parts = [p for p in re.split(r'[\s-]+', words) if p]
        if len(parts) == 1 and parts[0] in self.ONES:
            return self.ONES[parts[0]]
        if parts and parts[0] in self.TENS and len(parts) <= 2 and (len(parts) == 1 or parts[1] in self.ONES and self.ONES[parts[1]] < 10):
            return self.TENS[parts[0]] + (self.ONES[parts[1]] if len(parts) == 2 else 0)
        raise Problem(f'Virginia {where}: the order number "{words}" is not one this reads')

    def governor_on(self, date, where):
        if not self.TERMS[0][1] <= date <= self.KNOWN_THROUGH:
            raise Problem(f'Virginia {where}: an order dated {date} is outside the Governors this knows ({self.TERMS[0][0].title()} from {self.TERMS[0][1]} to the end of {self.KNOWN_THROUGH[:4]}): '
                          'the table of Governors in the reader (Virginia.TERMS) has to be extended')
        return [name for name, start in self.TERMS if start <= date][-1]

    def governor_page(self, src):
        """The current Governor's orders from his own list, as stubs (title only: each order is a PDF)."""
        pane = self.PANE.search(src)
        if not pane:
            raise Problem(f'{self.LIST}: the list of orders (the tab with id "orders") is not on the page')
        items = self.ITEM.findall(pane.group(1))
        if not items:
            raise Problem(f'{self.LIST}: the list has no items this reads (each is a paragraph of class "eoselect" or "edselect" with a link and a date)')
        stubs, seen = [], set()
        for kind, href, label, when in items:
            text = clean(label)
            n = re.match(r'(EO|ED)-(\d+)\s+(\S.*)$', text)
            if not n or (n.group(1) == 'EO') != (kind == 'eoselect'):
                raise Problem(f'{self.LIST}: "{text[:60]}" is not named as its kind of item is ("EO-<number> <title>" for an order, "ED-" for a directive)')
            if kind == 'edselect':
                continue
            d = re.fullmatch(r'([A-Z][a-z]+) (\d{1,2}), (\d{4})', clean(when))
            date = iso_date(d.group(1), d.group(2), d.group(3)) if d else None
            href = htmllib.unescape(href)
            if not date or not (href.startswith('/media/') and href.lower().endswith('.pdf')) or n.group(2) in seen:
                raise Problem(f'{self.LIST}: Executive Order {n.group(2)} has no date, no PDF link, or appears twice')
            seen.add(n.group(2))
            if date < FROM:
                continue
            stubs.append({'number': str(int(n.group(2))), 'n': int(n.group(2)), 'amend': 0, 'year': None, 'date': date, 'title': n.group(3).strip(), 'governor': self.governor_on(date, 'on the Governor\'s list'),
                          'text': None, 'printed': None, 'source': 'page', 'url': self.GOV + urllib.parse.quote(href, safe="/:@!$&'()*+,;=-._~%")})
        return stubs

    def archive(self, src, today):
        """Every issue of the Register since FROM: [(volume, issue as the archive writes it, ISO date)], oldest first."""
        out = []
        for vol, iss, mon, day, year, iss2 in self.ARCHIVED.findall(src):
            date = iso_date(mon, day, year)
            if not date or int(iss) != int(iss2):
                raise Problem(f'{self.ARCHIVE}: the issue "{mon} {day}, {year} (Issue {iss2})" is not one this reads')
            if date >= FROM:
                out.append((vol, iss, date))
        out.sort(key=lambda r: r[2])
        if not out or out[0][2] > '2019-02-01':
            raise Problem(f'{self.ARCHIVE}: its oldest issue since {FROM} is {out[0][2] if out else "none"}, so the page is not what this expects (every issue since January 2019)')
        if (today - datetime.date.fromisoformat(out[-1][2])).days > 60:
            raise Problem(f'{self.ARCHIVE}: its newest issue is dated {out[-1][2]}, so the archive is no longer kept up (or is not what this expects)')
        # A volume runs from issue 1 up without a hole, and the next volume starts again at 1: an entry this page lists but the pattern above did not catch would show here as a hole.
        for a, b in zip(out, out[1:]):
            if (int(b[0]), int(b[1])) not in ((int(a[0]), int(a[1]) + 1), (int(a[0]) + 1, 1)):
                raise Problem(f'{self.ARCHIVE}: issue {b[0]}:{b[1]} follows {a[0]}:{a[1]}, so an issue may be missing from the page')
        return out

    def lines_of(self, html):
        """The Governor section as lines, one for each paragraph. Whitespace is flattened first (the 2019 and 2020 pages break a paragraph, a title too, across lines of their own) and so is <br>
        (a title can run over two lines, a signature is a name and "Governor"). Early issues open the section with its own heading, "GOVERNOR". A heading the Register breaks after
        "Executive Order" (Governor Youngkin's in 2024) is joined again."""
        lines = [ln for ln in body_text(re.sub(r'\s+', ' ', re.sub(r'(?i)<br\s*/?>', ' ', html))).split('\n') if ln]
        if lines and lines[0].upper() == 'GOVERNOR':
            lines = lines[1:]
        out = []
        for ln in lines:
            if out and self.BROKEN.match(out[-1]) and self.BROKEN_NEXT.match(ln):
                out[-1] += ' ' + ln
            else:
                out.append(ln)
        return out

    def issue(self, vol, iss, when, src):
        """The orders printed in one issue: a list of stubs (empty when the issue has none). The Governor section is a run of paragraphs: for each order a heading, its title, its text, "Given under
        my hand ... this 11th day of July 2025." and the signature, with notes and attached orders after. A page with no order has the section empty, or (35:17) holds something else that the
        Register put there: text with no heading and no signing line before it is not an order. One order has no heading (EO 30 of 2024, printed with its title and nothing else): text with a
        signing line and no heading is an order without its number."""
        where = f'Register issue {vol}:{iss}'
        t = self.PAGE_TITLE.search(src)
        if not t or (int(t.group(1)), int(t.group(2))) != (int(vol), int(iss)) or iso_date(t.group(3), t.group(4), t.group(5)) != when:
            raise Problem(f'{where} ({when}): its page is not the Governor section of that issue')
        sec = self.SECTION.search(src)
        if not sec:
            raise Problem(f'{where}: the Governor section (id "ContentPlaceHolder1_divMisc") is not on the page')
        lines = self.lines_of(sec.group(1))
        heads = [i for i, ln in enumerate(lines) if self.HEADING.match(ln)]
        starts = heads[:]
        if lines and heads[:1] != [0]:
            lead = lines[:heads[0]] if heads else lines
            if self.GIVEN.search('\n'.join(lead)):
                if re.match(r'(?i)^(?:\w+ )?(?:amended )?executive order\b', lead[0]):
                    raise Problem(f'{where}: "{lead[0][:60]}" looks like the heading of an order but is not one this reads')
                starts = [0] + heads
        return [self.one_order(lines[a:(starts[k + 1] if k + 1 < len(starts) else len(lines))], where, when, vol, iss) for k, a in enumerate(starts)]

    def signer(self, rest):
        """The last name (lower case) of whoever signs as Governor in the lines after the signing date, when it is a Governor this knows: "/s/ Glenn Youngkin, Governor", "Ralph S. Northam Governor"."""
        for ln in rest[:3]:
            m = re.search(r"([A-Z][A-Za-z'-]+),?\s+Governor\b", ln)
            if m and m.group(1).lower() in {name for name, _ in self.TERMS}:
                return m.group(1).lower()
        return None

    def one_order(self, seg, where, printed, vol, iss):
        h = self.HEADING.match(seg[0])
        if h:
            joint, body = h.group(7) or '', seg[1:]
            while body and self.JOINT.match(body[0]):
                joint, body = re.sub(r'(?i)^and ', '', body[0]), body[1:]
            amended = h.group(2) or h.group(3) or h.group(6) or re.match(r'(?i)(?:(?:SECOND|THIRD) )?AMENDED ORDER', joint)
            ordinal = {'SECOND': 2, 'THIRD': 3, 'FOURTH': 4, 'FIFTH': 5}.get((h.group(1) or '').upper(), 1 if amended else 0)
            number, year = self.count_words(h.group(4).upper(), where), int(h.group(5))
            label = f'{"amended " * min(ordinal, 1)}Executive Order {number} ({year})'
        else:
            ordinal, number, year, label, body = 0, None, None, 'an order with no heading', seg
        title = body[0] if body and len(body[0]) <= 300 and not body[0].endswith(('.', ':')) else ''
        if not title:
            raise Problem(f'{where}: {label} has no title where this looks for it (the line after its heading)')
        text = '\n'.join(seg)
        d = self.SIGNED.search(text)
        if d:
            day = int(d.group(1)) if d.group(1).isdigit() else self.DAY_WORDS.get(d.group(1).lower())
            date = iso_date(d.group(2), day, d.group(3)) if day else None
            if not date:
                raise Problem(f'{where}: {label} is signed "{d.group(1)} day of {d.group(2)} {d.group(3)}", which is not a date')
            if date > printed or (datetime.date.fromisoformat(printed) - datetime.date.fromisoformat(date)).days > self.LAG:
                raise Problem(f'{where}: {label} is dated {date}, which cannot be right for an order printed on {printed}')
            dated = 'signed'
            upto = text[:d.end()].count('\n')
            rest = [text[d.end():].split('\n')[0]] + seg[upto + 1:]
        elif self.GIVEN.search(text):
            raise Problem(f'{where}: {label} has a signing line this cannot read the date of')
        else:
            date, dated, rest = printed, 'printed', seg[-3:]      # an order that shows no signing date (EO 45 of 2019): the Register's issue date, and the row says so
        last = self.signer(rest) or self.governor_on(date, where)
        return {'number': (str(number) + (' amended' if ordinal == 1 else f' amended {ordinal}' if ordinal > 1 else '')) if number else 'unnumbered', 'n': number, 'amend': ordinal, 'year': year,
                'date': date, 'dated': dated, 'title': title, 'governor': last, 'text': text, 'printed': printed, 'source': 'register', 'url': self.issue_url(vol, iss)}

    def list(self, fetch, today):
        stubs = self.governor_page(fetch.fresh(self.LIST))
        issues = self.archive(fetch.fresh(self.ARCHIVE), today)
        # Every page is fetched before any is read, so a page this cannot read does not stop the others from being kept in the cache folder.
        pages = []
        for vol, iss, when in issues:
            url = self.issue_url(vol, iss)
            pages.append((vol, iss, when, fetch.fresh(url) if (today - datetime.date.fromisoformat(when)).days <= self.RECENT else fetch.page(url)))
        printed = []
        for vol, iss, when, src in pages:
            printed += [o for o in self.issue(vol, iss, when, src) if o['date'] >= FROM]
        # The Register prints an order again when the next issue is made up from the same material (EO 17 and 18 of 2026 are in two issues in a row): the first print stands.
        firsts, seen = [], set()
        for o in sorted(printed, key=lambda o: o['printed']):
            k = (o['governor'], o['n'], o['amend'], o['date'], '' if o['n'] else o['title'])
            if k not in seen:
                seen.add(k)
                firsts.append(o)
        # An order on both is one row. The match is by the day it was signed, and by its number only when several were signed that day: the Register once printed 14 for the 15th order of 2026
        # (a typo that the Governor's list does not have), and its titles are the orders' own where the list's are short names ("Cost-Savings For Virginians").
        for o in firsts:
            same = [g for g in stubs if g['source'] == 'page' and g['governor'] == o['governor'] and g['date'] == o['date']]
            same = same if len(same) < 2 else [g for g in same if g['n'] == o['n']]
            if not same and not o['amend']:       # the Register and the list may not agree about the day (a posting date, say): then by the number, within a week
                same = [g for g in stubs if g['source'] == 'page' and g['governor'] == o['governor'] and g['n'] == o['n']
                        and abs((datetime.date.fromisoformat(g['date']) - datetime.date.fromisoformat(o['date'])).days) <= 7]
            if len(same) == 1 and not o['amend']:
                same[0].update(text=o['text'], printed=o['printed'], source='both', register_title=o['title'])
            else:
                stubs.append(o)
        if len(firsts) < self.MIN_PRINTED:
            raise Problem(f'Virginia: only {len(firsts)} orders found in the Register since {FROM[:4]}, where there were more than {self.MIN_PRINTED} (the pages are no longer read the way they were)')
        ids = [self.row_id(s) for s in stubs]
        if len(set(ids)) != len(ids):
            raise Problem(f'Virginia: two orders have the id {sorted(i for i in set(ids) if ids.count(i) > 1)[0]} (the Register and the Governor\'s list disagree about a number or a date)')
        return stubs

    def key(self, s):
        return (s['date'], s['n'] or 0, s['amend'])

    def key_of(self, number, date):
        m = re.match(r'(\d+)(?: amended(?: (\d))?)?$', number)
        return (date, int(m.group(1)) if m else 0, (int(m.group(2) or 1) if ' amended' in number else 0) if m else 0)

    def row_id(self, s):
        if not s['n']:
            return f'eo-va-{s["governor"]}-{s["date"].replace("-", "")}'
        return f'eo-va-{s["governor"]}-{s["n"]}' + ('-amended' if s['amend'] == 1 else f'-amended-{s["amend"]}' if s['amend'] > 1 else '')

    def read(self, s, fetch):
        return None                       # the list already carries the text (or there is none: the order is a PDF)

    def rule_title(self, s):
        """What the rule reads as the title: the Governor's list's name for an order and, once the Register has printed it, the order's own title as well (so an order that was listed by the one
        stays listed by the other)."""
        return self.shown(s) + (' ' + unshout(s['register_title']) if s.get('register_title') else '')

    def shown(self, s):
        """The title as the page shows it: the Governor's own wording, or the Register's capitals in their ordinary form, with the capitals inside a word (DeepSeek) put back from the order's
        text, which unshout() cannot know."""
        title = unshout(s['title'])
        if title == s['title'] or not s.get('text'):
            return title
        inner = {w.lower(): w for w in re.findall(r'\b[A-Za-z]*[a-z][A-Za-z]*[A-Z][A-Za-z]*\b', s['text'])}
        return re.sub(r'[A-Za-z]+', lambda m: inner.get(m.group(0).lower(), m.group(0)), title)

    def row(self, s, in_title, mentions):
        year = s['year'] or int(s['date'][:4])
        lead = {0: '', 1: 'Amended ', 2: 'Second Amended ', 3: 'Third Amended ', 4: 'Fourth Amended ', 5: 'Fifth Amended '}[s['amend']]
        title = (f'{lead}Executive Order {s["n"]} ({year}): ' if s['n'] else f'Executive Order of {long_date(s["date"])}: ') + self.shown(s)
        if s['source'] == 'page':
            what = f"On the Governor's list of executive orders, dated {long_date(s['date'])}. " + TITLE_ONLY
        elif s['source'] == 'both':
            own = unshout(s['register_title'])
            same = re.sub(r'\W+', ' ', own).lower() == re.sub(r'\W+', ' ', s['title']).lower()
            what = (f"On the Governor's list of executive orders, dated {long_date(s['date'])}. Its text is read from the Virginia Register of Regulations, which printed it on {long_date(s['printed'])}"
                    + ('.' if same else f', titled "{own}".'))
        elif s['dated'] == 'printed':
            what = f"Printed in the Virginia Register of Regulations on {long_date(s['printed'])}, which is the date shown here: the printed order gives no date of signing."
        elif s['n']:
            what = f"Signed on {long_date(s['date'])}; printed in the Virginia Register of Regulations on {long_date(s['printed'])}."
        else:
            what = f"Signed on {long_date(s['date'])}; the Virginia Register of Regulations printed it on {long_date(s['printed'])} without its number."
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'VA', 'body': 'Governor of Virginia', 'date': s['date'], 'title': title, 'what': what, 'outcome': NO_STATUS,
                'url': s['url'], 'inTitle': bool(in_title), 'mentions': None if mentions is None else int(mentions)}

    def title_ok(self, row, m):
        slug = m.group(1).split('-', 1)[1]
        if len(slug) == 8:
            return row['title'].startswith('Executive Order of ')
        number = re.match(r'\d+', slug).group(0)
        return bool(re.match(r'(?:(?:Second|Third|Fourth|Fifth) )?(?:Amended )?Executive Order ' + number + r' \(\d{4}\): \S', row['title']))

# ───────────────────────────── Washington ─────────────────────────────
class Washington(Reader):
    """Washington: the Governor's list of executive orders (governor.wa.gov/office-governor/office/official-actions/executive-orders), a server-rendered Drupal view with one table row for each order. Nothing is kept between reads: every
    order is judged again each day by its TITLE alone, because the orders are PDFs and no PDF is ever read. The list gives the number ("24-01"), the date issued (MM/DD/YYYY), the title (a link to the PDF), the state's own status
    ("Active", "Active - Supersedes 16-08", "Superseded by 18-01", "Expired") and the Governor's name; there is no summary.

    THE LIST HOLDS EVERY GOVERNOR (540 rows, back to the 1910s), and its default view is only the current Governor's (the filter's own default is his id, 220), so a plain address would show Governor Ferguson's orders and none of Governor
    Inslee's. Filtering by one governor means hard-coding a Drupal term id (71, 220) and adding a new one when a new Governor takes office. `?governor=All` is the filter's own "- Any -" choice: one list, no id, and the next Governor's
    orders are in it from their first day. The read checks that the page says All is the choice it shows, so a renamed filter stops the read instead of quietly showing one Governor.

    THE LIST IS SORTED BY DATE, NEWEST FIRST, 25 A PAGE (`&page=N`, counted from 0; the first page has no `page`, as the site's own links have it) and has no other order, so the read stops at the first row dated before 2019 and
    checks everything that makes that safe: the header ("Displaying 26 - 50 of 540") must say where the page starts and that it holds as many rows as it counts, the total must not change from one page to the next (an order added while
    the pages are read moves every later row down one place), the dates must never go up, and no order may appear twice. THE TRAP IN THE LAST CHECK: orders signed on one date (25-01, 25-02 and 25-03 are all January 15, 2025) have no
    order among themselves in the list's sort, and a database may put them in a different order for the second page than for the first, so one that straddles a page break can appear twice and another be missed. Two copies of one number stop the
    read ("read again later"): a new order moves the page break, so the next day's read is usually clean; the previous good read is kept meanwhile. Rows after the first one before 2019 are counted but not looked at, so an old
    row with a missing date or an odd number cannot stop the read.

    Numbers restart every year ("26-08", "25-01"), so the whole "YY-NN" is the order's number and its id ("eo-wa-26-08"); two orders with one number would be one id, so they stop the read. Orders of one date are told apart by
    number. The status cell can hold a link and a non-breaking space ("Active -&nbsp;Supersedes 05-05"), so only the TITLE cell's link is the order's. Links are relative ("/sites/default/files/exe_order/24-07%20-%20Serve...pdf"), and
    the file names are irregular (eo_21-03.pdf, "25-06_YourWashington (tmp)_0.pdf", "...%26amp%3B..."), so a link is used as printed; a title with no link, or a link to another host, is shown with the list's own address.

    NOT READ: the Governor's proclamations (the survey found that the 2020 emergency orders were issued as proclamations, kept on a page of their own and not on this list; that page was not read here). Every order is
    a PDF and is judged by its title, so an order whose title does not name AI is not listed however often its text does (the price of not reading PDFs, which the page says)."""
    code, name, source, unit = 'WA', 'Washington', 'governor.wa.gov', 'orders'
    how = ("read from the Governor's list of executive orders on governor.wa.gov (the orders of every Governor, from January 2019 on, each with the state's own status); the orders are PDFs, which this site does not read, "
           "so each is judged by its title alone, and the Governor's proclamations, which are on a page of their own, are not read")
    judged, stateless, has_status = 'title', True, True
    url_re = re.compile(r'^https://(?:www\.)?governor\.wa\.gov/\S+$')
    id_re = re.compile(r'^eo-wa-(\d{2}-\d{2,3})$')
    LIST = 'https://governor.wa.gov/office-governor/office/official-actions/executive-orders'
    MAX_PAGES = 12                    # 25 rows a page: 300 orders, six times what the list holds since 2019
    HEADER = re.compile(r'<div\b[^>]*\bclass="[^"]*\bview-header\b[^"]*"[^>]*>(.*?)</div>', re.S)
    COUNT = re.compile(r'Displaying\s+(\d+)\s*-\s*(\d+)\s+of\s+(\d+)', re.I)
    SELECT = re.compile(r'<select\b[^>]*\bname="governor"[^>]*>(.*?)</select>', re.S)
    ROW = re.compile(r'<tr\b[^>]*>(.*?)</tr>', re.S)
    CELL = re.compile(r'<td\b([^>]*)>(.*?)</td>', re.S)
    FIELD = re.compile(r'\bviews-field-field-([a-z-]+)')
    DATE = re.compile(r'^(\d{1,2})/(\d{1,2})/(\d{4})$')
    NUMBER = re.compile(r'^\d{2}-\d{2,3}$')
    FIELDS = ('eo-number', 'date', 'executive-order-title', 'eo-status', 'governor')

    def url(self, page):
        return self.LIST + '?governor=All' + (f'&page={page}' if page else '')

    def parse(self, src, page):
        """(first, last, total, rows) of one page: where it says it starts and ends, how many rows the list has, and each row's cells as {field: html}."""
        sel = self.SELECT.search(src)
        if not sel:
            raise Problem(f'Washington: page {page + 1} of the list has no Governor filter, so it is not what this expects')
        chosen = [re.search(r'\bvalue="([^"]*)"', o) for o in re.findall(r'<option\b([^>]*\bselected\b[^>]*)>', sel.group(1))]
        if len(chosen) != 1 or not chosen[0] or chosen[0].group(1) != 'All':
            raise Problem('Washington: the list does not show the Governor filter at "All", so it would show one Governor\'s orders: the filter is not what this expects')
        head = self.HEADER.search(src)
        m = self.COUNT.search(clean(head.group(1))) if head else None
        if not m:
            raise Problem(f'Washington: page {page + 1} of the list does not say "Displaying a - b of N", so it is not what this expects')
        rows = []
        for tr in self.ROW.findall(src):
            cells = {}
            for attrs, body in self.CELL.findall(tr):
                f = self.FIELD.search(attrs)
                if f:
                    cells[f.group(1)] = body
            if cells:
                rows.append(cells)
        return int(m.group(1)), int(m.group(2)), int(m.group(3)), rows

    def date_of(self, cells):
        m = self.DATE.match(clean(cells.get('date', '')))
        try:
            return datetime.date(int(m.group(3)), int(m.group(1)), int(m.group(2))).isoformat() if m else None
        except ValueError:
            return None

    def stub(self, cells, date):
        for f in self.FIELDS:
            if f not in cells:
                raise Problem(f'Washington: a row of the list ({clean(cells.get("eo-number", ""))[:12]!r}, {date}) has no "{f}" cell, so it is not what this expects')
        number, title = clean(cells['eo-number']), clean(cells['executive-order-title'])
        if not self.NUMBER.match(number):
            raise Problem(f'Washington: "{number[:20]}" ({date}) is not an executive order number like 24-07')
        if not title:
            raise Problem(f'Washington: Executive Order {number} has no title on the list')
        a = re.search(r'<a\b[^>]*\bhref="([^"]*)"', cells['executive-order-title'])
        link = urllib.parse.urljoin(self.LIST, urllib.parse.quote(htmllib.unescape(a.group(1)).strip(), safe="/%:@!$&'()*+,;=-._~?#")) if a else ''
        return {'number': number, 'date': date, 'title': title, 'url': link if self.url_re.match(link) else self.LIST,
                'status': clean(cells['eo-status']), 'governor': clean(cells['governor'])}

    def list(self, fetch, today):
        stubs, seen = [], set()
        last, total, newest = 0, None, None
        for page in range(self.MAX_PAGES):
            a, b, n, rows = self.parse(fetch.fresh(self.url(page)), page)
            if total is not None and n != total:
                raise Problem(f'Washington: the list went from {total} to {n} rows while it was being read (an order was added), so the pages do not fit together: read again later')
            total = n
            if a != last + 1 or b < a or b > n or len(rows) != b - a + 1:
                raise Problem(f'Washington: page {page + 1} of the list says it shows rows {a} to {b} of {n} (after row {last}) but holds {len(rows)} rows, so a row was lost or the pages do not fit together')
            last = b
            old = False
            for cells in rows:
                date = self.date_of(cells)
                if not date:
                    raise Problem(f'Washington: the date of Executive Order {clean(cells.get("eo-number", ""))[:12]} ("{clean(cells.get("date", ""))[:20]}") is not a date like 12/26/2024')
                if newest is not None and date > newest:
                    raise Problem(f'Washington: the list is not newest first (Executive Order {clean(cells.get("eo-number", ""))[:12]} is dated {date}, after one dated {newest}), so reading it down to 2019 would miss orders')
                newest = date
                if date < FROM:
                    old = True
                    break
                s = self.stub(cells, date)
                if s['number'] in seen:
                    raise Problem(f'Washington: Executive Order {s["number"]} is on the list twice: orders of one date can change places between two pages, so one may have been missed: read again later')
                seen.add(s['number'])
                stubs.append(s)
            if old or b >= n:
                break
        else:
            raise Problem(f'Washington: the list has more than {self.MAX_PAGES} pages of orders since 2019, more than this expects')
        if not stubs:
            raise Problem('Washington: no executive order dated 2019 or later was found at the top of the list, so it is not what this expects')
        return stubs

    def key(self, s):
        return (s['date'], number_tuple(s['number']))

    def key_of(self, number, date):
        return (date, number_tuple(number))

    def row_id(self, s):
        return 'eo-wa-' + s['number']

    def read(self, s, fetch):
        s['text'] = None                  # the orders are PDFs, which are never read

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        what = f'On the Governor\'s list of executive orders, issued {long_date(s["date"])}' + (f' by {s["governor"]}' if s['governor'] else '') + '.' + (' ' + TITLE_ONLY if mentions is None else '')
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'WA', 'body': 'Governor of Washington', 'date': s['date'], 'title': f'Executive Order {s["number"]}: {s["title"]}',
                'what': what, 'outcome': s['status'] or NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': None if mentions is None else int(mentions)}

# ───────────────────────────── Wisconsin ─────────────────────────────
class Wisconsin(Reader):
    """Wisconsin: the Governor's list of executive orders on evers.wi.gov, a SharePoint list view that the server draws in full (342 rows on one page, newest first, no pager), the orders themselves scanned
    PDFs that are never read, so each order is judged by its title alone. A row is the order's title (the number is written inside it, in a dozen forms: "Executive Order 1, Relating to ...", "Gov. Evers
    Executive Order 80: Relating to ...", "Gov. Evers Executive Order #308: Relating to ...", "Gov Evers ...", "Gov. Executive Order #257: ...", a colon or a comma, with or without a space after it, with or
    without a "#"), a link to the PDF, and a date; the "Title" column near the end of the row repeats the title but is cut short or empty on more than a hundred rows, so only the first cell is read.
    The same table holds 36 "Emergency Order" rows (March to May 2020, their own numbers 1 to 36), a separate series that is skipped. Traps: Executive Order 268's row is titled "#269" while its file is
    EO268-FlagHalfStaffOfficerCorder.pdf, so two rows claim 269 (the file's number settles which is which, see `settle`); numbers 151 and 170 are not on the list at all although the Legislature's archive
    (docs.legis.wisconsin.gov, which lists every order's number and year and nothing else) has them, so they are not read; the links are in seven shapes (a path on the site, a full address, http for https,
    an attachment on the Governor's mail service, and three typed wrongly: "http://https://evers.wi.gov/...", "evers.gov", "ever.wi.gov"), and only an address on evers.wi.gov is used for the row, the
    list's own page otherwise. The date column is headed just "Date" (m/d/yyyy): it is not said whether it is the day signed or the day posted. The Legislature's own date for an order (in its feed) is another thing: it
    equals the Governor's on 23 of the 99 orders compared and is days, weeks or even years later on the rest, so it is not used. The Legislature's feed is not read at all (its robots.txt disallows /feed/, though
    Python's robots.txt parser does not see that: a blank line follows its "User-agent" line). No status is published."""
    code, name, source, unit = 'WI', 'Wisconsin', 'evers.wi.gov', 'orders'
    how = ("read from the Governor's list of executive orders on evers.wi.gov, each order judged by its title alone because the orders are scanned PDFs, which this site does not read (the 36 COVID-19 "
           "emergency orders of March to May 2020 are a separate series and are not read, and two orders that the Legislature's archive shows, numbers 151 and 170, are missing from the Governor's list and so are not read either)")
    judged, stateless = 'title', True
    url_re = re.compile(r'^https://evers\.wi\.gov/\S+$')
    id_re = re.compile(r'^eo-wi-(\d+)$')
    HOST = 'https://evers.wi.gov'
    LIST = HOST + '/Pages/Newsroom/Executive-Orders.aspx'
    COLUMNS = ['Title2', 'URL', 'Date']          # the first three columns of the list view: the title (with the number in it), the PDF's link and the date
    PAGER = re.compile(r'ms-bottompaging|ms-paging\b|Paged=TRUE|PagedPrev=TRUE')
    ROW_OPEN = re.compile(r'<tr\b[^>]*\bclass="(?:[^"]*\s)?ms-itmhover(?:\s[^"]*)?"[^>]*>')
    ROW = re.compile(ROW_OPEN.pattern + r'(.*?)</tr>', re.S)
    CELL = re.compile(r'<td\b[^>]*\bclass="(?:[^"]*\s)?ms-vb2(?:\s[^"]*)?"[^>]*>(.*?)</td>', re.S)
    HEADING = re.compile(r'^(?:(?:Gov(?:ernor)?\.?|Evers|Tony|Wisconsin)\s+)*(Executive|Emergency)\s+Order\s*#?\s*(\d+)(?![\d.\-/])\s*[:,]?\s*(.*)$', re.I | re.S)
    FILE = re.compile(r'^(?:Evers[ _-]*)?E\.?\s?O\.?[ _]*0*(\d+)', re.I)

    def link(self, href):
        """The row's link: a PDF on evers.wi.gov (a path on the site, http, brackets in the name, all made into one https address), else the page that lists the order."""
        if href.startswith('/') and not href.startswith('//'):
            href = self.HOST + href
        p = urllib.parse.urlsplit(href)
        if p.scheme in ('http', 'https') and p.netloc.lower() == 'evers.wi.gov' and p.path.startswith('/'):
            return self.HOST + p.path.replace(' ', '%20').replace('[', '%5B').replace(']', '%5D') + ('?' + p.query if p.query else '')
        return self.LIST

    def settle(self, stubs):
        """One number for each order. A title that gives an order another order's number (a row copied and not renumbered: Executive Order 268 is titled "#269") is settled by the file the row links
        ("EO268-...pdf"): of the rows that claim a number, exactly one links a file with that number, and each of the others links a file with a number that no title claims and no other file has, which
        becomes its number. Anything else (two rows whose files agree, or files that disagree with each other) is not guessed at: Problem. A file whose number differs from its title's is otherwise
        left alone, because file names are typed freely and the title is what the page shows."""
        by = {}
        for s in stubs:
            by.setdefault(s['n'], []).append(s)
        filed = {}
        for s in stubs:
            if s['fnum'] is not None:
                filed[s['fnum']] = filed.get(s['fnum'], 0) + 1
        for n, group in sorted(by.items()):
            if len(group) < 2:
                continue
            owners = [s for s in group if s['fnum'] == n]
            moved = [s for s in group if s['fnum'] != n]
            if len(owners) != 1 or not all(s['fnum'] is not None and s['fnum'] not in by and filed[s['fnum']] == 1 for s in moved):
                raise Problem(f'Wisconsin: {len(group)} rows of the Governor\'s list are numbered {n} ({", ".join(s["file"][:40] for s in group)}) and this cannot tell which row is which')
            for s in moved:
                s['n'], s['number'] = s['fnum'], str(s['fnum'])

    def list(self, fetch, today):
        src = fetch.fresh(self.LIST)
        cols = re.findall(r'DisplayName="([^"]*)"', src)
        if cols[:3] != self.COLUMNS:
            raise Problem(f'Wisconsin: the Governor\'s list has the columns {cols[:3]} first, not {self.COLUMNS}, so this cannot tell which cell is the title, the link and the date')
        if self.PAGER.search(src):
            raise Problem('Wisconsin: the Governor\'s list now has a next page (SharePoint\'s paging is on the page), and this reads one page, so orders would be missing')
        rows = self.ROW.findall(src)
        if not rows:
            raise Problem('Wisconsin: no row of orders (class ms-itmhover) was found on the Governor\'s list, so the page is not what this expects')
        # a download cut off in the middle is the quiet failure here: every row is found on its own, so the rows before the cut would read as the whole list (the core only notices a shrink against an earlier read)
        if len(self.ROW_OPEN.findall(src)) != len(rows) or '</table>' not in src[src.rfind('ms-itmhover'):]:
            raise Problem('Wisconsin: the Governor\'s list ends in the middle of a row or of its table, so the page was cut short and orders would be missing')
        limit = (today + datetime.timedelta(days=1)).isoformat()      # a day of slack: the state dates an order in its own day
        stubs, seen = [], set()
        for row in rows:
            cells = self.CELL.findall(row)
            if len(cells) < 3:
                raise Problem(f'Wisconsin: a row of the Governor\'s list has {len(cells)} cells, fewer than the title, link and date this reads: "{clean(row)[:60]}"')
            title = clean(cells[0])
            m = self.HEADING.match(title)
            if not m:
                raise Problem(f'Wisconsin: the list has a row headed "{title[:70]}", which is not a heading this reads ("Executive Order 12: ...", "Gov. Evers Executive Order #12, ..." and its kin)')
            if m.group(1).lower() == 'emergency':
                continue                                  # the COVID-19 emergency orders of 2020: their own series, not executive orders
            n, rest = int(m.group(2)), m.group(3).strip()
            if not rest:
                raise Problem(f'Wisconsin Executive Order {n}: the list gives it no title')
            if not re.match(r'[A-Za-z0-9]', rest):
                raise Problem(f'Wisconsin Executive Order {n}: its heading has a separator this does not know before the title ("{title[:70]}")')
            when = clean(cells[2])
            date = None
            if when:
                d = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})', when)
                try:
                    date = datetime.date(int(d.group(3)), int(d.group(1)), int(d.group(2))).isoformat() if d else None
                except ValueError:
                    date = None
                if not date:
                    raise Problem(f'Wisconsin Executive Order {n}: the list gives the date "{when[:20]}", which is not a date this reads (m/d/yyyy)')
                if date > limit:
                    raise Problem(f'Wisconsin Executive Order {n}: the list dates it {date}, after today')
                if date < FROM:
                    continue
            a = re.search(r'href="([^"]*)"', cells[1])
            href = htmllib.unescape(a.group(1)).strip() if a else ''
            fn = urllib.parse.unquote(href.split('?')[0].rsplit('/', 1)[-1])
            fm = self.FILE.match(fn)
            if (n, rest, date, href) in seen:
                continue                                  # a row listed twice, exactly alike, is one order
            seen.add((n, rest, date, href))
            stubs.append({'number': str(n), 'n': n, 'fnum': int(fm.group(1)) if fm else None, 'title': rest, 'date': date, 'url': self.link(href), 'file': fn})
        self.settle(stubs)
        if len({s['n'] for s in stubs}) != len(stubs):
            raise Problem('Wisconsin: two orders of the Governor\'s list carry the same number')
        if not stubs:
            raise Problem('Wisconsin: no executive order was found on the Governor\'s list')
        return stubs

    def key(self, s):
        return (s['date'] or '', s['n'])

    def row_id(self, s):
        return f'eo-wi-{s["number"]}'

    def read(self, s, fetch):
        s['text'] = None                                  # the order is a scanned PDF, which is never read

    def rule_title(self, s):
        return s['title']

    def row(self, s, in_title, mentions):
        if not s['date']:
            raise Problem(f'Wisconsin Executive Order {s["number"]}: the Governor\'s list gives it no date, and an order that is listed needs one')
        what = f'On the Governor\'s list of executive orders, dated {long_date(s["date"])}.'
        if mentions is None:
            what += ' ' + TITLE_ONLY
        return {'id': self.row_id(s), 'kind': 'order', 'level': 'state', 'state': 'WI', 'body': 'Governor of Wisconsin', 'date': s['date'], 'title': f'Executive Order {s["number"]}: {s["title"]}',
                'what': what, 'outcome': NO_STATUS, 'url': s['url'], 'inTitle': bool(in_title), 'mentions': None if mentions is None else int(mentions)}


# the readers, in the order of their states' names
READERS = [Alabama(), Alaska(), Arizona(), Arkansas(), Louisiana(), Maine(), Maryland(), Michigan(), NewJersey(), NorthCarolina(), Utah(), Vermont(), Virginia(), Washington(), Wisconsin()]
for _reader in READERS:
    register(_reader)
