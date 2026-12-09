#!/usr/bin/env python3
"""state_readers_tests.py -- the tests of tools/state_readers.py, against canned pages and no network. A library: tools/state_orders.py's selftest calls `selftest(rule)`, and
`python3 tools/orders.py selftest` runs all of it. Each reader has fixtures that reproduce its state's real markup (the same tags, classes and attribute order around the values a test passes) and a
`test_<state>(t)` function."""
import datetime  # noqa: F401
import html as htmllib  # noqa: F401
import json  # noqa: F401
import re  # noqa: F401
import urllib.parse  # noqa: F401
import urllib  # noqa: F401

from state_orders import (FILL, FROM, ISO, NO_STATUS, TITLE_ONLY, Problem, _Site, read_state, states_problems)  # noqa: F401
from state_readers import (Alabama, Alaska, Arizona, Arkansas, Louisiana, Maine, Maryland, Michigan, NewJersey, NorthCarolina, Utah, Vermont, Virginia, Washington, Wisconsin)  # noqa: F401


class T:
    """What a test is handed: `expect(ok, what)`, `raises(fn, text, what)` (fn must raise Problem whose message holds `text`), `read(code, site, old=None, full=False, cache=None)` (one read of one
    state, no pauses, nothing printed), and `rule`, `today`."""

    def __init__(self, rule):
        self.rule, self.today, self.results = rule, datetime.date(2026, 12, 4), []

    def expect(self, ok, what):
        self.results.append((bool(ok), what))

    def raises(self, fn, text, what):
        try:
            fn()
            self.expect(False, what)
        except Problem as e:
            self.expect(text in str(e), what + f' (it says: {str(e)[:90]})')

    def read(self, code, site, old=None, full=False, cache=None):
        rec, rows = old if old else (None, [])
        return read_state(code, rec, rows, self.rule, site, cache=cache, full=full, sleep=lambda s: None, pause=0, out=lambda s: None, today=self.today)


# ───────────────────────────── Alabama ─────────────────────────────
def _al_article(pid, when, name, first='', second='Download', url=None):
    """One entry of the Governor's list as the theme writes it (its whitespace too): the number as the title, then two <p class="excerpt">, the short title and a label."""
    link = url or f'https://governor.alabama.gov/newsroom/{when[:4]}/{when[5:7]}/' + re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') + '/'
    shown = f'{int(when[5:7])}.{int(when[8:10])}.{when[:4]}'
    return (f'<article id="post-{pid}" class="post post-{pid} type-post status-publish format-standard hentry category-executive-orders">\n'
            f'              <figure class="story-thumb">\n              <a aria-label="{name}" href="{link}">\n                                  <img src="/img/story-fallback.gif" alt="No Photo For This Story" />\n'
            '                              </a>\n              </figure>\n\n              <div class="story-summary">\n'
            f'                <time class="updated" datetime="{when}" pubdate>{shown}</time>\n'
            f'                <h2 class="story-title"><a href="{link}">{name}</a></h2>\n'
            f'\t\t\t\t                <p class="excerpt">{first}</p>                <p class="excerpt">\n                  {second}                </p>\n'
            f'                <p class="read-more">\n                  <a href="{link}">\n                                    Read Full Text\n                                    &nbsp;<i class="ss-standard ss-navigateright"></i></a>\n'
            '                </p>\n              </div> <!-- /.story-summary-->\n\n            </article>\n\n')


def _al_page(n, total, articles, sidebar=''):
    """One page of the category archive: the entries in the stories list, then the page numbers ("Page n of N") when `total` says there are any."""
    nav = ''
    if total:
        nav = (f"<div class='wp-pagenavi' role='navigation'>\n<span class='pages'>Page {n} of {total}</span><span aria-current='page' class='current'>{n}</span>"
               '<a class="page larger" title="Page 2" href="https://governor.alabama.gov/newsroom/category/executive-orders/page/2/">2</a></div>')
    return ('<!doctype html><html><head><title>Executive Orders Archives -</title></head><body><aside>' + sidebar + '</aside>'
            '<section class="small-12 large-9 column"><div class="content-container"><header class="content-header"><h1>Executive Orders</h1></header>\n<div class="stories-list">\n'
            + ''.join(articles) + nav + '\n        </div> <!-- /.stories-list -->\n      </div></section><footer>Alabama the Beautiful</footer></body></html>')


def _al_site(articles, per_page=3, nav=True, sidebar=''):
    """The category archive, canned: `per_page` entries to a page and "Page n of N"; a page past the last is a URL the site does not hold (a 404)."""
    chunks = [articles[i:i + per_page] for i in range(0, len(articles), per_page)] or [[]]
    return _Site({Alabama().url(n): _al_page(n, len(chunks) if nav else 0, chunk, sidebar) for n, chunk in enumerate(chunks, 1)})


def test_alabama(t):
    ai = 'Providing for the responsible and productive use of Generative AI in state government'
    red_tape = 'Reducing &#8220;Red Tape&#8221; on citizens and businesses through a moratorium on new administrative rules and by establishing goals for the reduction of existing regulatory burdens'
    long_cut = 'Governing the use of generative artificial intelligence by all agencies, boards and commi&hellip;'
    arts = [_al_article(900, '2026-10-01T16:44:36-05:00', 'Executive Order 746', 'Rescinding Executive Orders', 'Link'),
            _al_article(899, '2026-07-22T13:15:12-05:00', 'Executive Order 745', "Establishing the Governor's Commission on Screen-Based Instruction"),
            _al_article(898, '2025-05-30T13:40:29-05:00', 'Amendment No. 1 to Executive Order 709', "Transferring Leadership of the Governor's Office of Volunteer Services to the Alabama Emergency Management Agency"),
            _al_article(897, '2024-02-08T13:42:22-06:00', 'Executive Order 738', ai),
            _al_article(896, '2023-10-13T14:06:41-05:00', 'Executive Order 737', 'Providing for continued state participation in the National Flood Insurance Program', url='https://governor.alabama.gov/newsroom/2023/10/14387/'),
            _al_article(895, '2023-03-08T09:43:04-06:00', 'Executive Order 735', '', red_tape + ' Do&hellip;'),
            _al_article(894, '2021-01-19T14:53:37-06:00', 'Executive Order 583', "Amendment 4: Allowing for Consideration of a Certificate of Need Application for a Veterans' Home in Enterprise, Alabama", ''),
            _al_article(893, '2019-07-18T08:58:33-05:00', 'EXECUTIVE ORDER NO. 718', "Establishing the Governor's Study Group on Criminal Justice Policy", ''),
            _al_article(892, '2018-10-15T11:07:06-05:00', 'EXECUTIVE ORDER NO. 716', 'Imposing a Temporary Moratorium on Early Parole Hearings', '')]
    rec, rows = t.read('AL', _al_site(arts))
    t.expect(rec['orders'] == 8 and rec['latest'] == {'number': '746', 'date': '2026-10-01'} and rec['from'] == '2019-07-18' and rec['judged'] == 'title' and rec['unit'] == 'orders',
             'Alabama: the list is read page by page (an order before 2019 is left out), the newest is Executive Order 746, and the record says it was judged by title')
    t.expect([r['id'] for r in rows] == ['eo-al-738'] and rows[0]['inTitle'] is True and rows[0]['mentions'] is None and rows[0]['date'] == '2024-02-08' and rows[0]['outcome'] == NO_STATUS,
             'Alabama: Executive Order 738 is listed because its short title names AI; its mentions are null and no status is published')
    t.expect(rows[0]['title'] == 'Executive Order 738: ' + ai and rows[0]['url'] == 'https://governor.alabama.gov/newsroom/2024/02/executive-order-738/'
             and rows[0]['what'] == "Posted on the Governor's site on February 8, 2024; the order's own date is inside its PDF. " + TITLE_ONLY,
             'Alabama: the row says the date is the day posted and that it was judged by its title alone (its `what` ends as the check requires)')
    t.expect(states_problems([rec], rows, t.rule) == [], 'Alabama: the record and rows pass the checks (a null count is accepted only for a title that names AI, in a state judged by title)')
    # numbering: what the state shows, and no two rows alike
    named = [_al_article(1, '2026-10-01T10:00:00-05:00', 'Executive Order 746', 'Governing AI in state agencies', 'Link'),
             _al_article(2, '2025-05-30T13:40:29-05:00', 'Amendment No. 2 to Executive Order 738', 'Extending the Task Force on Generative Artificial Intelligence'),
             _al_article(3, '2021-01-19T14:53:37-06:00', 'Executive Order 583', 'Amendment 4: Allowing artificial intelligence in a Veterans Home', ''),
             _al_article(4, '2021-06-01T14:53:37-06:00', 'Executive Order 583', 'Amendment 5: Allowing machine learning in a Veterans Home', ''),
             _al_article(5, '2019-07-18T08:58:33-05:00', 'EXECUTIVE ORDER NO. 718', 'Studying chatbots in schools', ''),
             _al_article(6, '2020-07-16T10:05:09-05:00', 'EXECUTIVE ORDER 720', 'Establishing the Alabama Innovation Commission on deepfakes', '')]
    recn, rown = t.read('AL', _al_site(named))
    got = {r['id']: r['title'] for r in rown}
    t.expect(sorted(got) == ['eo-al-583-amendment-4', 'eo-al-583-amendment-5', 'eo-al-718', 'eo-al-720', 'eo-al-738-amendment-2', 'eo-al-746'],
             'Alabama: "EXECUTIVE ORDER NO. 718" and "EXECUTIVE ORDER 720" are numbers 718 and 720, an amendment is its own row, and two posts titled "Executive Order 583" are two rows')
    t.expect(got['eo-al-718'] == 'Executive Order 718: Studying chatbots in schools' and got['eo-al-738-amendment-2'] == 'Amendment No. 2 to Executive Order 738: Extending the Task Force on Generative Artificial Intelligence'
             and got['eo-al-583-amendment-4'] == 'Executive Order 583: Amendment 4: Allowing artificial intelligence in a Veterans Home',
             'Alabama: a title shows the number the state shows ("Executive Order 583" with its short title, which says Amendment 4)')
    t.expect(states_problems([recn], rown, t.rule) == [] and recn['orders'] == 6 and recn['from'] == '2019-07-18', 'Alabama: the amendment rows pass the checks (their titles start the way the state\'s do)')
    t.expect(any('does not start' in p for p in states_problems([recn], [dict(rown[0], title='Order 746: Governing AI in state agencies')], t.rule)), 'Alabama: a row whose title does not start with its number fails the checks')
    twin = _al_article(77, '2021-02-19T14:53:37-06:00', 'Executive Order 583', 'Amendment 4: A corrected copy', '')
    t.raises(lambda: t.read('AL', _al_site([named[2], twin])), 'two entries', 'Alabama: two entries that carry one number stop the read')
    # the date, and the shapes of the two excerpts
    t.expect(t.read('AL', _al_site([_al_article(10, '2024-02-08T23:30:00-06:00', 'Executive Order 738', ai)]))[1][0]['date'] == '2024-02-08',
             'Alabama: the date is the entry\'s own day (half past eleven in the evening, Central time, is still that day, not the next in UTC)')
    cut = t.read('AL', _al_site([_al_article(11, '2023-03-08T09:43:04-06:00', 'Executive Order 735', '', red_tape + ' of AI Do&hellip;')]))[1]
    t.expect(cut[0]['title'] == 'Executive Order 735: Reducing ' + chr(0x201c) + 'Red Tape' + chr(0x201d) + ' on citizens and businesses through a moratorium on new administrative rules and by establishing goals for the reduction of existing regulatory burdens of AI',
             'Alabama: where the first excerpt is empty the short title is the second, without the label the theme cut off and ran into it (Executive Order 735)')
    run = {r['id']: r for r in t.read('AL', _al_site([_al_article(12, '2022-03-08T09:43:04-06:00', 'Executive Order 734', '', 'Using AI in public records Download'),
                                                      _al_article(13, '2022-04-08T09:43:04-06:00', 'Executive Order 736', '', 'Using AI in public records D&hellip;'),
                                                      _al_article(18, '2022-05-08T09:43:04-06:00', 'Executive Order 733', '', 'Using AI in public records Link')]))[1]}
    t.expect(run['eo-al-734']['title'] == 'Executive Order 734: Using AI in public records' and run['eo-al-733']['title'] == 'Executive Order 733: Using AI in public records',
             'Alabama: a whole label, "Download" or "Link", run into a second excerpt comes off too')
    t.expect(run['eo-al-736']['title'] == 'Executive Order 736: Using AI in public records', 'Alabama: a label the theme cut off at one letter comes off too')
    t.raises(lambda: t.read('AL', _al_site([_al_article(14, '2024-05-01T09:00:00-05:00', 'Executive Order 739', '', 'Download')])), 'no short title',
             'Alabama: an order with no short title in the list cannot be judged and stops the read (never judged "not AI" for want of a title)')
    t.raises(lambda: t.read('AL', _al_site([_al_article(15, '2024-05-01T09:00:00-05:00', 'Executive Order 739', '', long_cut)])), 'no short title',
             'Alabama: a second excerpt the theme cut inside the title, not inside the label, stops the read')
    t.raises(lambda: t.read('AL', _al_site([_al_article(16, '2024-05-01T09:00:00-05:00', 'Executive Order 739', long_cut)])), 'cuts the short title',
             'Alabama: a first excerpt the theme cut short stops the read')
    t.expect(t.read('AL', _al_site([_al_article(17, '2018-05-01T09:00:00-05:00', 'Legal Proclamation of something', '', ''), arts[3]]))[0]['orders'] == 1,
             'Alabama: an entry before 2019 is not read at all, whatever it looks like')
    # the list itself: what is an entry, and its pages
    sb = _al_article(99, '2026-11-01T09:00:00-05:00', 'Executive Order 999', 'Generative AI everywhere').replace('hentry category-executive-orders', 'hentry category-news')
    t.expect(t.read('AL', _al_site(arts, sidebar=sb))[0]['orders'] == 8, 'Alabama: an <article> that is not filed under the category (one in a sidebar) is not an order')
    one = _al_site(arts[:3], per_page=10, nav=False)
    t.expect(t.read('AL', one)[0]['orders'] == 3 and len(one.hits) == 2, 'Alabama: a list with no page numbers is read until a page is not there (a 404), one request more than it has pages')
    site = _al_site(arts)
    t.read('AL', site)
    t.expect(len(site.hits) == 3 and site.hits[-1].endswith('/page/3/'), 'Alabama: a list that says "Page 1 of 3" is read in three requests, and none past the last page')
    gap = _al_site(arts)
    del gap.pages[Alabama().url(3)]
    t.raises(lambda: t.read('AL', gap), 'is not there', 'Alabama: a list that says it has three pages and has two stops the read')
    t.expect(t.read('AL', _al_site(arts), old=(rec, rows)) == (rec, rows), 'Alabama: reading again gives the same record and rows (nothing is kept between reads)')
    # what stops the read
    t.raises(lambda: t.read('AL', _Site({Alabama().url(1): '<html>blocked</html>'})), 'no executive orders', 'Alabama: a page that is not the list stops the read')
    wrong = _al_site(arts)
    wrong.pages[Alabama().url(2)] = _al_page(3, 3, arts[3:6])
    t.raises(lambda: t.read('AL', wrong), 'says it is page 3 of 3', 'Alabama: a page that is not the page asked for stops the read')
    drift = _al_site(arts)
    drift.pages[Alabama().url(2)] = _al_page(2, 4, arts[3:6])
    t.raises(lambda: t.read('AL', drift), 'says it is page 2 of 4', 'Alabama: a list whose page count changes while it is read stops the read')
    echo = _al_site(arts)
    echo.pages[Alabama().url(2)] = _al_page(2, 3, arts[0:3])
    t.raises(lambda: t.read('AL', echo), 'repeats entries', 'Alabama: a page that only repeats earlier entries stops the read')
    bad = lambda a, why: t.raises(lambda: t.read('AL', _al_site([a])), why[0], f'Alabama: {why[1]}')
    bad(_al_article(20, '2026-10-01T10:00:00-05:00', 'Executive Order Seven Forty-Six', 'x'), ('not an order title', 'a title that is not an order\'s number stops the read'))
    bad(_al_article(21, '2026-10-01T10:00:00-05:00', 'Executive Order 746', 'x', url='https://elsewhere.example/newsroom/2026/10/x/'), ('not one of the Governor', 'a link that is not an order page on the Governor\'s site stops the read'))
    bad(_al_article(22, '2026-10-01T10:00:00-05:00', 'Executive Order 746', 'x').replace('datetime="2026-10-01T10:00:00-05:00"', 'datetime="2026-13-45T10:00:00-05:00"'), ('no date or no title link', 'a date that is not a calendar day stops the read'))
    bad(_al_article(23, '2026-10-01T10:00:00-05:00', 'Executive Order 746', 'x').replace('<h2 class="story-title">', '<h3 class="story-title">'), ('no date or no title link', 'an entry with no title link where it is looked for stops the read'))


# ───────────────────────────── Alaska ─────────────────────────────
def _ak_post(pid, when, number, paragraphs, slug=None):
    return {'id': pid, 'date': when + 'T10:00:00', 'link': f'https://gov.alaska.gov/admin-orders/{slug or "administrative-order-no-" + number.split()[0]}/',
            'title': {'rendered': f'Administrative Order No. {number}'}, 'content': {'rendered': ''.join(f'<p>{p}</p>' for p in paragraphs)}}


def _ak_site(posts, per_page=100):
    site = _Site()
    pages = [posts[i:i + per_page] for i in range(0, len(posts), per_page)] or [[]]
    for n, chunk in enumerate(pages, 1):
        site.pages[Alaska().url(n)] = json.dumps(chunk)
    site.pages[Alaska().url(len(pages) + 1)] = Exception('HTTP 400')
    return site


def test_alaska(t):
    ai = ['ADMINISTRATIVE ORDER NO. 365', 'WHEREAS the State of Alaska will use artificial intelligence (AI) with care, and the AI working group shall report on AI use; ' * 4, FILL]
    plain = ['ADMINISTRATIVE ORDER NO. 364', FILL * 2]
    posts = [_ak_post(11, '2026-09-21', '364', plain), _ak_post(12, '2026-10-05', '365', ai), _ak_post(13, '2026-10-20', '345', plain), _ak_post(14, '2026-10-21', '345 Amended', plain, slug='administrative-order-no-345-amended')]
    rec, rows = t.read('AK', _ak_site(posts))
    t.expect(rec['orders'] == 4 and rec['latest'] == {'number': '345 Amended', 'date': '2026-10-21'} and rec['from'] == '2026-09-21' and rec['judged'] == 'text', 'Alaska: every order is counted, and the record says it was judged by text')
    t.expect([r['id'] for r in rows] == ['eo-ak-365'] and rows[0]['title'] == 'Administrative Order No. 365' and rows[0]['inTitle'] is False and rows[0]['mentions'] >= 10, 'Alaska: an order with no title is listed by the mentions in its text')
    t.expect('Posted on the Governor\'s site on October 5, 2026' in rows[0]['what'] and rows[0]['what'].count('"') == 2 and rows[0]['outcome'] == NO_STATUS, 'Alaska: the row says when the order was posted and how its text opens, and no status is read')
    t.expect(states_problems([rec], rows, t.rule) == [], 'Alaska: the record and rows pass the checks')
    # the post that amends an order is its own order, listed as "345 Amended"
    amended = [_ak_post(11, '2026-09-21', '345', plain), _ak_post(12, '2026-10-05', '345 Amended', ai, slug='administrative-order-no-345-amended')]
    rec2, rows2 = t.read('AK', _ak_site(amended))
    t.expect([r['id'] for r in rows2] == ['eo-ak-345-amended'] and rows2[0]['title'] == 'Administrative Order No. 345 Amended' and states_problems([rec2], rows2, t.rule) == [], 'Alaska: an amended order is its own row, with its own id')
    # more than one page of orders
    per_page = Alaska.PER_PAGE
    Alaska.PER_PAGE = 2
    try:
        rec3, rows3 = t.read('AK', _ak_site(posts, per_page=2))
        t.expect(rec3['orders'] == 4 and [r['id'] for r in rows3] == ['eo-ak-365'], 'Alaska: the list is read page by page until a page is short, or past the end')
    finally:
        Alaska.PER_PAGE = per_page
    # a read of the same orders later gives the same rows (nothing is kept)
    again = t.read('AK', _ak_site(posts), old=(rec, rows))
    t.expect(again == (rec, rows), 'Alaska: reading again gives the same record and rows')
    # what stops the read
    t.raises(lambda: t.read('AK', _ak_site([_ak_post(11, '2026-09-21', '364', [])])), 'only', 'Alaska: an order with no text stops the read')
    t.raises(lambda: t.read('AK', _ak_site([dict(posts[0], title={'rendered': 'Something else'})])), 'not an administrative order', 'Alaska: a post that is not an administrative order stops the read')
    t.raises(lambda: t.read('AK', _ak_site([{'id': 1}])), 'lacks', 'Alaska: a post with a field missing stops the read')
    t.raises(lambda: t.read('AK', _ak_site([])), 'no administrative order', 'Alaska: no orders at all stops the read')
    t.raises(lambda: t.read('AK', _Site({Alaska().url(1): '<html>blocked</html>'})), 'did not send JSON', 'Alaska: a page that is not JSON stops the read')
    # one order posted twice is one order; any other clash of numbers still stops the read
    twin = dict(posts[0], id=99, link='https://gov.alaska.gov/admin-orders/administrative-order-no-364-2/')
    t.expect(t.read('AK', _ak_site([posts[0], twin]))[0]['orders'] == 1, 'Alaska: two posts with one number, one day and one text are one order, listed once')
    bare = _ak_post(13, '2026-10-05', '365', ai[1:], slug='administrative-order-no-365-2')           # the same order without its heading line
    rec4, rows4 = t.read('AK', _ak_site([bare, posts[1]]))
    t.expect(rec4['orders'] == 1 and [r['id'] for r in rows4] == ['eo-ak-365'] and rows4[0]['url'].endswith('/administrative-order-no-365/'), 'Alaska: of two copies of one order the fuller one (with its heading line) is the one listed')
    t.raises(lambda: t.read('AK', _ak_site([posts[0], dict(twin, date='2026-09-22T10:00:00')])), 'same number', 'Alaska: two posts with one number on different days stop the read')
    t.raises(lambda: t.read('AK', _ak_site([posts[0], dict(twin, content={'rendered': '<p>' + 'An entirely different order. ' * 6 + '</p>'})])), 'same number', 'Alaska: two posts with one number and different texts stop the read')
    t.expect(t.read('AK', _ak_site([_ak_post(11, '2018-12-31', '300', plain), posts[0]]))[0]['orders'] == 1, 'Alaska: an order signed before 2019 is not read')


# ───────────────────────────── Arizona ─────────────────────────────
def _az_url(slug):
    return 'https://azgovernor.gov/office-arizona-governor/executive-order/' + slug


def _az_item(slug, label, title, date):
    """One order of the list as the Governor's Drupal view builds it: the title (a link, also in its title attribute), the label, the date, "Learn More" and the tokenised "Download" link."""
    url = _az_url(slug)
    return ('<div>\n    \n<div class="panelizer-view-mode node node-dvm-1-featured node-executive-order node-7841">\n        <section class="panel-display panel-1col-clean clearfix">\n  \n    \n    \n    \n'
            '          <div class="item-box nomargin-top margin-bottom20">\n    <div class="item-box-desc">\n'
            f'        <h4 class="wrap"><a title="{title}" href="{url}" class="styleColor">{title}</a></h4>\n'
            f'        <h3 class="category col-xs-6">{label}</h3>\n'
            f'        <div class="date col-xs-12 padding6">{date}</div>\n'
            f'        <div class="item-box-more col-xs-12 nopadding"><span><a href="{url}">Learn More <i class="fa fa-play"></i></a></span> <span class="eo-download-btn"><a href="https://azgovernor.gov/file/64759/download?token=tif5Tujj">Download</a></span></div>\n'
            '    </div>\n</div>    \n    \n    \n</section>\n</div>\n  </div>\n')


def _az_list_page(items, more):
    """A page of the list, its pager after the orders: a "next" and a "last" link on every page but the last."""
    nxt = ('<li class="pager-next"><a title="Go to next page" href="/executive-orders?page=1">next</a></li>\n<li class="pager-last last"><a title="Go to last page" href="/executive-orders?page=4">last</a></li>\n' if more else '')
    return ('<html><head><title>Executive Orders | Office of the Arizona Governor</title></head><body><header><nav><ul class="nav"><li><a href="/executive-orders">Executive Orders</a></li></ul></nav></header>'
            '<div class="view view-executive-orders view-id-executive_orders view-display-id-panel_pane_2"><div class="view-content">' + ''.join(items) + '</div>\n  \n'
            '      <nav role="navigation" class="text-center pagination-wrapper"><ul class="pager pagination"><li class="pager-current active first"><span>1 <span class="sr-only">(current)</span></span></li>\n'
            '<li class="pager-item"><a title="Go to page 2" href="/executive-orders?page=1">2</a></li>\n' + nxt + '</ul></nav></div>'
            '<div class="radix-layouts-sidebar"><ul><li>Press Releases</li></ul></div></body></html>')


def _az_body(n):
    """The paragraphs of an order that names AI n times (one in each sentence), after two that name it never."""
    return [FILL, FILL] + (['The agencies shall report on their use of AI. ' * n] if n else [])


def _az_order_page(label, title, date, paragraphs=None, menu='', side='', marker=True, pdf=True):
    """An order's page: a column of panes (title, label, date, the body field when there is a text, the PDF), the site's menu before it and a sidebar menu after, which a count must not take for the order's."""
    body = ('<div class="panel-pane pane-entity-field pane-node-body  copybox" >\n  \n      \n  \n  <div class="pane-content">\n    <div class="field field-name-body field-type-text-with-summary field-label-hidden"><div class="field-items">'
            '<div class="field-item even">' + ''.join(f'<p dir="ltr"><span>{x}</span></p>' for x in paragraphs) + '</div></div></div>  </div>\n\n  \n  </div>\n<div class="clearfix margin-top20"></div>\n') if paragraphs is not None else ''
    pane = ('<div class="panel-pane pane-entity-field pane-node-field-eo-document  copybox" >\n        <h4 class="pane-title">Download Executive Order</h4>\n    \n  \n  <div class="pane-content">\n'
            '    <div class="field field-name-field-eo-document field-type-file field-label-hidden"><div class="field-items"><div class="field-item even"><span class="file"><img class="file-icon" alt="PDF icon" '
            'title="application/pdf" src="/modules/file/icons/application-pdf.png" /> <a href="https://azgovernor.gov/sites/default/files/executive_order.pdf" type="application/pdf; length=409353">executive_order.pdf</a></span>'
            '</div></div></div>  </div>\n\n  \n  </div>\n<div class="clearfix margin-top20"></div>\n') if pdf else ''
    return (f'<html><head><title>{label} | Office of the Arizona Governor</title></head><body><header><nav><ul class="nav"><li><a href="/news-releases">Press Releases</a></li><li>{menu}</li></ul></nav></header>'
            '<main id="main" class="clearfix" role="main"><div id="content"><div class="column"><div class="region region-content"><div id="block-system-main" class="block block-system"><div class="content">'
            f'<div class="panelizer-view-mode node node-dvm-1-full {"node-executive-order " if marker else ""}node-6067 full"><div class="container-fluid"><div class="row"><div class="col-md-8 radix-layouts-content panel-panel"><div class="panel-panel-inner">\n'
            f'<div class="panel-pane pane-custom pane-1" >\n  <div class="pane-content">\n    <h1>{title}</h1>  </div>\n  </div>\n<div class="clearfix margin-top20"></div>\n'
            f'<div class="panel-pane pane-custom pane-2" >\n  <div class="pane-content">\n    <h3 class="category">{label}</h3>  </div>\n  </div>\n<div class="clearfix margin-top20"></div>\n'
            '<div class="panel-pane pane-entity-field pane-node-field-issue-date  copybox" >\n  <div class="pane-content">\n    <div class="field field-name-field-issue-date field-type-datetime field-label-hidden"><div class="field-items">'
            f'<div class="field-item even"><span  class="date-display-single">{date}</span></div></div></div>  </div>\n  </div>\n<div class="clearfix margin-top20"></div>\n' + body + pane +
            '<div class="panel-pane pane-node-links link-wrapper" >\n  <div class="pane-content">\n      </div>\n  </div>\n        </div>\n      </div>\n'
            f'      <div class="col-md-4 radix-layouts-sidebar panel-panel">\n        <div class="panel-panel-inner">\n            <div class="panel-pane pane-menu-tree side-menu"  >\n'
            f'<ul class="nav nav-main scroll-menu"><li><a href="/governor/meet-governor-katie-hobbs">Governor Hobbs</a></li><li>{side}</li></ul></div></div></div></div></div></div></div></div></div></div></main><footer><p>Stay In Touch</p></footer></body></html>')


def _az_site(pages, orders):
    """The list in pages (lists of items) and the order pages by slug; a page of the list is at ?page=n, and the first at the list's own address."""
    site = _Site()
    for n, items in enumerate(pages):
        site.pages[Arizona.LIST if n == 0 else f'{Arizona.LIST}?page={n}'] = _az_list_page(items, n < len(pages) - 1)
    for slug, page in orders.items():
        site.pages[_az_url(slug)] = page
    return site


def _az_set():
    """Eight orders of the real shapes: text and PDF-only, a bare number ("Executive Order: 15"), a doubled label and slugs that are not the number ("3-2", "1-0"). The shapes are real, the titles and texts
    are made up (on 2026-12-04 no real title named AI, and none of the 34 real texts did), so a title here that names AI is no statement about the order that has that number."""
    items = {
        '2026-03': _az_item('2026-03', 'Executive Order: 2026-03', 'Taking Extraordinary Measures to Reduce Food Costs in Light of Disruptions from War', 'October 13, 2026'),
        '2026-02': _az_item('2026-02', 'Executive Order: 2026-02', 'Protecting the Public Trust by Prohibiting State Government Workers from Using Nonpublic Information for Personal Profit', 'July 8, 2026'),
        '2026-01': _az_item('2026-01', 'Executive Order: 2026-01', 'Establishing the Arizona Artificial Intelligence Council', 'May 20, 2026'),
        '2025-15': _az_item('2025-15', 'Executive Order: 2025-15', 'Cutting Taxes for Hard-Working Arizonans', 'November 25, 2025'),
        '15': _az_item('15', 'Executive Order: 15', 'Regulating Artificial Intelligence in State Government', 'June 29, 2023'),
        'executive-order-2023-10': _az_item('executive-order-2023-10', 'Executive Order: Executive Order 2023-10', 'Protecting the State’s Cybersecurity Interests', 'April 4, 2023'),
        '3-2': _az_item('3-2', 'Executive Order: 3', 'Establishing the Bipartisan Elections Task Force', 'January 6, 2023'),
        '1-0': _az_item('1-0', 'Executive Order: 1', 'Protecting Employment Opportunity', 'January 2, 2023')}
    orders = {
        '2026-03': _az_order_page('Executive Order 2026-03', 'Taking Extraordinary Measures', 'October 13, 2026', _az_body(12), menu='AI ' * 5, side='AI ' * 12),
        '2026-02': _az_order_page('Executive Order 2026-02', 'Protecting the Public Trust', 'July 8, 2026', _az_body(9), menu='AI ' * 5, side='AI ' * 12),
        '2026-01': _az_order_page('Executive Order 2026-01', 'Establishing the Arizona Artificial Intelligence Council', 'May 20, 2026'),
        '2025-15': _az_order_page('Executive Order 2025-15', 'Cutting Taxes', 'November 25, 2025'),
        '15': _az_order_page('Executive Order 15', 'Regulating Artificial Intelligence in State Government', 'June 29, 2023', _az_body(3)),
        'executive-order-2023-10': _az_order_page('Executive Order Executive Order 2023-10', 'Protecting the State’s Cybersecurity Interests', 'April 4, 2023', _az_body(0)),
        '3-2': _az_order_page('Executive Order 3', 'Establishing the Bipartisan Elections Task Force', 'January 6, 2023'),
        '1-0': _az_order_page('Executive Order 1', 'Protecting Employment Opportunity', 'January 2, 2023', _az_body(10))}
    return items, orders


def test_arizona(t):
    items, orders = _az_set()
    pages = [[items['2026-03'], items['2026-02'], items['2026-01'], items['2025-15']], [items['15'], items['executive-order-2023-10']], [items['3-2'], items['1-0']]]
    site = _az_site(pages, orders)
    rec, rows = t.read('AZ', site)
    t.expect(rec['orders'] == 8 and rec['latest'] == {'number': '2026-03', 'date': '2026-10-13'} and rec['from'] == '2023-01-02' and rec['judged'] == 'both' and rec['unit'] == 'orders', 'Arizona: the list is read page by page and every order is counted')
    t.expect(sorted(site.hits) == sorted([Arizona.LIST, Arizona.LIST + '?page=1', Arizona.LIST + '?page=2'] + [_az_url(s) for s in orders]), 'Arizona: a first read asks for each page of the list once (none past the last) and each order\'s own page, by the link the list gives')
    t.expect([r['id'] for r in rows] == ['eo-az-2026-03', 'eo-az-2026-01', 'eo-az-2023-15', 'eo-az-2023-01'], 'Arizona: listed are the order with 12 mentions, the PDF-only order whose title names AI, the one whose title names AI, and the one with exactly 10')
    by = {r['id']: r for r in rows}
    t.expect(by['eo-az-2026-03']['mentions'] == 12 and by['eo-az-2026-03']['inTitle'] is False, 'Arizona: the text is cut to the order\'s body: 12 mentions, not the 29 on the page with its menus')
    t.expect('eo-az-2026-02' not in by and rec['orders'] == 8, 'Arizona: an order whose body names AI 9 times (and whose sidebar 12) is not listed, and is still counted')
    t.expect(by['eo-az-2023-01']['mentions'] == 10 and by['eo-az-2023-01']['inTitle'] is False, 'Arizona: an order whose text names AI exactly 10 times is listed')
    t.expect(by['eo-az-2026-01']['mentions'] is None and by['eo-az-2026-01']['inTitle'] is True and by['eo-az-2026-01']['what'].endswith(TITLE_ONLY), 'Arizona: an order with no text on its page (only the PDF) is judged by its title, and the row says so')
    t.expect('eo-az-2025-15' not in by and 'eo-az-2023-03' not in by, 'Arizona: a PDF-only order whose title does not name AI is not listed')
    t.expect(by['eo-az-2023-15']['title'] == 'Executive Order 2023-15: Regulating Artificial Intelligence in State Government' and by['eo-az-2023-15']['mentions'] == 3 and not by['eo-az-2023-15']['what'].endswith(TITLE_ONLY),
             'Arizona: a bare number ("Executive Order: 15") takes the year of the date, and a text order listed by its title has its mentions counted')
    t.expect(by['eo-az-2023-01']['url'] == _az_url('1-0') and by['eo-az-2026-03']['what'] == "On the Governor's list of executive orders, issued October 13, 2026." and by['eo-az-2026-03']['outcome'] == NO_STATUS,
             'Arizona: the row links the order\'s page as the list gave it (slug "1-0"), says what the list said, and reads no status')
    t.expect(states_problems([rec], rows, t.rule) == [], 'Arizona: the record and rows pass the checks')
    t.expect('eo-az-2023-10' not in by and t.read('AZ', _az_site(pages, orders))[0]['orders'] == 8, 'Arizona: a doubled label ("Executive Order: Executive Order 2023-10") is read as 2023-10')

    # a second read asks only for the list and the new orders' pages, and keeps the old rows as they were
    new = _az_item('2026-04', 'Executive Order: 2026-04', 'Directing the Use of Artificial Intelligence by State Agencies', 'November 20, 2026')
    orders2 = dict(orders, **{'2026-04': _az_order_page('Executive Order 2026-04', 'Directing the Use of Artificial Intelligence', 'November 20, 2026', _az_body(4))})
    pages2 = [[new] + pages[0]] + pages[1:]
    site2 = _az_site(pages2, orders2)
    rec2, rows2 = t.read('AZ', site2, old=(rec, rows))
    t.expect(sorted(site2.hits) == sorted([Arizona.LIST, Arizona.LIST + '?page=1', Arizona.LIST + '?page=2', _az_url('2026-04')]), 'Arizona: a second read asks for the list and for the one new order\'s page, and for no other')
    t.expect(rec2['orders'] == 9 and rec2['latest'] == {'number': '2026-04', 'date': '2026-11-20'} and [r['id'] for r in rows2] == ['eo-az-2026-04'] + [r['id'] for r in rows] and rows2[1:] == rows and rows2[0]['mentions'] == 4 and rows2[0]['inTitle'] is True,
             'Arizona: the new order is listed first, and the rows the file had are kept as they were')
    t.expect(states_problems([rec2], rows2, t.rule) == [], 'Arizona: the record and rows of the second read pass the checks')
    again = t.read('AZ', _az_site(pages2, orders2), old=(rec2, rows2))
    t.expect(again == (rec2, rows2), 'Arizona: a read with nothing new gives the same record and rows')

    # an order that comes in out of sequence changes the count up to the newest, so everything is read again
    old_one = _az_item('2', 'Executive Order: 2', 'Reinstating the Commission on Artificial Intelligence', 'January 6, 2023')
    orders3 = dict(orders, **{'2': _az_order_page('Executive Order 2', 'Reinstating the Commission on Artificial Intelligence', 'January 6, 2023')})
    site3 = _az_site([pages[0], pages[1], pages[2] + [old_one]], orders3)
    rec3, rows3 = t.read('AZ', site3, old=(rec, rows))
    t.expect(rec3['orders'] == 9 and sorted(set(site3.asked('/executive-order/'))) == sorted(_az_url(s) for s in orders3) and 'eo-az-2023-02' in [r['id'] for r in rows3], 'Arizona: an order older than the newest that was not there before makes it read every order again')
    t.raises(lambda: t.read('AZ', _az_site([pages[0], pages[1]], orders), old=(rec, rows)), 'fewer than', 'Arizona: a list with fewer orders than the file says were read stops the read')

    # the same order shown on two pages (the list moved while it was read) is one order
    dup = t.read('AZ', _az_site([pages[0], [pages[0][-1]] + pages[1]], orders))
    t.expect(dup[0]['orders'] == 6, 'Arizona: an order that shows on two pages of the list is counted once')

    # what stops the read
    t.raises(lambda: t.read('AZ', _az_site([[]], {})), 'no executive order', 'Arizona: a list with no orders stops the read')
    t.raises(lambda: t.read('AZ', _az_site([pages[0], []], orders)), 'another', 'Arizona: a page the pager points to that has no orders stops the read')
    t.raises(lambda: t.read('AZ', _az_site([[items['15'].replace('<div class="date col-xs-12 padding6">June 29, 2023</div>', '')]], orders)), 'no title link, label or date', 'Arizona: an order with no date stops the read')
    t.raises(lambda: t.read('AZ', _az_site([[items['15'].replace('June 29, 2023', 'June 31, 2023')]], orders)), 'cannot read', 'Arizona: a date that is not a date stops the read')
    t.raises(lambda: t.read('AZ', _az_site([[items['15'].replace('Executive Order: 15', 'Executive Order: 15A')]], orders)), 'cannot read', 'Arizona: a label that is not a number stops the read')
    t.raises(lambda: t.read('AZ', _az_site([[items['15'].replace('https://azgovernor.gov/office-arizona-governor/executive-order/15', 'https://example.com/15')]], orders)), 'not one of the Governor', 'Arizona: a link to anything but one of the Governor\'s order pages stops the read')
    t.raises(lambda: t.read('AZ', _az_site([[items['15'], items['15'].replace('Regulating', 'Rewriting')]], orders)), 'two different orders carry the number 2023-15', 'Arizona: two different orders with one number stop the read')
    t.raises(lambda: t.read('AZ', _az_site([[items['15']]], {'15': _az_order_page('Executive Order 15', 'Regulating Artificial Intelligence in State Government', 'June 29, 2023', _az_body(3), marker=False)})), 'not an executive order page', 'Arizona: a page that is not an order\'s page stops the read')
    t.raises(lambda: t.read('AZ', _az_site([[items['15']]], {'15': _az_order_page('Executive Order 15', 'Regulating', 'June 29, 2023', pdf=False)})), 'neither the order\'s text nor its PDF', 'Arizona: an order page with neither text nor PDF stops the read')
    t.raises(lambda: t.read('AZ', _az_site([[items['15']]], {'15': _az_order_page('Executive Order 15', 'Regulating', 'June 29, 2023', ['See the PDF.'])})), 'only', 'Arizona: an order whose text is a few words stops the read')
    per_page = Arizona.MAX_PAGES
    Arizona.MAX_PAGES = 2
    try:
        t.raises(lambda: t.read('AZ', _az_site([[items['15']], [items['3-2']], [items['1-0']]], orders)), 'more pages', 'Arizona: a list with more pages than expected stops the read')
    finally:
        Arizona.MAX_PAGES = per_page


# ───────────────────────────── Arkansas ─────────────────────────────
def _ar_content(paras, head=None, greeting=True, style='br', dash=None, extra=None):
    """An item's content as the Governor's site gives it. 'br' (2024 on): one paragraph whose lines are split by <br>, the labels in <strong>: the greeting, then the heading ("EO 26-16:", spaces, the
    title in capitals), the WHEREAS lines, the signing line, and then a "###" paragraph. 'p' (the 2023 posts): a paragraph for each, no greeting, "###", then the link to the PDF. `extra` is one more
    paragraph after the end marker (something that is not the order)."""
    dash, zw = dash or chr(0x2013), chr(0x200b)
    if style == 'br':
        lines = [f'<strong>TO ALL TO WHOM THESE PRESENTS COME {dash} GREETINGS:</strong>'] if greeting else []
        if head:
            num, _, rest = head.partition(':')
            lines.append(f'<strong>{num}:{zw}</strong>&nbsp;&nbsp;<strong>{rest.strip()}</strong>')
        lines += [re.sub(r'^(WHEREAS:|NOW, THEREFORE,)', r'<strong>\1</strong>&nbsp;&nbsp;', p) for p in paras]
        lines.append('<strong>IN TESTIMONY WHEREOF,</strong>&nbsp;I have hereunto set my hand and caused the Great Seal of the State of Arkansas to be affixed this 12th day of June, in the year of our Lord 2026.')
        out = '\n<p class="wp-block-paragraph">' + '<br>&nbsp;<br>'.join(lines) + '</p>\n\n\n\n<p class="wp-block-paragraph"></p>\n\n\n\n<p class="has-text-align-center wp-block-paragraph">###</p>\n'
    else:
        signing = 'IN TESTIMONY WHEREOF, I have hereunto set my hand and cause the Great Seal of the State of Arkansas to be affixed this 10th day of January, in the year of our Lord 2023.'
        out = ''.join(f'\n<p class="wp-block-paragraph">{p}</p>\n\n\n' for p in paras + [signing])
        out += ('\n<p class="has-text-align-center wp-block-paragraph">###</p>\n\n\n\n<p class="wp-block-paragraph"><a href="https://governor.arkansas.gov/wp-content/uploads/EO-23-02-Reduce-Regulations.pdf" '
                'target="_blank" rel="noreferrer noopener">Click here to view the executive order</a></p>\n')
    return out + (f'\n<p class="wp-block-paragraph">{extra}</p>\n' if extra else '')


def _ar_post(pid, when, title, paras, slug=None, **kw):
    return {'id': pid, 'date': when + 'T17:51:57', 'link': f'https://governor.arkansas.gov/executive_orders/{slug or "post-" + str(pid)}/', 'title': {'rendered': title}, 'content': {'rendered': _ar_content(paras, **kw)}}


def _ar_site(posts, per_page=100):
    site = _Site()
    pages = [posts[i:i + per_page] for i in range(0, len(posts), per_page)] or [[]]
    for n, chunk in enumerate(pages, 1):
        site.pages[Arkansas().url(n)] = json.dumps(chunk)
    site.pages[Arkansas().url(len(pages) + 1)] = Exception('HTTP 400')
    return site


class _ar_Fetch:
    """Just enough of a Fetcher to call the reader's list() in a test."""
    def __init__(self, site):
        self.site = site

    def fresh(self, url):
        return self.site(url).decode('utf-8')


def _ar_stubs(t, posts):
    return Arkansas().list(_ar_Fetch(_ar_site(posts)), t.today)


def test_arkansas(t):
    plain = ['WHEREAS: ' + FILL, 'NOW, THEREFORE, I do hereby order: ' + FILL]
    nine, ten = ['WHEREAS: ' + 'AI ' * 9 + FILL], ['WHEREAS: ' + 'AI ' * 10 + FILL]
    zw = chr(0x200b)
    old = _ar_post(11, '2023-01-10', 'EXECUTIVE ORDER TO REDUCE GOVERNMENT RULES AND REGULATIONS', plain, style='p', greeting=False, slug='executive-order-to-reduce-government-rules-and-regulations')
    numbered = _ar_post(12, '2025-06-13', f'EO 25-12:{zw} AMENDING EO 25-07 TO PROVIDE FUNDING FOR SEVERE STORMS ON OR ABOUT APRIL 2ND, 2025', plain, greeting=False)
    by_title = _ar_post(13, '2026-10-05', 'Sanders Signs Executive Order to Establish an Artificial Intelligence Task Force', ten, head='EO 26-17: EXECUTIVE ORDER TO ESTABLISH THE ARKANSAS ARTIFICIAL INTELLIGENCE TASK FORCE')
    by_text = _ar_post(14, '2026-10-06', 'Sanders Signs Executive Order to Modernize State Technology', ten, head='EO 26-18: EXECUTIVE ORDER CONCERNING STATE TECHNOLOGY')
    just_under = _ar_post(15, '2026-10-07', 'Sanders Signs Executive Order Concerning Procurement', nine, head='EO 26-19: EXECUTIVE ORDER CONCERNING PROCUREMENT')
    posts = [old, numbered, by_title, by_text, just_under]
    rec, rows = t.read('AR', _ar_site(posts))
    t.expect(rec['orders'] == 5 and rec['from'] == '2023-01-10' and rec['latest'] == {'number': None, 'date': '2026-10-07'} and rec['judged'] == 'text' and rec['unit'] == 'orders',
             'Arkansas: every order is counted, `from` is the oldest the list gives, and the record carries no number (the real titles often have none)')
    t.expect('Hutchinson' in rec['how'] and '2019' in rec['how'] and 'January 2023' in rec['how'], 'Arkansas: `how` says the list holds only Governor Sanders\'s orders, from January 2023 on')
    t.expect([r['id'] for r in rows] == ['eo-ar-14', 'eo-ar-13'], 'Arkansas: an order is listed by 10 mentions of AI in its text, or by its title naming AI; one with 9 mentions is not')
    by_x, by_t = rows
    t.expect(by_t['inTitle'] is True and by_t['mentions'] >= 10 and by_x['inTitle'] is False and by_x['mentions'] == 10, 'Arkansas: the row says whether the title named AI and how many times the text did')
    t.expect(by_t['title'] == 'Executive Order 26-17: Sanders Signs Executive Order to Establish an Artificial Intelligence Task Force' and by_x['title'] == 'Executive Order 26-18: Sanders Signs Executive Order to Modernize State Technology',
             'Arkansas: the title is the headline the state posted, with the order\'s own number in front')
    t.expect("Posted on the Governor's site on October 5, 2026" in by_t['what'] and 'a few days earlier' in by_t['what'] and 'Its own heading reads: "Executive Order to Establish the Arkansas Artificial Intelligence Task Force"' in by_t['what']
             and by_t['outcome'] == NO_STATUS and by_t['url'].startswith('https://governor.arkansas.gov/executive_orders/') and by_t['date'] == '2026-10-05',
             'Arkansas: the row says the date is the day posted, and gives the order\'s own heading when the post\'s title is a headline')
    t.expect(states_problems([rec], rows, t.rule) == [], 'Arkansas: the record and rows pass the checks')
    # the rule also runs on the order's own heading: the headline does not name AI, the text names it once
    own_only = _ar_post(16, '2026-10-08', 'Sanders Signs Executive Order to Prepare State Government for the Future', ['WHEREAS: ' + FILL + ' AI.'], head='EO 26-20: EXECUTIVE ORDER ON GENERATIVE AI IN STATE GOVERNMENT')
    rec1, rows1 = t.read('AR', _ar_site([old, own_only]))
    t.expect([r['id'] for r in rows1] == ['eo-ar-16'] and rows1[0]['inTitle'] is True and rows1[0]['mentions'] < 10 and states_problems([rec1], rows1, t.rule) == [],
             'Arkansas: an order whose own heading names AI is listed although the post\'s headline does not')
    # the text is the order's own words: what follows the ### (or the link to the PDF) is not counted
    tail = _ar_post(17, '2026-10-09', 'Sanders Signs Executive Order Concerning Forms', plain, head='EO 26-21: EXECUTIVE ORDER CONCERNING FORMS', extra='Related: ' + 'AI ' * 20)
    tail23 = _ar_post(18, '2023-02-09', 'EXECUTIVE ORDER TO CREATE A WORKFORCE CABINET', plain, style='p', greeting=False, extra='AI ' * 20)
    no_hash = dict(tail23, id=19, content={'rendered': '<p>WHEREAS: ' + FILL + '</p><p>IN TESTIMONY WHEREOF, I set my hand.</p><p>Click <a href="https://governor.arkansas.gov/wp-content/uploads/x.pdf">here</a> to view the executive order</p>'
                                                      '<p>' + 'AI ' * 20 + '</p>'}, link='https://governor.arkansas.gov/executive_orders/post-19/')
    rec2, rows2 = t.read('AR', _ar_site([tail, tail23, no_hash]))
    t.expect(rec2['orders'] == 3 and rows2 == [], 'Arkansas: nothing after the end marker is counted (a block of related items after the ###, and a link to the PDF with no ### before it, name AI here and the orders are not listed)')
    # the number: from the order's own heading or title, never from a number the text only names
    nums = {r['id']: r['title'] for r in t.read('AR', _ar_site([
        _ar_post(12, '2025-06-13', f'EO 25-12:{zw} AMENDING EO 25-07 TO ESTABLISH AN AI TASK FORCE ON OR ABOUT APRIL 2ND, 2025', plain, greeting=False),
        _ar_post(19, '2026-10-10', 'Sanders Signs Executive Order to Study AI', ['WHEREAS: This amends EO 26-15 and E.O. 25-07 and DR 24-03.'], head='EO 26-22: AMENDING EO 26-15'),
        _ar_post(21, '2023-03-01', 'EXECUTIVE ORDER ON AI AND ALGORITHMS', ['WHEREAS: See EO 23-20.'], style='p', greeting=False),
        _ar_post(22, '2026-10-12', 'EO 26-30: ORDER ABOUT AI', plain, head='EO 26-31: ORDER ABOUT AI'),
        _ar_post(24, '2024-05-02', 'E.O. 24-06: EXECUTIVE ORDER ON AI', plain, dash=chr(0x2014))]))[1]}
    t.expect(nums.get('eo-ar-19') == 'Executive Order 26-22: Sanders Signs Executive Order to Study AI' and nums.get('eo-ar-21') == 'Executive Order on AI and Algorithms',
             'Arkansas: the number is the one in the order\'s heading (EO 26-22); a number the text only names (EO 26-15, EO 25-07, DR 24-03, EO 23-20) is not taken for it, so an order with none shows none')
    t.expect(nums.get('eo-ar-12') == 'Executive Order 25-12: Amending EO 25-07 to Establish an AI Task Force on or About April 2nd, 2025' and nums.get('eo-ar-24') == 'Executive Order 24-06: Executive Order on AI',
             'Arkansas: a title that starts with the order\'s number gives it ("EO 25-12:" or "E.O. 24-06:", a zero-width space after the colon), the number is not repeated, and the capitals come out ordinary (EO, April 2nd)')
    t.expect(nums.get('eo-ar-22') == 'EO 26-30: Order About AI', 'Arkansas: a title and a heading that give two different numbers give none, and the title stays as the state wrote it (in the capitals\' ordinary form)')
    t.expect(Arkansas.caps('EXECUTIVE ORDER AMENDING DR 24-03 AND PRIORITIZE L.E.A.R.N.S. FOR FEMA ON APRIL 2ND') == 'Executive Order Amending DR 24-03 and Prioritize L.E.A.R.N.S. for FEMA on April 2nd'
             and Arkansas.caps('EXECUTIVE ORDER AS AUTHORIZED BY ARK. CODE ANN. 12-75-101, et seq., AND THE FUND') == 'Executive Order as Authorized by Ark. Code Ann. 12-75-101, et seq., and the Fund'
             and Arkansas.caps('Sanders Signs an Executive Order on AI') == 'Sanders Signs an Executive Order on AI', 'Arkansas: capitals are made ordinary where the state wrote a whole title in them (even with an "et seq." in lower case), and a title with lower case is left as written')
    # a zero-width space inside a term does not hide it from the rule
    split = _ar_post(23, '2026-10-13', f'Sanders Signs Executive Order on Artificial{zw} Intelligence', plain, head='EO 26-32: EXECUTIVE ORDER ON TECHNOLOGY')
    t.expect([r['id'] for r in t.read('AR', _ar_site([split]))[1]] == ['eo-ar-23'], 'Arkansas: a zero-width space inside "Artificial Intelligence" in a title does not hide it from the rule')
    # what is and is not an executive order
    flag = _ar_post(31, '2026-10-18', 'Sanders Orders Flags to Half-Staff on October 19, 2026', ['WHEREAS: A veteran was laid to rest.', 'NOW, THEREFORE, I order the flag be flown at half-staff.'])
    procl = _ar_post(32, '2026-03-11', 'Sanders Signs Proclamation Encouraging Students to Start a Chapter', plain, head='A PROCLAMATION ENCOURAGING STUDENTS TO START A CHAPTER')
    procl2 = _ar_post(33, '2026-03-12', 'Sanders Honors a Local Team', plain, head='A PROCLAMATION HONORING A LOCAL TEAM')
    dr = _ar_post(34, '2026-09-18', 'Sanders Declares Disaster Area From Severe Storms and Flooding on or About May 28, 2026', plain, head='DR 26-02: DECLARING DISASTER AREA FROM SEVERE STORMS')
    headline_only = _ar_post(35, '2026-08-23', 'Sanders Declares State of Emergency in Response to Wildfires', plain, head='EO 26-13: DECLARING AN EMERGENCY AND AUTHORIZING FUNDS FOR SEVERE WILDFIRES')
    unknown = _ar_post(36, '2026-11-02', 'Sanders Names a Commission on Rural Health', plain)
    rec4, rows4 = t.read('AR', _ar_site([old, flag, procl, procl2, dr, headline_only, unknown]))
    t.expect(rec4['orders'] == 3 and rec4['latest']['date'] == '2026-11-02' and rec4['from'] == '2023-01-10',
             'Arkansas: a flag order, proclamations and a disaster declaration are not counted; an order with a press headline that does not say "executive order" but states its number is, and so is an item that says neither')
    t.raises(lambda: t.read('AR', _ar_site([flag, procl, dr])), 'no executive order was found', 'Arkansas: a list with nothing but proclamations, a flag order and a disaster declaration stops the read')
    mixed = _ar_post(37, '2026-10-20', 'Sanders Signs Proclamation Honoring Executive Order 26-01', plain, head='EO 26-01: EXECUTIVE ORDER CONCERNING THINGS')
    t.expect(_ar_stubs(t, [mixed])[0]['number'] == '26-01', 'Arkansas: an item that carries an executive order\'s number is an order even when its title says proclamation')
    # an order posted before 2019 is not read; reading again gives the same rows
    before = _ar_post(40, '2018-12-31', 'EXECUTIVE ORDER OF THE OLD GOVERNOR', plain, style='p', greeting=False)
    t.expect(t.read('AR', _ar_site([before, old]))[0]['orders'] == 1, 'Arkansas: an order posted before 2019 is not read')
    t.expect(t.read('AR', _ar_site(posts), old=(rec, rows)) == (rec, rows), 'Arkansas: reading again gives the same record and rows (nothing is kept between reads)')
    # more than one page of items; the same item on two pages (it moved while the read was under way)
    per_page = Arkansas.PER_PAGE
    Arkansas.PER_PAGE = 2
    try:
        rec5, rows5 = t.read('AR', _ar_site(posts, per_page=2))
        t.expect(rec5['orders'] == 5 and [r['id'] for r in rows5] == ['eo-ar-14', 'eo-ar-13'], 'Arkansas: the list is read page by page until a page is short, or past the end')
        t.expect(t.read('AR', _ar_site(posts[:4] + [posts[3]], per_page=2))[0]['orders'] == 4, 'Arkansas: an item that shows up on two pages is counted once')
        endless = _Site({Arkansas().url(n): json.dumps([dict(posts[0], id=900 + 2 * n), dict(posts[0], id=901 + 2 * n)]) for n in range(1, 14)})
        t.raises(lambda: t.read('AR', endless), 'more pages', 'Arkansas: a list that never ends stops the read')
    finally:
        Arkansas.PER_PAGE = per_page
    # what stops the read
    t.raises(lambda: t.read('AR', _ar_site([dict(posts[0], content={'rendered': '<p>Too short.</p>'})])), 'only', 'Arkansas: an order with next to no text stops the read')
    t.raises(lambda: t.read('AR', _ar_site([{'id': 1}])), 'lacks', 'Arkansas: an item with a field missing stops the read')
    t.raises(lambda: t.read('AR', _ar_site([dict(posts[0], date='sometime in 2023')])), 'not an item this can read', 'Arkansas: an item whose date is not a date stops the read')
    t.raises(lambda: t.read('AR', _ar_site([dict(posts[0], date='2023-13-45T10:00:00')])), 'not an item this can read', 'Arkansas: a date that is not a calendar day stops the read')
    t.raises(lambda: t.read('AR', _ar_site([dict(posts[0], link='https://elsewhere.example/executive_orders/x/')])), 'not an item this can read', 'Arkansas: a link that is not on the Governor\'s site stops the read')
    t.raises(lambda: t.read('AR', _ar_site([dict(posts[0], title={'rendered': ' '})])), 'not an item this can read', 'Arkansas: an item with no title stops the read')
    t.raises(lambda: t.read('AR', _ar_site([])), 'no executive order', 'Arkansas: no items at all stops the read')
    t.raises(lambda: t.read('AR', _Site({Arkansas().url(1): '<html>blocked</html>'})), 'did not send JSON', 'Arkansas: a page that is not JSON stops the read')
    t.raises(lambda: t.read('AR', _Site({Arkansas().url(1): json.dumps({'code': 'rest_forbidden'})})), 'other than a list', 'Arkansas: an answer that is not a list stops the read')


# ───────────────────────────── Louisiana ─────────────────────────────
_la_em, _la_en = chr(0x2014), chr(0x2013)


def _la_item(heading, title, when, href, target=' target="_blank"'):
    """One item of the Governor's list as the page's own script gets it: laid out over lines, the date as "Month DD, YYYY" (the day padded to two digits), an empty `datetime`, and a link that opens in a new window
    (a press release's link does not, which leaves two spaces in the tag)."""
    day = datetime.date.fromisoformat(when).strftime('%B %d, %Y') if ISO.match(when) else when
    return (f'\n  <li class="news-pod">\n    <article>\n      <div class="header">\n        <time datetime="" class="date">{day}</time>\n        <h2>{heading}</h2>\n      </div>\n      \n'
            f'        <p>{title}</p>\n      \n      <a href="{href}"{target} aria-label="read more from: \'{heading}\'"> </a>\n    </article>\n  </li>\n')


def _la_order(number, title, when, href):
    return _la_item('EXECUTIVE ORDER NO. ' + number, title, when, href)


def _la_press(news, headline, when):
    return _la_item(headline, 'Governor Landry has issued an Executive Order declaring a state of emergency.', when, f'/news/{news}', target=' ')


def _la_feed_items(foster='JML 25-120'):
    """The Governor's list, newest first, with the traps of the real one: a press release among the orders, the Foster Care order under the number of the order before it (its PDF is 25-130), a heading with a space
    ("JML 24- 94"), an en dash in a title, a title with markup and a line break in it."""
    return [_la_order('JML 26-115', 'Renewal of State of Emergency- Cybersecurity Incidents', '2026-11-25', '/assets/2026-Executive-Orders/JML-Exective-Order-26-115.pdf'),
            _la_press(5178, 'Lowering Fuel Costs, Governor Jeff Landry Takes Action to Help Louisiana Farmers and Timber Harvesters', '2026-09-23'),
            _la_order(foster, 'Modernization and Efficiency of the Louisiana Foster Care System', '2025-11-07', '/assets/ExecutiveOrders/2025/JML-Exective-Order-25-130.pdf'),
            _la_order('JML 25-120', 'State of Emergency Maximum Security Camp J Repairs and Operation Louisiana State Penitentiary', '2025-10-22', '/assets/ExecutiveOrders/2025/JML-Exective-Order-25-120.pdf'),
            _la_order('JML 25-109', "Amended State Government's use of AI", '2025-09-29', '/assets/ExecutiveOrders/2025/JML-Executive-Order-25-109.pdf'),
            _la_order('JML 25-103', "State Government's Use of AI", '2025-09-16', '/assets/ExecutiveOrders/2025/JML-Exective-Order-25-103.pdf'),
            _la_order('JML 24- 94', "Authorization for Chair of the State Mineral and Energy Board to Sign Certification Documents on Governor's Behalf", '2024-06-26', '/assets/ExecutiveOrders/2024/JML-Executive-Order-94.pdf'),
            _la_order('JML 24-12', f'Renewal of State of Emergency {_la_en} Department of Transportation and Development', '2024-01-29', '/assets/ExecutiveOrders/2024/JML-12-2024-EO.pdf'),
            _la_order('JML 24-01', 'Veto of Graduation Appeals Process\n<em>(LAC 28:CXV.717, 2321, and 2322)</em>', '2024-01-08', '/assets/ExecutiveOrders/2024/JML-Executive-Order-01.pdf')]


def _la_acc(n, title, entries):
    """One accordion of a State Register page: an entry is (text, href) or (text, href, what follows its link in the paragraph); the real list has a paragraph and a link to a Word or PDF file for each order."""
    body = ''.join(f'<p><a rel="noopener" href="{e[1]}" target="_blank" title="x">{e[0]}</a>{e[2] if len(e) > 2 else ""}</p>\n' for e in entries)
    return (f'            <div class="topElement">\n             <div id="ch{n}" class="accordion-item">\n                 <button class="accButton" id="accordion-button-ch{n}" aria-expanded="false">\n'
            f'                     <span class="accordion-title">{title}</span>\n                     <span class="icon" aria-hidden="true"></span>\n                 </button>\n'
            f'               <div class="accordion-content doa-RTE">\n                 <p>{body}</p>\n               </div>\n            </div>\n           </div>\n')


def _la_osr(accordions):
    """A State Register page: the accordions, then the footer, whose links the last accordion's slice of the page includes."""
    return ('<div class="leftContainer pt-1 pb-3">\n      <div class="accordion">\n' + ''.join(accordions) + '      </div>\n    </div>\n'
            '        <div class="row footer-text">\n            <a style="color: #fff" href="https://www.lla.la.gov/report-fraud"target="new"><span class="footer-span">REPORT FRAUD, WASTE<br>&amp; ABUSE </span></a>\n        </div>\n'
            '<div class="row footer-bottom"><a href="" class="@specialLink"></a><a style="color: #fff; font-size: small;" href="/doa/ogc/public-records-request/"><span>Public Records Request</span></a></div>\n')


def _la_current(extra=()):
    return [_la_acc(39899, '2026 JML Executive Orders', [
        ('JML 26-01 - Amendment to Fiscal Responsibility Program', '/media/doyifef2/jml-26-001-fiscal-responsibility-copy-amendment.docx'),
        ('JML 26-096- Prohibited Technology on State Devices and Networks', '/media/bbfm1b25/jml-26-096-prohibited-technology-on-state-devices-and-networks.docx'),
        ('JML 26-115- Renewal of State of Emergency- Cybersecurity Incidents', '/media/qq11aa22/jml-26-115-renewal-of-state-of-emergency-cybersecurity-incidents.docx'),
        ('JML 26-116- Bond Allocation 2026 Ceiling', '/media/xkkhe1qo/jml-26-116-bond-allocation-december-2026.docx')] + list(extra))]


def _la_archive(without=''):
    def keep(entries):
        return [e for e in entries if not (without and e[0].startswith(without))]
    oddity = ('<a rel="noopener" href="" target="_blank" title="JML 24 103 Bond Allocation 2024 Ceiling"></a><br />'
              '<a rel="noopener" href="/media/ys5pyawj/jml-24-104-flags-at-half-staff.pdf" target="_blank" title="JML 24 103 Bond Allocation 2024 Ceiling"></a>')
    return [_la_acc(33471, '2025 JML Executive Orders', keep([
                ('JML 25-7- Flags at Half-Staff- Example', '/media/aaaa1111/jml-25-007-flags-at-half-staff.pdf'),
                ("JML 25-103- State Government's Use of AI", '/media/rfqnnxwf/jml-25-103-state-government-s-use-of-ai.pdf'),
                ("JML 25-109- Amended State Government's Use of AI", '/media/tzqptbak/jml-25-109-amended-state-government-s-use-of-ai.pdf'),
                ('JML 25-120- State of Emergency- Maximum Security Camp J Repairs and Operation- Louisiana State Penitentiary', '/media/bbbb2222/jml-25-120-state-of-emergency.pdf'),
                ('JML 25-130- Modernization and Efficiency of the Louisiana Foster Care System', '/media/0ynpv1hd/jml-25-130-modernization-and-efficiency-of-the-louisiana-foster-care-system.pdf')])),
            _la_acc(33470, '2024 JML Executive Orders', keep([
                ('JML 24-01 Veto of Graduation Appeals Process', '/media/4jykv3vd/jml-24-01.pdf'),
                (f'JML 24-12{_la_em}Renewal of State of Emergency{_la_em}Department of Transportation and Development', '/media/cccc3333/jml-24-12-renewal.pdf'),
                ("JML 24-94- Authorization for Chair of the State Mineral and Energy Board to Sign Certification Documents on Governor's Behalf", '/media/dddd4444/jml-24-94.pdf'),
                ('JML 24-104 Flags at Half-Staff-Representative Jacquelyn "Jackie" Sophie Brechtel Clarkson', '/media/3eaniozh/jml-24-104-flags-at-half-staff.pdf', oddity)])),
            _la_acc(30208, '2023 JBE Executive Orders', [(f'JBE 23-01 Flags at Half-Staff{_la_em}Representative Kenneth Louis Odinet, Sr.', ''), ('JBE 23-04 Carry-Forward Bond Allocation 2022', '')]),
            _la_acc(7001, '2012 Louisiana Register, Volume 38', [('Louisiana Register Vol. 38, No. 1, January 20, 2012', '/media/abcd1234/lr-2012-01.pdf')])]


def _la_site(feed=None, current=None, archive=None, per_page=3):
    """Both State Register pages and the Governor's list cut into pages of `per_page` items, then the empty answer the page past the last gets."""
    feed = _la_feed_items() if feed is None else feed
    site = _Site({Louisiana.OSR[0]: _la_osr(_la_current() if current is None else current), Louisiana.OSR[1]: _la_osr(_la_archive() if archive is None else archive)})
    pages = [feed[i:i + per_page] for i in range(0, len(feed), per_page)] or [[]]
    for n, chunk in enumerate(pages, 1):
        site.pages[Louisiana.FEED.format(n)] = ''.join(chunk)
    site.pages[Louisiana.FEED.format(len(pages) + 1)] = ''
    return site


class _la_fetch:
    """Just enough of a Fetcher for a test that calls the reader's `list` itself."""
    def __init__(self, site):
        self.site = site

    def fresh(self, url):
        return self.site(url).decode('utf-8')


def test_louisiana(t):
    la = Louisiana()
    site = _la_site()
    rec, rows = t.read('LA', site)
    t.expect(rec['orders'] == 13 and rec['latest'] == {'number': 'JML 26-115', 'date': '2026-11-25'} and rec['from'] == '2024-01-08' and rec['judged'] == 'title',
             'Louisiana: the orders of both lists are counted, the newest is the newest one that has a date (not JML 26-116, which the State Register has and the Governor\'s list does not yet), and the record says it was judged by title')
    t.expect([r['id'] for r in rows] == ['eo-la-jml-25-109', 'eo-la-jml-25-103'] and all(r['inTitle'] is True and r['mentions'] is None for r in rows), 'Louisiana: the two orders whose titles name AI are listed, with no count of mentions')
    r = rows[1]
    t.expect(r['title'] == "Executive Order JML 25-103: State Government's Use of AI" and r['date'] == '2025-09-16' and r['url'] == 'https://gov.louisiana.gov/assets/ExecutiveOrders/2025/JML-Exective-Order-25-103.pdf'
             and r['outcome'] == NO_STATUS and r['what'].endswith(TITLE_ONLY) and 'September 16, 2025' in r['what'] and 'posted' in r['what'], 'Louisiana: a row has the number and title, the date (said to be the day posted), the order\'s PDF, no status, and says it was judged by title')
    t.expect(rows[0]['title'] == "Executive Order JML 25-109: Amended State Government's use of AI", 'Louisiana: an order that is on both lists takes the Governor\'s list\'s title and date')
    t.expect(states_problems([rec], rows, t.rule) == [], 'Louisiana: the record and rows pass the checks')
    t.expect(site.hits == [Louisiana.OSR[0], Louisiana.OSR[1]] + [Louisiana.FEED.format(n) for n in (1, 2, 3, 4)], 'Louisiana: a read asks the State Register\'s two pages first, then the Governor\'s list page by page, up to the empty page past the end')
    # the Governor's list
    page1, page3 = site.pages[Louisiana.FEED.format(1)], site.pages[Louisiana.FEED.format(3)]
    first = la.items(page1)
    t.expect([o['number'] for o in first] == ['JML 26-115', 'JML 25-120'] and len(la.ITEM.findall(page1)) == 3 and la.items(_la_item('Louisiana to Become First in the Nation', 'Today, Governor Landry announced', '2026-06-03', 'https://gov.louisiana.gov/news/5111/', target=' ')) == [],
             'Louisiana: a press release filed under Executive Orders (its link is /news/<number>, written either way) is not an order')
    last = la.items(page3)
    t.expect([(o['number'], o['date']) for o in last] == [('JML 24-94', '2024-06-26'), ('JML 24-12', '2024-01-29'), ('JML 24-01', '2024-01-08')] and last[2]['title'] == 'Veto of Graduation Appeals Process (LAC 28:CXV.717, 2321, and 2322)',
             'Louisiana: the heading "JML 24- 94" and a padded day ("January 08") are read, and markup and a line break in a title are cleaned')
    # the State Register's lists
    reg = la.register(site.pages[Louisiana.OSR[1]], Louisiana.OSR[1])
    t.expect(sorted(reg) == [('JML', 24, 1), ('JML', 24, 12), ('JML', 24, 94), ('JML', 24, 104), ('JML', 25, 7), ('JML', 25, 103), ('JML', 25, 109), ('JML', 25, 120), ('JML', 25, 130)],
             'Louisiana: the State Register\'s numbers are read in every form it types them ("JML 25-7- ", "JML 24-01 ", an em dash right after the number), and the previous Governor\'s and the Register\'s volumes are not orders')
    t.expect(reg[('JML', 24, 104)]['url'] == 'https://doa.louisiana.gov/media/3eaniozh/jml-24-104-flags-at-half-staff.pdf' and reg[('JML', 24, 12)]['title'].startswith('Renewal of State of Emergency'), 'Louisiana: the stray empty links beside an entry do not make entries, and the entry keeps its own link')
    now = la.register(site.pages[Louisiana.OSR[0]], Louisiana.OSR[0])
    t.expect(sorted(now) == [('JML', 26, 1), ('JML', 26, 96), ('JML', 26, 115), ('JML', 26, 116)], 'Louisiana: the links of the page\'s footer, which the last accordion swallows, are not entries')
    # joining them
    stubs = la.list(_la_fetch(_la_site()), t.today)
    ids = {la.row_id(s): s for s in stubs}
    t.expect(len(stubs) == len(ids) == 13 and sorted(i for i, s in ids.items() if s['date'] is None) == ['eo-la-jml-24-104', 'eo-la-jml-25-007', 'eo-la-jml-26-001', 'eo-la-jml-26-096', 'eo-la-jml-26-116'],
             'Louisiana: an order only the State Register has is counted, with no date, and is not listed (its title does not name AI)')
    t.expect(ids['eo-la-jml-25-130']['date'] == '2025-11-07' and ids['eo-la-jml-25-130']['url'].endswith('JML-Exective-Order-25-130.pdf') and ids['eo-la-jml-25-120']['date'] == '2025-10-22',
             'Louisiana: the item the Governor\'s list numbered 25-120 for the Foster Care order goes to the State Register\'s own 25-130, which has its title, and the emergency order keeps 25-120')
    alone = {la.row_id(s): s for s in la.list(_la_fetch(_la_site(archive=_la_archive(without='JML 25-130'))), t.today)}
    t.expect(len(alone) == 13 and alone['eo-la-jml-25-120-2']['title'].startswith('Modernization') and 'eo-la-jml-25-130' not in alone, 'Louisiana: with no entry of its own to go to, the second item with a number stays an order, under an id with a 2')
    rec2, rows2 = t.read('LA', _la_site(_la_feed_items(foster='JML 25-130')), old=(rec, rows))
    t.expect((rec2, rows2) == (rec, rows), 'Louisiana: the day the Governor\'s office corrects that heading the count does not shrink (the core refuses to write over a list that is shorter than the last read)')
    # what the State Register has first
    ai_only = _la_current(extra=[('JML 26-117- Use of Artificial Intelligence by State Agencies', '/media/zzzz0000/jml-26-117.docx')])
    t.raises(lambda: t.read('LA', _la_site(current=ai_only)), 'does not (yet)', 'Louisiana: an order about AI that only the State Register has stops the read, since only the Governor\'s list gives an order a date')
    caught_up = [_la_order('JML 26-117', 'Use of Artificial Intelligence by State Agencies', '2026-12-01', '/assets/2026-Executive-Orders/JML-Exective-Order-26-117.pdf')] + _la_feed_items()
    rec3, rows3 = t.read('LA', _la_site(caught_up, ai_only))
    t.expect([r['id'] for r in rows3][0] == 'eo-la-jml-26-117' and rec3['latest'] == {'number': 'JML 26-117', 'date': '2026-12-01'} and states_problems([rec3], rows3, t.rule) == [],
             'Louisiana: the same order is listed with its date as soon as the Governor\'s list has it')
    t.expect(rec3['orders'] == len(la.list(_la_fetch(_la_site(current=ai_only)), t.today)) == 14, 'Louisiana: and the count of orders is what it was while only the State Register had it, so it never shrinks when the Governor\'s list catches up')
    # things that are not what they were
    other = _la_feed_items()
    other[0] = _la_item('Governor Landry announces a plan', 'Something', '2026-11-25', '/assets/2026-Executive-Orders/plan.pdf')
    t.raises(lambda: t.read('LA', _la_site(other)), 'not an executive order', 'Louisiana: an item that is not a press release and not an order stops the read')
    t.raises(lambda: t.read('LA', _la_site([_la_order('JML 26-115', 'Renewal', 'Sometime in 2026', '/assets/x.pdf')])), 'no date, title or link', 'Louisiana: a date that is not a date stops the read')
    t.raises(lambda: t.read('LA', _la_site([_la_order('JML 26-115', '', '2026-11-25', '/assets/x.pdf')])), 'no date, title or link', 'Louisiana: an order with no title stops the read')
    t.raises(lambda: t.read('LA', _la_site([re.sub(r'<a .*?</a>', '', _la_order('JML 26-115', 'Renewal', '2026-11-25', '/assets/x.pdf'), flags=re.S)])), 'no heading, title, date or link', 'Louisiana: an item with no link stops the read')
    t.raises(lambda: t.read('LA', _la_site(feed=[])), 'no executive order was found', 'Louisiana: a Governor\'s list that answers nothing stops the read')
    t.raises(lambda: t.read('LA', _la_site([_la_press(5178, 'A headline', '2026-09-23')])), 'no executive order was found', 'Louisiana: a Governor\'s list of press releases only stops the read')
    shell = _la_site()
    shell.pages[Louisiana.FEED.format(2)] = '<html><body>Access denied</body></html>'
    t.raises(lambda: t.read('LA', shell), 'no item', 'Louisiana: a page that is not the end of the list and has no items (an error page) stops the read instead of ending it')
    t.raises(lambda: t.read('LA', _la_site(current=[], archive=[_la_acc(7001, '2012 Louisiana Register, Volume 38', [('Louisiana Register Vol. 38', '/media/a/b.pdf')])])), 'no order was found on the State Register', 'Louisiana: State Register pages with no order stop the read')
    t.raises(lambda: t.read('LA', _la_site(current=_la_current(extra=[('JML 26 117 Something', '/media/x/y.docx')]))), 'not an order number', 'Louisiana: an entry whose number is in a form this does not know stops the read')
    t.raises(lambda: t.read('LA', _la_site(archive=_la_archive() + [_la_acc(9, '2025 Executive Orders of the Governor', [('JML 25-200- Something', '/media/x/y.pdf')])])), 'not a year of executive orders', 'Louisiana: a year\'s accordion that is titled another way stops the read')
    t.raises(lambda: t.read('LA', _la_site(archive=[])), 'of the 7 orders', 'Louisiana: a Governor\'s list that the State Register\'s lists mostly lack stops the read')
    cap = Louisiana.MAX_PAGES
    Louisiana.MAX_PAGES = 2
    try:
        t.raises(lambda: t.read('LA', _la_site()), 'more than 2 pages', 'Louisiana: a list that does not end stops the read')
    finally:
        Louisiana.MAX_PAGES = cap
    # what is left out, repeated or different
    old = _la_order('JBE 18-01', 'Flags at Half-Staff', '2018-12-31', '/assets/ExecutiveOrders/2018/JBE-18-01.pdf')
    t.expect(t.read('LA', _la_site(_la_feed_items() + [old]))[0]['orders'] == 13, 'Louisiana: an item dated before 2019 is not read')
    again = _la_feed_items()
    again.insert(2, again[0])
    t.expect(t.read('LA', _la_site(again))[0]['orders'] == 13, 'Louisiana: an item that appears twice (a page shifted while the list was read) is one order')
    xyz = t.read('LA', _la_site([_la_order('XYZ 26-01', 'Use of AI in State Government', '2026-03-02', '/assets/2026-Executive-Orders/XYZ-26-01.pdf')], [_la_acc(1, '2026 XYZ Executive Orders', [('XYZ 26-01- Use of AI in State Government', '/media/a/b.docx')])], []))
    t.expect([r['id'] for r in xyz[1]] == ['eo-la-xyz-26-001'] and xyz[0]['latest']['number'] == 'XYZ 26-01' and states_problems([xyz[0]], xyz[1], t.rule) == [], 'Louisiana: another Governor\'s series (another three letters) is read the same way')
    t.expect(t.read('LA', _la_site(), old=(rec, rows)) == (rec, rows), 'Louisiana: reading again gives the same record and rows')
    wrong = [dict(rows[0], title="Executive Order JML 25-104: Amended State Government's use of AI")] + rows[1:]
    t.expect(states_problems([rec], wrong, t.rule) != [], 'Louisiana: a row whose title carries another number than its id is caught')


# ───────────────────────────── Maine ─────────────────────────────
def _me_path(slug):
    return '/governor/mills/official_documents/executive-orders/' + slug


def _me_pdf(fy, name, folder=None, host='http://lldc.mainelegislature.org'):
    return f'{host}/Open/Exec/ExecutiveOrders/74_Mills/{folder or fy}/eo_{fy}no{name}.pdf'


def _me_ai(n):
    return 'The Council will study artificial intelligence. ' * n


def _me_table():
    """Mills's rows of the Law Library's table in its order: (number, date, title, link). Each oddity is one the real table has (titles of the real rows are reused; the AI-titled PDF order is made up)."""
    wrapper = 'http://www.mainelegislature.org/legis/bills/getPDF.asp?' + _me_pdf('2019-20', '44')
    new = 'https://lldc.mainelegislature.org'
    return [
        ('1', '01/03/2019', 'An order to require expeditious implementation of the MaineCare expansion', _me_pdf('2019-20', '01')),
        ('13', '11/26/2019', 'An order for state agencies to lead by example through energy efficiency', None),                       # no link at all
        ('28', '03/31/2020', 'An order about the first of two orders', _me_pdf('2019-20', '28')),
        ('29', '03/31/2020', 'An order modifying provisions of the Maine General Assistance Program', _me_pdf('2019-20', '28')),       # links the wrong order's PDF
        ('29-A', '04/27/2020', 'An order amending Executive Order 29 FY 19/20', _me_pdf('2019-20', '29-a')),
        ('44', '04/24/2020', 'An order extending a certain reporting period', wrapper),                                               # the PDF behind a getPDF.asp wrapper
        ('5', '08/20/2020', 'An order creating an artificial intelligence advisory group', _me_pdf('2020-21', '05')),
        ('7', '08/26/2020', 'An order regarding pre-k-12 education', _me_pdf('2020-21', '07')),
        ('07-A', '&nbsp;12/31/2020', 'An order regarding pre-k-12 education and suspending certain requirements', _me_pdf('2020-21', '07-a')),   # zero-padded, and a date with a space before it
        ('36', '03/30/2021', 'An order to advance clean transportation solutions for Maine', _me_pdf('2020-21', '36')),
        ('36', '04/28/2021', 'An order to amend face covering requirements', _me_pdf('2020-21', '36a')),                              # the same number again: only the file name says 36-A
        ('4', '07/05/2022', 'An order protecting access to reproductive health care services in Maine', _me_pdf('2021-22', '04')),    # signed in July, still of FY 21/22
        ('4-A', '03/29/2023', 'An order regarding administrative rulemaking', _me_pdf('2019-20', '04-A', folder='2022-23', host=new)),  # filed in 2022-23, named for FY 19/20
        ('1', '10/04/2024', "An order establishing the Governor's Commission on School Construction", _me_pdf('2024-25', '01', host=new)),
        ('2', '12/20/2024', 'An Order Establishing the Maine Artificial Intelligence Task Force', _me_pdf('2024-25', '02', host=new)),
        ('1', '9/18/2025', 'An Order Updating the State of Maine Emergency Response and Disaster Recovery Teams', _me_pdf('2025-26', '01', host=new)),
    ]


def _me_law_html(rows):
    def tr(gov, num, date, title, href):
        link = f'<a href="{href}">{title}</a>' if href else title
        return f'<tr valign="top">\n <td align="center">{gov}</td>\n <td scope="row"><strong>{num}</strong></td>\n <td align="center">{date}</td>\n <td>{link}</td>\n </tr>\n'
    return ('<html><head><title>Executive Orders 1942-</title></head><body><table width="100%"><tr><td><table width="100%" id="eotable">\n'
            '<tr valign="top"><th scope="row"><strong>Governor</strong></th><th scope="row"><strong>No.</strong></th><th scope="row"><strong>Date</strong></th><th scope="row"><strong>Title</strong></th></tr>\n'
            + tr('LePage', '7', '&nbsp;', '[Untitled order]', None)                                    # another Governor's rows are never looked at: this one has no date
            + '<tr valign="top"><td align="center">Baldacci</td><td>only two cells</td></tr>\n'
            + ''.join(tr('Mills', n, d, t, h) for n, d, t, h in rows)
            + '</table><p>This resource is provided by the Maine State Legislature 2/3/2026</p></td></tr></table></body></html>')


def _me_gov_li(slug, title, iso, text):
    return (f'<li><span class="views-field views-field-title"><span class="field-content"><a href="{_me_path(slug)}" hreflang="en">{title}</a></span></span> - '
            f'<span class="views-field views-field-field-date"><span class="field-content"><time datetime="{iso}T18:12:50Z">{text}</time>\n</span></span></li>\n')


def _me_gov():
    """The Governor's block as (heading, [rows]): a numbered order of FY 25/26 newer than the table, one the table has, and in FY 24/25 the order on AI (no number in its title) and one dated differently from the table."""
    return [('FY 25/26', [_me_gov_li('2026-04-executive-order-3-order-establishing-maine-data-center', 'Executive Order 3: An Order Establishing the Maine Data Center Advisory Council', '2026-04-29', 'April 29, 2026'),
                          _me_gov_li('2025-09-executive-order-1-order-updating-state-maine-emergency', 'Executive Order 1: An Order Updating the State of Maine Emergency Response and Disaster Recovery Teams', '2025-09-18', 'September 18, 2025')]),
            ('FY 24/25', [_me_gov_li('2024-12-order-establishing-maine-artificial-intelligence-task', 'An Order Establishing the Maine Artificial Intelligence Task Force', '2024-12-20', 'December 20, 2024'),
                          _me_gov_li('2024-10-executive-order-1-order-establishing-governors', 'Executive Order 1: An Order Establishing the The Governor' + chr(0x2019) + 's Commission on School Construction', '2024-10-07', 'October 7, 2024')])]


def _me_gov_html(groups, block='block-views-block-executive-orders-block-block-1'):
    out = f'<html><body><div id="{block}" class="block"><div class="view-content">'
    for heading, lis in groups:
        out += f'<div>\n      <h3>{heading}</h3>\n  \n  <ul class="plain">\n' + ''.join(lis) + '</ul></div>\n'
    return (out + '</div></div><div id="block-governor-content" class="block"><article><ul>'
            '<li><a href="/governor/mills/sites/maine.gov.governor.mills/files/inline-files/EO%208A.pdf">Executive Order : An Order Amending Executive Order 8 FY 20/21 (PDF)</a> - 3/31/</li>'
            '</ul></article></div></body></html>')


def _me_order_html(slug, fy, paragraphs, menu=''):
    return ('<html><head><title>An order</title></head><body><nav><ul><li>' + menu + f'</li></ul></nav><article about="{_me_path(slug)}">\n <div>\n <div>{fy}</div>\n <div>'
            + ''.join(f'<p>{p}</p>' for p in paragraphs) + '</div>\n </div>\n</article><div id="block-executiveorderfooter"><p>Janet T. Mills</p><p>Governor</p></div></body></html>')


_ME_AI_SLUG = '2024-12-order-establishing-maine-artificial-intelligence-task'
_ME_DC_SLUG = '2026-04-executive-order-3-order-establishing-maine-data-center'


def _me_pages():
    """The order pages the default Governor's block links: the AI order (12 mentions, and 40 more in the menu), the data-center order (12 in its body, 40 in the menu), one with 9 mentions, one with none in its body and 30 in the menu."""
    return {_ME_AI_SLUG: _me_order_html(_ME_AI_SLUG, 'FY 24/25', [FILL * 2, _me_ai(12)], menu=_me_ai(40)),
            _ME_DC_SLUG: _me_order_html(_ME_DC_SLUG, 'FY 25/26', [FILL * 2, _me_ai(12)], menu=_me_ai(40)),
            '2024-10-executive-order-1-order-establishing-governors': _me_order_html('2024-10-executive-order-1-order-establishing-governors', 'FY 24/25', [FILL * 2, _me_ai(9)]),
            '2025-09-executive-order-1-order-updating-state-maine-emergency': _me_order_html('2025-09-executive-order-1-order-updating-state-maine-emergency', 'FY 25/26', [FILL * 3], menu=_me_ai(30))}


def _me_site(table=None, gov=None, pages=None):
    site = _Site()
    site.pages[Maine.LAW] = _me_law_html(table if table is not None else _me_table())
    site.pages[Maine.GOV] = _me_gov_html(gov if gov is not None else _me_gov())
    for slug, page in (pages if pages is not None else _me_pages()).items():
        site.pages[Maine.HOST + _me_path(slug)] = page
    return site


class _me_Fetch:
    """What Maine.list is handed in a read, without robots.txt and pauses: the pages of a canned site."""
    def __init__(self, site):
        self.site = site

    def fresh(self, url):
        return self.site(url).decode('utf-8')

    page = fresh


def test_maine(t):
    site = _me_site()
    rec, rows = t.read('ME', site)
    by = {r['id']: r for r in rows}
    reader = Maine()
    t.expect(rec['orders'] == 17 and rec['latest'] == {'number': '3 FY 25/26', 'date': '2026-04-29'} and rec['from'] == '2019-01-03' and rec['judged'] == 'both',
             "Maine: the table's 16 orders and the Governor's newer one are counted, `latest` is the newest by date, and the record says both kinds of judgement")
    t.expect([r['id'] for r in rows] == ['eo-me-2025-26-3', 'eo-me-2024-25-2', 'eo-me-2020-21-5'], "Maine: three orders are listed, newest first, and no other Governor's odd rows stopped the read")
    ai = by['eo-me-2024-25-2']
    t.expect(ai['inTitle'] is True and ai['mentions'] == 12 and ai['title'] == 'Executive Order 2 FY 24/25: An Order Establishing the Maine Artificial Intelligence Task Force' and ai['outcome'] == NO_STATUS
             and ai['url'] == Maine.HOST + _me_path(_ME_AI_SLUG) and ai['what'] == "On the Governor's list of executive orders, dated December 20, 2024.",
             "Maine: the order on AI is listed by its title WITH a count of the order's own words (the menu's 40 mentions are not counted), the table's number, the page as its link")
    dc = by['eo-me-2025-26-3']
    t.expect(dc['inTitle'] is False and dc['mentions'] == 12 and dc['date'] == '2026-04-29' and dc['title'] == 'Executive Order 3 FY 25/26: An Order Establishing the Maine Data Center Advisory Council',
             "Maine: an order newer than the table is read from the Governor's block, and listed by 12 mentions in its text")
    pdf = by['eo-me-2020-21-5']
    t.expect(pdf['inTitle'] is True and pdf['mentions'] is None and pdf['what'].endswith(TITLE_ONLY) and pdf['what'].startswith("On the Law Library's table") and pdf['date'] == '2020-08-20'
             and pdf['url'] == _me_pdf('2020-21', '05').replace('http:', 'https:'), 'Maine: an order that is only a PDF is judged by its title: no count, TITLE_ONLY, the PDF as its link')
    t.expect(states_problems([rec], rows, t.rule) == [], 'Maine: the record and rows pass the checks')
    t.expect('eo-me-2024-25-1' not in by and 'eo-me-2025-26-1' not in by, 'Maine: an order with 9 mentions, and one whose menu (not its body) names AI, are not listed')
    stubs = reader.list(_me_Fetch(site), t.today)
    sid = {reader.row_id(s): s for s in stubs}
    t.expect(sorted(sid) == sorted(['eo-me-2019-20-1', 'eo-me-2019-20-13', 'eo-me-2019-20-28', 'eo-me-2019-20-29', 'eo-me-2019-20-29-a', 'eo-me-2019-20-44', 'eo-me-2019-20-4-a', 'eo-me-2020-21-5',
                                    'eo-me-2020-21-7', 'eo-me-2020-21-7-a', 'eo-me-2020-21-36', 'eo-me-2020-21-36-a', 'eo-me-2021-22-4', 'eo-me-2024-25-1', 'eo-me-2024-25-2', 'eo-me-2025-26-1', 'eo-me-2025-26-3'])
             and 'eo-me-2020-21-8-a' not in sid, "Maine: every order of the table, the Governor's newer one, once each; the hand-written PDF lists under the Governor's block (their garbled row too) are not read")
    t.expect(sid['eo-me-2020-21-36-a']['url'] == _me_pdf('2020-21', '36a').replace('http:', 'https:') and sid['eo-me-2020-21-36']['date'] == '2021-03-30' and sid['eo-me-2020-21-7-a']['date'] == '2020-12-31'
             and sid['eo-me-2019-20-4-a']['date'] == '2023-03-29' and sid['eo-me-2021-22-4']['date'] == '2022-07-05' and sid['eo-me-2019-20-13']['fy'] == '2019-20',
             'Maine: a repeated number is told apart by its file name, a padded number and a spaced date are read, an FY comes from the file name (2023 amendment of FY 19/20, July order of FY 21/22) or the rows around it')
    t.expect(sid['eo-me-2019-20-29']['url'] == Maine.LAW and sid['eo-me-2019-20-13']['url'] == Maine.LAW and sid['eo-me-2019-20-44']['url'] == _me_pdf('2019-20', '44').replace('http:', 'https:')
             and sid['eo-me-2019-20-28']['url'].endswith('/eo_2019-20no28.pdf'), "Maine: a link to another order's PDF, or none, becomes the table's page; a getPDF.asp wrapper is unwrapped to the PDF")
    t.expect(sid['eo-me-2024-25-1']['date'] == '2024-10-07' and sid['eo-me-2024-25-1']['page'] and sid['eo-me-2024-25-1']['title'].startswith('An Order Establishing the The Governor')
             and sid['eo-me-2024-25-2']['number'] == '2 FY 24/25' and sid['eo-me-2024-25-2']['page'], "Maine: the Governor's date (and title) win for an order with a page; a title with no number takes the table's")
    edge = reader.law_rows(_me_law_html([('5', '06/30/2020', 'An order before the new year', _me_pdf('2019-20', '05')), ('6', '07/01/2020', 'An order with no link', None), ('7', '07/02/2020', 'An order after it', _me_pdf('2020-21', '07'))]))
    mid = reader.law_rows(_me_law_html([('3', '06/13/2022', 'An order before', _me_pdf('2021-22', '03')), ('4', '07/05/2022', 'An order signed in July with no link', None), ('5', '07/06/2022', 'An order after', _me_pdf('2021-22', '05'))]))
    t.expect([(s['fy'], s['num']) for s in edge] == [('2019-20', '5'), ('2020-21', '6'), ('2020-21', '7')] and [(s['fy'], s['num']) for s in mid] == [('2021-22', '3'), ('2021-22', '4'), ('2021-22', '5')],
             'Maine: a row with no link takes its fiscal year from the rows around it, and from its date only where they differ')
    top = max(stubs, key=reader.key)
    t.expect(reader.key_of(rec['latest']['number'], rec['latest']['date']) == reader.key(top) and reader.key({'date': '2020-04-07', 'fy': '2019-20', 'num': '19-A'}) > reader.key({'date': '2020-03-24', 'fy': '2019-20', 'num': '20'}),
             'Maine: key_of rebuilds the key of the latest order, and the key goes by date first (an amendment signed after the next number is later)')
    t.expect([Maine.norm_number(x) for x in ('07-A', '7A', '36a', '28-A-2', '22-R-1', '44')] == ['7-A', '7-A', '36-A', '28-A-2', '22-R-1', '44'] and Maine.fy_of_date('2019-01-03') == '2019-20'
             and Maine.fy_of_date('2020-06-30') == '2019-20' and Maine.fy_of_date('2020-07-01') == '2020-21', 'Maine: the numbers and fiscal years come out as the citations are written')
    # a second read asks for only the new order's page; a changed count re-reads every page; a shorter list is refused
    new_slug = '2026-06-executive-order-4-order-establishing-maine-test-council'
    gov2, pages2 = _me_gov(), _me_pages()
    gov2[0][1].insert(0, _me_gov_li(new_slug, 'Executive Order 4: An Order Establishing the Maine Test Council', '2026-06-15', 'June 15, 2026'))
    pages2[new_slug] = _me_order_html(new_slug, 'FY 25/26', [FILL * 3])
    site2 = _me_site(gov=gov2, pages=pages2)
    rec2, rows2 = t.read('ME', site2, old=(rec, rows))
    t.expect(site2.asked('/executive-orders/') == [Maine.HOST + _me_path(new_slug)] and len(site2.hits) == 3 and rec2['orders'] == 18 and rec2['latest']['number'] == '4 FY 25/26' and rows2 == rows,
             'Maine: a second read asks for the two lists and only the new order, and keeps the old rows')
    table3 = _me_table()
    table3.insert(7, ('8-A', '08/26/2020', 'An order amending an order of the same week', _me_pdf('2020-21', '08-a')))
    site3 = _me_site(table=table3)
    rec3, rows3 = t.read('ME', site3, old=(rec, rows))
    t.expect(len(site3.asked('/executive-orders/')) == 4 and rec3['orders'] == 18 and rows3 == rows, 'Maine: an older order added to the table changes the count up to the latest, so every order page is read again')
    t.raises(lambda: t.read('ME', _me_site(table=[r for r in _me_table() if r[0] != '5']), old=(rec, rows)), 'fewer than', 'Maine: a list shorter than the last read is refused, not written over it')
    # the two sources disagreeing
    twin = [('FY 24/25', [_me_gov_li('2024-10-executive-order-9-order-establishing-governors', "Executive Order 9: An Order Establishing the Governor's Commission on School Construction", '2024-10-05', 'October 5, 2024')])]
    t.raises(lambda: reader.list(_me_Fetch(_me_site(gov=twin)), t.today), 'but the table numbers it', 'Maine: an order the Governor numbers differently from the table is refused, not listed twice')
    other = [('1', '01/04/2024', 'An order about something else', r[3]) if (r[0], r[1]) == ('1', '10/04/2024') else r for r in _me_table()]
    t.raises(lambda: reader.list(_me_Fetch(_me_site(table=other)), t.today), 'give different orders', 'Maine: one number that the Governor and the table give to two different orders (other title, dates weeks apart) is refused')
    t.raises(lambda: t.read('ME', _me_site(table=[r for r in _me_table() if r[0] != '2'])), 'has no number in its title', 'Maine: an order with no number in its title that the table does not hold yet stops the read (no number is guessed)')
    again = _me_table() + [('3', '06/15/2025', 'An Order Establishing the Maine Artificial Intelligence Task Force', _me_pdf('2024-25', '03', host='https://lldc.mainelegislature.org'))]
    s7 = {reader.row_id(s): s for s in reader.list(_me_Fetch(_me_site(table=again)), t.today)}
    t.expect(s7['eo-me-2024-25-2']['page'] and not s7['eo-me-2024-25-3']['page'], 'Maine: two table orders with one title are told apart by the date (within a week)')
    # what stops the read
    good_law, good_gov = _me_law_html(_me_table()), _me_gov_html(_me_gov())
    t.raises(lambda: reader.law_rows(good_law.replace('id="eotable"', 'id="other"')), 'id="eotable"', 'Maine: a page without the table stops the read')
    t.raises(lambda: reader.law_rows(good_law.replace('>Mills<', '>Another<')), 'no row of Mills', "Maine: a table with no row of Mills's stops the read")
    t.raises(lambda: reader.law_rows(good_law.replace('9/18/2025', '9/18/25')), 'a date that is not one', 'Maine: a Mills row whose date is not a date stops the read')
    t.raises(lambda: reader.law_rows(_me_law_html(_me_table() + [('36', '05/01/2021', 'Another order numbered 36', _me_pdf('2020-21', '36'))])), 'do not tell apart', 'Maine: two orders with one number that the file names do not tell apart stop the read')
    t.raises(lambda: reader.gov_rows(_me_gov_html(_me_gov(), block='block-views-block-other')), 'is not on the page', "Maine: a Governor's page without the Executive Orders block stops the read")
    t.raises(lambda: reader.gov_rows(good_gov.replace('FY 25/26', 'Archive')), 'not a fiscal year', 'Maine: a heading that is not a fiscal year stops the read')
    t.raises(lambda: reader.gov_rows(re.sub(r'<time\b.*?</time>', '', good_gov, flags=re.S)), 'no link or no date', "Maine: a row of the Governor's block with no date stops the read")
    t.raises(lambda: reader.gov_rows(good_gov.replace('April 29, 2026', 'May 9, 2026')), 'more than a day', "Maine: a printed date that is not the <time>'s (within a day) stops the read")
    t.raises(lambda: reader.gov_rows(good_gov.replace(_me_path(_ME_DC_SLUG), '/governor/mills/news/other')), 'not an order page', 'Maine: a row that links something other than an order page stops the read')
    bad = _me_pages()
    bad[_ME_AI_SLUG] = '<html><body><p>Page not found</p></body></html>'
    t.raises(lambda: t.read('ME', _me_site(pages=bad)), 'has no <article>', 'Maine: an order page without its article stops the read')
    bad[_ME_AI_SLUG] = _me_order_html(_ME_AI_SLUG, 'FY 24/25', ['Too short.'])
    t.raises(lambda: t.read('ME', _me_site(pages=bad)), 'only', 'Maine: an order page with next to no text stops the read')
    bad[_ME_AI_SLUG] = _me_order_html(_ME_DC_SLUG, 'FY 24/25', [FILL * 3])
    t.raises(lambda: t.read('ME', _me_site(pages=bad)), 'has no <article>', "Maine: a page whose article is about another order's page stops the read")
    t.raises(lambda: reader.key_of('6', '2026-06-15'), 'is not a number this reads', "Maine: a latest number that is not 'N FY yy/yy' stops the read")
    # Mills's term ends: the reader says so instead of going quiet
    last = t.today
    try:
        t.today = datetime.date(2027, 2, 20)
        within = t.read('ME', _me_site())[0]['orders'] == 17
        t.today = datetime.date(2027, 2, 21)
        t.raises(lambda: t.read('ME', _me_site()), 'left office', 'Maine: six weeks after the Governor changes, the read stops with a message that says why')
    finally:
        t.today = last
    t.expect(within, "Maine: until then it still reads Mills's orders")


# ───────────────────────────── Maryland ─────────────────────────────
def _md_item(title, media, when, desc=''):
    """One row of the Governor's list as the Drupal page builds it: an eyebrow, the title link to the PDF (the title, a divider and "PDF 182.1 KB" in one heading), the date, and a description that is empty on nearly every row."""
    return ('          <li class="maryland-listing-item">\n\n<article data-component-id="maryland:listing_page_item" class="maryland-listing-item__container maryland-listing-item__" id="listing-item" aria-labelledby="listing-item-title">\n'
            '  <div class="maryland-listing-item__content">\n                        <div class="maryland-listing-item__eyebrow">\n              Executive Order\n  \n        </div>\n              \n'
            f'    <a class="maryland-listing-item__title" href="/media/{media}">\n      <h3 id="listing-item-title"><span class="maryland-link__document-title">{title}</span>\n'
            '          <span class="maryland-link__document-divider"> - </span>\n          <span class="maryland-link__document-format-size">PDF 182.1 KB</span></h3>\n'
            '          <span aria-label="(download link)">\n      <svg aria-hidden="true" xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 -960 960 960"><path d="M480-313Z"></path></svg>\n    </span>\n  \n    </a>\n    \n\n    \n'
            f'          <div class="maryland-listing-item__date">{when}\n</div>\n    \n    <div class="maryland-listing-item__description">\n          {desc}\n      </div>\n  </div>\n</article>\n</li>\n')


def _md_page(items, first, last, total):
    """A page of the list: the filter form, the "Displaying 1 - 50 of 118 results." line, the results, and the site's footer (which has list items of its own)."""
    return ('<html><body><main><form class="views-exposed-form maryland-listing__form" action="/official-actions/executive-orders" method="get"><input type="text" name="keys" /></form>\n'
            f'      <header>\n      <div class="maryland-listing__list-summary" role="status" aria-live="polite" aria-atomic="true">\n<p>Displaying {first} - {last} of {total} results.</p>\n</div>\n    </header>\n'
            '  <h2 class="usa-sr-only">Results</h2>\n  <div>\n  <ul class="maryland-listing__list">\n' + ''.join(items) + '  </ul></div></main>'
            '<footer><ul><li><a href="https://gocpp.maryland.gov/">Report Human Trafficking</a></li></ul></footer></body></html>')


def _md_site(rows, per_page=5):
    """The whole list, canned: `rows` are (title, media id, date) newest first, cut into pages of `per_page` with the summary line the real list gives each."""
    site = _Site()
    for n in range(max(1, -(-len(rows) // per_page))):
        chunk = rows[n * per_page:(n + 1) * per_page]
        site.pages[Maryland.LIST.format(n)] = _md_page([_md_item(*r) for r in chunk], n * per_page + 1, n * per_page + len(chunk), len(rows))
    return site


class _md_fetch:
    """Just enough of a Fetcher for a test that calls the reader's `list` itself."""
    def __init__(self, site):
        self.site = site

    def fresh(self, url):
        return self.site(url).decode('utf-8')


_md_ai = 'Catalyzing the Responsible and Productive Use of Artificial Intelligence in Maryland State Government (EO# 01.01.2024.02)'
_md_rows = [('EO 01.01.2026.22 Renewal of Executive Order 01.01.2026.19 - Declaration of a State of Emergency', 1148, 'November 12, 2026'),
            ('EO 01.01.2026.21 - Maryland Maritime Task Force Accessible ', 1141, 'October 21, 2026', '<p>EO 01.01.2026.21 &mdash; Maryland Maritime Task Force Accessible&nbsp;</p>'),
            ('EO 01.01.2026.16_Responsible Data Center Development in Maryland-Protecting Ratepayers. Empowering Communities, and Ensuring Transparency and Accountability', 1083, 'September 23, 2026'),
            ('EO 01.01.2026.12 &ndash;&nbsp;Declaration of a State of Preparedness - Extreme Heat Event', 989, 'June 30, 2026'),
            ('EO 01.01.2026.10 &ndash;&nbsp;Use of In-State Wood for Publicly Funded State Construction (EO 01.01.2026.10)', 920, 'June 1, 2026'),
            ('Rescission of Executive Order 01.01.2026.07 Declaration of a State of Preparedness (EO# 01.01.2026.08)', 374, 'March 17, 2026'),
            ('Declaration of a State of Preparedness - Winter Storm (EO# 01.01.2026.04)', 781, 'February 21, 2026'),
            ('Declaration of a State of Preparedness (EO# 01.01.2026.04)', 376, 'February 21, 2026'),
            ('Renewal of EO 12 State of Emergency (EO# 01.01.2025.13)', 395, 'June 13, 2025'),
            ('Executive Clemency - Full Pardons of Certain Convictions for Cannabis Possession', 744, 'June 17, 2024'),
            ('Procurement Guidelines: Authorizing Project Labor Agreements for Large-Scale Public Work Contracts (Clean Copy)', 836, 'May 31, 2024'),
            ('Procurement Guidelines: Authorizing Project Labor Agreements for Large-Scale Public Work Contracts', 837, 'May 31, 2024'),
            (_md_ai, 741, 'January 8, 2024'),
            ('Judicial Nominating Commissions (EO# 01.01.2023.04)', 739, 'October 5, 2023'),
            ('Judicial Nominating Commissions (EO# 01.01.2023.04)', 870, 'March 7, 2023'),
            ("Governor's Commission on South Asian American Affairs (EO# 01.01.2012.17)", 324, 'August 29, 2012')]


def test_maryland(t):
    site = _md_site(_md_rows)
    rec, rows = t.read('MD', site)
    t.expect(rec['orders'] == 12 and rec['from'] == '2023-03-07' and rec['latest'] == {'number': None, 'date': '2026-11-12'} and rec['judged'] == 'title' and len(site.hits) == 4,
             'Maryland: the list is read page by page (four pages of five rows here) until the summary line says it is done, an order is counted once, one signed before 2019 is not read, and the record says the orders are judged by title')
    t.expect([r['id'] for r in rows] == ['eo-md-01.01.2024.02'] and rows[0]['mentions'] is None and rows[0]['inTitle'] is True and rows[0]['what'].endswith(TITLE_ONLY), 'Maryland: an order whose title names AI is listed with no count of mentions, and its row says it was judged by its title alone')
    t.expect(rows[0]['title'] == 'Executive Order 01.01.2024.02: Catalyzing the Responsible and Productive Use of Artificial Intelligence in Maryland State Government' and rows[0]['url'] == 'https://governor.maryland.gov/media/741'
             and rows[0]['what'].startswith("On the Governor's list of executive orders, dated January 8, 2024.") and rows[0]['outcome'] == NO_STATUS and rows[0]['body'] == 'Governor of Maryland',
             'Maryland: the row is titled with the order\'s number and the state\'s own title (the number taken out of the title where the state put it), links the PDF, and says which date the list gives')
    t.expect(states_problems([rec], rows, t.rule) == [], 'Maryland: the record and rows pass the checks')
    t.expect(t.read('MD', _md_site(_md_rows), old=(rec, rows)) == (rec, rows), 'Maryland: reading again gives the same record and rows (nothing is kept between reads)')
    # the numbers: each form the real list uses
    md = Maryland()
    got = {s['media']: s for s in md.items(_md_page([_md_item(*r) for r in _md_rows], 1, len(_md_rows), len(_md_rows)))}
    t.expect([(got[m]['number'], got[m]['title']) for m in (1148, 1141, 1083)] == [('01.01.2026.22', 'Renewal of Executive Order 01.01.2026.19 - Declaration of a State of Emergency'), ('01.01.2026.21', 'Maryland Maritime Task Force Accessible'),
                                                                                    ('01.01.2026.16', 'Responsible Data Center Development in Maryland-Protecting Ratepayers. Empowering Communities, and Ensuring Transparency and Accountability')],
             'Maryland: a number at the start is the order\'s own whether a space, " - " or an underscore follows it, and a number the title names later (the order it renews) is not')
    t.expect([(got[m]['number'], got[m]['title']) for m in (989, 920)] == [('01.01.2026.12', 'Declaration of a State of Preparedness - Extreme Heat Event'), ('01.01.2026.10', 'Use of In-State Wood for Publicly Funded State Construction')],
             'Maryland: an en dash and a no-break space after the number are taken out with it, and a number given both at the start and (without "#") at the end is one number')
    t.expect([(got[m]['number'], got[m]['title']) for m in (374, 395)] == [('01.01.2026.08', 'Rescission of Executive Order 01.01.2026.07 Declaration of a State of Preparedness'), ('01.01.2025.13', 'Renewal of EO 12 State of Emergency')],
             'Maryland: a number at the end, "(EO# 01.01.2026.08)", is the order\'s own, and the order a title rescinds (or "EO 12") is not')
    t.expect(got[744]['number'] is None and got[744]['title'].startswith('Executive Clemency') and got[836]['number'] is None, 'Maryland: a row with no number at all (a clemency order, the procurement order of 2024) is an order with no number')
    # one order, listed more than once
    stubs = {(s['number'], s['media']): s for s in md.list(_md_fetch(site), t.today)}
    t.expect(('01.01.2023.04', 870) in stubs and ('01.01.2023.04', 739) not in stubs and stubs[('01.01.2023.04', 870)]['date'] == '2023-03-07', 'Maryland: an order listed twice (Judicial Nominating Commissions was) is one order, with the first date it was listed')
    t.expect(('01.01.2026.04', 781) in stubs and ('01.01.2026.04', 376) not in stubs, 'Maryland: two files of one order listed on one day keep the fuller title ("... - Winter Storm")')
    t.expect((None, 837) in stubs and (None, 836) not in stubs and (None, 744) in stubs, 'Maryland: an unnumbered row\'s "(Clean Copy)" is a second file of the same order, and counts once')
    # an unnumbered order can be about AI too: its id is its file's
    rec2, rows2 = t.read('MD', _md_site([('Responsible Use of AI in Schools', 1200, 'December 1, 2026')] + _md_rows))
    t.expect([r['id'] for r in rows2] == ['eo-md-media-1200', 'eo-md-01.01.2024.02'] and rows2[0]['title'] == 'Responsible Use of AI in Schools' and states_problems([rec2], rows2, t.rule) == [] and rec2['latest']['date'] == '2026-12-01',
             'Maryland: an unnumbered order that names AI is listed under its file\'s id, titled as the state titles it, and the newest order is still the newest by date')
    # what stops the read
    one = lambda title, when='January 7, 2026': _Site({Maryland.LIST.format(0): _md_page([_md_item(title, 1, when)], 1, 1, 1)})
    t.raises(lambda: t.read('MD', one('EO 01.01.2026.01 - A (EO# 01.01.2026.02)')), 'two order numbers', 'Maryland: a title with two different numbers of its own stops the read')
    t.raises(lambda: t.read('MD', one('Renewal of Executive Order 01.01.2024.09')), 'a place this does not read', 'Maryland: a title that names an order number but gives none of its own where this looks stops the read')
    t.raises(lambda: t.read('MD', one('EO-12 A new kind of title')), 'a place this does not read', 'Maryland: a title with "EO" and no number this reads stops the read')
    t.raises(lambda: t.read('MD', one('A (EO# 01.01.2026.02)', 'sometime in January')), 'not a date', 'Maryland: a date that is not a date stops the read')
    t.raises(lambda: t.read('MD', _Site({Maryland.LIST.format(0): _md_page([_md_item('A (EO# 01.01.2026.02)', 1, 'January 7, 2026').replace('Executive Order', 'Proclamation', 1)], 1, 1, 1)})), 'not marked as an executive order', 'Maryland: a row that is not marked as an executive order stops the read')
    t.raises(lambda: t.read('MD', _Site({Maryland.LIST.format(0): _md_page([_md_item('A (EO# 01.01.2026.02)', 1, 'January 7, 2026').replace('href="/media/1"', 'href="/files/1"')], 1, 1, 1)})), 'no link', 'Maryland: a row whose title does not link a /media file stops the read')
    t.raises(lambda: t.read('MD', _Site({Maryland.LIST.format(0): '<html><body><p>Maintenance</p></body></html>'})), 'Displaying', 'Maryland: a page without the "Displaying ... results" line stops the read')
    t.raises(lambda: t.read('MD', _Site({Maryland.LIST.format(0): _md_page([], 1, 0, 0)})), 'no executive order since 2019', 'Maryland: a list with no rows stops the read')
    short = _md_site(_md_rows)
    short.pages[Maryland.LIST.format(1)] = short.pages[Maryland.LIST.format(1)].replace(_md_item(*_md_rows[5]), '')
    t.raises(lambda: t.read('MD', short), 'holds 4 rows', 'Maryland: a page that holds fewer rows than its summary line says (a markup change, or a row that went missing) stops the read')
    grew = _md_site(_md_rows)
    grew.pages[Maryland.LIST.format(1)] = grew.pages[Maryland.LIST.format(1)].replace('of 16 results', 'of 17 results')
    t.raises(lambda: t.read('MD', grew), 'changed while it was read', 'Maryland: a total that changes between two pages (an order was added while the list was read) stops the read')
    t.raises(lambda: t.read('MD', _Site({Maryland.LIST.format(0): _md_page([_md_item('A (EO# 01.01.2026.02)', 1, 'January 7, 2026')], 2, 2, 2)})), 'holds 1 rows', 'Maryland: a first page that does not start at the first row stops the read')
    max_pages = Maryland.MAX_PAGES
    Maryland.MAX_PAGES = 2
    try:
        t.raises(lambda: t.read('MD', _md_site(_md_rows)), 'more than 2 pages', 'Maryland: more pages than this expects stops the read')
    finally:
        Maryland.MAX_PAGES = max_pages
    t.raises(lambda: t.read('MD', _md_site([('Old order (EO# 01.01.2012.01)', 1, 'August 29, 2012')])), 'no executive order since 2019', 'Maryland: a list with nothing since 2019 stops the read')
    t.expect(any('title does not start' in p for p in states_problems([rec], [dict(rows[0], title='Catalyzing the Responsible Use of Artificial Intelligence')], t.rule)), 'Maryland: a row whose title does not start with its number fails the checks')


# ───────────────────────────── Michigan ─────────────────────────────
def _mi_props(**over):
    """The settings the list page carries for its search, as the real page prints them (made-up identifiers, so that a reader that wrote the real ones down would fail)."""
    p = {'endpoint': '/whitmer/sxa/search/results/', 'v': '{AAAAAAAA-0000-4000-8000-000000000001}', 's': '{BBBBBBBB-0000-4000-8000-000000000002}|{CCCCCCCC-0000-4000-8000-000000000003}', 'l': '', 'p': 10,
         'defaultSortOrder': 'Article Date,Descending', 'sig': '', 'itemid': '{DDDDDDDD-0000-4000-8000-000000000004}', 'autoFireSearch': True}
    p.update(over)
    return p


def _mi_shell(props):
    """The list page: an empty shell whose components carry data-properties (single quotes round JSON, entity-escaped for the results, raw for the search box), the search's among others."""
    esc = lambda p: json.dumps(p, separators=(',', ':')).replace('"', '&quot;')
    box = {'endpoint': props['endpoint'], 'suggestionEndpoint': '/whitmer/sxa/search/suggestions/', 'suggestionsMode': 'ShowSearchResults', 'resultPage': '', 'targetSignature': '', 'v': '', 's': props['s'],
           'p': 10, 'l': '', 'languageSource': 'SearchResultsLanguage', 'searchResultsSignature': '', 'itemid': props['itemid'], 'minSuggestionsTriggerCharacterCount': 2}
    return ('<html><body><div class="component navigation" data-properties="' + esc({'easing': 'swing', 'speed': 500, 'expandOnHover': False, 'expandedByDefault': False}) + '"></div>'
            '<div class="component search-box news-listing__search-box" data-properties=\'' + json.dumps(box, separators=(',', ':')) + '\'><div class="component-content"></div></div>'
            '<div class="component search-results-count" data-properties=\'' + esc({'targetSignature': ''}) + '\'><div class="component-content"><div class="results-count">{count} News items </div></div></div>'
            '<div class="component search-results component__section component__section-latest-news-content" data-class-variant="component__section-latest-news-content" data-properties=\''
            + esc(props) + '\'><div class="container"><div class="component-content"><div class="no-results" style="display: none">No results</div></div></div></div>'
            '<div class="component load-more component__section" data-properties=\'' + esc({'searchResultsSignature': ''}) + '\'></div></body></html>')


def _mi_entry(title, when, iso, paragraphs=None, slug='item', rid=None):
    """One item of the list. `title` as the list prints it (entities and all), `when` the date it shows, `iso` the date in its address (one order's differs), `paragraphs` the order's text
    (None for a directive, whose page is not canned: a reader that asked for it would get a 404)."""
    return {'title': title, 'when': when, 'paragraphs': paragraphs, 'url': f'/whitmer/news/state-orders-and-directives/{iso[:4]}/{iso[5:7]}/{iso[8:]}/{slug}', 'id': rid or f'id-{slug}'}


def _mi_result(e):
    html = ('<div class="com-wrapper search-results__section">\r\n<div class="row">\r\n    <div class="col-12 col-md-8">\r\n        <div class="search-results__section-content">\r\n'
            f'            <a href={e["url"]}>\r\n                            <h3>{e["title"]}</h3>\r\n                        </a>\r\n                        \r\n'
            f'            <strong class="upcoming-event-location" style="display:none;"> {e["when"]}\r\n             </strong>\r\n                \r\n        </div>\r\n    </div>\r\n    \r\n</div>\r\n</div>\r\n')
    return {'Id': e['id'], 'Language': 'en', 'Path': '/sitecore/content/Websites/Whitmer/Home' + e['url'][len('/whitmer'):], 'Url': e['url'], 'Name': None, 'Html': html}


def _mi_order_page(title, when, paragraphs, menu_ai=12, related_ai=12, container='news-item__section-content', ends=True, h1=None):
    """An order's page as the site builds it: a menu, the title in an <h1>, the displayed date, the order's text in news-item__section-content, a block of tags, a contact block, and a footer of
    "Related News". The menu and the footer name AI (12 times each by default), as a real one could, so a reader that counted more than the order's own text would list every order. `ends=False`
    leaves out the tags, the contact block and the footer, so that nothing marks where the order ends."""
    text = ''.join(f'<p>{x}</p>\n<p>&nbsp;</p>\n' for x in paragraphs) + '<p>Click to view the full PDF of the&nbsp;<a href="/whitmer/-/media/Project/Websites/Whitmer/Documents/Exec-Orders/EO.pdf?rev=1&amp;hash=2">executive order</a>.</p>'
    related = ''.join('<div class="com-wrapper"><div class="row"><div class="col-12 col-md-8"><div class="related-content__section-content"><a href="/whitmer/news/proclamations/x"><h3>AI Awareness Week</h3></a><p></p></div></div></div></div>'
                      for _ in range(related_ai))
    after = ('<div class="news-item__section-tags"><a href="/whitmer/news/state-orders-and-directives#ordertype=c541e150185740f685558d7d1d23255f Executive Orders" class="solid-button">Executive Orders</a></div></div>'
             '<div class="col-12 col-md-4 order-0 order-md-1"><div><p class="news-item__section-header">Author:</p><div class="news-item__section-meta"><p class="news-item__section-author">Executive Office of the Governor</p></div></div></div>'
             if ends else '</div>')
    footer = ('<section class="component component-wrapper section__pagefooter"><div class="container"><div class="component content component__section related-content__section related-content__section-dynamic-news">'
              '<div class="component-content"><div class="container"><div class="row"><div class="col"><h2 class="content-title">Related News</h2></div></div>' + related + '</div></div></div></div></section>') if ends else ''
    return ('<html><head><title>' + title + '</title></head><body><div class="component navigation col-12 d-none d-md-block navigation-main"><div class="main-nav"><a href="/whitmer/news">News</a> ' + 'AI ' * menu_ai + '</div></div>'
            '<section class="component component-wrapper section__pageheader"><div class="component content component__section"><div class="component-content"><div class="com-wrapper"><div class="container"><div class="row">'
            f'<div class="col-12 col-md-10"><div class="title__content"><h1 >{h1 or title}</h1></div></div></div></div></div></div></div></section>'
            '<section class="component component-wrapper section__pagebody" id="pagebody"><div class="component content component__section news-item__section"><div class="component-content"><div class="com-wrapper"><div class="container">'
            f'<div class="row"><div class="col-12 col-md-10 col-lg-8"><div class="news-item__section-date"><p >{when} </p></div></div></div>'
            '<div class="row"><div class="col-12 col-md-8 order-1 order-md-0"><div class="row"><div class="col"></div></div>'
            f'<div class="row"><div class="col"><div class="{container}">{text}</div></div></div><div class="row"><div class="col"></div></div>{after}</div></div></div></div></div></section>'
            + footer + '</body></html>')


def _mi_site(entries, props=None):
    """The whole site, canned: the list page, the search (paged as the reader pages it), and each order's page."""
    props = props or _mi_props()
    site = _Site({Michigan.LIST: _mi_shell(props)})
    results = [_mi_result(e) for e in entries]
    for offset in range(0, max(len(results), 1), Michigan.PAGE):
        site.pages[Michigan().search_url(props, offset)] = json.dumps({'TotalTime': 275, 'QueryTime': 142, 'Signature': '', 'Index': 'sitecore_sxa_web_index', 'Count': len(results),
                                                                        'Results': results[offset:offset + Michigan.PAGE]})
    for e in entries:
        if e['paragraphs'] is not None:
            site.pages[Michigan.HOST + e['url']] = _mi_order_page(e['title'], e['when'], e['paragraphs'])
    return site


def test_michigan(t):
    plain, ten, nine = [FILL * 2], [FILL, 'AI ' * 10], [FILL, 'AI ' * 9]
    e = _mi_entry
    ai_title = e('Executive Order 2026-14: Artificial Intelligence in State Government', 'July 09, 2026', '2026-07-12', [FILL, 'AI ' * 3], 'executive-order-2026-14-ai')
    entries = [
        e('EXECUTIVE ORDER No. 2026-15 Declaration of State of Energy Emergency', 'October 12, 2026', '2026-10-12', plain, 'executive-order-no-2026-15-declaration-of-state-of-energy-emergency'),
        e('Executive Directive 2026-4: Protecting Reproductive Health Data', 'November 05, 2026', '2026-11-05', None, 'executive-directive-2026-4-state-department-directors-and-autonomous-agency-heads'),
        ai_title,
        e('EXECUTIVE ORDER No. 2026-13 Gun Violence Prevention Task Force Department of Health and Human Services', 'June 04, 2026', '2026-06-04', ten, 'gun-violence-prevention'),
        e('Executive Order 2026-12: Every Child Reads Champions Council', 'May 28, 2026', '2026-05-28', nine, 'executive-order-2026-12-every-child-reads-champions-council'),
        e('Executive Directive 2019 - 17', 'February 21, 2020', '2020-02-21', None, 'executive-directive-2019-17'),
        e('Executive Order 2020-184: Use of Artificial Intelligence by Employers - RESCINDED', 'September 25, 2020', '2020-09-25', plain, 'executive-order-2020-184'),
        e('Executive Order 2019-1: Declaration of State of Emergency', 'January 28, 2019', '2019-01-28', plain, 'executive-order-2019-1-declaration-of-state-of-emergency'),
        e('Executive Order 2019-07', 'March 01, 2019', '2019-03-01', plain, 'executive-order-2019-7'),
        e('Executive Order 2019-01 - Declaration of State of Emergency', 'January 01, 2019', '2019-01-01', plain, 'executive-order-2019-1'),
    ]
    mi = Michigan()

    # ---- the titles, in the spellings of the real list
    forms = {'Executive Order 2022-11: Michigan Center for Data and Analytics': ('order', '2022-11', 'Michigan Center for Data and Analytics', False),
             'EXECUTIVE ORDER No. 2026-13 Gun Violence Prevention Task Force': ('order', '2026-13', 'Gun Violence Prevention Task Force', False),
             'EXECUTIVE ORDER No 2026-11 Declaration of State of Emergency': ('order', '2026-11', 'Declaration of State of Emergency', False),
             'Executive Order 2019-04 - Declaration of State of Emergency': ('order', '2019-4', 'Declaration of State of Emergency', False),
             'Executive Order 2021-4 Task Force on Forensic Science': ('order', '2021-4', 'Task Force on Forensic Science', False),
             'Executive Order 2019-07': ('order', '2019-7', '', False),
             'Executive Order No. 2021-14: Department of Health and Human Services Executive Reorganization': ('order', '2021-14', 'Department of Health and Human Services Executive Reorganization', False),
             "Executive Order 2020-184: Safeguards to protect Michigan's workers from COVID-19 - RESCINDED": ('order', '2020-184', "Safeguards to protect Michigan's workers from COVID-19", True),
             'EXECUTIVE DIRECTIVE  No. 2026-1 Establishing the Michigan Geologic Hydrogen Exploration and Preparedness Initiative': ('directive', '2026-1', 'Establishing the Michigan Geologic Hydrogen Exploration and Preparedness Initiative', False),
             'Executive Directive 2019 - 17': ('directive', '2019-17', '', False)}
    wrong = [k for k, v in forms.items() if mi.parse_title(k) != v]
    t.expect(not wrong and mi.parse_title('Proclamation 2026-1: Something') is None, f'Michigan: every spelling of a title is read the same way (number without its zero, no separator, the RESCINDED mark apart) {wrong[:1]}')

    # ---- a first read
    site = _mi_site(entries)
    rec, rows = t.read('MI', site)
    t.expect(rec['orders'] == 7 and rec['latest'] == {'number': '2026-15', 'date': '2026-10-12'} and rec['from'] == '2019-01-28' and rec['judged'] == 'text' and rec['unit'] == 'orders',
             'Michigan: the orders are counted without the directives, EO 2019-1 listed twice counts once (with its later date, not the placeholder), and the newest is by number')
    t.expect([r['id'] for r in rows] == ['eo-mi-2026-14', 'eo-mi-2026-13', 'eo-mi-2020-184'], 'Michigan: an order whose title names AI and an order whose text names it 10 times are listed; 9 mentions and none are not')
    t.expect(rows[0]['inTitle'] is True and rows[0]['mentions'] == t.rule.mentions('\n'.join([FILL, 'AI ' * 3])) and rows[1]['inTitle'] is False and rows[1]['mentions'] == t.rule.mentions('\n'.join(ten)),
             "Michigan: the mentions are those of the order's own text: the menu's and the footer's 24 are not counted, nor is the Click-to-view line")
    t.expect(rows[0]['title'] == 'Executive Order 2026-14: Artificial Intelligence in State Government' and rows[0]['date'] == '2026-07-09' and rows[0]['url'].endswith('/2026/07/12/executive-order-2026-14-ai'),
             "Michigan: the date is the one the list shows, not the one in the address, and the row links the order's page")
    t.expect(rows[1]['title'] == 'Executive Order 2026-13: Gun Violence Prevention Task Force Department of Health and Human Services' and rows[1]['outcome'] == NO_STATUS and rows[1]['body'] == 'Governor of Michigan',
             'Michigan: a title with no colon after its number gives the number and the title; no status is published')
    t.expect(rows[2]['title'] == 'Executive Order 2020-184: Use of Artificial Intelligence by Employers' and rows[2]['outcome'].startswith('Rescinded'),
             "Michigan: the state's RESCINDED mark is the row's status, and is not part of its title")
    t.expect(len(site.hits) == 2 + 7 and site.hits[0] == Michigan.LIST and 'sxa/search/results' in site.hits[1] and 'p=50' in site.hits[1] and 'e=0' in site.hits[1] and not site.asked('executive-directive'),
             "Michigan: a first read asks for the list page, the search, and the page of each order, and never a directive's")
    t.expect(states_problems([rec], rows, t.rule) == [], 'Michigan: the record and rows pass the checks')

    class Spy:                                                  # what list() is handed, with the pause the core starts from
        pause = 1.5

        def __init__(self, site):
            self.site = site

        def fresh(self, url):
            return self.site(url).decode('utf-8')
    spy = Spy(_mi_site(entries))
    mi.list(spy, t.today)
    t.expect(spy.pause == Michigan.PAUSE and Michigan.PAUSE > 1.5, 'Michigan: the reader asks for a longer pause between requests than the core does, because michigan.gov stalls a client that asks quickly')

    # ---- the search's identifiers come from the page
    other = _mi_props(s='{EEEEEEEE-1111-4111-8111-111111111111}|{FFFFFFFF-2222-4222-8222-222222222222}', v='{99999999-3333-4333-8333-333333333333}', itemid='{77777777-4444-4444-8444-444444444444}')
    site2 = _mi_site(entries, other)
    t.read('MI', site2)
    t.expect(all(urllib.parse.urlencode({k: other[k]}) in site2.hits[1] for k in ('s', 'v', 'itemid')), 'Michigan: the search is asked with the identifiers the list page carries, whatever they are (a changed site is followed)')

    # ---- a later read: the list and the new orders only; a status change shows at once
    new = e('Executive Order 2026-16: Generative AI Procurement', 'December 01, 2026', '2026-12-01', plain, 'executive-order-2026-16')
    later = [new, e('Executive Directive 2026-5: Something', 'December 02, 2026', '2026-12-02', None, 'executive-directive-2026-5')] + [dict(x, title=x['title'] + ' - RESCINDED') if x is ai_title else x for x in entries]
    site3 = _mi_site(later)
    rec2, rows2 = t.read('MI', site3, old=(rec, rows))
    t.expect(len(site3.hits) == 3 and len(site3.asked('2026-16')) == 1 and rec2['orders'] == 8 and rec2['latest'] == {'number': '2026-16', 'date': '2026-12-01'} and rec2['from'] == rec['from'],
             "Michigan: a second read asks for the list and only the new order's page, and moves `latest` on")
    t.expect([r['id'] for r in rows2] == ['eo-mi-2026-16', 'eo-mi-2026-14', 'eo-mi-2026-13', 'eo-mi-2020-184'] and rows2[3] == rows[2] and rows2[2] == rows[1],
             'Michigan: the rows of the orders already read are kept, with the judgement they were given')
    t.expect(rows2[1]['outcome'].startswith('Rescinded') and rows2[1]['title'] == rows[0]['title'] and rows2[1]['mentions'] == rows[0]['mentions'],
             "Michigan: a kept row takes the list's status as of today (a mark added later) and keeps its count")
    t.expect(rows2[0]['inTitle'] is True and rows2[0]['mentions'] == 0 and states_problems([rec2], rows2, t.rule) == [], 'Michigan: an order listed by its title alone has a count of 0 and passes the checks')
    late_one = e('Executive Order 2026-11: Declaration of State of Emergency', 'May 10, 2026', '2026-05-10', plain, 'executive-order-no-2026-11')
    site4 = _mi_site([late_one] + later)
    rec3, rows3 = t.read('MI', site4, old=(rec2, rows2))
    t.expect(rec3['orders'] == 9 and len(site4.hits) == 2 + 9 and rows3 == rows2, 'Michigan: an order that appears below the newest one read (a number the list had missed) makes the read start again from the first order')

    # ---- the search in pages
    saved = Michigan.PAGE
    Michigan.PAGE = 3
    try:
        paged = _mi_site(entries)
        recp, rowsp = t.read('MI', paged)
        t.expect(len(paged.asked('sxa/search')) == 4 and recp['orders'] == 7 and rowsp == rows, 'Michigan: the search is read page by page until its count is reached')
        overlap = _mi_site(entries)
        first = json.loads(overlap.pages[Michigan().search_url(_mi_props(), 0)])['Results']
        k = Michigan().search_url(_mi_props(), 3)
        d = json.loads(overlap.pages[k])
        d['Results'] = [first[-1]] + d['Results'][:2]
        overlap.pages[k] = json.dumps(d)
        t.raises(lambda: t.read('MI', overlap), 'different ones', 'Michigan: a page that repeats an item (so another is missing) stops the read')
    finally:
        Michigan.PAGE = saved

    # ---- what stops the read
    def search_with(edit, offset=0):
        site = _mi_site(entries)
        k = Michigan().search_url(_mi_props(), offset)
        d = json.loads(site.pages[k])
        edit(d)
        site.pages[k] = json.dumps(d)
        return site
    t.raises(lambda: t.read('MI', _Site({Michigan.LIST: '<html><body>nothing</body></html>'})), 'no search component', 'Michigan: a list page with no search component stops the read')
    t.raises(lambda: t.read('MI', _mi_site(entries, _mi_props(itemid=''))), 'no search component', 'Michigan: a results component with no itemid is not the one (the search box, which has an empty v, is not either), so the read stops')
    t.raises(lambda: t.read('MI', _mi_site(entries, _mi_props(endpoint='https://example.org/sxa/search/results/'))), 'not on', 'Michigan: a search component that points at another site stops the read')
    t.raises(lambda: t.read('MI', _Site({Michigan.LIST: _mi_shell(_mi_props()), Michigan().search_url(_mi_props(), 0): '<html>blocked</html>'})), 'did not send JSON', 'Michigan: a search that does not send JSON stops the read')
    t.raises(lambda: t.read('MI', search_with(lambda d: d.update(Count=0, Results=[]))), 'counts no items', 'Michigan: a search that counts nothing stops the read')
    t.raises(lambda: t.read('MI', search_with(lambda d: d.pop('Results'))), 'did not send a list', 'Michigan: a search with no list of items stops the read')
    short = search_with(lambda d: d.update(Count=11))
    short.pages[Michigan().search_url(_mi_props(), 10)] = json.dumps({'Count': 11, 'Results': []})
    t.raises(lambda: t.read('MI', short), 'but sent none', 'Michigan: a search that counts more items than it sends, and then sends none, stops the read')
    t.raises(lambda: t.read('MI', _mi_site([e('Proclamation 2026-1: Something', 'May 01, 2026', '2026-05-01', plain, 'p')] + entries)), 'followed by its number', 'Michigan: an item whose title is neither an order nor a directive stops the read')
    t.raises(lambda: t.read('MI', _mi_site([e('Executive Order 2026-17: Something', 'Sometime in May', '2026-05-01', plain, 'p')] + entries)), 'no date', 'Michigan: an item whose date is not a date stops the read')
    t.raises(lambda: t.read('MI', _mi_site([dict(e('Executive Order 2026-17: Something', 'May 01, 2026', '2026-05-01', plain, 'p'), url='/elsewhere/x')] + entries)), 'not a page under', "Michigan: an item that is not under the orders' folder stops the read")
    t.raises(lambda: t.read('MI', _mi_site([x for x in entries if 'Directive' in x['title']])), 'no executive order', 'Michigan: a list of directives alone stops the read')
    t.raises(lambda: t.read('MI', _mi_site([e('Executive Order 2026-14: Something else', 'July 10, 2026', '2026-07-10', plain, 'other')] + entries)), 'more than one executive order numbered 2026-14',
             'Michigan: two orders with one number that are not the same order stop the read')
    one = e('Executive Order 2026-18: Something', 'May 01, 2026', '2026-05-01', plain, 'one')

    def spoiled(**kw):
        site = _mi_site([one])
        site.pages[Michigan.HOST + one['url']] = _mi_order_page(one['title'], one['when'], plain, **kw)
        return site
    t.expect(t.read('MI', spoiled())[0]['orders'] == 1, 'Michigan: the canned order page that the next checks spoil is readable as it is')
    t.raises(lambda: t.read('MI', spoiled(container='news-item__section-text')), 'news-item__section-content', 'Michigan: an order page with no text container stops the read')
    t.raises(lambda: t.read('MI', spoiled(ends=False)), 'where the order ends', 'Michigan: an order page with no tags, contact block or footer after the text stops the read')
    t.raises(lambda: t.read('MI', spoiled(h1='Executive Order 2026-19: Another order')), 'another order', 'Michigan: an order page headed as another order stops the read')
    t.raises(lambda: t.read('MI', _mi_site([dict(one, paragraphs=['Click to view the full PDF.'])])), 'characters of text', 'Michigan: an order page with almost no text (only a PDF) stops the read')


# ───────────────────────────── New Jersey ─────────────────────────────
def _nj_card(folder, slug, name, years, href=None):
    """One Governor's card on the Infobank's front page."""
    href = href or f'/infobank/eo/{folder}{slug}/approved/eo_archive.shtml'
    return ('<div class="col-lg-3 col-md-4 col-sm-6 col-6 eo-border">\n<div class="card border-0" style="max-width: 295px;">\n'
            f'<div class="col-sm-12"><a href="{href}"><img class="rounded-circle" src="/infobank/eo/assets/slices/{folder}_x.jpg" alt="{name}" width="111" height="111"></a></div>\n'
            f'<div class="photo-name col-sm-12">{name}</div>\n<div class="photo-date col-sm-12">{years}</div>\n</div>\n</div>\n')


def _nj_landing(extra=(), cards=None):
    """The front page: the cards (the two Governors from 2019, then the older ones, which link index.shtml), template code in comments, and a footer that links every Governor again."""
    cards = _nj_card('057', 'sherrill', 'Mikie Sherrill', '2026 -') + _nj_card('056', 'murphy', 'Phil Murphy', '2018 - 2026') if cards is None else cards
    return ('<html><body><main><!--\n<iw_if expr="x"><a href="/infobank/eo/099ghost/approved/eo_archive.shtml">template code</a></iw_if>\n-->'
            '<p class="lead"><div class="row text-center">\n' + ''.join(extra) + cards + _nj_card('055', 'christie', 'Chris Christie', '2010 - 2018', '/infobank/eo/055christie/index.shtml') + '</div></p></main>'
            '<footer><ul class="footer-links"><li><a href="/infobank/eo/057sherrill/approved/eo_archive.shtml">Mikie Sherrill (2026 - )</a></li><li><a href="/infobank/eo/056murphy/approved/eo_archive.shtml">Phil Murphy (2018 - 2026)</a></li>'
            '<li><a href="/infobank/eo/055christie/">Chris Christie (2010 - 2018)</a></li><li><a href="/infobank/eo/054corzine">Jon S. Corzine (2006 - 2010)</a></li></ul></footer></body></html>')


def _nj_row(folder, number, desc, when, href=None, shown=None, marker='<!--  Skipped --><!-- FLAG = 1 -->'):
    """One row as the Infobank writes it: a comment, then the number as a link to the PDF, the description and the date."""
    href = href or f'/infobank/eo/{folder}/pdf/EO-{number}.pdf'
    return (f'\t\t\t\t{marker}\n\t\t\t<tr>\n\t\t\t\t<td align="center" valign="top"><a href="{href}" target="_blank">{shown or number}</a></td>\n'
            f'\t\t\t\t<td align="left" valign="top">{desc}</td>\n\t\t\t\t<td align="center" valign="top">{when}</td>\n\t\t\t</tr>\n')


def _nj_page(rows, head='<th>Number</th>\n\t\t\t\t\t<th>Description</th>\n\t\t\t\t\t<th>Date Issued</th>\t\t\t\t'):
    return ('<html><head><title>Executive Orders | </title></head><body><main><div class="row">\n'
            '\t\t\t\t\t<table id="eo" class="table table-striped table-bordered" style="width: 100%;">\n\t\t\t\t\t<thead>\n\t\t\t\t\t<tr>\n\t\t\t\t\t' + head + '\n\t\t\t\t\t</tr>\n\t\t\t\t\t</thead>\n\t\t\t\t\t<tbody>\n'
            + ''.join(rows) + '\t\t\t\t\t</tbody>\n\t\t\t\t\t</table> \n</div></main></body></html>')


def _nj_ai():
    """The real description of Murphy's Executive Order 346, with the curly quotes the state typed."""
    lq, rq = chr(0x201c), chr(0x201d)
    return (f'Governor Murphy Signs Executive Order to establish the Artificial Intelligence Task Force (the {lq}Task Force{rq}), which shall be responsible for studying emerging artificial intelligence '
            'technologies in order to issue findings on the potential impacts of these technologies on society and offer recommendations to identify government actions appropriate to encourage the '
            'ethical and responsible use of artificial intelligence technologies')


def _nj_murphy(extra=()):
    m = '056murphy'
    return _nj_page([
        _nj_row(m, 415, 'The States of Emergency declared pursuant to the following executive orders are terminated effective at 5:00 p.m., Eastern Standard Time, on January 16, 2026.', '2026/01/16'),
        _nj_row(m, 346, _nj_ai(), '2023/10/10'),
        _nj_row(m, 283, 'Governor Murphy Signs Executive Order Strengthening COVID-19 Vaccination Requirements', '2022/01/19'),
        _nj_row(m, 282, 'Governor Murphy Lifts Storm-Related States of Emergency', '2022/01/13'),
        _nj_row(m, 282, 'Governor Murphy Lifts Storm-Related States of Emergency', '2022/01/13'),
        _nj_row(m, 281, 'EO 281 Appendix', '2022/01/11', href='/infobank/eo/056murphy/pdf/EO-281-APPENDIX.pdf'),
        _nj_row(m, 281, 'Governor Murphy continues Executive Orders Nos. 111, 112, and 207', '2022/01/11'),
        _nj_row(m, 275, 'Governor Murphy Signs Executive Order Clarifying Certain Statutory Deadlines Across State Government - <a href="/infobank/eo/056murphy/pdf/EO-275_Appendix.pdf" target="_blank">Appendix To Executive Order No. 275</a>', '2021/11/23'),
        _nj_row(m, 49, 'The flag of the United States of America and the flag of New Jersey shall be flown at half-staff', '2019/01/04'),
        _nj_row(m, 48, 'Governor Murphy Directs U.S. and New Jersey Flags to Fly at Half-Staff', '2018/12/20'),
        _nj_row(m, 2, 'Code of Conduct for the Governor', '2018/01/16', href='/infobank/eo/056murphy/pdf/EO-2-APPENDIX A.pdf', shown='2A'),
    ] + list(extra))


def _nj_sherrill(extra=()):
    s = '057sherrill'
    mk = '<!-- 20260120_6 Included --><!-- FLAG = 1 -->'
    return _nj_page([
        _nj_row(s, 32, 'Governor Sherrill declares State of EmergeThe State of Emergency declared pursuant to Executive Order No. 31 (2026) is terminated effective 3:00 p.m.', '11/28/2026', marker=mk),
        _nj_row(s, 6, 'Prioritizing Agency Focus on children' + chr(0x2019) + 's mental health and digital environments and establishing office of Youth Online Mental Health Safety and Awareness', '01/20/2026', marker=mk),
        _nj_row(s, 3, 'Code of Conduct for the Governor', '01/20/2026', href='/infobank/eo/057sherrill/pdf/EO-3-Ethics-Appendix-A.pdf', shown='3 App. A', marker=mk),
        _nj_row(s, 3, 'Outlining Ethics and Standards', '01/20/2026', marker=mk),
        _nj_row(s, 1, 'Declaring an electricity affordability emergency, addressing affordability of electricity rates, and promoting electric utility accountability.', '01/20/2026', marker=mk),
    ] + list(extra))


def _nj_site(murphy=None, sherrill=None, landing=None):
    return _Site({'https://nj.gov/infobank/eo/': landing or _nj_landing(), 'https://nj.gov/infobank/eo/056murphy/approved/eo_archive.shtml': murphy or _nj_murphy(),
                  'https://nj.gov/infobank/eo/057sherrill/approved/eo_archive.shtml': sherrill or _nj_sherrill()})


def test_new_jersey(t):
    rec, rows = t.read('NJ', _nj_site())
    t.expect(rec['orders'] == 11 and rec['from'] == '2019-01-04' and rec['latest'] == {'number': '32', 'date': '2026-11-28'} and rec['judged'] == 'title',
             'New Jersey: both Governors\' tables are read (Murphy 415, 346, 283, 282, 281, 275 and 49; Sherrill 32, 6, 3 and 1), the record says it was judged by title, and the newest order is Sherrill\'s 32')
    t.expect([r['id'] for r in rows] == ['eo-nj-murphy-346'] and rows[0]['date'] == '2023-10-10' and rows[0]['inTitle'] is True and rows[0]['mentions'] is None,
             'New Jersey: the one order whose description names AI is listed, by its title alone (mentions is null)')
    t.expect(rows[0]['title'] == 'Executive Order 346 (Murphy): ' + _nj_ai() and rows[0]['what'].endswith(TITLE_ONLY) and 'issued on October 10, 2023' in rows[0]['what'] and rows[0]['outcome'] == NO_STATUS,
             'New Jersey: the row\'s title is the Governor, the number and the whole description, and `what` says which date it is and ends with the title-only sentence')
    t.expect(rows[0]['url'] == 'https://nj.gov/infobank/eo/056murphy/pdf/EO-346.pdf' and rows[0]['body'] == 'Governor of New Jersey', 'New Jersey: the row links the order\'s PDF on nj.gov')
    t.expect(states_problems([rec], rows, t.rule) == [], 'New Jersey: the record and rows pass the checks')
    site = _nj_site()
    t.read('NJ', site)
    t.expect(site.hits == ['https://nj.gov/infobank/eo/', 'https://nj.gov/infobank/eo/056murphy/approved/eo_archive.shtml', 'https://nj.gov/infobank/eo/057sherrill/approved/eo_archive.shtml'],
             'New Jersey: a read asks for the front page and one table for each Governor, nothing else (no PDF, no older Governor, no commented-out link)')
    # numbering restarts with each Governor: the same number of two Governors is two orders with two ids
    twin = 'Establishing an artificial intelligence working group'
    rec2, rows2 = t.read('NJ', _nj_site(murphy=_nj_murphy([_nj_row('056murphy', 60, twin, '2019/02/01')]),
                                        sherrill=_nj_sherrill([_nj_row('057sherrill', 60, twin, '03/01/2026', marker='<!-- 20260301_60 Included --><!-- FLAG = 1 -->')])))
    t.expect(sorted(r['id'] for r in rows2) == ['eo-nj-murphy-346', 'eo-nj-murphy-60', 'eo-nj-sherrill-60'] and rec2['orders'] == 13, 'New Jersey: the same number under two Governors is two orders with two ids')
    t.expect([r['title'].startswith(f'Executive Order 60 ({g}): ') for g, r in zip(('Sherrill', 'Murphy'), [r for r in rows2 if r['id'].endswith('-60')])] == [True, True] and states_problems([rec2], rows2, t.rule) == [],
             'New Jersey: each of the two rows names its Governor in its title, and both pass the checks')
    # appendices are not orders, a repeated row is one order, a pre-2019 order is not read, a link inside a description is cut off
    t.expect(rec['orders'] == 11, 'New Jersey: the appendix rows ("2A", "3 App. A", the second 281), the repeated 282 and the 2018 order are not counted as orders')
    rec3, rows3 = t.read('NJ', _nj_site(murphy=_nj_murphy([_nj_row('056murphy', 274, 'Establishing a task force on machine learning in schools - <a href="/infobank/eo/056murphy/pdf/EO-274_APPENDIX.pdf" target="_blank">'
                                                                   'Appendix To Executive Order No. 274</a>', '2021/11/20')])))
    t.expect([r['title'] for r in rows3 if r['id'].endswith('-274')] == ['Executive Order 274 (Murphy): Establishing a task force on machine learning in schools'] and rec3['orders'] == 12,
             'New Jersey: a description that ends with a link to its appendix is cut off before the link')
    # the markup of a Governor's table and of the front page
    four = [_nj_row('057sherrill', 4, 'Establishing the office of the Chief Operating Officer in the office of the Governor', '01/20/2026')]
    t.expect(t.read('NJ', _nj_site(sherrill=_nj_sherrill(four)))[0]['orders'] == 12, 'New Jersey: a row is read whichever comment stands before it (Murphy\'s "Skipped", Sherrill\'s dated "Included")')
    # a new Governor on the front page is read too
    site = _nj_site(landing=_nj_landing(extra=[_nj_card('058', 'doe', 'Jane Doe', '2026 -')]))
    site.pages['https://nj.gov/infobank/eo/058doe/approved/eo_archive.shtml'] = _nj_page([_nj_row('058doe', 1, 'Establishing a Generative AI council', '12/03/2026', marker='<!-- 20261203_1 Included --><!-- FLAG = 1 -->')])
    rec4, rows4 = t.read('NJ', site)
    t.expect('eo-nj-doe-1' in [r['id'] for r in rows4] and rec4['latest'] == {'number': '1', 'date': '2026-12-03'} and states_problems([rec4], rows4, t.rule) == [],
             'New Jersey: a Governor added to the front page is read, and his order is the newest')
    # what stops the read
    t.raises(lambda: t.read('NJ', _nj_site(landing='<html><body>Executive Orders</body></html>')), 'front page is not what this expects', 'New Jersey: a front page that links no Governor stops the read')
    t.raises(lambda: t.read('NJ', _nj_site(murphy='<html><body>moved</body></html>')), 'no table of orders', 'New Jersey: a page without the table stops the read')
    t.raises(lambda: t.read('NJ', _nj_site(murphy=_nj_page([], head='<th>Number</th><th>Summary</th><th>Date Issued</th>'))), 'cannot tell which cell', 'New Jersey: a table with other columns stops the read')
    t.raises(lambda: t.read('NJ', _nj_site(murphy=_nj_page([]))), 'has no row', 'New Jersey: a table with no row stops the read')
    t.raises(lambda: t.read('NJ', _nj_site(murphy=_nj_murphy([_nj_row('056murphy', 300, 'Flags', '2024/13/45')]))), 'not a date', 'New Jersey: a date that is not a date stops the read')
    t.raises(lambda: t.read('NJ', _nj_site(murphy=_nj_murphy([_nj_row('056murphy', 300, 'Flags', '12/2024')]))), 'not a date', 'New Jersey: a date in another form stops the read')
    t.raises(lambda: t.read('NJ', _nj_site(murphy=_nj_murphy([_nj_row('056murphy', 300, 'Flags', '2062/01/01')]))), 'after today', 'New Jersey: a date in the future stops the read')
    t.raises(lambda: t.read('NJ', _nj_site(murphy=_nj_murphy([_nj_row('056murphy', 300, 'Flags', '2024/01/01', href='/infobank/eo/056murphy/pdf/EO-301.pdf')]))), 'neither an order', 'New Jersey: a number that does not match its PDF stops the read')
    t.raises(lambda: t.read('NJ', _nj_site(murphy=_nj_murphy([_nj_row('056murphy', 300, 'Flags', '2024/01/01', shown='300 Rev.')]))), 'neither an order', 'New Jersey: a number this does not know stops the read')
    t.raises(lambda: t.read('NJ', _nj_site(murphy=_nj_murphy([_nj_row('056murphy', 282, 'A different description', '2022/01/13')]))), 'two different rows', 'New Jersey: two different rows with one number stop the read')
    t.raises(lambda: t.read('NJ', _nj_site(murphy=_nj_murphy([_nj_row('056murphy', 300, '', '2024/01/01')]))), 'no description', 'New Jersey: an order with no description stops the read')
    t.raises(lambda: t.read('NJ', _nj_site(murphy=_nj_murphy(['<tr><td>301</td><td>x</td></tr>']))), 'not a number with a link', 'New Jersey: a row with other cells stops the read')
    # a list that shrinks does not overwrite what was read
    t.raises(lambda: t.read('NJ', _nj_site(sherrill=_nj_page([_nj_row('057sherrill', 1, 'Declaring an electricity affordability emergency', '01/20/2026')])), old=(rec, rows)), 'fewer than',
             'New Jersey: a list with fewer orders than the last read stops the read')


# ───────────────────────────── North Carolina ─────────────────────────────
def _nc_day(iso):
    """The day as the list prints it beside the machine-readable date ("November 18, 2026"); a value that is not a date is printed as it is, so that a test can make a bad one."""
    try:
        d = datetime.date.fromisoformat(iso)
    except ValueError:
        return iso
    return f'{d:%B} {d.day}, {d.year}'


def _nc_href(title):
    return '/' + re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')


def _nc_row(title, iso, href=None, shown=None):
    """One row of the Governor's list as Drupal writes it: the tab the real titles carry before </a>, the Last Updated date as a datetime at noon UTC, and the same day spelled out beside it."""
    return ('          <tr class="nc-doc-row">\n'
            f'            <td headers="view-name-table-column" class="views-field views-field-name"><a href="{href or _nc_href(title)}" hreflang="en">{title}\t</a>          </td>\n'
            '            <td headers="view-field-document-entity-updated-table-column" class="views-field views-field-field-document-entity-updated">'
            f'<time datetime="{iso}T12:00:00Z" class="datetime">{shown or _nc_day(iso)}</time>\n          </td>\n              </tr>\n')


def _nc_list_page(rows, more=False):
    """A page of the list: the table under its two column heads, then the pager, which links the next page (rel="next") only when there is one."""
    nxt = '<li class="page-item"><a href="?page=1" title="Go to next page" rel="next" class="page-link"><span aria-hidden="true">&rsaquo;&rsaquo;</span></a></li>' if more else ''
    return ('<html><body><div class="view-content row"><div class="table-responsive col"><table class="table views-table views-view-table cols-2 jsonviewsDT"><thead class=\'\'><tr>'
            '<th id="view-name-table-column" class="views-field views-field-name" scope="col">Proclamation</th>'
            '<th id="view-field-document-entity-updated-table-column" class="views-field views-field-field-document-entity-updated" scope="col">Last Updated</th>'
            '</tr></thead><tbody>\n' + ''.join(_nc_row(*r) for r in rows) + '</tbody></table></div></div>\n'
            '<nav aria-label="pagination"><ul class="pagination js-pager__items"><li class="page-item"><a href="?page=0" title="Go to first page" class="page-link">First</a></li>' + nxt + '</ul></nav></body></html>')


def _nc_p(text, word=False):
    """One paragraph of an order's body: the plain kind the Governor's staff type (<strong>Whereas</strong>, a no-break space, an empty Word tag) or the kind pasted from Word (MsoNormal, the text in a styled <span>)."""
    if word:
        return f'<p class="MsoNormal" style="line-height:normal;margin-bottom:0in;" align="center"><span style="font-family:&quot;Times New Roman&quot;,serif;font-size:12.0pt;">{text}</span></p>'
    return f'<p><strong>Whereas</strong>, {text}&nbsp;<o:p></o:p></p>'


def _nc_order_page(title, iso, paragraphs=None, ends=True):
    """An order's own page. First the article (the title, a link to the PDF, the file's date). For an order whose text is on the page the body field follows it, then the fields that close the content (the
    division, the dates) and the section. The menu above and the footer below name AI on every page, as the real ones do: none of it may count. `ends=False` leaves out what closes the content."""
    body = ''
    if paragraphs is not None:
        body = '<div class="clearfix text-formatted field field--name-field-document-entity-body field--type-text-with-summary field--label-hidden field__item">' + ''.join(paragraphs) + '</div>\n'
    closing = ('<div class="field field--name-field-division-office field--type-entity-reference field--label-above"><div class="field__label">Division/Office</div>'
               '<ul class=\'field__items\'><li class="field__item"><a href="/agencydepartment/governors-office" hreflang="en">Governor&#039;s Office</a></li></ul></div>\n'
               '<div class="field field--name-field-document-entity-pub-date field--type-datetime field--label-above"><div class="field__label">First Published</div>'
               f'<div class="field__item"><time datetime="{iso}T12:00:00Z" class="datetime">{_nc_day(iso)}</time>\n</div></div>\n</div>\n</section>\n') if ends else ''
    return ('<html><body><header><nav class="navbar"><a href="/ai">AI</a> <a href="/issues/artificial-intelligence">Artificial Intelligence</a> <a href="/ai-council">AI Council</a></nav></header>\n'
            '<main><div class="main-content col order-first" id="content"><section class="section"><div>\n'
            f'    \t<article  class="file">\n\t\t<h1 itemprop="name"> {title} </h1>\n      <p> <a href="{_nc_href(title)}/open">EO.pdf</a> </p>\n'
            f'    \t\t<div class="meta"><span class="label category">PDF</span> <span class="label file-date">\n         - {_nc_day(iso)}\n       </span></div>\n\t</article>\n'
            + body + closing + '<footer class="site-footer"><h2>Contact Information</h2><p>AI Innovation Hub: AI and machine learning resources</p></footer></body></html>')


def _nc_pages(rows, size=5):
    return [rows[i:i + size] for i in range(0, len(rows), size)]


def _nc_empty_page():
    """What the list answers when its search finds nothing: the filter form and a message, no table."""
    return ('<html><body><div class="view-filters"><form class="views-exposed-form" action="/news/executive-orders" method="get"><input type="text" name="combine" value="" /></form></div>'
            '<div class="view-empty"> There are no results for your search. </div></body></html>')


def _nc_site(pages, bodies=None, last_has_next=False, hidden=(), search_size=20):
    """The Governor's site, canned: the pages of the list (each a list of rows, (title, date) or (title, date, link, day shown), newest first), the page of every order a row links on governor.nc.gov, and the
    list's own search for each number (the rows whose title holds it, the `hidden` ones too: they are on the site, and the paged list does not show them; `search_size` rows to a page of its results). `bodies` gives the paragraphs of an order's text by
    its title; an order that is not in it is a PDF-only page (the article and nothing more), as most of Governor Cooper's are."""
    site, reader = _Site(), NorthCarolina()
    shown = [r for rows in pages for r in rows]
    for n, rows in enumerate(pages):
        site.pages[reader.list_url(n)] = _nc_list_page(rows, more=n + 1 < len(pages) or last_has_next)
    everything = sorted(shown + list(hidden), key=lambda r: r[1], reverse=True)
    for r in everything:
        link = (r[2] if len(r) > 2 else None) or _nc_href(r[0])
        if link.startswith('/') and not link.endswith('.pdf'):
            site.pages.setdefault(reader.HOST + link, _nc_order_page(r[0], r[1], (bodies or {}).get(r[0])))
    for n in range(1, 400):
        found = [r for r in everything if str(n) in r[0]]
        chunks = [found[i:i + search_size] for i in range(0, len(found), search_size)]
        for p in range(max(len(chunks), 1)):
            site.pages[f'{reader.LIST}?combine={n}' + (f'&page={p}' if p else '')] = _nc_list_page(chunks[p], more=p + 1 < len(chunks)) if chunks else _nc_empty_page()
    return site


def test_north_carolina(t):
    host = NorthCarolina.HOST
    ai = 'The agencies shall use AI only with human review. '
    cut = '</span><span style="font-family:&quot;Times New Roman&quot;,serif;font-size:12.0pt;">'     # Word splits a word where a revision or the spelling checker once was
    t24 = 'Executive Order No. 24: Advancing Trustworthy Artificial Intelligence That Benefits All North Carolinians'
    t26, t25, t23, t22 = 'Executive Order No. 26: Hurricane Relief', 'Executive Order No. 25: Fleet Technology', 'Gov. Stein Executive Order 23', 'Executive Order No. 22: Use of Generative AI in State Government'
    t303, t302, t300 = 'Executive Order No. 303: Use of Artificial Intelligence by State Agencies', 'Executive Order No. 302: Automated Decision Systems', 'Executive Order No. 300: Machine Learning Pilot'
    # Newest first, as the list is. Governor Stein's run is 22 to 26, Governor Cooper's 300 to 304 without a 301 (a number the site never listed: its search finds nothing). The two rows of No. 300 are how the
    # site lists one order twice (a link ending "-0"); No. 302 is linked to its PDF, which is never read; the rows of 2018 are the old end of the list.
    rows = [(t26, '2026-11-18'), ('Council of State Concurrence for Executive Order No. 26', '2026-11-18'), (t25, '2025-09-10'), (t24, '2025-09-02'), (t23, '2025-08-26'), (t22, '2025-08-12'),
            ('Executive Order No. 304', '2024-12-18'), (t303, '2024-06-18'), (t302, '2024-02-12', '/sites/default/files/documents/EO302-Automated-Decision-Systems.pdf'),
            (t300, '2023-03-09', '/executive-order-no-300-0'), (t300, '2023-03-07', '/executive-order-no-300'), ('Executive Order No. 300 Spanish', '2023-03-07'), ('COSVotePTCSixteen9.22.23', '2023-01-04')]
    rows += [(f'Executive Order No. {62 - i}: Hurricane Recovery', f'2018-{12 - i:02d}-14') for i in range(5)]
    bodies = {t26: [_nc_p(FILL * 3)],
              t25: [_nc_p(FILL), _nc_p(ai * 9)],                                                       # nine in the order, and seven more in its menu and footer
              t24: [_nc_p(FILL, word=True), _nc_p(ai * 12, word=True), _nc_p(FILL)],
              t23: [_nc_p(FILL), _nc_p(ai * 9), _nc_p('the arti' + cut + 'ficial intelligence office', word=True)],    # nine and one a span splits: ten only if the span is not a space
              t22: [_nc_p('See the attached PDF.', word=True)]}                                        # a body too short to be the order
    site = _nc_site(_nc_pages(rows), bodies, last_has_next=True)
    rec, out = t.read('NC', site)
    by = {r['id']: r for r in out}
    order_pages = [h for h in site.hits if '/news/executive-orders' not in h]
    # what is counted
    t.expect(rec['orders'] == 9 and rec['latest'] == {'number': '26', 'date': '2026-11-18'} and rec['from'] == '2023-03-07' and rec['judged'] == 'both',
             'North Carolina: nine orders are counted (not the Council of State row, the Spanish copy, the stray vote, the repeated order, nor the five of 2018), the newest is No. 26, and the record says text and titles are both judged')
    t.expect(len([h for h in site.hits if '/news/executive-orders' in h and 'combine=' not in h]) == 4 and site.asked('page=4') == [] and len(order_pages) == 8 and site.asked('.pdf') == []
             and site.asked('combine=') == [host + '/news/executive-orders?combine=301'],
             'North Carolina: the read stops at the first page of the list that is all older than 2019 although the pager offers more, asks the search only for the number missing from Cooper\'s run, and asks for each order page once, but not a link to a PDF')
    t.expect([r['id'] for r in out] == ['eo-nc-stein-24', 'eo-nc-stein-23', 'eo-nc-stein-22', 'eo-nc-cooper-303', 'eo-nc-cooper-302', 'eo-nc-cooper-300'],
             'North Carolina: the orders listed are those whose title names AI or whose text does, newest first, with the Governor in the id')
    # a title and a text
    a = by['eo-nc-stein-24']
    t.expect(a['title'] == 'Executive Order 24: Advancing Trustworthy Artificial Intelligence That Benefits All North Carolinians' and a['inTitle'] is True and a['mentions'] == 12 and a['date'] == '2025-09-02'
             and a['url'] == host + _nc_href(t24) and a['outcome'] == NO_STATUS and a['body'] == 'Governor of North Carolina' and 'Last Updated' in a['what'] and not a['what'].endswith(TITLE_ONLY),
             'North Carolina: Governor Stein\'s No. 24 is listed with its title, the twelve mentions in its text, and a note that the date is the list\'s Last Updated date')
    b = by['eo-nc-stein-23']
    t.expect('eo-nc-stein-25' not in by and t.rule.mentions(site.pages[host + _nc_href(t25)]) >= t.rule.threshold and b['title'] == 'Executive Order 23' and b['inTitle'] is False and b['mentions'] == 10,
             'North Carolina: an order is judged by the mentions in its own text (nine are not ten although its menu and footer, counted whole, would add seven; a word that Word split across spans is one word), and an order with only its number for a title is listed by its text')
    c, d, e = by['eo-nc-stein-22'], by['eo-nc-cooper-303'], by['eo-nc-cooper-302']
    t.expect(all(r['mentions'] is None and r['inTitle'] is True and r['what'].endswith(TITLE_ONLY) for r in (c, d, e)) and e['url'].endswith('.pdf'),
             'North Carolina: an order with no text (a short body, no body, a list link to a PDF) is listed by its title, and says so')
    t.expect(states_problems([rec], out, t.rule) == [], 'North Carolina: the record and rows pass the checks')
    # who is an order
    both = _nc_site([[(t24, '2025-09-02'), ('Executive Order No. 24: Chatbots for Public Services', '2019-03-04')]], bodies)
    rec_b, out_b = t.read('NC', both)
    t.expect(rec_b['orders'] == 2 and [r['id'] for r in out_b] == ['eo-nc-stein-24', 'eo-nc-cooper-24'] and states_problems([rec_b], out_b, t.rule) == []
             and by['eo-nc-cooper-300']['url'] == host + '/executive-order-no-300' and site.asked('300-0') == [],
             'North Carolina: the same number for two Governors is two orders, told apart by the date of the Governor\'s term (Cooper\'s No. 24 is made up: the real one is of 2017); an order listed twice is one order, the earlier of its rows, and the copy is not read')
    forms = {'Executive Order No. 24: Title': ('24', 'Title'), 'Executive Order 13: Title': ('13', 'Title'), 'Executive Order No.36: Title': ('36', 'Title'), 'Executive Order No. 23 Title': ('23', 'Title'),
             'Executive Order. No. 285': ('285', ''), 'Executive Order No 3': ('3', ''), 'Gov. Stein Executive Order 10': ('10', ''), 'EO221 Title Words': ('221', 'Title Words'), 'EO 153 Title': ('153', 'Title')}
    aside = ['Council of State Concurrence for Executive Order No. 42', 'Executive Order No. 322 COS Concurrence Record', 'Executive Order No. 274 Spanish', 'Executive Order No. 31 FAQs', 'COSVotePTCSixteen9.22.23']

    def title_of(title):
        s = NorthCarolina().item('/x', title, '2026-01-02')
        return (s['number'], s['title']) if s else None
    t.expect({k: title_of(k) for k in forms} == forms and all(title_of(k) is None for k in aside),
             'North Carolina: an order is told by its number in each form the site has used, and the rows about an order (concurrence, FAQs, a Spanish copy, a stray vote) are not orders')
    full = 'Executive Order No. 77: Establishing a Task Force on the Use of Artificial Intelligence'
    cutoff = full[:48] + chr(0x2026)                       # the list shortens a long title to an ellipsis; the order's page may hold all of it
    one_site = _nc_site([[(cutoff, '2020-04-01', '/eo77')]])
    one_site.pages[host + '/eo77'] = _nc_order_page(full, '2020-04-01')
    t.expect([r['title'] for r in t.read('NC', one_site)[1]] == [full.replace('Order No. 77', 'Order 77')],
             'North Carolina: a title the list cut short is completed from the order\'s own page, so that a title naming AI after the cut is not missed')
    # the paging hides a row (No. 24, and the row before it is given twice, as at the edge of a page): the search finds it, and the read is the same as when nothing is hidden
    seen_rows = rows[:3] + rows[4:]
    pages_h = _nc_pages(seen_rows)
    pages_h[1] = [pages_h[0][-1]] + pages_h[1]
    site_h = _nc_site(pages_h, bodies, last_has_next=True, hidden=[rows[3]])
    t.expect(t.read('NC', site_h) == (rec, out) and site_h.asked('combine=24') != [],
             'North Carolina: an order the paged list hides is found by the list\'s own search for its number, and the record and rows are the same as when nothing is hidden')
    # a short number is in many titles ("Phase 2", "2025"), so the search for it can have the order on a later page: the pager is followed as far as it must and no further. Two orders are hidden: No. 2, whose
    # search has it on its third page, and No. 4, which is the newest of the rows that hold a "4" and so is on the first although a second page exists.
    ordr = [('Executive Order No. 5: Hurricane Season 2025', '2025-05-05'), ('Executive Order No. 4: Use of AI by State Agencies', '2025-04-04'), ('Executive Order No. 3: Phase 2 Reopening', '2025-03-03'),
            ('Executive Order No. 2: Use of Generative AI', '2025-02-02'), ('Executive Order No. 1: Section 4 Transition', '2025-01-01')]
    shown_o = [ordr[0], ordr[2], ordr[4]]
    deep = _nc_site([shown_o], hidden=[ordr[1], ordr[3]], search_size=1)
    rec_p, out_p = t.read('NC', deep)
    pages_cap = NorthCarolina.SEARCH_PAGES
    NorthCarolina.SEARCH_PAGES = 2
    try:
        rec_q, out_q = t.read('NC', _nc_site([shown_o], hidden=[ordr[1], ordr[3]], search_size=1))
    finally:
        NorthCarolina.SEARCH_PAGES = pages_cap
    q = host + '/news/executive-orders?combine='
    t.expect(rec_p['orders'] == 5 and [r['id'] for r in out_p] == ['eo-nc-stein-4', 'eo-nc-stein-2'] and states_problems([rec_p], out_p, t.rule) == []
             and deep.asked('combine=') == [q + '2', q + '2&page=1', q + '2&page=2', q + '4'] and rec_q['orders'] == 4 and [r['id'] for r in out_q] == ['eo-nc-stein-4'],
             'North Carolina: a search whose first page does not have the order is followed to the page that does and not past it, and for SEARCH_PAGES pages at most: an order it does not show by then is not read, and the read goes on')
    short = _nc_site([shown_o], hidden=[ordr[1], ordr[3]], search_size=1)
    short.pages[NorthCarolina.LIST + '?combine=2&page=1'] = _nc_empty_page()
    t.raises(lambda: t.read('NC', short), 'no rows on a page its pager offered', 'North Carolina: a search whose pager offers a page with no rows on it stops the read')
    # the next day: one new order, then an order that was not there before, then a list that has lost one
    new = 'Executive Order No. 27: Workforce Training'
    site2 = _nc_site(_nc_pages([(new, '2026-12-02')] + rows), dict(bodies, **{new: [_nc_p(FILL), _nc_p(ai * 11)]}), last_has_next=True)
    rec2, out2 = t.read('NC', site2, old=(rec, out))
    t.expect([h for h in site2.hits if '/news/executive-orders' not in h] == [host + _nc_href(new)] and rec2['orders'] == 10 and rec2['latest'] == {'number': '27', 'date': '2026-12-02'}
             and out2[0]['id'] == 'eo-nc-stein-27' and out2[0]['mentions'] == 11 and out2[1:] == out and states_problems([rec2], out2, t.rule) == [],
             'North Carolina: the next read asks only for the new order\'s page, keeps the rows it has, and adds the new one')
    site3 = _nc_site(_nc_pages(rows[:9] + [('Executive Order No. 301: Notice', '2023-06-01')] + rows[9:]), bodies, last_has_next=True)
    rec3, out3 = t.read('NC', site3, old=(rec, out))
    t.expect(len([h for h in site3.hits if '/news/executive-orders' not in h]) == 9 and rec3['orders'] == 10 and [r['id'] for r in out3] == [r['id'] for r in out] and site3.asked('combine=') == [],
             'North Carolina: an order that appears among the old ones makes the count differ, so every order is read again')
    t.raises(lambda: t.read('NC', _nc_site(_nc_pages(rows[:6] + rows[7:]), bodies, last_has_next=True), old=(rec, out)), 'fewer than',
             'North Carolina: a list with fewer orders than the last read stops the read')
    # what stops the read
    ok = [('Executive Order No. 5: Something', '2026-11-18')]
    t.raises(lambda: t.read('NC', _Site({NorthCarolina().list_url(0): '<html><body>Access denied</body></html>'})), 'has no rows', 'North Carolina: a page that is not the list stops the read')
    t.raises(lambda: t.read('NC', _Site({NorthCarolina().list_url(0): '<table><tbody><tr class="nc-doc-row"><td><a href="/executive-order-no-5" hreflang="en">Executive Order No. 5</a></td></tr></tbody></table>'})),
             'no link or no date', 'North Carolina: a row with no date stops the read')
    t.raises(lambda: t.read('NC', _nc_site([[('Executive Order No. 5: Something', 'soon')]])), 'a date this cannot read', 'North Carolina: a date that is not a date stops the read')
    t.raises(lambda: t.read('NC', _nc_site([[('Executive Order No. 5: Something', '2026-11-18', None, 'November 19, 2026')]])), 'on the screen', 'North Carolina: a row whose two dates disagree stops the read')
    t.raises(lambda: t.read('NC', _nc_site([[('Executive Order No. 24A: Something', '2026-11-18')]])), 'not a title this reads', 'North Carolina: a row about an executive order in a form not known stops the read')
    t.raises(lambda: t.read('NC', _nc_site([[('Executive Order No. 5: Something', '2026-11-18', 'https://example.com/executive-order-no-5')]])), 'not governor.nc.gov', 'North Carolina: a link off the Governor\'s site stops the read')
    t.raises(lambda: t.read('NC', _nc_site([[('Executive Order No. 6: A', '2026-01-02'), ('Executive Order No. 7: B', '2026-02-03')]])), 'no longer sorted by date', 'North Carolina: a list that is not newest first stops the read')
    t.raises(lambda: t.read('NC', _nc_site([[('Council of State Concurrence for Executive Order No. 42', '2026-11-18')]])), 'no executive order was found', 'North Carolina: a list with no order in it stops the read')
    cap = NorthCarolina.MAX_PAGES
    NorthCarolina.MAX_PAGES = 2
    try:
        t.raises(lambda: t.read('NC', _nc_site([[('Executive Order No. 6: A', '2026-03-02')], [('Executive Order No. 5: B', '2026-02-03')]], last_has_next=True)), 'more than 2 pages',
                 'North Carolina: a pager that does not end stops the read')
    finally:
        NorthCarolina.MAX_PAGES = cap
    t.raises(lambda: t.read('NC', _nc_site([[('Executive Order No. 200: A', '2023-02-02'), ('Executive Order No. 100: B', '2022-02-02')]])), 'more than the 30',
             'North Carolina: a run of numbers with a hundred missing stops the read before the search is asked for each')
    broken = _nc_site(_nc_pages(rows), bodies, last_has_next=True)
    broken.pages[NorthCarolina.LIST + '?combine=301'] = '<html><body>Access denied</body></html>'
    t.raises(lambda: t.read('NC', broken), 'neither rows nor its message', 'North Carolina: a search that gives neither rows nor its message for none stops the read')
    gone = _nc_site([ok])
    del gone.pages[host + _nc_href(ok[0][0])]
    t.raises(lambda: t.read('NC', gone), 'not there', 'North Carolina: an order whose page the site says is not there stops the read')
    other = _nc_site([ok])
    other.pages[host + _nc_href(ok[0][0])] = '<html><body><p>Page not found</p></body></html>'
    t.raises(lambda: t.read('NC', other), 'no article with a title heading', 'North Carolina: an order page that is not an order page stops the read')
    endless = _nc_site([ok])
    endless.pages[host + _nc_href(ok[0][0])] = _nc_order_page(ok[0][0], ok[0][1], [_nc_p(FILL * 3)], ends=False)
    t.raises(lambda: t.read('NC', endless), 'nothing after it', 'North Carolina: a text with nothing after it to say where it ends stops the read')


# ───────────────────────────── Utah ─────────────────────────────
def _ut_pdf(name):
    return 'https://governor.utah.gov/wp-content/uploads/' + name


def _ut_drive(name):
    return f'https://drive.google.com/file/d/{name}/view?usp=sharing'


def _ut_li(date, title, number=None, form='in', href=None, after=''):
    """One <li> of the Governor's list, in the shapes the state has really used: 'in' the number opens the link's text ("Executive Order 2026-01 Title "), 'colon' the same with a colon after the number,
    'before' the number is before the link ("September 21: Executive Order 2026-07 <a>Title </a>"), 'beforecolon' that with a colon (2025-7), 'span' the number is in a span before the link (the 2022 section),
    'none' there is none and an empty span stands there (2021), 'pdf' the link's text ends ".pdf" and the date runs into the link (2023 and 2024)."""
    a = f'<a href="{href or _ut_pdf("x.pdf")}">'
    b = f'<a href="{href or _ut_pdf("x.pdf")}" target="_blank" rel="noopener">'
    if form == 'in':
        return f'<li>{date}: {a}{number + " " if number else ""}{title} </a>{after}</li>'
    if form == 'colon':
        return f'<li>{date}: {a}{number}: {title}</a>{after}</li>'
    if form == 'before':
        return f'<li>{date}: {number} {a}{title} </a>{after}</li>'
    if form == 'beforecolon':
        return f'<li>{date}: {number}: {a}{title} </a>{after}</li>'
    if form == 'span':
        return f'<li>{date}:<span> {number} </span>{b}{title}</a>{after}</li>'
    if form == 'none':
        return f'<li>{date}:<span> </span>{b}{title}</a>{after}</li>'
    return f'<li>{date}:<span> </span>{b}{number} {title}.pdf</a>{after}</li>'


def _ut_section(year, lis):
    """A year's section as the Governor's page builds it: a section of nested divs around a text block with the year as a heading and a bulleted list."""
    return (f'<div class="x-section e570-e10 mfu-0 mfu-2 mfu-3" id="orders{year}"><div class="x-row x-container max width e570-e11 mfu-6"><div class="x-row-inner"><div class="x-col e570-e12 mfu-g">'
            f'<div id="orders{year}" class="x-text x-content e570-e13 mfu-i flag-status"><h2>{year}</h2>\n<ul>\n' + ''.join(f' \t{li}\n' for li in lis) + '</ul></div></div></div></div></div>')


def _ut_cox_page(sections):
    return ('<html><head><title>Executive Orders | Governor Spencer J. Cox</title></head><body><header><nav><ul><li><a href="/">Home</a></li><li>2026</li></ul></nav></header><article>'
            '<div class="x-section"><div class="x-text x-content"><h2>Executive Orders</h2><p>Under authority granted by the Utah Constitution, the Governor periodically issues Executive Documents. '
            'You can find Executive Orders signed by Gov. Cox below.</p></div></div>' + ''.join(sections) + '</article><footer><div>Utah State Capitol</div></footer></body></html>')


def _ut_cox(sfx=''):
    """Governor Cox's sections as the real page has them: 2026 in full (printed numbers 01 and 07 to 09, five orders with none, a date with no year, a Modified copy), 2025 (every way of writing a number), 2024
    (a link to Google Drive), 2023 (".pdf", "EO", an en dash), 2022 (the wrong year printed) and 2021 (no numbers at all). `sfx` is added to every title."""
    q = chr(0x2013)
    modified = ' (Modified November 12, 2026 [<a href="https://drive.google.com/file/d/16zxvWkTwNcJXUam34qkzN130Klwp2XwF/view?usp=drive_link">link</a>])'
    report = '<br />\n(<a href="https://governor.utah.gov/wp-content/uploads/Final-Wildfire-Management-Report.pdf" target="_blank" rel="noopener">Strengthening the State’s Wildfire Preparedness Report</a>)'
    return [
        _ut_section(2026, [
            _ut_li('May 15, 2026', 'Declaring a State of Emergency in Certain Counties Due to Crop Loss' + sfx, 'Executive Order 2026-01', href=_ut_pdf('EO-2026.05.15-Crop-Emergency-Declaration.pdf')),
            _ut_li('May 21, 2026', 'Declaring a State of Emergency in the State of Utah Due to Drought Conditions' + sfx, href=_ut_pdf('2026.05.20-EO-Drought-Declaration-1.pdf')),
            _ut_li('May 29, 2026', 'Establishing a Higher Bar for Data Center Development in Utah' + sfx, href=_ut_pdf('2026.05.29-EO-Higher-Bar-for-Data-Center-Development-1.pdf')),
            _ut_li('June 25, 2026', 'Declaring a State of Emergency and Enabling the State Forester to Protect Municipalities from Fires Caused by Fireworks' + sfx, href=_ut_pdf('2026.06.25-EO-State-Forester-Authority.pdf')),
            _ut_li('July 22', 'Declaring a State of Emergency in Certain Counties Due to Wildfires and Flooding Related to Wildfires' + sfx, href=_ut_pdf('executive-order-wildfires-related-flooding-2026.05-1.pdf')),
            _ut_li('August 10', 'Establishing and Launching the Utah Quantum Initiative' + sfx, href='https://drive.google.com/file/d/1y5moVjZhoDzwF-suwTVfc-Dkgh5s_MIX/view'),
            _ut_li('September 21', 'Establishing the Recovery Utah Initiative' + sfx, 'Executive Order 2026-07', 'before', _ut_pdf('2026.09.21-Executive-Order-Recovery-Utah-Initiative.pdf')),
            _ut_li('October 6', 'Establishing Utah’s Pro-Human Approach to Artificial Intelligence in State Government' + sfx, 'Executive Order 2026-08', 'before', _ut_pdf('2026.10.06-Pro-Human-AI-Executive-Order-1.pdf')),
            _ut_li('November 6', 'Declaring a State of Emergency Due to Flooding' + sfx, 'Executive Order 2026-09', 'before', _ut_pdf('2026.11.06-EXECUTIVE-ORDER-2026-09-Declaring-a-State-of-Emergency-Due-to-Flooding-_-S.pdf'), modified)]),
        _ut_section(2025, [
            _ut_li('Jan. 7, 2025', 'Expanding and Improving Permitting Efficiency at DEQ and DOGM' + sfx, 'Executive Order 2025-01', href=_ut_pdf('Executive-Order-2025.01.07-Expanding-and-Improving-Permitting-Efficiency-at-DEQ-and-DOGM.pdf')),
            _ut_li('April 21, 2025', 'Strengthening Wildfire Preparedness' + sfx, 'Executive Order 2025-03', href=_ut_pdf('EO-Fire-Preparedness-04212025-1.pdf'), after=report),
            _ut_li('May 9, 2025', 'Expanding Government Efficiency to Best Serve Utahns' + sfx, 'Executive Order 2025-05', 'colon', _ut_pdf('2025.05.09-Efficiency-EO-1.pdf')),
            _ut_li('May 28, 2025', 'Establishing the BUILD Coordinating Council' + sfx, 'Executive Order 2025-6', 'colon', _ut_pdf('EO-BUILD-Coordinating-Council-05282025.pdf')),
            _ut_li('June 23, 2025', 'Directing that the Referendum Regarding H.B. 267 Public Sector Labor Union Amendments be Submitted to the Voters at the 2026 General Election' + sfx, 'Executive Order 2025-7', 'beforecolon',
                   _ut_pdf('EO-2025-07-H.B.-267-Referendum-.pdf'))]),
        _ut_section(2024, [_ut_li('Aug. 23, 2024', 'Declaring a State of Emergency Due to Flooding' + sfx, 'Executive Order 2024-01', 'pdf', _ut_drive('1D529IlAgMSy4ratjaESamStm4H3qJii8'))]),
        _ut_section(2023, [
            _ut_li('Feb. 1, 2023', 'Creating a Time-Limited Task Force on State Agency Collaboration and Data Sharing' + sfx, 'Executive Order 2023-01', 'pdf', _ut_drive('17xzyQrtIODRgkcyiJBDqcqy3T2ScI7N_')),
            _ut_li('April 18, 2023', 'Declaring a State of Emergency Due to Flooding' + sfx, 'Executive Order 2023-05 ' + q, 'pdf', _ut_drive('1N1m5iNRkEWvEHdqMYOruYCwL91HQYFUZ')),
            _ut_li('May 10, 2023', 'Requiring Water Conservation at State Facilities and Increasing Utah’s Drought Resiliency' + sfx, 'EO 2023-07', 'pdf', _ut_drive('1iPCRYNOuPrkf2pkcPsYJa7tP2y-c2nMD'))]),
        _ut_section(2022, [
            _ut_li('Jan. 4, 2022', 'Declaring a Liquid Petroleum Gas Emergency' + sfx, 'Executive Order 2023-01', 'span', _ut_drive('1mKd9sSua405P4018lEUn8zJJ9VRMVmRI')),
            _ut_li('Jan. 31, 2022', 'Providing Optional Substitute Leave for State Employees to Support Utah Schools' + sfx, 'Executive Order 2023-02', 'span', _ut_drive('1WPDtovWp1o7s1WgEQ7QNr8vzPzCMNu9a'))]),
        _ut_section(2021, [
            _ut_li('Jan. 4, 2021', 'Requiring a review of all regulated occupations and professions' + sfx, form='none', href=_ut_drive('12Amln8rLO68Sqt2wh0mzdilhViZsbDqQ')),
            _ut_li('Jan. 8, 2021', 'Establishing a COVID-19 Vaccination Plan' + sfx, form='none', href=_ut_drive('1xO6ROKAzeU7LnFgc4ipRKXIMd6qWBADU'))])]


def _ut_h_entry(date, title, link_text, href, tag='li', note=''):
    """One entry of Governor Herbert's page: a bulleted item (a paragraph for 2021's) with the date and title in a span, the link, then "[published ...]" and sometimes a NOTE."""
    s = f'<span style="font-weight: 400;">{date}: {title}, </span><a href="{href}" target="_blank" rel="noopener"><span style="font-weight: 400;">{link_text}</span></a><span style="font-weight: 400;"> [published 12/01/2020]{note}</span>'
    return f'<li style="font-weight: 400;" aria-level="1">{s}</li>' if tag == 'li' else f'<p>{s}</p>'


def _ut_herbert_page(years):
    """The page of his executive documents: an accordion with an item for each year, each holding a paragraph about downloads and then the year's entries (a list, or paragraphs)."""
    acc = ''
    for year, entries in years.items():
        body = ''.join(e for e in entries if e.startswith('<p>')) + '<ul>\n \t' + '\n \t'.join(e for e in entries if e.startswith('<li')) + '\n</ul>'
        acc += (f'<div class="e1043-e42 x-acc-item" id="{year}"><button class="x-acc-header" role="button" aria-expanded="false" type="button"><span class="x-acc-header-content"><span class="x-acc-header-indicator">'
                f'<svg class="icon-expand-circle-down" viewBox="0 0 33.334 33.334"><g><path d="M16.667,22.209Z"/></g></svg></span><span class="x-acc-header-text">{year}</span></span></button>'
                '<div role="tabpanel" aria-hidden="true" class="x-collapsed"><div class="x-acc-content"><div class="x-text x-content e1043-e43"><p><span>Downloads and opens as a PDF. Executive documents of this time period '
                f'are archived and available for reference, research, or recordkeeping.</span></p>\n{body}</div></div></div></div>')
    return ('<html><body><nav><ul><li>Menu</li></ul></nav><h1>Executive Documents of Gary R. Herbert</h1><h2>Executive Documents of Governor Gary R. Herbert</h2>'
            f'<div class="x-acc e1043-e41" id="x-acc-e1043-e41">{acc}</div><h2>Related Pages</h2><div><ul><li><a href="https://governor.utah.gov/">Governor’s Office</a></li></ul></div></body></html>')


def _ut_herbert(sfx=''):
    pdf = '/wp-content/uploads/Utah-Executive-Order-No.-'
    note = ' (NOTE: this order supersedes Utah Executive Order No. 2020-74.)'
    return {
        2021: [_ut_h_entry('01/03/2021', 'Rescinding Prior Executive Orders' + sfx, 'Utah Executive Order No. 2020-76,', pdf + '2020-76.pdf', 'p')],
        2020: [_ut_h_entry('11/25/2020', 'Calling the Sixty-Third Legislature Into the Tenth Extraordinary Session', 'Utah Proclamation No. 2020-10E,', '/wp-content/uploads/Utah-Proclamation-No.-2020-10E.pdf'),
               _ut_h_entry('11/12/2020', 'Temporary Statewide COVID-19 Restrictions' + sfx, 'Utah Executive Order No. 2020-75,', pdf + '2020-75.pdf', note=note),
               _ut_h_entry('04/17/2020', 'Directive to the State of Utah', 'Directive to the State of Utah, the Governor' + "'" + 's Coronavirus Directive for Utah', '/wp-content/uploads/Governors_Coronavirus_Directive_for_Utah_Update_04-17-2020.pdf'),
               _ut_h_entry('03/30/2020', 'Suspending Provisions of the Utah Postretirement Reemployment Restrictions Act' + sfx, 'Utah Executive Order No. 2020-9 ', pdf + '9.pdf')],
        2019: [_ut_h_entry('10/09/2019', 'Declaring a State of Emergency Due to Flooding and Landslides' + sfx, 'Utah Exec. Order No. 2019-7', '/wp-content/uploads/ExecDoc161654.pdf'),
               _ut_h_entry('02/05/2019', 'Prohibiting Unlawful Workplace Harassment, Discrimination, and Retaliation and Ordering a Mandatory Supervisor Training Program' + sfx, 'Utah Exec. Order. 2019-01', '/wp-content/uploads/ExecDoc160963.pdf')],
        2018: [_ut_h_entry('10/01/2018', 'Declaring a State of Emergency', 'Utah Exec. Order No. oops', '/wp-content/uploads/ExecDoc1.pdf')]}


def _ut_site(sfx='', cox=None, herbert=None):
    return _Site({Utah.GOVERNOR: cox if cox is not None else _ut_cox_page(_ut_cox(sfx)), Utah.HERBERT: herbert if herbert is not None else _ut_herbert_page(_ut_herbert(sfx))})


def test_utah(t):
    AI = ' and Artificial Intelligence'
    site = _ut_site()
    rec, rows = t.read('UT', site)
    t.expect(rec['orders'] == 27 and rec['latest'] == {'number': '2026-09', 'date': '2026-11-06'} and rec['from'] == '2019-02-05' and rec['judged'] == 'title' and rec['unit'] == 'orders', 'Utah: every order of the two lists is counted, and the record says it was judged by title')
    t.expect(sorted(site.hits) == sorted([Utah.GOVERNOR, Utah.HERBERT]), 'Utah: a read asks for the Governor\'s page and Governor Herbert\'s page, and for no order')
    t.expect([r['id'] for r in rows] == ['eo-ut-2026-08'] and rows[0]['inTitle'] is True and rows[0]['mentions'] is None, 'Utah: only the order whose title names AI is listed, with no mentions counted')
    r = rows[0]
    t.expect(r['what'].endswith(TITLE_ONLY) and 'dated October 6, 2026' in r['what'] and 'does not print' not in r['what'] and r['outcome'] == NO_STATUS, 'Utah: the row says it was judged by its title alone, and no status is read')
    t.expect(r['title'] == 'Executive Order 2026-08: Establishing Utah’s Pro-Human Approach to Artificial Intelligence in State Government' and r['url'] == _ut_pdf('2026.10.06-Pro-Human-AI-Executive-Order-1.pdf'), 'Utah: the title keeps the state\'s words and the link is the order\'s own PDF')
    t.expect(states_problems([rec], rows, t.rule) == [], 'Utah: the record and rows pass the checks')

    # every order listed (an AI phrase on every title) shows how each is numbered, dated and linked
    arec, arows = t.read('UT', _ut_site(AI))
    by = {r['id']: r for r in arows}
    t.expect(len(arows) == 27 and states_problems([arec], arows, t.rule) == [], 'Utah: with every title naming AI all 27 orders are listed and pass the checks')
    t.expect(sorted(by) == sorted(['eo-ut-2026-%02d' % n for n in range(1, 10)] + ['eo-ut-2025-01', 'eo-ut-2025-03', 'eo-ut-2025-05', 'eo-ut-2025-06', 'eo-ut-2025-07', 'eo-ut-2024-01', 'eo-ut-2023-01', 'eo-ut-2023-05',
                                                                                    'eo-ut-2023-07', 'eo-ut-2022-01', 'eo-ut-2022-02', 'eo-ut-2021-01', 'eo-ut-2021-02', 'eo-ut-2020-09', 'eo-ut-2020-75', 'eo-ut-2020-76', 'eo-ut-2019-01', 'eo-ut-2019-07']),
             'Utah: the ids use two digits at least, whatever the state wrote (2025-6, 2019-7, 2020-9)')
    t.expect(by['eo-ut-2025-06']['title'].startswith('Executive Order 2025-6: Establishing the BUILD') and by['eo-ut-2019-07']['title'].startswith('Executive Order 2019-7: ') and by['eo-ut-2019-01']['title'].startswith('Executive Order 2019-01: Prohibiting Unlawful Workplace Harassment, Discrimination, and Retaliation'),
             'Utah: the title keeps the form of the number the state wrote ("2025-6", "2019-7", "2019-01"), and a title with commas stays whole')
    t.expect(by['eo-ut-2025-07']['title'].startswith('Executive Order 2025-7: Directing that') and by['eo-ut-2023-05']['title'].startswith('Executive Order 2023-05: Declaring a State of Emergency Due to Flooding')
             and by['eo-ut-2023-07']['title'].startswith('Executive Order 2023-07: Requiring Water') and not by['eo-ut-2023-05']['title'].split(' and Artificial')[0].endswith('.pdf'), 'Utah: a number before the link, "EO", an en dash and ".pdf" at the end are all read')
    t.expect(by['eo-ut-2022-01']['title'].startswith('Executive Order 2022-01: Declaring') and 'prints its number as 2023-01' in by['eo-ut-2022-01']['what'] and by['eo-ut-2022-02']['date'] == '2022-01-31',
             'Utah: the 2022 section prints 2023-01 and 2023-02: the year of the number is not trusted, and the row says what the list printed')
    t.expect(by['eo-ut-2021-01']['title'].startswith('Executive Order 2021-01: Requiring a review') and 'does not print its number' in by['eo-ut-2021-01']['what'] and 'does not print' in by['eo-ut-2026-03']['what'] and 'does not print' not in by['eo-ut-2026-07']['what'],
             'Utah: an order with no printed number is numbered by its place in the year, as the register does, and the row says so')
    t.expect(by['eo-ut-2026-05']['date'] == '2026-07-22' and by['eo-ut-2026-06']['date'] == '2026-08-10' and by['eo-ut-2024-01']['date'] == '2024-08-23', 'Utah: a date with no year takes the year of its section, and "Aug." and "Sept." are months')
    t.expect(by['eo-ut-2026-09']['what'].count('modified on November 12, 2026') == 1 and by['eo-ut-2026-09']['url'].endswith('Declaring-a-State-of-Emergency-Due-to-Flooding-_-S.pdf') and len([r for r in arows if r['id'] == 'eo-ut-2026-09']) == 1,
             'Utah: a "Modified" copy is not another order: one row, linked to the first link, which says the copy exists')
    t.expect(by['eo-ut-2025-03']['url'] == _ut_pdf('EO-Fire-Preparedness-04212025-1.pdf') and by['eo-ut-2025-03']['title'].endswith('Strengthening Wildfire Preparedness' + AI), 'Utah: a report linked after an order is not part of it')
    t.expect(by['eo-ut-2024-01']['url'] == Utah.GOVERNOR and by['eo-ut-2021-01']['url'] == Utah.GOVERNOR and by['eo-ut-2026-06']['url'] == Utah.GOVERNOR and by['eo-ut-2026-07']['url'].startswith('https://governor.utah.gov/wp-content/uploads/'),
             'Utah: a Google Drive link is not the state\'s own host, so those rows link the list page; a PDF on the Governor\'s site links itself')
    t.expect(by['eo-ut-2020-76']['date'] == '2021-01-03' and by['eo-ut-2020-76']['url'] == 'https://rules.utah.gov/wp-content/uploads/Utah-Executive-Order-No.-2020-76.pdf' and "Office of Administrative Rules' list of Governor Herbert's" in by['eo-ut-2020-76']['what'],
             'Utah: Governor Herbert\'s order 2020-76 keeps its number though it is dated 2021, and his links are made whole')
    t.expect(len([r for r in arows if r['id'].startswith('eo-ut-2020-')]) == 3 and 'eo-ut-2020-10' not in by, 'Utah: his proclamations and directives are not orders, and an entry before 2019 is not read at all (the 2018 one has no number)')

    # a read of the same lists gives the same rows (nothing is kept between reads)
    again = t.read('UT', _ut_site(), old=(rec, rows))
    t.expect(again == (rec, rows) and t.read('UT', _ut_site(AI), old=(rec, rows)) == (arec, arows), 'Utah: reading again gives the same record and rows, whatever the file held')

    # the Governor's page: what is allowed and what stops the read
    def cox(*sections, extra=''):
        return _ut_cox_page(list(sections) + ([extra] if extra else []))
    base = _ut_section(2025, [_ut_li('Jan. 7, 2025', 'Expanding and Improving Permitting Efficiency', 'Executive Order 2025-01')])
    t.expect(t.read('UT', _ut_site(cox=cox(_ut_section(2026, []), base)))[0]['orders'] == 6, 'Utah: this year\'s heading may be up before its first order is')
    t.raises(lambda: t.read('UT', _ut_site(cox=cox(_ut_section(2026, []), base, _ut_section(2024, [])))), 'no orders under 2024', 'Utah: an older year with no orders stops the read')
    t.raises(lambda: t.read('UT', _ut_site(cox=cox('<div class="x-section"><div><h2>2026</h2><p>May 15, 2026: Executive Order 2026-01 Declaring an emergency</p></div></div>', base))), 'no orders under 2026 that this can read', 'Utah: a section with dates in it and no list this can read stops the read')
    t.raises(lambda: t.read('UT', _ut_site(cox='<html><body><h2>Executive Orders</h2><p>Page not found</p></body></html>')), 'no section for a year', 'Utah: a page with no year sections stops the read')
    t.raises(lambda: t.read('UT', _ut_site(cox=cox(base, base))), 'two sections for one year', 'Utah: two sections for one year stop the read')
    t.raises(lambda: t.read('UT', _ut_site(cox=cox(_ut_section(2025, ['<li>Jan. 7, 2025: Executive Order 2025-01 Expanding permitting efficiency</li>'])))), 'has no link', 'Utah: an entry with no link stops the read')
    t.raises(lambda: t.read('UT', _ut_site(cox=cox(_ut_section(2025, [_ut_li('Feb. 31, 2025', 'Expanding and Improving Permitting Efficiency', 'Executive Order 2025-01')])))), 'not a date', 'Utah: a date that is not a date stops the read')
    t.raises(lambda: t.read('UT', _ut_site(cox=cox(_ut_section(2025, ['<li><a href="https://governor.utah.gov/x.pdf">Executive Order 2025-01 Expanding permitting efficiency</a></li>'])))), 'does not start with a date', 'Utah: an entry with no date stops the read')
    t.raises(lambda: t.read('UT', _ut_site(cox=cox(_ut_section(2025, [_ut_li('Jan. 7, 2024', 'Expanding and Improving Permitting Efficiency', 'Executive Order 2025-01')])))), 'is dated 2024', 'Utah: an entry whose year is not its section\'s stops the read')
    t.raises(lambda: t.read('UT', _ut_site(cox=cox(_ut_section(2025, [_ut_li('Jan. 7, 2025', 'Expanding and Improving Permitting Efficiency', 'Executive Order 2025-02'), _ut_li('Feb. 7, 2025', 'Strengthening Wildfire Preparedness', 'Executive Order 2025-02')])))), 'prints "2025-02"', 'Utah: printed numbers that do not rise stop the read (two orders would share an id)')
    t.raises(lambda: t.read('UT', _ut_site(cox=cox(_ut_section(2025, [_ut_li('Feb. 7, 2025', 'Strengthening Wildfire Preparedness', 'Executive Order 2025-02'), _ut_li('Jan. 7, 2025', 'Expanding and Improving Permitting Efficiency', 'Executive Order 2025-01')])))), 'not in date order', 'Utah: a year listed out of date order stops the read (the numbers of unnumbered orders depend on it)')
    t.raises(lambda: t.read('UT', _ut_site(cox=cox(_ut_section(2025, [_ut_li('Jan. 7, 2025', 'Expanding and Improving Permitting Efficiency', 'Executive Order No. 12')])))), 'in a form this does not read', 'Utah: an order number in a form this does not know stops the read')

    # Governor Herbert's page
    t.raises(lambda: t.read('UT', _ut_site(herbert='<html><body><h2>Executive Documents of Governor Gary R. Herbert</h2><p>Page not found</p></body></html>')), 'no executive order was found', 'Utah: Governor Herbert\'s page with no orders stops the read')
    broken = _ut_herbert()
    broken[2019] = broken[2019] + [_ut_h_entry('03/01/2019', 'Declaring an Emergency', 'Utah Exec. Order No. oops', '/wp-content/uploads/ExecDoc2.pdf')]
    t.raises(lambda: t.read('UT', _ut_site(herbert=_ut_herbert_page(broken))), 'has no date, number or title', 'Utah: an order of 2019 or later on his page with no number this can read stops the read')
    clash = _ut_herbert()
    clash[2021] = clash[2021] + [_ut_h_entry('01/03/2021', 'Declaring an Emergency', 'Utah Executive Order No. 2021-01,', '/wp-content/uploads/ExecDoc3.pdf', 'p')]
    t.raises(lambda: t.read('UT', _ut_site(herbert=_ut_herbert_page(clash))), 'two orders carry the same number', 'Utah: two orders with one number, one on each page, stop the read')


# ───────────────────────────── Vermont ─────────────────────────────
def _vt_item(heading, day, summary=None, href=None):
    """One item of the list as the site writes it: the heading in a <span> in the h2 link, the category, the date as text, the summary line when there is one, and the "Read more" link."""
    href = href or '/document/' + re.sub(r'[^a-z0-9]+', '-', heading.lower()).strip('-')
    summ = f'            <div class="field field--name-field-summary field--type-string-long field--label-hidden field__item">{summary}</div>\n' if summary else ''
    return ('<div class="views-row"><article data-history-node-id="7491" about="' + href + '">\n\n  \n      <h2 class="margin-0">\n      <a href="' + href + '" rel="bookmark">\n      <span>' + heading + '</span>\n</a>\n    </h2>\n    \n\n  \n  <div>\n    \n\n'
            '            <div class="field field--name-field-doc-category field--type-entity-reference field--label-hidden field__item"><a href="/document-types/executive-orders" hreflang="en">Executive Orders</a></div>\n      \n\n'
            '            <div class="field field--name-field-date field--type-datetime field--label-hidden field__item">' + day + '</div>\n' + summ +
            '      <ul class="links inline usa-list usa-list--unstyled"><li><a href="' + href + '" rel="tag" title="' + heading + '" hreflang="en">Read more<span class="visually-hidden"> about ' + heading + '</span></a></li></ul>\n  </div>\n\n</article>\n</div>\n    ')


def _vt_list_page(items, n, total):
    """A page of the list: its items, then the pager (a link to each page near this one, "Next" unless this is the last of `total`, and the link to the last page that every page has)."""
    nxt = ('<li class="usa-pagination__item usa-pagination__arrow">\n <a href="?page=' + str(n + 1) + '" class="usa-pagination__link usa-pagination__next-page" aria-label="Next page" >\n'
           ' <span class="usa-pagination__link-text"> Next </span>\n </a>\n </li>\n ') if n + 1 < total else ''
    return ('<html><body><div class="usa-layout-docs__main"><h1 class="margin-0">Executive Orders</h1><div class="views-element-container"><div class="js-view-dom-id-3078">\n <header><div about="/document-types/executive-orders">'
            '<p>The following are Executive Orders issued by Governor Philip B. Scott.</p></div></header>\n ' + ''.join(items) + '\n <nav aria-label="Pagination" class="usa-pagination">\n <ul class="usa-pagination__list js-pager__items">\n'
            ' <li class="usa-pagination__item usa-pagination__page-no">\n <a href="?page=0" aria-label="Page 1" class="usa-pagination__button">1</a>\n </li>\n ' + nxt +
            '<li class="usa-pagination__item usa-pagination__arrow">\n <a href="?page=' + str(total - 1) + '" class="usa-pagination__link usa-pagination__last-page" aria-label="Last page" ><span> Last </span></a>\n </li>\n </ul>\n </nav></div></div></div></body></html>')


def _vt_order_page(heading, day, link_text, file_name):
    """An order's own page: the heading in the h1, the article with the date and the link to its PDF (the link text is what the editors typed, the title attribute is the file's name), and PDF links in
    the header and the footer that are not the order's."""
    return ('<html><body><header><a href="/sites/scott/files/documents/Accessibility.pdf" type="application/pdf">Artificial Intelligence statement.pdf</a></header><main><div class="usa-layout-docs__main"><h1 class="margin-0">\n  <span>' + heading + '</span>\n</h1>\n'
            '<article data-history-node-id="7491" about="/document/x">\n <div>\n <div class="field field--name-field-doc-category field--type-entity-reference field--label-hidden field__item"><a href="/document-types/executive-orders" hreflang="en">Executive Orders</a></div>\n'
            ' <div class="field field--name-field-date field--type-datetime field--label-hidden field__item">' + day + '</div>\n <div class="field field--name-field-file field--type-file field--label-above">\n <div class="title">File</div>\n'
            ' <div class="field__item"><span class="file file--mime-application-pdf file--application-pdf"><a href="/sites/scott/files/documents/' + file_name.replace(' ', '%20') + '" type="application/pdf" title="' + file_name + '">' + link_text + '</a></span>\n'
            ' <span>(401.7 KB)</span>\n</div>\n </div>\n </div>\n</article></div></main><footer><a href="/sites/scott/files/documents/Accessibility.pdf" type="application/pdf">Artificial Intelligence statement.pdf</a></footer></body></html>')


def _vt_site(pages, orders=None, more_after=False):
    """The Governor's site, canned: the pages of the list (each a list of items) and, by address, the order pages. `more_after` has the pager offer one page more than there are."""
    site = _Site()
    for n, items in enumerate(pages):
        site.pages[Vermont().list_url(n)] = _vt_list_page(items, n, len(pages) + (1 if more_after else 0))
    for path, page in (orders or {}).items():
        site.pages[Vermont.HOST + path] = page
    return site


def test_vermont(t):
    host = Vermont.HOST
    ai = 'Establishing the Vermont AI Economic Taskforce'
    p07, p06 = '/document/executive-order-no-07-26', '/document/eo-06-26-local-media-considerations-state-marketing-and-advertising-purchasing'
    # Newest first, as the list is. Made up, to show what the rule must do with them: No. 07-26 (the real list stops at 06-26: it is a new order with no summary, whose PDF is named for its title), the addendum to 04-26,
    # the second ADDENDUM 8 (its summary), and the AI order of 2019 (title first, and "Excutive" as four of 2019 are spelt). The rest is as the list has it, down to the two items of 2017 out of order.
    items = [('EXECUTIVE ORDER NO. 07-26', 'September 1, 2026', None, p07),
             ('ADDENDUM 1 TO EXECUTIVE ORDER NO. 04-26', 'August 3, 2026', 'Extending the Vermont AI Economic Taskforce'),
             ('EXECUTIVE ORDER NO. 06-26', 'July 23, 2026', None, p06),
             ('EXECUTIVE ORDER NO. 04-26', 'May 18, 2026', ai, '/document/executive-order-no-04-26'),
             ('EXECUTIVE ORDER NO. 02-26', 'February 16, 2026', 'Transfer of Property in Pittsford from ANR Fish and Wildlife to Agency of Transportation'),
             ('EXECUTIVE ORDER NO. 01-26', 'February 16, 2026', 'Transfer of Property in Pittsford from ANR Fish and Wildlife to Agency of Transportation'),
             ('ADDENDUM 5 to AMENDED and RESTATED EXECUTIVE ORDER NO. 03-23', 'December 31, 2024', 'Extended Environmental Regulatory Relief'),
             ('AMENDED and RESTATED EXECUTIVE ORDER NO. 03-23', 'July 10, 2024', 'Declaration of State of Emergency, Guard Call-Out and Activation of Emergency Operations Center'),
             ('DIRECTIVE NO. 1', 'August 25, 2023', 'Gubernatorial Directive to the Secretary of the Agency of Transportation'),
             ('ADDENDUM 8 TO AMENDED AND RESTATED EXECUTIVE ORDER 01-20', 'November 20, 2020', 'Extension of State of Emergency Declared March 13, 2020', '/content/addendum-8-amended-and-restated-executive-order-01-20-'),
             ('ADDENDUM 8 TO AMENDED AND RESTATED EXECUTIVE ORDER 01-20', 'November 13, 2020', 'Pilot of Generative AI in Emergency Dispatch', '/content/addendum-8-amended-and-restated-executive-order-01-20'),
             ('Racial Equity Task Force (Executive Order 02-20)', 'June 1, 2020', None, '/content/racial-equity-task-force-executive-order-02-20'),
             ('ADDENDUM 12 TO EXECUTIVE ORDER 01-20', 'May 1, 2020', None, '/content/addendum-12-executive-order-01-20'),
             ('Artificial Intelligence Advisory Council (Excutive Order 07-19)', 'September 8, 2019', 'The Council created by this Executive Order shall be a consultative body.', '/content/artificial-intelligence-advisory-council-excutive-order-07-19'),
             ('Interagency Committee on Chemical Management (Executive Order 02-19)', 'March 14, 2019', None, '/content/interagency-committee-chemical-management-executive-order-02-19'),
             ('State Emergency Management Plan Promulgation (Executive Order 01-19)', 'January 8, 2019', 'An Executive Order promulgating the Vermont State Emergency Management Plan.', '/content/state-emergency-management-plan-promulgation-executive-order-01-19'),
             ('Creation of the Agency of Economic Opportunity (Executive Order 05-17)', 'January 15, 2017', 'An Executive Order to create an Agency of Economic Opportunity.', '/content/creation-agency-economic-opportunity-executive-order-05-17'),
             ('Creation of the Agency of Digital Services (Executive Order 06-17)', 'January 17, 2017', 'An Executive Order to create an Agency of Digital Services.', '/content/creation-agency-digital-services-executive-order-06-17')]
    items = [_vt_item(*i) for i in items]
    pages = [items[0:5], [items[4]] + items[5:10], items[10:15], items[15:18], [_vt_item(f'Executive Order No. 0{i} of 2016', 'May 1, 2016') for i in range(1, 4)]]     # the item that ends page 0 opens page 1, as the list can
    orders = {p07: _vt_order_page('EXECUTIVE ORDER NO. 07-26', 'September 1, 2026', 'EO 07-26 - Responsible Use of Artificial Intelligence in State Government.pdf', 'EO 07-26 - Responsible Use of Artificial Intelligence in State Government.pdf'),
              p06: _vt_order_page('EXECUTIVE ORDER NO. 06-26', 'July 23, 2026', 'EO 06-26 - Local Media Considerations in State Marketing and Advertising Purchasing.pdf', 'EO 06-26 - Local Media Considerations in State Marketing and Advertising Purchasing.pdf'),
              '/content/addendum-12-executive-order-01-20': _vt_order_page('ADDENDUM 12 TO EXECUTIVE ORDER 01-20', 'May 1, 2020', 'Addendum 12 - Artificial Intelligence in Emergency Dispatch.pdf', 'Addendum 12 - Artificial Intelligence in Emergency Dispatch.pdf')}
    site = _vt_site(pages, orders, more_after=True)
    rec, out = t.read('VT', site)
    by = {r['id']: r for r in out}
    t.expect(rec['orders'] == 16 and rec['latest'] == {'number': '07-26', 'date': '2026-09-01'} and rec['from'] == '2019-01-08' and rec['judged'] == 'title',
             'Vermont: sixteen items are counted since 2019 (a numbered order, an addendum, a directive and a restatement alike; an item given twice and the three of 2016 and 2017 are not), the newest is No. 07-26, and the record says titles are judged')
    t.expect(len(site.asked('executive-orders?page=')) + 1 == 5 and site.asked('page=5') == [] and sorted(h for h in site.hits if '?page' not in h and h != Vermont().list_url(0)) == sorted([host + p07, host + p06]),
             'Vermont: the read stops at the first page of the list that is all older than 2019 although the pager offers more, and asks for the page of the two numbered orders with no summary and no other (an addendum with no summary is judged by its heading)')
    t.expect([r['id'] for r in out] == ['eo-vt-07-26', 'eo-vt-addendum-1-to-executive-order-no-04-26', 'eo-vt-04-26', 'eo-vt-addendum-8-amended-and-restated-executive-order-01-20', 'eo-vt-07-19'],
             'Vermont: the items listed are those whose title names AI, newest first: a numbered order by its number, any other item by its address')
    a = by['eo-vt-04-26']
    t.expect(a['title'] == 'Executive Order 04-26: Establishing the Vermont AI Economic Taskforce' and a['inTitle'] is True and a['mentions'] is None and a['what'].endswith(TITLE_ONLY) and a['date'] == '2026-05-18'
             and a['url'] == host + '/document/executive-order-no-04-26' and a['outcome'] == NO_STATUS and a['body'] == 'Governor of Vermont' and 'summary line' in a['what'],
             'Vermont: No. 04-26 is listed by the summary line that is its title (its heading is only its number), with no count of mentions')
    b = by['eo-vt-07-26']
    t.expect(b['title'] == 'Executive Order 07-26: Responsible Use of Artificial Intelligence in State Government' and 'name of its PDF' in b['what'] and b['what'].endswith(TITLE_ONLY) and 'eo-vt-06-26' not in by,
             'Vermont: a new order with no summary is judged by the name of its PDF (not the PDF), without the "EO 07-26 -" in front; the footer\'s own PDF link is not taken for it')
    c = by['eo-vt-addendum-1-to-executive-order-no-04-26']
    t.expect(c['title'] == 'Addendum 1 to Executive Order No. 04-26: Extending the Vermont AI Economic Taskforce' and 'eo-vt-04-26' in by,
             'Vermont: an addendum is an item of its own, judged by its heading and its summary, with the heading\'s capitals made ordinary, and it does not take its parent\'s number')
    d = by['eo-vt-07-19']
    t.expect(d['title'] == 'Executive Order 07-19: Artificial Intelligence Advisory Council' and 'title in its heading' in d['what'],
             'Vermont: an order of 2019 whose heading is its title and whose number is last, "Excutive" misspelt, is judged by its heading and numbered from the parentheses')
    t.expect(by['eo-vt-addendum-8-amended-and-restated-executive-order-01-20']['title'].endswith('Pilot of Generative AI in Emergency Dispatch') and states_problems([rec], out, t.rule) == [],
             'Vermont: two items headed alike are two orders (their addresses differ), and the record and rows pass the checks')
    # numbers and ids
    two = _vt_site([[_vt_item('ADDENDUM 9', 'May 1, 2026', 'Generative AI Pilot', '/document/addendum-9'), _vt_item('ADDENDUM 9', 'May 2, 2026', 'Generative AI Pilot', '/content/addendum-9'),
                     _vt_item('EXECUTIVE ORDER NO. 04-26', 'May 18, 2026', ai, '/document/executive-order-no-04-26'), _vt_item('EXECUTIVE ORDER NO. 04-26', 'May 19, 2026', ai, '/document/executive-order-no-04-26-0')]])
    rec2, out2 = t.read('VT', two)
    t.expect(sorted(r['id'] for r in out2) == ['eo-vt-04-26', 'eo-vt-addendum-9', 'eo-vt-addendum-9-2', 'eo-vt-executive-order-no-04-26-0'] and states_problems([rec2], out2, t.rule) == [],
             'Vermont: two items that would have one id are told apart (the earlier keeps the number, or the address, and the other gets its own address or a "-2")')
    add = t.read('VT', _vt_site([[_vt_item('ADDENDUM 5 to AMENDED and RESTATED EXECUTIVE ORDER NO. 03-23', 'December 31, 2024', 'Extended Environmental Regulatory Relief')]]))
    t.expect(add[0]['latest']['number'] == '03-23 Addendum 5' and add[1] == [],
             'Vermont: when the newest item is an addendum, the latest number the page shows is its parent\'s with "Addendum 5"')
    same = t.read('VT', _vt_site([[_vt_item('ADDENDUM 1 TO EXECUTIVE ORDER NO. 04-26', 'May 18, 2026', 'Extending the Vermont AI Economic Taskforce'), _vt_item('EXECUTIVE ORDER NO. 02-26', 'May 18, 2026', 'Transfer of Property')]]))
    t.expect(same[0]['latest'] == {'number': '02-26', 'date': '2026-05-18'} and [r['id'] for r in same[1]] == ['eo-vt-addendum-1-to-executive-order-no-04-26'],
             'Vermont: on a day with an order and an addendum to another, the latest number the page shows is the order\'s')
    odd = t.read('VT', _vt_site([[_vt_item('GUBERNATORIAL ORDER ON ARTIFICIAL INTELLIGENCE', 'May 1, 2026', 'Use by State Agencies')]]))[1]
    t.expect([(r['id'], r['title']) for r in odd] == [('eo-vt-gubernatorial-order-on-artificial-intelligence', 'Gubernatorial Order on Artificial Intelligence: Use by State Agencies')],
             'Vermont: a heading in a form not known is still read, by its heading and summary, and named by its address')
    # a numbered order with no summary and no page, and the switch for reading pages
    t.expect(t.read('VT', _vt_site([[_vt_item('EXECUTIVE ORDER NO. 07-26', 'September 1, 2026', None, p07)]]))[1] == [],
             'Vermont: a numbered order with no summary whose page is gone is not listed, and does not stop the read')
    Vermont.PAGE_TITLES = False
    try:
        off = _vt_site([[_vt_item('EXECUTIVE ORDER NO. 07-26', 'September 1, 2026', None, p07)]], orders)
        t.expect(t.read('VT', off)[1] == [] and off.asked('/document/') == [], 'Vermont: with the switch off no page of an order is read')
    finally:
        Vermont.PAGE_TITLES = True
    t.expect([Vermont.file_title(n) for n in ('Establishing the Vermont AI Economic Taskforce - EO 04-26.pdf', 'EO 06-26 - Local Media Considerations in State Marketing and Advertising Purchasing.pdf',
                                               'EO 05-26 - Expanding Affordable Health Insurance Choices for Vermonters (1).pdf', 'Expanding Affordable Health Insurance Choices for Vermonters', 'EO 05-26.pdf')]
             == ['Establishing the Vermont AI Economic Taskforce', 'Local Media Considerations in State Marketing and Advertising Purchasing', 'Expanding Affordable Health Insurance Choices for Vermonters',
                 'Expanding Affordable Health Insurance Choices for Vermonters', ''],
             'Vermont: the name of a PDF is a title without ".pdf", without the order\'s number in front or behind, and without a "(1)"')
    # the next day, and a list that has lost an item (a hidden one is not in that day's read)
    t.expect(t.read('VT', _vt_site(pages, orders, more_after=True), old=(rec, out)) == (rec, out), 'Vermont: reading again gives the same record and rows (nothing is kept)')
    t.raises(lambda: t.read('VT', _vt_site([pages[0][:3] + pages[0][4:]] + pages[1:], orders, more_after=True), old=(rec, out)), 'fewer than', 'Vermont: a list with fewer items than the last read stops the read, and the last good read is kept')
    # what stops the read
    t.raises(lambda: t.read('VT', _Site({Vermont().list_url(0): '<html><body>Access denied</body></html>'})), 'has no items', 'Vermont: a page that is not the list stops the read')
    t.raises(lambda: t.read('VT', _vt_site([[_vt_item('EXECUTIVE ORDER NO. 04-26', 'Soon', ai)]])), 'a date this cannot read', 'Vermont: a date that is not a date stops the read')
    t.raises(lambda: t.read('VT', _Site({Vermont().list_url(0): '<div class="views-row"><article about="/document/x"><h2><span>EXECUTIVE ORDER NO. 04-26</span></h2></article></div>'})), 'no heading link or no date',
             'Vermont: an item with no heading link stops the read')
    t.raises(lambda: t.read('VT', _vt_site([[_vt_item('EXECUTIVE ORDER NO. 04-26', 'May 18, 2026', ai, 'https://example.com/order')]])), 'not governor.vermont.gov', 'Vermont: a link off the Governor\'s site stops the read')
    t.raises(lambda: t.read('VT', _vt_site([[_vt_item('Executive Order No. 01 of 2016', 'May 1, 2016')]])), 'no executive order since 2019', 'Vermont: a list with nothing since 2019 stops the read')
    cap = Vermont.MAX_PAGES
    Vermont.MAX_PAGES = 2
    try:
        t.raises(lambda: t.read('VT', _vt_site([[_vt_item('EXECUTIVE ORDER NO. 02-26', 'May 18, 2026', ai)], [_vt_item('EXECUTIVE ORDER NO. 01-26', 'May 17, 2026', ai)]], more_after=True)), 'more than 2 pages',
                 'Vermont: a pager that does not end stops the read')
    finally:
        Vermont.MAX_PAGES = cap


# ───────────────────────────── Virginia ─────────────────────────────
_va_ai = 'The agencies shall use artificial intelligence (AI) with care, and the AI working group shall report on AI use. '      # 4 mentions
_va_nine = 'The agencies shall use AI with care, and report on AI use and on AI risks. ' * 3                                         # 9 mentions: one short of being listed


def _va_issues(today):
    """The Register's issues as its archive lists them: every two weeks from 35:10 (2019-01-07), 26 to a volume, the next volume starting again at 1."""
    out, vol, iss, day = [], 35, 10, datetime.date(2019, 1, 7)
    while day <= today:
        out.append((vol, iss, day))
        vol, iss, day = (vol, iss + 1, day + datetime.timedelta(days=14)) if iss < 26 else (vol + 1, 1, day + datetime.timedelta(days=14))
    return out


def _va_archive(issues):
    """The archive page: every issue a link with its date, newest first, the issue number plain in the text and zero-padded in the link."""
    return ("<html><body><div id=\"ContentPlaceHolder1_ArchiveIssues\"><div class='archiveContainer columns' id='43'>"
            + ''.join(f"<div class='archiveDetail' ><a href='toc.aspx?voliss={v}:{i:02d}'>{d.strftime('%b %d, %Y')} (Issue {i})</a><div class='archivePDF'>&nbsp;<a href='http://register.dls.virginia.gov/vol{v}/iss{i:02d}/v{v}i{i:02d}.pdf'>PDF</a></div></div>"
                      for v, i, d in reversed(issues)) + '</div></div></body></html>')


def _va_list(items):
    """The Governor's page: its list of orders and directives twice, in two tab panes. An item is a paragraph, class eoselect for an order and edselect for a directive, with a PDF link
    named "EO-<number> <title>", and the date in an <em> after "~"."""
    def one(kind, n, title, when):
        path = f'/media/governorvirginiagov/governor-of-virginia/pdf/{kind.lower()}/{kind}-{n}-' + '-'.join(title.split()[:3]) + '.pdf'
        return f'<p class="{"eoselect" if kind == "EO" else "edselect"}"><a href="{path}" target="_blank">{kind}-{n} {title}</a>&nbsp;&nbsp;~<em> {when}</em></p>'
    ps = ''.join(one(*i) for i in items)
    return ('<html><body><p><em>Executive Orders and Directives in effect that were issued by former Governors of Virginia can be viewed&nbsp;<a href="https://lva.primo.exlibrisgroup.com/">here</a></em>.</p>\n'
            '<div id="grantsTabContent" class="tab-content">\n\n<div id="orders" class="tab-pane active in">\n\n<div class="executiveactions">\n' + ps + '\n</div>\n</div>\n'
            '<div id="directives" class="tab-pane">\n<div class="executiveactions">\n' + ps + '\n</div>\n</div>\n</div></body></html>')


def _va_page(vol, iss, day, section):
    """One issue's "Governor (Exec. Order)" page: a title, the empty divs of the other sections, and the Governor's section in divMisc, which is empty in most issues."""
    empty = ''.join(f'<div id="ContentPlaceHolder1_div{n}" class="inthisissue"></div>\n' for n in ('RegInfo', 'PubDates', 'Petitions', 'PRSBIR', 'NOIRA', 'Regs', 'Guidance'))
    return (f'<html><head><title>\n\tGovernor (Exec. Order), Vol. {vol} Iss. {iss} {day.strftime("%b %d, %Y")}\n</title></head><body>\n' + empty
            + f'<div id="ContentPlaceHolder1_divMisc" class="inthisissue">{section}</div>\n<div id="ContentPlaceHolder1_divGenNotices" class="inthisissue"></div>\n</body></html>')


def _va_new(heading, title, body, signed, who='Abigail D. Spanberger', at='this'):
    """An order as the Register prints the current Governor's: a heading (underlined), the title (bold), the paragraphs, the signing line and the signature, a <p> each."""
    return (f'<p><u>{heading} </u></p>\n<p><b>{title}</b></p>\n' + ''.join(f'<p class="sectbl">{b}</p>\n' for b in body)
            + f'<p class="sectbl">Given under my hand and under the Seal of the Commonwealth of Virginia {at} {signed}.</p>\n<p class="sectbl">/s/ {who}, Governor</p>\n')


def _va_word(heading, title, body, signed, who='Ralph&nbsp;S.&nbsp;Northam'):
    """An order as the Register printed Governor Northam's in 2019 and 2020 (Word's markup): the signature is a name, a <br> and "Governor", and the signing line may give the day in words."""
    span = lambda x: f"<span style='font-family:\"TimesNewRomanPSMT\",serif'>{x}</span>"
    return (f"<p class=SECTbl style='margin-top:0in'><u>{span(heading)}</u></p><p class=CENTER style='margin-top:6.0pt'>{title}</p>"
            + ''.join(f'<p class=SECTbl>{span(b)}</p>' for b in body)
            + f'<p class=SECTbl>{span("Given under my hand and under the Seal of the Commonwealth of Virginia this " + signed + ".")}</p><p class=SECTbl>{span("/s/&nbsp;" + who + "<br> Governor")}</p>')


def _va_site(sections=None, items=(), skip=None, until=None):
    """A whole canned Register and Governor's page. `sections` maps an issue's date (ISO) to its Governor section, and every other issue has none; `skip` is the date of an issue the archive leaves out, `until` the date after which it lists none."""
    issues = _va_issues(datetime.date(2026, 12, 4))
    assert all(k in {d.isoformat() for _, _, d in issues} for k in (sections or {})), 'a fixture names a date that is not a Register issue'
    pages = {Virginia.LIST: _va_list(items), Virginia.ARCHIVE: _va_archive([x for x in issues if x[2].isoformat() != skip and (not until or x[2] <= until)])}
    for v, i, d in issues:
        pages[Virginia().issue_url(v, f'{i:02d}')] = _va_page(v, i, d, (sections or {}).get(d.isoformat(), ''))
    return _Site(pages)


def _va_stubs(section, day='2026-10-19', vol=43, iss=5):
    """What the reader makes of one issue's section, without a read around it."""
    return Virginia().issue(str(vol), f'{iss:02d}', day, _va_page(vol, iss, datetime.date.fromisoformat(day), section))


def _va_world():
    """Orders of every kind the Register has printed, each in the markup of its time, and the current Governor's list: what the tests read. Returns (sections by issue date, list items)."""
    sections = {
        '2026-10-19': (_va_new('EXECUTIVE ORDER 21 (2026)', 'DECLARATION OF EMERGENCY DUE TO SEVERE DROUGHT IMPACTS ON FARMS', [FILL], '16th day of September 2026')
                       + _va_new('EXECUTIVE ORDER 22 (2026)', 'ESTABLISHING NEW NATION-LEADING STANDARDS AND INITIATIVES TO RESPOND TO RISK FROM ARTIFICIAL INTELLIGENCE', [FILL, _va_ai * 4], '18th day of September 2026')),
        '2025-03-10': (_va_new('EXECUTIVE ORDER NUMBER FORTY-FIVE (2025)', 'DECLARATION OF A STATE OF EMERGENCY DUE TO SEVERE WINTER WEATHER', [FILL], '10th day of February 2025', 'Glenn Youngkin')
                       + _va_new('EXECUTIVE ORDER NUMBER FORTY-SIX (2025)', 'BANNING THE USE OF DEEPSEEK ARTIFICIAL INTELLIGENCE ON STATE GOVERNMENT TECHNOLOGY', [FILL, 'DeepSeek is a risk. ' + _va_nine], '11th day of February 2025', 'Glenn Youngkin')
                       + _va_new('EXECUTIVE ORDER NUMBER FORTY-SEVEN (2025)', 'KEEPING VIRGINIANS SAFE FROM DANGEROUS CRIMINAL ILLEGAL IMMIGRANTS', [FILL, _va_ai * 4], '27th day of February 2025', 'Glenn Youngkin')),
        '2024-02-12': ('<p><b>IMPLEMENTATION OF STANDARDS FOR THE SAFE USE OF ARTIFICIAL </b><b>INTELLIGENCE ACROSS THE COMMONWEALTH</b></p>\n<p>' + _va_ai * 4 + '</p>\n<p><b><u>Effective Date of the Executive Order</u></b></p>\n'
                       '<p>This Executive Order shall be effective upon signing. Given under my hand and under the Seal of the Commonwealth of Virginia this 18th day of January 2024.</p>\n<p>/s/ Glenn Youngkin, Governor</p>'),
        '2024-11-04': ('<p class="center0"><b>Executive Order</b></p>\n<p class="center0"><b>Number Thirty-One (2024)</b></p>\n<p class="center0"><b>Establishment of Multi-Agency Data Sharing Protocols </b></p>\n<p><span>' + FILL
                       + '</span></p>\n<p><span>Given under my hand and under the Seal of the Commonwealth of Virginia, this 7th day of June 2024.</span></p>\n<p><span>/s/ Glenn Youngkin, Governor</span></p>'),
        '2020-02-03': '<h1><a name="_Toc10469958"></a>GOVERNOR</h1>' + _va_word('EXECUTIVE ORDER NUMBER FORTY-EIGHT (2020)', 'Establishment of the Virginia Data Commission', [FILL, _va_ai * 4], '7th day of January, 2020'),
        '2019-12-09': ('<h1>GOVERNOR</h1><p class=SECTbl><u>EXECUTIVE ORDER NUMBER FORTY-FIVE (2019)</u></p><p class=CENTER>Floodplain Management Requirements for State Agencies</p><p class=SECTbl>' + _va_ai * 4
                       + '</p><p class=SECTbl>This Executive Order shall be effective November 15, 2019.</p><p class=SECTbl>/s/ Ralph S. Northam Governor</p>'),
        '2019-06-24': '<h1>GOVERNOR</h1>' + _va_word('EXECUTIVE ORDER NUMBER THIRTY-TWO (2019)', 'Establishment of the Commission to Examine Racial Inequity in Virginia Law', [FILL], 'fourth day of June, 2019'),
        '2019-01-07': '<h1>GOVERNOR</h1>' + _va_word('EXECUTIVE ORDER NUMBER TWENTY-SIX (2018)', 'Declaration of a State of Emergency for the Commonwealth of Virginia', [FILL], '8th day of December, 2018'),
        '2026-06-01': _va_new('EXECUTIVE ORDER 14 (2026)', "STRENGTHENING VIRGINIA'S ECONOMIC COMPETITIVENESS", [FILL, _va_ai * 4], '7th day of May 2026'),
        '2026-04-06': _va_new('EXECUTIVE ORDER 14 (2026)', 'ESTABLISHING THE ROLE OF CHIEF ENERGY OFFICER', [FILL], '25th day of March 2026'),
        '2026-07-13': _va_new('EXECUTIVE ORDER 18 (2026)', 'DESIGNATION OF EXECUTIVE BRANCH OFFICERS AND EMPLOYEES REQUIRED TO FILE FINANCIAL DISCLOSURE STATEMENTS', [FILL, _va_ai * 3], '30th day of June 2026')
                      + _va_new('EXECUTIVE ORDER 17 (2026)', 'DEVELOPMENT AND REVIEW OF STATE AGENCY REGULATIONS', [FILL], '30th day of June 2026'),
        '2026-07-27': _va_new('EXECUTIVE ORDER 18 (2026)', 'DESIGNATION OF EXECUTIVE BRANCH OFFICERS AND EMPLOYEES REQUIRED TO FILE FINANCIAL DISCLOSURE STATEMENTS', [FILL, _va_ai * 3], '30th day of June 2026')
                      + _va_new('EXECUTIVE ORDER 17 (2026)', 'DEVELOPMENT AND REVIEW OF STATE AGENCY REGULATIONS', [FILL], '30th day of June 2026'),
    }
    items = [('EO', 24, 'Establishing the Artificial Intelligence Advisory Council', 'November 30, 2026'), ('EO', 23, 'Declaration of a State of Emergency Due to Severe Coastal Storm', 'November 27, 2026'),
             ('ED', 6, 'Directing Preparedness for Cyber Threats Posed by Artificial Intelligence', 'October 23, 2026'),
             ('EO', 22, 'Establishing New Nation-Leading Standards and Initiatives to Respond to Risk From Artificial Intelligence', 'September 18, 2026'),
             ('EO', 21, 'Declaration of Emergency Due to Severe Drought Impacts on Farms', 'September 16, 2026'), ('EO', 18, 'Designation of Executive Branch Officers Required to File Disclosure Statements', 'June 30, 2026'),
             ('EO', 17, 'Development and Review of State Agency Regulations', 'June 30, 2026'),
             ('EO', 15, 'Strengthening Virginia’s Economic Competitiveness', 'May 7, 2026'), ('EO', 14, 'Establishing the Role of Chief Energy Officer', 'March 25, 2026')]
    return sections, items


def _va_checks(t):
    sections, items = _va_world()
    rec, rows = t.read('VA', _va_site(sections, items))
    by = {r['id']: r for r in rows}
    t.expect(rec['orders'] == 16 and rec['from'] == '2019-06-04' and rec['latest'] == {'number': '24', 'date': '2026-11-30'} and rec['judged'] == 'both',
             f'Virginia: every order is counted once, on the Governor\'s list and in the Register together, a second print and a 2018 order not at all ({rec["orders"]}, from {rec["from"]}, newest {rec["latest"]})')
    t.expect(sorted(by) == ['eo-va-northam-45', 'eo-va-northam-48', 'eo-va-spanberger-15', 'eo-va-spanberger-18', 'eo-va-spanberger-22', 'eo-va-spanberger-24', 'eo-va-youngkin-20240118', 'eo-va-youngkin-46', 'eo-va-youngkin-47'],
             'Virginia: the orders listed are those whose title names AI or whose text does it ten times, from both sources: ' + str(sorted(by)))
    t.expect(states_problems([rec], rows, t.rule) == [], 'Virginia: the record and rows pass the checks')
    # on the Governor's list and in the Register: one row, the list's PDF and title, the Register's text
    m = by['eo-va-spanberger-22']
    t.expect(m['mentions'] == 17 and m['inTitle'] is True and m['url'].startswith('https://www.governor.virginia.gov/media/') and m['url'].endswith('.pdf') and not m['what'].endswith(TITLE_ONLY)
             and m['title'] == 'Executive Order 22 (2026): Establishing New Nation-Leading Standards and Initiatives to Respond to Risk From Artificial Intelligence' and m['date'] == '2026-09-18'
             and 'printed it on October 19, 2026' in m['what'] and 'titled' not in m['what'], 'Virginia: an order on both is one row, with the list\'s PDF and wording and the Register\'s text counted')
    # on the list only: judged by its title, which the row says; and a directive is not an order
    p = by['eo-va-spanberger-24']
    t.expect(p['mentions'] is None and p['inTitle'] is True and p['what'].endswith(TITLE_ONLY) and 'dated November 30, 2026' in p['what'] and not any('-6' in i for i in by),
             'Virginia: an order the Register has not printed yet is listed by its title alone, and an executive directive is not read')
    # the Register's number is a typo (14 for the 15th order): the list's day and number are the order's
    f = by['eo-va-spanberger-15']
    t.expect(f['mentions'] == 16 and 'eo-va-spanberger-14' not in by and f['inTitle'] is False and f['title'] == 'Executive Order 15 (2026): Strengthening Virginia’s Economic Competitiveness',
             'Virginia: the Register\'s misprinted number gives way to the Governor\'s list when they are one order')
    # two orders signed on one day are told apart by their numbers, wherever they stand on the page, and a second print of them adds nothing
    t.expect(by['eo-va-spanberger-18']['mentions'] == 12 and by['eo-va-spanberger-18']['title'].startswith('Executive Order 18 (2026): Designation of Executive Branch Officers') and 'eo-va-spanberger-17' not in by
             and 'printed it on July 13, 2026' in by['eo-va-spanberger-18']['what'] and 'titled "Designation of Executive Branch Officers and Employees Required to File Financial Disclosure Statements".' in by['eo-va-spanberger-18']['what'],
             'Virginia: two orders signed on one day are matched by number, a second print is not another order, and a title that differs from the list\'s is given')
    # several orders on one page: each is counted on its own words, and the title is given its capitals back (DeepSeek)
    t.expect(by['eo-va-youngkin-46']['mentions'] == 10 and by['eo-va-youngkin-47']['mentions'] == 16 and by['eo-va-youngkin-46']['inTitle'] is True and by['eo-va-youngkin-47']['inTitle'] is False,
             'Virginia: an order is judged on its own part of a page that holds three')
    t.expect(by['eo-va-youngkin-46']['title'] == 'Executive Order 46 (2025): Banning the Use of DeepSeek Artificial Intelligence on State Government Technology', 'Virginia: a title printed in capitals is read in the ordinary way, and keeps the capital inside a word')
    t.expect(by['eo-va-youngkin-46']['what'] == 'Signed on February 11, 2025; printed in the Virginia Register of Regulations on March 10, 2025.' and by['eo-va-youngkin-46']['url'] == 'https://register.dls.virginia.gov/issue.aspx?voliss=41:15&type=7',
             'Virginia: an order only the Register has says when it was signed and when the Register printed it, and links the Register')
    # the order printed with no heading and no number
    h = by['eo-va-youngkin-20240118']
    t.expect(h['title'] == 'Executive Order of January 18, 2024: Implementation of Standards for the Safe Use of Artificial Intelligence Across the Commonwealth' and h['date'] == '2024-01-18' and h['mentions'] == 17
             and 'without its number' in h['what'], 'Virginia: an order printed with no heading is named by its date, and its title (set in two runs of bold) is whole')
    # Governor Northam's, in Word's markup: the day in words, and the date the Register printed it when the order gives none
    t.expect(by['eo-va-northam-48']['what'] == 'Signed on January 7, 2020; printed in the Virginia Register of Regulations on February 3, 2020.' and by['eo-va-northam-48']['mentions'] == 16,
             'Virginia: Governor Northam\'s orders are read from Word\'s markup, the Governor in the id')
    t.expect(by['eo-va-northam-45']['date'] == '2019-12-09' and 'gives no date of signing' in by['eo-va-northam-45']['what'], 'Virginia: an order that shows no date of signing is dated by the Register\'s issue, and the row says so')
    w = _va_stubs('<h1>GOVERNOR</h1>' + _va_word('EXECUTIVE ORDER NUMBER THIRTY-TWO (2019)', 'Establishment of the Commission', [FILL], 'fourth day of June, 2019'), '2019-06-24', 35, 22)
    t.expect([(o['n'], o['date'], o['governor'], o['title'], o['dated']) for o in w] == [(32, '2019-06-04', 'northam', 'Establishment of the Commission', 'signed')], 'Virginia: a signing day written in words is read, and the signature with its <br>')
    # the headings and dates of the real pages
    j = _va_stubs(_va_word('EXECUTIVE ORDER NUMBER SIXTY-ONE (2020) AND AMENDED ORDER OF PUBLIC HEALTH EMERGENCY THREE', 'Phase One Easing', [FILL], '19th day of May, 2020'), '2020-06-08', 36, 21)
    t.expect([(o['n'], o['amend'], Virginia().row_id(o)) for o in j] == [(61, 1, 'eo-va-northam-61-amended')], 'Virginia: an order printed again with an amended health order is an amended order, with an id of its own')
    k = _va_stubs(_va_new('SECOND AMENDED EXECUTIVE ORDER NUMBER SIXTY-FOUR (2020)', 'DECLARATION OF A STATE OF EMERGENCY', [FILL], '3rd day of June, 2020', 'Ralph S. Northam'), '2020-06-22', 36, 22)
    t.expect([(o['n'], o['amend'], Virginia().row_id(o)) for o in k] == [(64, 2, 'eo-va-northam-64-amended-2')], 'Virginia: a second amended order is the second amendment')
    l = _va_stubs(_va_word('EXECUTIVE ORDER NUMBER SEVENTY-TWO (2020)', 'Commonsense Surge Restrictions', [FILL], '10th day of December, 2020').replace('Commonsense', 'AND ORDER OF PUBLIC HEALTH EMERGENCY NINE</p><p class=CENTER>Commonsense'), '2021-01-04', 37, 10)
    t.expect([(o['n'], o['title']) for o in l] == [(72, 'Commonsense Surge Restrictions')], 'Virginia: the second heading line of a joint order is not taken for the title')
    variants = (('this', '15th day of January 2022', '2022-01-15'), ('this', '6 day of December, 2022', '2022-12-06'), ('this', '6th August 2024', '2024-08-06'), ('this', 'Ist day of November, 2023', '2023-11-01'),
                ('this', '20th Day of March 2020', '2020-03-20'), ('this', 'twenty-fifth day of June, 2019', '2019-06-25'), ('on this', '30th day of June 2026', '2026-06-30'))
    got = [[o['date'] for o in _va_stubs(_va_new('EXECUTIVE ORDER 9 (2026)', 'A TITLE', [FILL], signed, at=at), (datetime.date.fromisoformat(iso) + datetime.timedelta(days=20)).isoformat())] for at, signed, iso in variants]
    t.expect(got == [[iso] for _, _, iso in variants], 'Virginia: the signing lines of the real pages are read: ' + '; '.join(f'"{at} {signed}"' for at, signed, _ in variants))
    # what is not an order
    t.expect(_va_stubs('') == [] and _va_stubs('<p class="center">PUBLIC COMMENT OPPORTUNITY</p><p>Title of Document: Property Lines. Agency Contact: the Department, 109 Governor Street.</p>') == [],
             'Virginia: an issue with an empty Governor section, or with other notices there, has no order')
    t.expect(len(_va_stubs(_va_new('EXECUTIVE ORDER 21 (2026)', 'A TITLE', [FILL], '16th day of September 2026') + _va_new('EXECUTIVE ORDER 22 (2026)', 'ANOTHER TITLE', [FILL], '18th day of September 2026'))) == 2,
             'Virginia: two orders on a page are two stubs')
    t.expect(Virginia().key_of('61 amended', '2020-05-19') == ('2020-05-19', 61, 1) and Virginia().key_of('64 amended 2', '2020-06-03') == ('2020-06-03', 64, 2) and Virginia().key_of('23', '2026-11-27') == ('2026-11-27', 23, 0)
             and Virginia().key_of('unnumbered', '2024-01-18') == ('2024-01-18', 0, 0), 'Virginia: the record\'s number and date give back the key the order sorts by')
    t.expect(t.read('VA', _va_site(sections, items), old=(rec, rows)) == (rec, rows), 'Virginia: reading again gives the same record and rows')
    # what stops the read
    bad = lambda sec: (lambda: t.read('VA', _va_site(dict(sections, **{'2026-10-19': sec}), items)))
    t.raises(bad(_va_new('EXECUTIVE ORDER 22 (2026)', 'A TITLE', [FILL], '18th day of Septembre 2026')), 'has a signing line', 'Virginia: a signing line with no date in it stops the read')
    t.raises(bad(_va_new('EXECUTIVE ORDER 22 (2026)', 'A TITLE', [FILL], '31st day of December 2026')), 'cannot be right', 'Virginia: an order dated after the issue that printed it stops the read')
    t.raises(bad(_va_new('EXECUTIVE ORDER 22 (2026)', 'A TITLE', [FILL], '18th day of September 2025')), 'cannot be right', 'Virginia: an order dated a year before the issue that printed it stops the read')
    t.raises(bad(_va_new('EXECUTIVE ORDER 31 (2026)', 'A TITLE', [FILL], '31st day of February 2026')), 'not a date', 'Virginia: a day that is not on the calendar stops the read')
    t.raises(bad(_va_new('EXECUTIVE ORDER NUMBER ONE HUNDRED (2026)', 'A TITLE', [FILL], '18th day of September 2026')), 'not one this reads', 'Virginia: a number in words this does not know stops the read')
    t.raises(bad(_va_new('EXECUTIVE ORDER 22 (2026)', 'A title that is a sentence.', [FILL], '18th day of September 2026')), 'no title', 'Virginia: an order whose heading is not followed by a title stops the read')
    t.raises(bad(_va_new('EXECUTIVE ORDER NO 22 - 2026', 'A TITLE', [FILL], '18th day of September 2026')), 'looks like the heading', 'Virginia: a heading in a form this does not know stops the read')
    t.raises(lambda: Virginia().governor_on('2030-01-12', 'x'), 'has to be extended', 'Virginia: an order dated after the last Governor this knows stops the read, so the table is extended in time')
    t.raises(lambda: t.read('VA', _va_site(sections, items, skip='2026-10-05')), 'may be missing', 'Virginia: an archive with an issue missing stops the read')
    t.raises(lambda: t.read('VA', _va_site(sections, items, until=datetime.date(2026, 9, 1))), 'no longer kept up', 'Virginia: an archive whose newest issue is old stops the read')
    site = _va_site(sections, items)
    site.pages[Virginia().issue_url(43, '05')] = _va_page(43, 4, datetime.date(2026, 10, 5), '')
    t.raises(lambda: t.read('VA', site), 'not the Governor section', 'Virginia: an issue page that is another issue stops the read')
    site = _va_site(sections, items)
    site.pages[Virginia().issue_url(43, '05')] = site.pages[Virginia().issue_url(43, '05')].replace('ContentPlaceHolder1_divMisc', 'ContentPlaceHolder1_divOther')
    t.raises(lambda: t.read('VA', site), 'is not on the page', 'Virginia: an issue page with no Governor section stops the read')
    t.raises(lambda: t.read('VA', _Site(dict(_va_site(sections, items).pages, **{Virginia.LIST: '<html>maintenance</html>'}))), 'is not on the page', 'Virginia: a Governor\'s page without its list stops the read')
    t.raises(lambda: t.read('VA', _va_site(sections, [])), 'no items this reads', 'Virginia: a Governor\'s page with a list that has no items stops the read')
    t.raises(lambda: t.read('VA', _va_site(sections, items + [('EO', 25, 'No date', 'sometime')])), 'no date', 'Virginia: an order on the Governor\'s list with no date stops the read')
    t.raises(lambda: t.read('VA', _va_site(sections, items + [('EO', 22, 'Again', 'September 18, 2026')])), 'twice', 'Virginia: an order listed twice on the Governor\'s list stops the read')
    t.raises(lambda: t.read('VA', _Site(dict(_va_site(sections, items).pages, **{Virginia.LIST: _va_list(items).replace('EO-22 ', 'Order 22 ')}))), 'is not named as', 'Virginia: an item of the list that is not "EO-n title" stops the read')
    clash = dict(sections, **{'2020-03-02': _va_word('EXECUTIVE ORDER NUMBER FORTY-EIGHT (2020)', 'Another Order', [FILL], '20th day of February, 2020')})
    t.raises(lambda: t.read('VA', _va_site(clash, items)), 'two orders have the id', 'Virginia: two orders with one number on different days, which the Governor\'s list cannot settle, stop the read')
    late = dict(sections, **{'2026-04-06': _va_new('EXECUTIVE ORDER 14 (2026)', 'ESTABLISHING THE ROLE OF CHIEF ENERGY OFFICER', [FILL], '26th day of March 2026')})
    t.expect(t.read('VA', _va_site(late, items))[0]['orders'] == 16, 'Virginia: a Register that dates an order a day off the Governor\'s list still matches it by its number')
    # the cost: a first read asks for every issue; the next, with a cache folder, for the lists and the issues of the last four weeks
    import shutil
    import tempfile
    folder = tempfile.mkdtemp()
    try:
        first = _va_site(sections, items)
        t.read('VA', first, cache=folder)
        again = _va_site(sections, items)
        t.read('VA', again, old=(rec, rows), cache=folder)
        recent = [h.split('voliss=')[1][:5] for h in again.hits if 'issue.aspx' in h]
        t.expect(len(first.hits) == 209 and len(again.hits) == 4 and recent == ['43:07', '43:08'],
                 f'Virginia: a first read asks for the two lists and 207 issues ({len(first.hits)}), the next with a cache folder for the lists and the two issues of the last four weeks ({len(again.hits)})')
    finally:
        shutil.rmtree(folder)


def test_virginia(t):
    floor = Virginia.MIN_PRINTED
    Virginia.MIN_PRINTED = 3                 # the canned Register has a dozen orders, not a hundred
    try:
        _va_checks(t)
        t.raises(lambda: t.read('VA', _va_site({}, _va_world()[1][:1])), 'orders found in the Register', 'Virginia: a Register with next to no orders in it stops the read')
    finally:
        Virginia.MIN_PRINTED = floor


# ───────────────────────────── Washington ─────────────────────────────
_wa_form = ('<form class="views-exposed-form" data-drupal-selector="views-exposed-form-executive-orders-executive-order-list-block" action="/office-governor/office/official-actions/executive-orders" method="get" '
            'id="views-exposed-form-executive-orders-executive-order-list-block" accept-charset="UTF-8"><div class="d-flex flex-wrap">'
            '<div class="js-form-item js-form-type-textfield form-item-combine mb-3"><label for="edit-combine">Search</label><input type="text" id="edit-combine" name="combine" value="" class="form-control" /></div>'
            '<div class="js-form-item js-form-type-select form-item-governor mb-3"><label for="edit-governor">Governor</label>'
            '<select data-drupal-selector="edit-governor" id="edit-governor" name="governor" class="form-select">{governors}</select></div>'
            '<div class="js-form-item js-form-type-select form-item-field-executive-order-status-target-id mb-3"><label for="edit-field-executive-order-status-target-id">Status</label>'
            '<select data-drupal-selector="edit-field-executive-order-status-target-id" id="edit-field-executive-order-status-target-id" name="field_executive_order_status_target_id" class="form-select">'
            '<option value="All" selected="selected">- Any -</option><option value="221">Active</option><option value="222">Expired</option></select></div></div></form>')
_wa_head = ('<thead>\n      <tr>\n<th id="view-field-eo-number-table-column" class="views-field views-field-field-eo-number" scope="col">Number</th>\n'
            '<th id="view-field-date-table-column" class="views-field views-field-field-date" scope="col">Issued Date</th>\n'
            '<th id="view-field-executive-order-title-table-column" class="views-field views-field-field-executive-order-title" scope="col">Title</th>\n'
            '<th id="view-field-eo-status-table-column" class="views-field views-field-field-eo-status" scope="col">Status</th>\n'
            '<th id="view-field-governor-table-column" class="views-field views-field-field-governor" scope="col">Governor</th>\n'
            '<th class="views-field views-field-edit-node" scope="col"></th>\n      </tr>\n    </thead>\n')
_wa_pager = ('<nav aria-label="pagination-heading"><h2 id="pagination-heading" class="visually-hidden">Pagination</h2><ul class="pagination js-pager__items">'
             '<li class="page-item active"><span class="page-link">1</span></li><li class="page-item "><a href="?governor=All&amp;page=1" title="" class="page-link">2</a></li></ul></nav>')


def _wa_row(number, when, title, status='Active', governor='Jay Inslee', href=True, drop=None):
    """One <tr> as the list prints it: a cell for each field, the text followed by ten spaces, the link in the title cell (a relative PDF address), and an empty cell for the editor's link."""
    if href is True:
        href = f'/sites/default/files/exe_order/{number}%20-%20Order.pdf'
    link = f'<a href="{href}" title="Link to Executive Order {number}">{title}</a>' if href else title
    cells = [('eo-number', 'eo-number', number), ('date', 'date', when), ('executive-order-title', 'executive-order-title', link), ('eo-status', 'eo-status', status), ('governor', 'governor', governor)]
    pad = ' ' * 10
    tds = ''.join(f'                    <td headers="view-field-{h}-table-column" class="views-field views-field-field-{f}">{body}{pad}</td>\n' for h, f, body in cells if h != drop)
    return '          <tr>\n' + tds + '                    <td class="views-field views-field-edit-node">' + pad + '</td>\n          </tr>\n'


def _wa_page(rows, a, b, n, selected='All', header=True):
    options = ''.join(f'<option value="{v}"' + (' selected="selected"' if v == selected else '') + f'>{t}</option>' for v, t in (('All', '- Any -'), ('220', 'Bob Ferguson'), ('71', 'Jay Inslee'), ('72', 'Chris Gregoire')))
    head = f'<div class="view-header">\n      Displaying {a} - {b} of {n}\n    </div>\n' if header else ''
    return ('<html><body><main>' + _wa_form.format(governors=options) + head + '<div class="view-content row">\n<table class="table table-bordered table-striped tablesaw cols-6">\n        ' + _wa_head
            + '    <tbody>\n' + ''.join(rows) + '      </tbody>\n</table>\n</div>\n' + _wa_pager + '</main></body></html>')


def _wa_site(rows, per_page=25, total=None, **kw):
    """The list, canned: the newest-first rows cut into pages of `per_page`, each with its own "Displaying a - b of N"."""
    site = _Site()
    for page, i in enumerate(range(0, len(rows), per_page)):
        chunk = rows[i:i + per_page]
        site.pages[Washington().url(page)] = _wa_page(chunk, i + 1, i + len(chunk), total or len(rows), **kw)
    return site


def test_washington(t):
    ai, curly = 'Artificial Intelligence', chr(0x2019)
    rows = [_wa_row('26-02', '06/25/2026', 'Economic Development Council', governor='Bob Ferguson', href='/sites/default/files/exe_order/26-02%20-%20Economic%20Development%20Council%20%28tmp%29.pdf'),
            _wa_row('25-03', '01/15/2025', f'Improving Transparency and Building Efficiency in the State{curly}s Permitting and Licensing Processes', governor='Bob Ferguson'),
            _wa_row('25-02', '01/15/2025', 'Data Center Workgroup', governor='Bob Ferguson'),
            _wa_row('24-07', '12/26/2024', 'Serve Washington', 'Active - Supersedes 16-08'),
            _wa_row('24-01', '01/30/2024', ai),
            _wa_row('19-01', '05/14/2019', 'Veteran and Military Transition and Readiness Support', 'Active - Supersedes 13-01'),
            _wa_row('18-03', '06/12/2018', 'Supporting Workers&#039; Rights to Effectively Address Workplace Violations'),
            _wa_row('', 'n/a', '', status='', governor='', href=False)]            # a row the list may have far down: it is counted and not looked at
    site = _wa_site(rows, per_page=4)
    rec, got = t.read('WA', site)
    t.expect(rec['orders'] == 6 and rec['latest'] == {'number': '26-02', 'date': '2026-06-25'} and rec['from'] == '2019-05-14' and rec['judged'] == 'title' and rec['unit'] == 'orders',
             'Washington: the list is read from the top down to the first order before 2019, page by page, and the record counts the orders since 2019')
    t.expect(len(site.hits) == 2 and site.asked('?governor=All') == site.hits and site.asked('&page=1') == [Washington().url(1)] and '&page' not in Washington().url(0),
             'Washington: every Governor is asked for at once (governor=All), the first page has no page number, and the read stops at the page that holds the first order before 2019')
    t.expect([r['id'] for r in got] == ['eo-wa-24-01'] and got[0]['title'] == 'Executive Order 24-01: Artificial Intelligence' and got[0]['inTitle'] is True and got[0]['mentions'] is None,
             'Washington: an order whose title names AI is listed, and the others (a data center workgroup, a service program) are not')
    t.expect(got[0]['what'] == "On the Governor's list of executive orders, issued January 30, 2024 by Jay Inslee. " + TITLE_ONLY and got[0]['what'].endswith(TITLE_ONLY),
             'Washington: the row says when it was issued and by whom, and that the PDF was not read (its count of mentions is null)')
    t.expect(got[0]['outcome'] == 'Active' and got[0]['url'] == 'https://governor.wa.gov/sites/default/files/exe_order/24-01%20-%20Order.pdf' and got[0]['body'] == 'Governor of Washington',
             'Washington: the status is the state\'s own and the link is the PDF, made absolute')
    t.expect(states_problems([rec], got, t.rule) == [], 'Washington: the record and rows pass the checks')
    # a second day: nothing is kept, the whole list is read again, and a status that changed shows
    again = t.read('WA', _wa_site(rows, per_page=4), old=(rec, got))
    t.expect(again == (rec, got), 'Washington: reading the same list again gives the same record and rows')
    moved = [r.replace('>Active          <', '>Superseded by 26-01          <') if 'Link to Executive Order 24-01' in r else r for r in rows]
    t.expect(t.read('WA', _wa_site(moved, per_page=4), old=(rec, got))[1][0]['outcome'] == 'Superseded by 26-01', 'Washington: a status the state changes is read again the next day')
    # entities, spaces and links as the real list has them
    odd = [_wa_row('25-09', '09/25/2025', 'Generative AI &amp; the Public&#039;s Services', 'Active -&nbsp;Supersedes&nbsp;05-05', governor='Bob Ferguson', href='/sites/default/files/exe_order/25-09%20-%20Fraud%20%26amp%3B%20Accountability%20%28tmp%29_1.pdf'),
           _wa_row('25-08', '09/19/2025', 'Machine Learning in State Government', href='https://www.governor.wa.gov/sites/default/files/exe_order/eo_25-08.pdf'),
           _wa_row('25-07', '09/09/2025', 'Chatbots for Customers', href='/sites/default/files/exe_order/25-07 - Chatbots (tmp).pdf'),
           _wa_row('25-06', '09/03/2025', 'Deepfakes and Elections', href=False),
           _wa_row('25-05', '9/3/2025', 'Algorithm Use', href='https://example.com/25-05.pdf'),
           _wa_row('18-03', '06/12/2018', 'Old')]
    orec, ogot = t.read('WA', _wa_site(odd))
    by = {r['id']: r for r in ogot}
    t.expect(by['eo-wa-25-09']['title'] == "Executive Order 25-09: Generative AI & the Public's Services" and by['eo-wa-25-09']['outcome'] == 'Active - Supersedes 05-05', 'Washington: entities, non-breaking spaces and doubled spaces in a title and a status are read as the text they print')
    t.expect(by['eo-wa-25-09']['url'].endswith('/exe_order/25-09%20-%20Fraud%20%26amp%3B%20Accountability%20%28tmp%29_1.pdf'), 'Washington: a link is used as printed, a percent-encoded file name with its odd characters kept')
    t.expect(by['eo-wa-25-08']['url'] == 'https://www.governor.wa.gov/sites/default/files/exe_order/eo_25-08.pdf' and by['eo-wa-25-07']['url'].endswith('/exe_order/25-07%20-%20Chatbots%20(tmp).pdf'),
             'Washington: a link on the www host is kept, and a space in a link is encoded so that it stays one address')
    t.expect(by['eo-wa-25-06']['url'] == Washington.LIST and by['eo-wa-25-05']['url'] == Washington.LIST and by['eo-wa-25-05']['date'] == '2025-09-03',
             'Washington: a title with no link, or a link to another site, is shown with the list\'s own address, and a date without leading zeros is read')
    t.expect(len(ogot) == 5 and states_problems([orec], ogot, t.rule) == [] and all(r['mentions'] is None and r['what'].endswith(TITLE_ONLY) for r in ogot), 'Washington: every row that is listed by its title says it was judged by its title alone')
    # numbers restart every year, so the year is part of the id; orders of one date are told apart by number
    same = [_wa_row('26-01', '06/25/2026', 'Alpha Council'), _wa_row('26-02', '06/25/2026', 'Beta Council'), _wa_row('25-01', '01/15/2025', ai), _wa_row('24-01', '01/30/2024', 'Artificial Intelligence in Health'), _wa_row('18-01', '01/16/2018', 'Old')]
    srec, sgot = t.read('WA', _wa_site(same))
    t.expect(srec['latest'] == {'number': '26-02', 'date': '2026-06-25'} and [r['id'] for r in sgot] == ['eo-wa-25-01', 'eo-wa-24-01'],
             'Washington: the newest order is the highest number of the newest date, and 25-01 and 24-01 are two orders with two ids')
    t.raises(lambda: t.read('WA', _wa_site([_wa_row('26-02', '06/25/2026', ai), _wa_row('26-02', '06/24/2026', 'Beta'), _wa_row('18-01', '01/16/2018', 'Old')])), 'on the list twice', 'Washington: one number twice stops the read')
    # one page of a list with every row since 2019 ends at the last row; a list with more pages than expected stops the read
    recent = [_wa_row(f'26-{i:02d}', f'0{i}/10/2026', 'Council') for i in range(9, 0, -1)]
    t.expect(t.read('WA', _wa_site(recent, per_page=4))[0]['orders'] == 9 and t.read('WA', _wa_site(recent))[0]['orders'] == 9, 'Washington: a list with nothing before 2019 is read to its last row, on one page or on several')
    many = [_wa_row(f'26-{14 - k:02d}', (datetime.date(2026, 12, 28) - datetime.timedelta(days=10 * k)).strftime('%m/%d/%Y'), 'Council') for k in range(14)]
    t.raises(lambda: t.read('WA', _wa_site(many, per_page=1)), 'more than 12 pages', 'Washington: more pages than this expects stop the read')
    # what stops the read
    t.raises(lambda: t.read('WA', _wa_site(rows, per_page=4, selected='220')), 'filter', 'Washington: a list that shows one Governor and not "All" stops the read')
    t.raises(lambda: t.read('WA', _wa_site(rows, header=False)), 'Displaying', 'Washington: a page that does not say how many rows it shows stops the read')
    t.raises(lambda: t.read('WA', _Site({Washington().url(0): '<html><body>Please enable JavaScript</body></html>'})), 'no Governor filter', 'Washington: a page that is not the list stops the read')
    short = _wa_site(rows)
    short.pages[Washington().url(0)] = _wa_page(rows[:4], 1, 5, 8)
    t.raises(lambda: t.read('WA', short), 'a row was lost', 'Washington: a page that holds fewer rows than it says stops the read')
    grown = _wa_site(rows, per_page=4)
    grown.pages[Washington().url(1)] = _wa_page(rows[4:], 5, 8, 9)
    t.raises(lambda: t.read('WA', grown), 'went from 8 to 9', 'Washington: a list that grows while it is read stops the read')
    ignored = _wa_site(rows, per_page=4)
    ignored.pages[Washington().url(1)] = ignored.pages[Washington().url(0)]
    t.raises(lambda: t.read('WA', ignored), 'after row 4', 'Washington: a second page that shows the first again stops the read')
    split = [_wa_row('26-04', '06/25/2026', 'D'), _wa_row('26-03', '06/24/2026', 'C'), _wa_row('26-03', '06/24/2026', 'C'), _wa_row('26-02', '06/23/2026', 'B'), _wa_row('18-01', '01/16/2018', 'Old')]
    t.raises(lambda: t.read('WA', _wa_site(split, per_page=2)), 'on the list twice', 'Washington: an order that shows on two pages (orders of one date change places) stops the read')
    t.raises(lambda: t.read('WA', _wa_site([_wa_row('24-07', '12/26/2024', 'A'), _wa_row('26-02', '06/25/2026', 'B'), _wa_row('18-01', '01/16/2018', 'Old')])), 'not newest first', 'Washington: a list that is not sorted newest first stops the read')
    t.raises(lambda: t.read('WA', _wa_site(list(reversed(rows[:7])))), 'no executive order dated 2019 or later', 'Washington: a list that starts with the oldest orders stops the read')
    t.raises(lambda: t.read('WA', _wa_site([_wa_row('26-02', '13/45/2026', 'A'), _wa_row('18-01', '01/16/2018', 'Old')])), 'is not a date', 'Washington: a date that is not a date stops the read')
    t.raises(lambda: t.read('WA', _wa_site([_wa_row('26-02', '06/25/2026', 'A', drop='eo-status'), _wa_row('18-01', '01/16/2018', 'Old')])), 'no "eo-status" cell', 'Washington: a row with a cell missing stops the read')
    t.raises(lambda: t.read('WA', _wa_site([_wa_row('26-2', '06/25/2026', 'A'), _wa_row('18-01', '01/16/2018', 'Old')])), 'is not an executive order number', 'Washington: a number that is not like 24-07 stops the read')
    t.raises(lambda: t.read('WA', _wa_site([_wa_row('26-02', '06/25/2026', ' '), _wa_row('18-01', '01/16/2018', 'Old')])), 'has no title', 'Washington: an order with no title stops the read')
    t.raises(lambda: t.read('WA', _wa_site([_wa_row('18-01', '01/16/2018', 'Old')])), 'no executive order dated 2019 or later', 'Washington: a list with no order since 2019 stops the read')


# ───────────────────────────── Wisconsin ─────────────────────────────
_wi_forms = {'colon#': 'Gov. Evers Executive Order #{n}&#58; {t}', 'colon': 'Gov. Evers Executive Order {n}&#58; {t}', 'comma': 'Executive Order {n}, {t}', 'govevers': 'Gov Evers Executive Order {n}&#58; {t}',
             'govonly': 'Gov. Executive Order #{n}&#58; {t}', 'tightcolon': 'Gov. Evers Executive Order {n}&#58;{t}', 'tightcomma': 'Executive Order {n},{t}', 'hash': 'Executive Order #{n}&#58; {t}',
             'govcomma': 'Gov. Evers Executive Order {n}, {t}', 'plaincolon': 'Executive Order {n}&#58; {t}'}


def _wi_row(n, heading, href, when, alt=False, title_col=''):
    """One row as the SharePoint list view draws it: a checkbox cell, then the title (a rich-text field), the link (its text is the address), the date, ten cells for the other versions (all empty),
    the month, the repeated title and the year."""
    parts = when.split('/')
    m, y = (parts[0], parts[2]) if len(parts) == 3 else ('', '')
    link = f'<a href="{href}">{href}</a>' if href else ''
    return (f'<tr class="{"ms-alternating " if alt else ""}ms-itmhover" iid="41,{n},0"><td class="ms-vb-itmcbx ms-vb-firstCell"><input type="checkbox" class="s4-itm-cbx" /></td>'
            f'<td class="ms-vb2"><div dir="" class="ms-rtestate-field">{heading}</div></td><td class="ms-vb2">{link}</td><td class="ms-vb2"><nobr>{when}</nobr></td>'
            '<td class="ms-vb2"></td><td class="ms-vb2"><div dir="" class="ms-rtestate-field"></div></td><td class="ms-vb2"></td><td class="ms-vb2"><nobr></nobr></td>'
            '<td class="ms-vb2"><div dir="" class="ms-rtestate-field"></div></td><td class="ms-vb2"></td><td class="ms-vb2"><nobr></nobr></td>'
            '<td class="ms-vb2"><div dir="" class="ms-rtestate-field"></div></td><td class="ms-vb2"></td><td class="ms-vb2"><nobr></nobr></td>'
            f'<td class="ms-vb2">{m}</td><td class="ms-vb2">{title_col}</td><td class="ms-vb2">{y}</td></tr>')


def _wi_eo(n, text, when, form='colon#', href=None, **kw):
    """An executive order's row: its heading in one of the state's forms, and (by default) the PDF the state names after the number."""
    return _wi_row(n, _wi_forms[form].format(n=n, t=text), href if href is not None else f'https://evers.wi.gov/Documents/EO/EO{n}-Flag.pdf', when, **kw)


def _wi_page(rows, cols=None, pager=''):
    cols = cols or ['Title2', 'URL', 'Date', 'AccessibleURL', 'EmergencyOrderTitle', 'EmergencyOrderURL', 'EmergencyOrderDate', 'SpanishTitle', 'SpanishURL', 'SpanishDate', 'HmongTitle', 'HmongURL', 'HmongDate',
                    'Month', 'Title', 'Year']
    head = ''.join(f'<th nowrap scope="col" onmouseover="OnChildColumn(this)" class="ms-vh2"><div Sortable="" SortDisable="" FilterDisable="" Filterable="" FilterDisableMessage="" name="{c}" CTXNum="41" '
                   f'DisplayName="{c}" FieldType="Text" ResultType="" class="ms-vh-div">{c}</div></th>' for c in cols)
    return ('<html><body><div class="ms-webpart-chrome"><table summary="ExecutiveOrders " width="100%" border="0" cellspacing="0" cellpadding="1" class="ms-listviewtable"><thead>'
            '<tr valign="top" class="ms-viewheadertr ms-vhltr"><th class="ms-vh-icon" scope="col"><input type="checkbox" title="Select or deselect all items" /></th>' + head + '</tr></thead>'
            + ''.join(rows) + pager + '</table></div></body></html>')


def _wi_site(rows, **kw):
    return _Site({Wisconsin.LIST: _wi_page(rows, **kw)})


def test_wisconsin(t):
    ai = "Relating to the Creation of the Governor's Task Force on Workforce and Artificial Intelligence"
    flag = 'Relating to a Proclamation that the Flag of the United States and the Flag of the State of Wisconsin Be Flown at Half-Staff'
    rows_ = [_wi_eo(308, flag, '12/4/2026'), _wi_eo(211, ai, '8/23/2023', href='/Documents/EO/EO211-AITaskForce.pdf', alt=True), _wi_eo(210, flag, '8/10/2023'), _wi_eo(1, 'Relating to Prohibiting Discrimination In State Employment', '1/7/2019', 'comma')]
    site = _wi_site(rows_)
    rec, rows = t.read('WI', site)
    t.expect(rec['orders'] == 4 and rec['from'] == '2019-01-07' and rec['latest'] == {'number': '308', 'date': '2026-12-04'} and rec['judged'] == 'title', 'Wisconsin: the list is read (4 orders, from the first of 2019 to 308), and the record says it was judged by title')
    t.expect(site.hits == [Wisconsin.LIST], 'Wisconsin: a read asks for the Governor\'s list and nothing else (no PDF, no Legislature page)')
    t.expect([r['id'] for r in rows] == ['eo-wi-211'] and rows[0]['date'] == '2023-08-23' and rows[0]['inTitle'] is True and rows[0]['mentions'] is None, 'Wisconsin: the order whose title names AI is listed, by its title alone (mentions is null)')
    t.expect(rows[0]['title'] == 'Executive Order 211: ' + ai and rows[0]['what'] == "On the Governor's list of executive orders, dated August 23, 2023. " + TITLE_ONLY and rows[0]['outcome'] == NO_STATUS,
             'Wisconsin: the row\'s title is the number and the Governor\'s own title, and `what` gives the list\'s date and ends with the title-only sentence')
    t.expect(rows[0]['url'] == 'https://evers.wi.gov/Documents/EO/EO211-AITaskForce.pdf' and rows[0]['body'] == 'Governor of Wisconsin', 'Wisconsin: a path on the site becomes the https address of the PDF')
    t.expect(states_problems([rec], rows, t.rule) == [], 'Wisconsin: the record and rows pass the checks')
    # every form of heading the state has used, with the entities and markup it has in the cell
    forms = list(_wi_forms)
    page = [_wi_eo(100 + i, f'Relating to artificial intelligence {i}', '2/1/2023', f) for i, f in enumerate(forms)]
    rec2, rows2 = t.read('WI', _wi_site(page))
    t.expect(sorted(r['id'] for r in rows2) == sorted(f'eo-wi-{100 + i}' for i in range(len(forms))) and all(r['title'] == f'Executive Order {r["id"][6:]}: Relating to artificial intelligence {int(r["id"][6:]) - 100}' for r in rows2),
             'Wisconsin: every form of heading (colon or comma, with or without "#", "Gov Evers", "Gov.", no space after the colon or the comma) gives its number and its title')
    cell = ('Gov. Evers Executive Order #190&#58; Relating to&#160; Updates to the Telecommunications Relay Service Council on &quot;artificial intelligence&quot; &amp; AI<br>')
    rows3 = t.read('WI', _wi_site([_wi_row(190, cell, 'https://evers.wi.gov/Documents/EO/EO190-TRSCouncil.pdf', '3/9/2023')]))[1]
    t.expect([r['title'] for r in rows3] == ['Executive Order 190: Relating to Updates to the Telecommunications Relay Service Council on "artificial intelligence" & AI'], 'Wisconsin: entities, a non-breaking space and a trailing line break in the title cell come out as plain text')
    cut = t.read('WI', _wi_site([_wi_eo(178, 'Relating to a Special Election for the Eighth Senate District', '8/1/2022', title_col=''), _wi_eo(179, ai, '8/2/2022', title_col='Gov. Evers Executive Order 179')]))
    t.expect([r['title'] for r in cut[1]] == ['Executive Order 179: ' + ai] and cut[0]['orders'] == 2, 'Wisconsin: the "Title" column near the end of the row (cut short or empty on the real list) is not read: the title is the first cell')
    # the emergency orders of 2020 are another series
    em = [_wi_row(36, 'Gov. Evers Emergency Order #36&#58; Interim Order to Turn the Dial', '/Documents/COVID19/EO36.pdf', '5/11/2020'), _wi_row(12, 'Gov Evers Emergency Order 12&#58; Safer at Home Order', '/Documents/COVID19/EO12.pdf', '3/13/2020')]
    t.expect(t.read('WI', _wi_site(rows_ + em))[0]['orders'] == 4, 'Wisconsin: "Emergency Order" rows are another series and are not counted or read')
    # Executive Order 268 is titled #269
    p = [_wi_eo(267, 'Relating to artificial intelligence a', '6/17/2025'), _wi_row(268, _wi_forms['colon#'].format(n=269, t='Relating to artificial intelligence b'), 'https://evers.wi.gov/Documents/EO/EO268-FlagHalfStaffOfficerCorder.pdf', '6/30/2025'),
         _wi_eo(269, 'Relating to artificial intelligence c', '7/17/2025'), _wi_eo(270, 'Relating to artificial intelligence d', '7/23/2025')]
    rec4, rows4 = t.read('WI', _wi_site(p))
    t.expect([r['id'] for r in rows4] == ['eo-wi-270', 'eo-wi-269', 'eo-wi-268', 'eo-wi-267'] and rows4[2]['title'] == 'Executive Order 268: Relating to artificial intelligence b' and rows4[1]['date'] == '2025-07-17',
             'Wisconsin: a row titled with another order\'s number is settled by its file (the row titled #269 whose file is EO268 is order 268)')
    t.raises(lambda: t.read('WI', _wi_site([p[2], _wi_eo(269, 'Relating to artificial intelligence e', '7/18/2025')])), 'cannot tell which row', 'Wisconsin: two rows with one number whose files both agree are not guessed at')
    t.raises(lambda: t.read('WI', _wi_site([p[2], _wi_row(268, _wi_forms['colon#'].format(n=269, t='x'), 'https://evers.wi.gov/Documents/EO/EO270-Flag.pdf', '7/18/2025'), p[3]])), 'cannot tell which row', 'Wisconsin: a row whose file number is another title\'s is not guessed at')
    t.expect(t.read('WI', _wi_site([p[2], p[2]]))[0]['orders'] == 1, 'Wisconsin: a row listed twice exactly alike is one order')
    t.expect(t.read('WI', _wi_site([_wi_eo(150, ai, '12/28/2021'), _wi_eo(152, ai, '1/10/2022')]))[0]['orders'] == 2, 'Wisconsin: a number missing from the list (151, 170) is not an error: the order is just not on the list')
    # the links
    u = {'path': '/Pages/Newsroom/Executive%20Orders/EO%20027%20-%20Flag.pdf', 'http': 'http://evers.wi.gov/Documents/EO/EO183-%20Energy%20Emergency.pdf', 'brackets': 'https://evers.wi.gov/Documents/EO/EO184-Cybersecurity[73].pdf',
         'mail': 'https://content.govdelivery.com/attachments/WIGOV/2023/02/23/file_attachments/2416964/EO186-EnergyEmergency.pdf', 'typo': 'https://evers.gov/Documents/EO/EO167-Flag.pdf',
         'typo2': 'https://ever.wi.gov/Documents/EO/EO147-Flag.pdf', 'double': 'http://https://evers.wi.gov/Documents/EO/EO168-SSRoe.pdf', 'none': ''}
    nums = {'path': 27, 'http': 183, 'brackets': 184, 'mail': 186, 'typo': 167, 'typo2': 147, 'double': 168, 'none': 150}
    got = {r['id']: r['url'] for r in t.read('WI', _wi_site([_wi_eo(nums[k], 'Relating to artificial intelligence', '2/1/2023', href=v) for k, v in u.items()]))[1]}
    t.expect(got == {'eo-wi-27': 'https://evers.wi.gov/Pages/Newsroom/Executive%20Orders/EO%20027%20-%20Flag.pdf', 'eo-wi-183': 'https://evers.wi.gov/Documents/EO/EO183-%20Energy%20Emergency.pdf',
                     'eo-wi-184': 'https://evers.wi.gov/Documents/EO/EO184-Cybersecurity%5B73%5D.pdf', 'eo-wi-186': Wisconsin.LIST, 'eo-wi-167': Wisconsin.LIST, 'eo-wi-147': Wisconsin.LIST, 'eo-wi-168': Wisconsin.LIST, 'eo-wi-150': Wisconsin.LIST},
             'Wisconsin: a link on evers.wi.gov is made an https address (brackets encoded); a link to the mail service, to a mistyped host or to nothing is replaced by the list\'s own page')
    # dates
    undated = t.read('WI', _wi_site([_wi_eo(300, flag, '2/1/2023'), _wi_eo(301, 'Relating to a Proclamation', '')]))
    t.expect(undated[0]['orders'] == 2 and undated[0]['latest'] == {'number': '300', 'date': '2023-02-01'}, 'Wisconsin: an order with no date on the list is counted, and is not the newest')
    t.raises(lambda: t.read('WI', _wi_site([_wi_eo(300, ai, '')])), 'no date', 'Wisconsin: an order that is listed but has no date on the list stops the read')
    t.raises(lambda: t.read('WI', _wi_site([_wi_eo(300, flag, '13/45/2023')])), 'not a date', 'Wisconsin: a date that is not a date stops the read')
    t.raises(lambda: t.read('WI', _wi_site([_wi_eo(300, flag, '2023-02-01')])), 'not a date', 'Wisconsin: a date in another form stops the read')
    t.raises(lambda: t.read('WI', _wi_site([_wi_eo(300, flag, '2/1/2062')])), 'after today', 'Wisconsin: a date in the future stops the read')
    # what stops the read
    t.raises(lambda: t.read('WI', _wi_site([])), 'no row of orders', 'Wisconsin: a page with no rows stops the read')
    t.raises(lambda: t.read('WI', _Site({Wisconsin.LIST: '<html><body>Access denied</body></html>'})), 'columns', 'Wisconsin: a page that is not the list stops the read')
    t.raises(lambda: t.read('WI', _wi_site(rows_, cols=['Title2', 'Date', 'URL'])), 'columns', 'Wisconsin: columns in another order stop the read')
    t.raises(lambda: t.read('WI', _wi_site(rows_, pager='<tr><td class="ms-bottompaging"><a href="?Paged=TRUE&amp;p_ID=1">Next</a></td></tr>')), 'next page', 'Wisconsin: a next page stops the read')
    t.raises(lambda: t.read('WI', _wi_site([_wi_eo(300, flag, '2/1/2023'), _wi_row(301, 'Gov. Evers Executive Directive #301&#58; Relating to x', '/Documents/EO/x.pdf', '2/1/2023')])), 'not a heading', 'Wisconsin: a heading this does not know stops the read')
    t.raises(lambda: t.read('WI', _wi_site([_wi_row(301, 'Executive Order 2025-12: Relating to x', '/Documents/EO/x.pdf', '2/1/2023')])), 'not a heading', 'Wisconsin: a number in another form stops the read')
    t.raises(lambda: t.read('WI', _wi_site([_wi_row(301, 'Gov. Evers Executive Order #301&#58;', '/Documents/EO/x.pdf', '2/1/2023')])), 'no title', 'Wisconsin: an order with no title stops the read')
    t.raises(lambda: t.read('WI', _wi_site([_wi_row(301, 'Gov. Evers Executive Order #301 - Relating to x', '/Documents/EO/x.pdf', '2/1/2023')])), 'separator this does not know', 'Wisconsin: a separator between the number and the title that this does not know stops the read')
    t.raises(lambda: t.read('WI', _wi_site(['<tr class="ms-itmhover" iid="41,1,0"><td class="ms-vb2">Executive Order 1, Relating to x</td></tr>'])), 'fewer than', 'Wisconsin: a row with too few cells stops the read')
    t.raises(lambda: t.read('WI', _wi_site(rows_[:2]), old=(rec, rows)), 'fewer than', 'Wisconsin: a list with fewer orders than the last read stops the read')
    whole = _wi_page(rows_)
    t.raises(lambda: t.read('WI', _Site({Wisconsin.LIST: whole[:whole.rfind('</tr>')]})), 'cut short', 'Wisconsin: a page cut off in the middle of its last row stops the read, even with no earlier read to compare with')
    t.raises(lambda: t.read('WI', _Site({Wisconsin.LIST: whole.replace('</table>', '')})), 'cut short', 'Wisconsin: a page cut off after its last row, before the table closes, stops the read')
    t.expect(t.read('WI', _Site({Wisconsin.LIST: whole.replace('</div></body></html>', '')}))[0]['orders'] == 4, 'Wisconsin: what follows the table is not checked (only the table has to be whole)')


TESTS = [test_alabama, test_alaska, test_arizona, test_arkansas, test_louisiana, test_maine, test_maryland, test_michigan, test_new_jersey, test_north_carolina, test_utah, test_vermont, test_virginia, test_washington, test_wisconsin]          # one test function for each reader, in the order of the states' names


def selftest(rule):
    """(how many checks, the ones that failed) for every reader in tools/state_readers.py."""
    t = T(rule)
    for test in TESTS:
        test(t)
    return len(t.results), [what for ok, what in t.results if not ok]
