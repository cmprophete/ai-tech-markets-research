  /* ── Executive orders, and Enforcement and cases ────────────────────────────────────────────────────────────────────
     Two of the four sections of the Government action tab (All and Legislation, the others, are 60-legislation.js). Executive orders lists what the President has ordered about AI, and Enforcement and cases what agencies and attorneys general have done about it and what courts
     have decided or are deciding, in ONE list (the owner, 2026-12-09: "cases and enforcement aren't combined on the site"; they were two sections, Enforcement and Cases, until then, and the Sheet's two tabs had been one `actions` tab since the day before). That list's rows are the rows of LEGISLATION_ACTIONS (data/legislation-actions.js, which tools/actions.py generates from the `actions` tab of the Google Sheet and nobody edits by hand: the row format is at the top of that file, and the rules for filling a row in, which are strict, are in content/README.md), of two KINDS, 'enforcement' and 'case' (a court in a row's `who acted` makes it a case: the tool works that out), and a row says which it is in a plain label under its "Who acted" (enfRow). Executive orders are
     EXECUTIVE_ORDERS (data/executive-orders.js, which tools/orders.py generates every day from the Federal Register and, for each state that has a reader, from that state's own pages (tools/state_orders.py and tools/state_readers.py: the owner's lists of 2026-12-04, four states and then fifteen more), with no Sheet tab and nothing by hand: the owner, 2026-12-03, "it should be automatic and synced from the data sources"), and enfRows joins the two. Together they are drawn as TWO
     lists: the open view (orders or enforcement, activeView) says which is listed, and the two share the area (#enforcementArea), the search and the topic chips and, with Legislation, the toolbar, the Show menu and the map (the Government action area, src/views/60-legislation.html). While the
     data has no row of the list's kinds the section is the placeholder it was (the note in src/views/60-legislation.html, under the tab's one masthead); the first row of one of them turns its list on, so nothing about
     a section changes on the live site until its first row is in the data (a row approved in the Sheet, or the sync's first read of the Federal Register).

     One tab, four sections, one PLACE. The nav has one tab, Government action; a switch in the toolbar (src/views/60-legislation.html) moves between Legislation, Executive orders, Enforcement and cases, and All, and each section
     has an address of its own (#orders, #enforcement, #legislation; #cases, the cases' old address, lands on Enforcement and cases, and keeps the place). A jurisdiction is a filter here, not a home, so the place chosen in the Show menu or on the map is SHARED by every section (legView.pinned in
     60-legislation.js): pick Texas on one and it is still Texas on the others. "Federal" is a different body in each section, Congress on Legislation, the President on Executive orders and the federal agencies and courts on Enforcement and cases (a list's `fed`), and the menus say so. A
     federal row has no state; a state attorney general's action or a state court's case carries its state's USPS code, and that is where it is listed (an executive order is the President's, which is federal, or a governor's in one of the states that are read, which carries its state; any other state is empty on Executive orders and says it is NOT READ YET, never that it has none: no one has checked, enfEmpty, enfCardBlock). The address carries the place (#enforcement/texas,
     #enforcement/federal, #enforcement/states for every state at once: the States button, 2026-11-24), so a link opens the section on it, and the map's card on Legislation (legPanel) counts the rows of the place it shows and links to each section that has some (enfCardBlock): the card is
     the one-screen summary of a place, and the sections are where its detail is.

     Orders, actions and cases are never counted with the bills, nor an order with an action: an order, a settlement or a ruling is not a bill, and a total that mixed them would mean nothing. An enforcement action and a case ARE one list since 2026-12-09, but they are still counted kind by kind
     in words ("13 enforcement actions and 1 key case", enfCountWords), and the one place they are added together is the map's shading, which counts a state's rows of both (its legend says "actions and cases"). A row's KIND ('enforcement', 'case' or 'order': ENF_KINDS) is what it is; a LIST
     (ENF_LISTS) is what a section shows, and holds one or more kinds (enfRowsOf takes either). Adding a list is a row in ENF_LISTS (and its kinds in ENF_KINDS), a kind in tools/actions.py or a tool of its own (tools/orders.py), a
     route (VIEWS in 40-router.js), its view's keys in 70-render.js (GOV_VIEWS, VIEW_TAB_IDS, a body class and a name), a button in the switch, its rules in policy.css, and its words in the data file's header (the tool's HEADER; the masthead is the tab's, one for all its sections). Executive orders, added 2026-12-03, is the last list added. A status and an outcome are plain text, not pills (a pill looks
     like a button, and these are labels to read; the owner's preference, 2026-11-17); the topic filter is the Papers chips, as on Legislation.

     ALL, the last section (the owner, 2026-11-18: "There should be an All view that's separate from the Legislation view. Currently it looks like legislation holds all the data"), holds everything, in this order in its
     card and on its page: the bills, then these two lists, the executive orders and then the enforcement actions and key cases (enfRenderAll; ENF_LISTS_ALL says the order). It shows the bills' controls (Status, the checkbox, the chips, the search, Sort), and those narrow the lists here as well: a
     row's words and topics are the same vocabulary as a bill's, so what the chips and the search mean is the same on every list (enfFilt says whose state they are). Legislation, Executive orders and Enforcement and cases show their own data alone.

     THE MAP follows the open section. It is the same map in all four, and legPaint (60-legislation.js) shades its states by how many of that section's rows each has: the bills on Legislation, the executive orders on Executive orders, the enforcement
     actions and the key cases together on Enforcement and cases, all of them added up on All (enfMapData, above), with a legend that says which. The card holds the section's own block or blocks (enfCardBlock), each with a "See more details below" link where the place has rows. A place that has
     none of the section's rows is left plain, which is the data's own answer: the lists are not complete (see the note under each).

     PAGES. A list shows ten rows to a page, as the bills' table does (LEG_PAGE_SIZE), with the Papers pager under it (enfSection, enfPagers); the title counts every row in view. Each list keeps its own page, and a change in what
     is in view (the place, the search, the topics, the order, the section) starts them again at 1 (enfSyncPages).

     SORT. The Sort menu is on every section, in the same place (the search bar's first row, after the search), and its three choices mean the same thing on each: Most recent (the default), Oldest and
     Jurisdiction (the federal side first, then the states A to Z, each place's rows newest first). The bills' menu is #legSort and the lists' is #enfSort, two menus because the two sections' own
     controls are separate throughout, but one setting for the tab, legView.sort: choose Oldest on one section and the others open oldest first. Sort is not a filter, so "Clear filters" leaves it alone. (The bills' menu also has two Status orders, by progress; a list has no stage to order by, so under one of them it lists most recent first and its menu says Most recent.)

     ORDER. This file runs BEFORE 60-legislation.js, because the first card is drawn when that file finishes (buildLegislationView) and the card calls enfCardBlock: what the card uses here is a
     function declaration or a const at the top of this file. What this file takes from the Legislation script (legView, legName, legSlug, ...) is read when it runs, never when it loads. */
  // KINDS and LISTS. A row's KIND is what its data says it is (`kind` in data/legislation-actions.js and data/executive-orders.js), and ENF_KINDS has the words for each, which a row's label and a count by kind use. A LIST is what a section shows (ENF_LISTS):
  // one or more kinds drawn as one table, with its own count, note and pager. Enforcement actions and key cases are two kinds in ONE list (the owner, 2026-12-09); the executive orders are a kind and a list of their own. A list's `kind` is its own key (the DOM
  // ids and the pages: "enfTitle-enforcement") and `kinds` the kinds it holds. cols: the table's own headers, where the default ones (Date, Who acted, Matter, Outcome, Source: enfSection) would say the wrong thing for the list; fed: what Federal names in the
  // list's section, where it is not ENF_FED_NAME; tag and tags: the short names the map's legend counts in (it adds a list's kinds together, which is why Enforcement and cases says "actions and cases").
  const ENF_KINDS = [
    { kind: 'enforcement', one: 'enforcement action', many: 'enforcement actions' },
    { kind: 'case',        one: 'key case',           many: 'key cases' },
    { kind: 'order',       one: 'executive order',    many: 'executive orders' },
  ];
  const ENF_LISTS = [
    { kind: 'enforcement', kinds: ['enforcement', 'case'], view: 'enforcement', one: 'enforcement action or key case', many: 'enforcement actions and key cases', tag: 'action or case', tags: 'actions and cases' },
    { kind: 'order',       kinds: ['order'],               view: 'orders',      one: 'executive order',                many: 'executive orders',                  tag: 'order',          tags: 'orders', cols: ['Date', 'Signed by', 'Order', 'Status', 'Source'], fed: 'Federal (President)' },
  ];
  // The order All holds the lists in, in its card and on its page (the owner, 2026-11-18: the bills, "and then cases and enforcement"; the midterm results that came before the bills were removed on 2026-11-23): the executive orders (added 2026-12-03, second in the switch and so right after the bills here), then the enforcement actions and key cases, which were two lists, the cases first, until 2026-12-09. Chosen by name, so a list added to ENF_LISTS never moves another.
  const ENF_LISTS_ALL = ['order', 'enforcement'].map(name => ENF_LISTS.find(k => k.kind === name));
  // The kinds a list holds, and the kind of a row (ENF_KINDS has the words for each).
  const enfKindsOf = k => ENF_KINDS.filter(d => (k.kinds || [k.kind]).indexOf(d.kind) >= 0);
  const enfKindOf = a => ENF_KINDS.find(d => d.kind === a.kind);
  const ENF_FED_NAME = 'Federal (agencies and courts)';   // what Federal names on Enforcement and cases; the Legislation menu says "Federal (Congress)" and Executive orders "Federal (President)" (a list's `fed`): three bodies, three names
  // Whether a view is one of the lists' sections (Executive orders, Enforcement and cases) and not Legislation or All; the open view by default. Every place that had to ask "orders or actions?" asks this, so a new list is one more row in ENF_LISTS.
  function enfIsList(view) { const v = view || activeView; return ENF_LISTS.some(k => k.view === v); }
  // pages: the page each list is on, by kind (a list shows LEG_PAGE_SIZE rows, ten, like the bills' table: the owner, 2026-11-18, "There should be a max of 10 bills per page").
  const enfView = { q: '', topics: new Set(), pages: { enforcement: 1, order: 1 } };
  // The note under each list's table, above the divider under its page numbers (the owner, 2026-11-18: each blurb below its table and above the divider). It also carries the caution each section's own blurb used to
  // carry, now that the masthead is the tab's and one for all its sections: an allegation is not a finding; a ruling is only what that court held (the two cautions are one paragraph since the list is one, 2026-12-09).
  const ENF_NOTES = {
    enforcement: "Each entry is checked against the agency's, attorney general's or court's own page before it goes in. An allegation is described as an allegation: most enforcement actions end in a settlement with no admission. A ruling is only what that court held, and a case can still change. The list is kept by hand and is not complete: a place with none listed may still have actions or cases we have not added.",
    order: "This list is read every day: the President's orders from the Federal Register, and a governor's from the state's own pages, one state at a time. An order is listed when its title names AI or its text names it at least ten times, so one that mentions AI only in passing is not. The President's status is the Office of the Federal Register's own record of what a later order did to it; a governor's is only what the state publishes, and where it publishes none the row says so. \"No revocation recorded\" is not a statement that the order is in force: it does not say whether a court has blocked it (see Enforcement and cases) or whether it ended by its own terms.",
  };
  /* The states whose governors' orders are read: EXECUTIVE_ORDERS_READ.states in data/executive-orders.js, one record for each (what tools/state_orders.py read, and how far). Only that record says a state was read, so the page never calls a state "read" on
     its own say-so, and a file with no such record (the President's orders alone) has none. A state that is not in it has not been read: the page says so, and never that it has no orders, which no one has checked. */
  const enfStates = () => (typeof EXECUTIVE_ORDERS_READ !== 'undefined' && EXECUTIVE_ORDERS_READ && Array.isArray(EXECUTIVE_ORDERS_READ.states)) ? EXECUTIVE_ORDERS_READ.states : [];
  const enfStateRead = code => enfStates().find(s => s.code === code) || null;
  // What was read for a state, as the phrase "its governor's ___ were read": its orders, or (California, which publishes no list of them) the press releases that announce them.
  const enfReadWhat = s => s.unit === 'orders' ? 'orders' : `${s.unit} about orders`;
  const ENF_NOT_READ = 'Not read yet: no single official source lists governors\' orders, so each state is added from its own pages.';
  /* How the rule was run on a state, from `judged` in its record (tools/state_orders.py): on each order's text ('text'), on its title alone because the orders are PDFs that the sync does not read ('title'), or on the text where
     an order has a page of it and on the title where it is only a PDF ('both'). A record with no `judged` (a file written before the fifteen later states were added) is 'text', which is how the four it held were judged. */
  const enfJudged = s => (s.judged === 'title' || s.judged === 'both') ? s.judged : 'text';
  const ENF_JUDGED = [['text', "judged by each order's text"], ['title', 'judged by title alone, because the orders are PDFs'], ['both', 'judged by text where an order has a page and by title where it is only a PDF']];
  const enfBrief = s => `${s.name} (${legNum(s.orders)} ${s.unit} since ${String(s.from).slice(0, 4)})`;
  // The note under a list, a paragraph at a time. The orders' ends with the states that have been read, and how far (EXECUTIVE_ORDERS_READ in data/executive-orders.js). With twenty states the paragraph gives each one only its name, how many
  // it read and since which year, grouped by how the rule was run on it; a state's own dates and how it was read are in the paragraph for the state chosen in the place menu (so a reader who wants them asks for that state, and a reader who does not is not
  // given twenty states' dates). A state that is not read the way the others are (California: through the Governor's press releases, because he publishes no list) always says how, in the words the file's record of it carries.
  function enfNote(k) {
    const read = (typeof EXECUTIVE_ORDERS_READ !== 'undefined' && EXECUTIVE_ORDERS_READ && EXECUTIVE_ORDERS_READ.latest) || null, out = [];
    out.push(ENF_NOTES[k.kind] + (k.kind === 'order' && read ? ` Last order read: Executive Order ${read.number}, published ${legDateLong(read.published) || read.published}.` : ''));
    const states = k.kind === 'order' ? enfStates() : [];
    if (states.length) {
      const groups = ENF_JUDGED.map(([j, words]) => [words, states.filter(s => enfJudged(s) === j)]).filter(g => g[1].length);
      out.push(`States read so far${groups.length > 1 ? ', each from its own pages. ' : ': '}${groups.length > 1 ? groups.map(([words, ss], i) => `${i ? words : words[0].toUpperCase() + words.slice(1)}: ${ss.map(enfBrief).join(', ')}`).join('; ') : groups[0][1].map(enfBrief).join(', ')}. Every other state is not read yet, so a place that shows none may still have orders we have not added.`);
      if (groups.some(g => g[0] !== ENF_JUDGED[0][1])) out.push('An order that names AI only inside a PDF is not listed where the PDFs are not read: the rule cannot count what it cannot read, so for those states only a title that names AI lists an order.');
      const pinned = legView.pinned && legView.pinned !== LEG_FED && legView.pinned !== LEG_STATES ? enfStateRead(legView.pinned) : null;
      states.filter(s => s.unit !== 'orders' && s.how && s !== pinned).forEach(s => out.push(`${s.name}: ${s.how}.`));
      if (pinned) out.push(`${pinned.name}: ${legNum(pinned.orders)} ${enfReadWhat(pinned)} read since ${legDateLong(pinned.from) || pinned.from}, the latest ${pinned.latest.number ? `No. ${pinned.latest.number}, ` : ''}${legDateLong(pinned.latest.date) || pinned.latest.date}; ${pinned.how}.`);
    }
    return out;
  }
  let enfSig = '';   // what was in view when the pages were last put right (enfSyncPages)
  let enfSearchTimer;   // the pause before the search box narrows the list (the Reset button cancels a pending one)
  let enfPillsFor = null;   // the kind and the list of topic ids the pills were built for

  /* The list's order, a key of enfSorters (the Sort menu, whose setting is legView.sort, shared with the bills). "Most recent" and "Oldest" go by the row's date, a tie by title, and a row with no date comes
     last either way (the data file requires a date, so that is only a guard). "Jurisdiction" puts the federal agencies and courts first, then the states A to Z, then a row with no place, each place's
     rows newest first. */
  const enfByDate = asc => (a, b) => { const x = String(a.date || ''), y = String(b.date || ''); if (!x !== !y) return x ? -1 : 1; return (x === y ? 0 : ((x < y) === asc ? -1 : 1)) || String(a.title || '').localeCompare(String(b.title || '')); };
  const enfRank = a => { const p = enfPlaceOf(a); return p === LEG_FED ? 0 : p ? 1 : 2; };
  const enfSorters = {
    recent: enfByDate(false),
    oldest: enfByDate(true),
    jurisdiction: (a, b) => (enfRank(a) - enfRank(b)) || (enfRank(a) === 1 ? legName(enfPlaceOf(a)).localeCompare(legName(enfPlaceOf(b))) : 0) || enfByDate(false)(a, b),
  };

  // The list the open section shows: Executive orders its orders, Enforcement and cases its actions and cases (and, for any other view, the first list).
  const enfCurrent = () => ENF_LISTS.find(k => k.view === activeView) || ENF_LISTS[0];

  // Every row of every kind: the enforcement actions and key cases of LEGISLATION_ACTIONS (the Sheet's) and the executive orders of EXECUTIVE_ORDERS (the Federal Register's), two files with two writers that this one list joins.
  function enfRows() {
    const raw = [];
    if (typeof LEGISLATION_ACTIONS !== 'undefined' && Array.isArray(LEGISLATION_ACTIONS)) raw.push(...LEGISLATION_ACTIONS);
    if (typeof EXECUTIVE_ORDERS !== 'undefined' && Array.isArray(EXECUTIVE_ORDERS)) raw.push(...EXECUTIVE_ORDERS);
    return raw.filter(a => a && a.id && ENF_KINDS.some(k => k.kind === a.kind));
  }
  // A row's topics: the ones its data names (`uses`, on a Sheet row), or for an executive order, whose record from the Federal Register names none, the bills' own rule applied to its title (legTopicsOf in 60-legislation.js:
  // a topic is assigned when one of its words is in the title), so a topic means the same thing on every list. A title is short, so an order often has none: the page says "Topics:" only where it has some.
  const enfUses = a => a.uses || (a.kind === 'order' ? legTopicsOf(a) : []);
  // The rows of a list (or of one kind, which has no `kinds` of its own: the policy cards count by kind).
  const enfRowsOf = k => { const kinds = k.kinds || [k.kind]; return enfRows().filter(a => kinds.indexOf(a.kind) >= 0); };
  // Where a row is listed in the Show menu: a federal row under Federal, a state attorney general's action or a state court's case under its state; a row with neither is listed only while all
  // jurisdictions are showing.
  function enfPlaceOf(a) { return a.state ? String(a.state) : (a.level === 'federal' ? LEG_FED : ''); }
  // What Federal is called in a kind's section: the body that kind is about (the President on Executive orders: its `fed`), else the agencies and courts.
  const enfFedName = k => (k && k.fed) || ENF_FED_NAME;
  const enfPlaceName = (place, k) => place === LEG_FED ? enfFedName(k) : place === LEG_STATES ? legScopeName(LEG_STATES) : legName(place);
  // What a place is called inside a sentence ("None listed for the states yet."): the States place (every state at once, 60-legislation.js) reads as a plural there, not as the menu's "All states".
  const enfPlaceWords = (place, k) => place === LEG_STATES ? legScopeWords(LEG_STATES) : enfPlaceName(place, k);
  // What a list's title says it is about: the place pinned, named for the kind (Federal is the President's on Executive orders), or every jurisdiction.
  const enfScope = k => escapeHTML(legView.pinned ? enfPlaceName(legView.pinned, k) : 'All jurisdictions');
  const enfSlug = place => place === LEG_FED ? LEG_FED : place === LEG_STATES ? LEG_STATES : legSlug(place);

  /* The rows of the open section in view: the place, the search and the topics. skipTopics leaves the topics out, which is what the topic pills are counted against. */
  const enfHayMemo = new WeakMap();
  function enfHay(a) {
    let h = enfHayMemo.get(a);
    if (h === undefined) {
      // (an enforcement action's or a case's kind is one of its words now that one list holds both, since the row says it: "case" finds the cases; an executive order's list holds nothing else, so it says no kind)
      h = [a.title, a.body, a.what, a.outcome, a.status, a.date, a.state ? legName(a.state) : (a.level === 'federal' ? 'federal' : ''), enfUses(a).map(legTopicLabel).join(' '), a.kind === 'order' ? '' : enfKindOf(a).one].filter(Boolean).join(' ').toLowerCase();
      enfHayMemo.set(a, h);
    }
    return h;
  }
  const enfTopicsOk = (a, picked) => { let ok = true; picked.forEach(id => { if (enfUses(a).indexOf(id) < 0) ok = false; }); return ok; };
  // The search and the topics that narrow the rows: the lists' own (enfView) on Executive orders and Enforcement and cases, and the bills' (legView) on All, which shows the bills' controls and lets them apply to everything it holds.
  const enfFilt = () => activeView === 'all' ? legView : enfView;
  function enfList(skipTopics, anyPlace, kind) {   // anyPlace leaves the place out: what the map counts (its steps are every state's; legPaint then shades only the pinned state, when one is); kind is the LIST whose rows (the open section's by default)
    const f = enfFilt(), words = legWords(f.q), place = anyPlace ? null : legView.pinned;
    return enfRowsOf(kind || enfCurrent()).filter(a => legPlaceIn(enfPlaceOf(a), place) && words.every(w => enfHay(a).indexOf(w) >= 0) && (skipTopics || enfTopicsOk(a, f.topics)));
  }
  // The topics some row of the open section bears on, in the order of LEGISLATION_TOPICS (the same list as the bills' topics, so a topic means the same thing on every section).
  function enfTopicIds() {
    const used = new Set();
    enfRowsOf(enfCurrent()).forEach(a => enfUses(a).forEach(id => used.add(id)));
    return legTopicRules().rules.map(r => r.id).filter(id => used.has(id));
  }

  /* The map's data on Executive orders and Enforcement and cases (legPaint in 60-legislation.js shades and counts from it): the open section's rows by state, with the lists' own search and chips applied, as the bills' filters apply to the
     map on Legislation, and the place left out (but not its level: Federal counts only the federal rows, which are on no state, and All states only the states', so `level`, from legPaint; a single pinned state is left out here too, and legPaint shades only it). A federal row (an agency's action, a federal court's case) is on no state, and a row under a place with no shape (a territory) has none to colour: the legend counts
     both apart. */
  function enfMapData(kinds, level) {   // kinds: the lists, the open section's by default; All passes all of them (a list's kinds are added together here). level: what the place pinned limits the map to (legPaint): 'federal' counts only the federal rows, 'state' only the states' and territories', else all
    const ks = kinds || [enfCurrent()], counts = {};
    let fed = 0, terr = 0;
    ks.forEach(k => enfList(false, true, k).forEach(a => {
      const p = enfPlaceOf(a);
      if (level === 'federal' ? p !== LEG_FED : level === 'state' && p === LEG_FED) return;
      if (p === LEG_FED) fed++; else if (p && legOnMap(p)) counts[p] = (counts[p] || 0) + 1; else if (p) terr++;
    }));
    return { k: ks[0], counts, fed, terr };
  }
  // A list's rows counted kind by kind, in each kind's own words: "13 enforcement actions and 1 key case". A kind with none among the rows is left out, and with none at all it says "0 enforcement actions and key cases". An enforcement action and a case are
  // counted apart because a settlement is not a ruling; the map's shading is the one place they are added (its legend says "actions and cases").
  const enfKindWords = (k, rows) => enfKindsOf(k).map(d => [d, rows.filter(a => a.kind === d.kind).length]).filter(p => p[1]).map(([d, n]) => `${legNum(n)} ${n === 1 ? d.one : d.many}`);
  const enfCountWords = (k, rows) => { const w = enfKindWords(k, rows); return w.length ? legJoin(w) : `0 ${k.many}`; };
  // "11 of 13 enforcement actions" and "1 of 1 key case": what the search and the topics leave of each kind of a list, as the pieces of a line (a kind the data has no row of is left out). The result line joins them, and so does All's.
  const enfOfPieces = (k, inView, inData) => enfKindsOf(k).map(d => [d, inView.filter(a => a.kind === d.kind).length, inData.filter(a => a.kind === d.kind).length]).filter(p => p[2]).map(([d, n, t]) => `${legNum(n)} of ${legNum(t)} ${t === 1 ? d.one : d.many}`);
  // All's result line (legFilterBar in 60-legislation.js) says, after the bills' count, how many of each list the search and the topics leave (the place is not part of the count, as for the bills): each kind on its own, never added together.
  const enfAllLine = () => [].concat(...ENF_LISTS_ALL.filter(k => enfRowsOf(k).length).map(k => enfOfPieces(k, enfList(false, true, k), enfRowsOf(k))));

  /* The place, in the address bar and from it. */
  function enfRoute() { return enfCurrent().view + (legView.pinned ? '/' + enfSlug(legView.pinned) : ''); }
  function enfPlaceFromSlug(slug) {
    const s = String(slug || '').toLowerCase();
    if (s === LEG_FED) return LEG_FED;
    if (s === LEG_STATES) return LEG_STATES;
    const sel = document.getElementById('legStateSelect');
    const codes = sel ? [...sel.options].map(o => o.value).filter(v => v && v !== LEG_FED) : [];
    return codes.find(c => legSlug(c) === s) || null;
  }
  // From a link (the router): an unknown place, a stale or mistyped link, shows every jurisdiction.
  function enfOpenPlace(slug) { legSetPinned(enfPlaceFromSlug(slug)); }

  /* The map card's blocks (legPanel in 60-legislation.js), one for each list the card holds: the executive orders, then the enforcement actions and key cases, on All; the open list alone on its own section. Each says what is listed for
     the place the card shows, as a count (no titles: the list below has them, as the bills' block has no previews), and where the place has rows it ends with a "See more details below" link that pins the place and takes the reader to that list (the owner, 2026-11-18: a
     link wherever the table below has information for the place, and none where there is no data yet to show). A place with none says "None listed", never "none" (the lists are not complete), and has
     no link. A list with no row at all in the file has no block, so the card does not advertise a list that is not there; a block counts its kinds in words ("2 enforcement actions and 1 key case"). The whole country's card is not a place and has no link: the lists below are in full.
     code is null for the whole country, LEG_FED for the federal card, or a state's USPS code. */
  function enfCardBlock(code, lists) {
    return (lists || ENF_LISTS_ALL).map(k => {
      const all = enfRowsOf(k);
      if (!all.length) return '';
      const here = code ? all.filter(a => legPlaceIn(enfPlaceOf(a), code)) : all, label = capitalizeFirst(k.many);
      if (!here.length) {
        // (a state's card says whether its governor's orders were read, none of them about AI, or not read at all, which is not the same: see enfEmpty)
        const st = k.kind === 'order' && code && code !== LEG_FED && code !== LEG_STATES ? enfStateRead(code) : null;
        const none = k.kind === 'order' && code && code !== LEG_FED && code !== LEG_STATES ? (st ? (enfJudged(st) === 'title' ? `None with AI in the title: its governor's ${escapeHTML(enfReadWhat(st))} were read, and the orders themselves are PDFs.` : `None about AI: its governor's ${escapeHTML(enfReadWhat(st))} were read.`) : 'Not read yet.') : `None listed${code ? ` for ${escapeHTML(enfPlaceWords(code, k))}` : ''} yet.`;
        return `<div class="leg-block"><div class="leg-label">${label}</div><p class="leg-muted">${none}</p></div>`;
      }
      // (while every executive order listed is the President's, the whole country's count of them does not say "federal and in the states": it does once a governor's is in the list)
      return `<div class="leg-block"><div class="leg-label">${label}</div><p>${enfCountWords(k, here)}${code || (k.kind === 'order' && !here.some(a => enfPlaceOf(a) !== LEG_FED)) ? '' : ', federal and in the states'}.</p>` +
        (code ? `<p class="leg-more"><button type="button" class="leg-more-link" data-more="${escapeHTML(code)}" data-kind="${k.kind}">See more details below</button></p>` : '') + '</div>';
    }).join('');
  }
  /* The card's "See more details below" in a block of executive orders or of enforcement actions and cases: pin the place, so the list below is about it, and take the reader to that list (legGoToDetails does the same for the bills). */
  function enfGoToDetails(kindKey, code) {
    const k = ENF_LISTS.find(x => x.kind === kindKey);
    if (code && legView.pinned !== code) legSetPinned(code);
    if (k) enfTableTop(k);
  }

  /* A list ten rows to a page, with the Papers pager under it (renderPager). A change in what is in view (the place, the search, the topics, the order, or the section) starts every list again at page 1; a page the reader
     turns to leaves what is in view alone, so it stays. The title counts every row in view, not the page's. */
  function enfSyncPages() {
    const f = enfFilt(), sig = [activeView, legView.pinned || '', f.q, [...f.topics].sort().join('|'), legView.sort].join('\x01');
    if (sig !== enfSig) { enfSig = sig; Object.keys(enfView.pages).forEach(k => { enfView.pages[k] = 1; }); }
  }
  // A state whose governor's orders are not read yet has no count in its list's title: "0 executive orders" would say that none was issued, which no one has checked. (A state that was read, with none about AI, has a count of 0, and says so.)
  const enfUnread = k => k.kind === 'order' && !!legView.pinned && legView.pinned !== LEG_FED && legView.pinned !== LEG_STATES && !enfStateRead(legView.pinned);
  function enfSection(k, rows, emptyText, scope) {
    const pages = Math.max(1, Math.ceil(rows.length / LEG_PAGE_SIZE)), page = enfView.pages[k.kind] = Math.min(Math.max(1, enfView.pages[k.kind] || 1), pages);
    const shown = rows.slice((page - 1) * LEG_PAGE_SIZE, page * LEG_PAGE_SIZE);
    // An h2, as the Bills title is (60-legislation.html): on All the three lists are peers, and at h3 a screen reader's outline put the orders and the cases under Bills (the accessibility audit, 2026-12-09).
    return `<section class="leg-section" data-kind="${k.kind}"><h2 class="leg-section-title" id="enfTitle-${k.kind}"><span class="leg-scope leg-scope--title">${scope} · ${enfUnread(k) && !rows.length ? 'not read yet' : enfCountWords(k, rows)}</span></h2>` +
      `<div class="leg-table-wrap" id="enfTable-${k.kind}" tabindex="-1">${legTable(k.cols || ['Date', 'Who acted', 'Matter', 'Outcome', 'Source'], shown.map(a => enfRow(a, k)), emptyText, 'leg-table--enf')}</div>${enfNote(k).map(t => `<p class="leg-source">${escapeHTML(t)}</p>`).join('')}<nav class="pager" data-kind="${k.kind}" hidden></nav></section>`;
  }
  // The pagers are drawn once the sections are in the document (renderPager writes into a <nav>); counts is each kind's number of rows in view.
  function enfPagers(kinds, counts) {
    kinds.forEach(k => {
      const nav = document.querySelector(`#enfLists nav.pager[data-kind="${k.kind}"]`);
      if (nav) renderPager(nav, { page: enfView.pages[k.kind], pages: Math.max(1, Math.ceil((counts[k.kind] || 0) / LEG_PAGE_SIZE)), noun: k.many, onPage: n => { enfView.pages[k.kind] = n; enfRender(); enfTableTop(k); } });
    });
  }
  // After a page change: the top of that list, with the keyboard on it so a reader starts at its first row, not at the pager they used (as legTableTop does for the bills).
  function enfTableTop(k) {
    const title = document.getElementById('enfTitle-' + k.kind), wrap = document.getElementById('enfTable-' + k.kind);
    if (title && typeof title.scrollIntoView === 'function') title.scrollIntoView({ block: 'start' });
    if (wrap) wrap.focus({ preventScroll: true });
  }

  /* One row of a list. The date is the order's, the action's or the ruling's; the outcome is plain text with the status and the date it was last checked beneath it (a case moves, so a status always says
     when it was looked at); the source is the agency's, the court's or the issuing office's own page, shown as its host, and is a link only when it is http or https. */
  // A description longer than this is shown four lines deep and whole in a tooltip (a state's own one-line description of an order can run to a paragraph; Missouri's does), and the order's own page, in the Source column, has all of it.
  const ENF_WHAT_LONG = 260;
  function enfRow(a, k) {
    const url = legSafeUrl(a.url), host = url ? url.replace(/^https?:\/\/(www\.)?/i, '').split('/')[0] : '';
    const topics = enfUses(a).map(id => escapeHTML(legTopicLabel(id)));
    const status = [a.status ? escapeHTML(a.status) : '', a.asOf ? `checked ${escapeHTML(legDateLong(a.asOf) || a.asOf)}` : ''].filter(Boolean).join(', ');
    const outcome = a.outcome ? escapeHTML(a.outcome) + (status ? `<div class="leg-status-note">${status}</div>` : '') : (status || LEG_DASH);
    // A list that holds more than one kind says which each row is, in plain words under who acted ("Key case", "Enforcement action"): the section no longer says it (a plain label, not a pill: the owner's preference, 2026-11-17).
    const kind = k && enfKindsOf(k).length > 1 ? `<div class="leg-status-note">${escapeHTML(capitalizeFirst(enfKindOf(a).one))}</div>` : '';
    // The source link's visible words are the host ("gov.ca.gov"), the same on several rows, so the row's matter follows them, hidden: a screen reader's list of links then tells them apart (the name still begins with the visible words, WCAG 2.5.3).
    const sourceLink = url ? `<a href="${escapeHTML(url)}" target="_blank" rel="noopener">${escapeHTML(host)}<span class="sr-only"> for ${escapeHTML(a.title || a.id)}</span></a>` : LEG_DASH;
    return `<tr data-id="${escapeHTML(a.id)}"><td>${escapeHTML(legDateLong(a.date) || a.date || '')}</td><td>${escapeHTML(a.body || '')}${kind}</td>` +
      `<td class="leg-col-matter"><div class="enf-title">${escapeHTML(a.title || a.id)}</div>${a.what ? (String(a.what).length > ENF_WHAT_LONG ? `<div class="enf-what-long" title="${escapeHTML(a.what)}">${escapeHTML(a.what)}</div>` : `<div>${escapeHTML(a.what)}</div>`) : ''}${topics.length ? `<div class="leg-status-note">Topics: ${topics.join(', ')}</div>` : ''}</td>` +
      `<td>${outcome}</td><td>${sourceLink}</td></tr>`;
  }

  // How many rows of a kind are listed in the place chosen, before the search and the topics: what an empty list needs to know to say "match the search" rather than "none listed".
  const enfInPlace = k => enfRowsOf(k).filter(a => legPlaceIn(enfPlaceOf(a), legView.pinned)).length;
  function enfEmpty(k, inPlace) {
    const place = legView.pinned, where = place ? ` in ${escapeHTML(enfPlaceWords(place, k))}` : '', f = enfFilt();
    if ((legWords(f.q).length || f.topics.size) && inPlace > 0) return `No ${k.many}${where} match the search and filters chosen.`;
    // (a state with none is empty for one of two reasons the list tells apart: its governor's orders were read and none is about AI, or they have not been read, so no one knows)
    if (k.kind === 'order' && place && place !== LEG_FED) {
      const st = place === LEG_STATES ? null : enfStateRead(place);
      if (place === LEG_STATES ? !enfStates().length : !st) return ENF_NOT_READ;
      if (st) return `None listed for ${escapeHTML(enfPlaceWords(place, k))}: its governor's ${escapeHTML(enfReadWhat(st))} were read from ${escapeHTML(st.source)} and ${enfJudged(st) === 'title' ? 'none has a title that names AI (the orders themselves are PDFs, which are not read)' : enfJudged(st) === 'both' ? 'none is about AI (judged by the text where an order has a page, and by the title where it is only a PDF)' : 'none is about AI'}.`;
    }
    return place ? `None listed for ${escapeHTML(enfPlaceWords(place, k))} yet.` : 'None listed yet.';
  }

  /* All: every list, one after the other, each with its own count, narrowed by the place and by the search and the topics in the bar above (on All those are the bills' own, legView). A kind with no row is left out, All has no
     placeholder, and with no row of any kind the whole area is hidden. The order is the tab's Sort setting. */
  function enfRenderAll(live, note) {
    const kinds = ENF_LISTS_ALL.filter(k => enfRowsOf(k).length), lists = document.getElementById('enfLists');
    live.hidden = !kinds.length;
    note.hidden = true;
    if (!lists) return;
    enfSyncPages();
    const order = enfSorters[legView.sort] || enfSorters.recent, counts = {};
    lists.innerHTML = kinds.map(k => {
      const rows = enfList(false, false, k).sort(order);
      counts[k.kind] = rows.length;
      return enfSection(k, rows, enfEmpty(k, enfInPlace(k)), enfScope(k));
    }).join('');
    enfPagers(kinds, counts);
  }

  function enfRender() {
    const live = document.getElementById('enfLive'), note = document.getElementById('enfPlaceholder');
    if (!live || !note) return;
    legSyncReset();   // the Reset button counts what is on, and the lists' own search and chips are part of it
    if (activeView === 'all') { enfRenderAll(live, note); return; }
    const k = enfCurrent(), all = enfRowsOf(k);
    const what = document.getElementById('enfPlaceholderWhat');
    if (what) what.textContent = capitalizeFirst(k.many);
    live.hidden = !all.length;
    note.hidden = !!all.length;
    // The lists' own controls (the chips, the search and the result line, in the shared bars above the map) go while there is nothing to narrow.
    ['enfTopicPills', 'enfSearchWrap', 'enfSortPair', 'enfResultRow'].forEach(id => { const el = document.getElementById(id); if (el) el.hidden = !all.length; });
    if (!all.length) { legPaint(); return; }   // (the map's legend says there is nothing to shade)
    // the place is the shared one (legView.pinned, chosen in the Show menu, whose Federal entry is named for the section by govViewChanged in 60-legislation.js)
    const search = document.getElementById('enfSearch');
    if (search) { search.placeholder = `Search the ${k.many}…`; search.setAttribute('aria-label', `Search the ${k.many}`); }
    // the order is the tab's one setting (legView.sort), so the menu says what the bills' menu says; the bills' Status orders are not ones a list has (a row has no stage), so a list under one is ordered most recent
    // first and its menu says so, rather than show a choice it does not offer
    const sort = document.getElementById('enfSort');
    if (sort) { sort.value = enfSorters[legView.sort] ? legView.sort : 'recent'; sort.setAttribute('aria-label', `Sort the ${k.many}`); }
    // The topic pills: the topics some row of this section bears on, built once for that list. They carry no counts (the owner, 2026-11-24: "Remove counts from topics in the Government Action tab"); a topic that would leave nothing
    // with the place and the search applied is disabled, as it was when its count said 0. A topic picked
    // on the other section that this one has no row for is dropped, so the filter never hides everything for a reason the reader cannot see.
    const ids = enfTopicIds(), wrap = document.getElementById('enfTopicPills'), key = k.kind + ':' + ids.join('|');
    enfView.topics.forEach(id => { if (ids.indexOf(id) < 0) enfView.topics.delete(id); });
    if (wrap && enfPillsFor !== key) {
      enfPillsFor = key;
      const chip = (id, label) => `<button class="kw-pill" type="button" data-topic="${escapeHTML(id)}" aria-pressed="false">${escapeHTML(label)}</button>`;
      wrap.innerHTML = ids.length ? '<span class="ctl-label kw-label">Topics</span>' + chip('all', 'All') + ids.map(id => chip(id, legTopicLabel(id))).join('') : '';
    }
    const base = enfList(true);
    if (wrap) wrap.querySelectorAll('button[data-topic]').forEach(btn => {
      const id = btn.getAttribute('data-topic'), on = id === 'all' ? !enfView.topics.size : enfView.topics.has(id);
      const n = id === 'all' ? base.length : base.filter(a => enfTopicsOk(a, new Set([...enfView.topics, id]))).length;
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      btn.disabled = n === 0 && !on;
    });
    const shown = enfList();
    const line = document.getElementById('enfResultLine');
    if (line) line.textContent = legJoin(enfOfPieces(k, shown, all)) + '.';
    // The list, with its count, in the order the Sort menu says (newest first until it is changed).
    const lists = document.getElementById('enfLists');
    if (lists) {
      enfSyncPages();
      const rows = shown.slice().sort(enfSorters[legView.sort] || enfSorters.recent);
      lists.innerHTML = enfSection(k, rows, enfEmpty(k, enfInPlace(k)), enfScope(k));
      enfPagers([k], { [k.kind]: rows.length });
    }
    // The map is shaded from the same rows (the search and the topics, not the place), so it is drawn again whenever the list is: after the topics a section lacks were dropped above, too.
    legPaint();
  }

  // The place is shared by the four sections and chosen in the shared Show menu or on the shared map: legSetPinned (60-legislation.js) calls this when it changes, and when Executive orders or Enforcement and cases is open the list is
  // drawn again and the place goes in the address.
  function enfPlaceChanged() {
    if (enfIsList()) { enfRender(); setHash(enfRoute()); }
    else if (activeView === 'all') enfRender();   // All lists the place too, and its address carries none
  }
  function enfFiltersChanged() { enfRender(); }

  (function wireEnforcement() {
    const area = document.getElementById('enforcementArea');
    const search = document.getElementById('enfSearch'), wrap = document.getElementById('enfTopicPills');
    if (!area) return;
    if (search) search.addEventListener('input', () => { clearTimeout(enfSearchTimer); enfSearchTimer = setTimeout(() => { enfView.q = search.value; enfFiltersChanged(); }, 150); });
    // "All" clears the topics; any other is added or taken off (the topics are ANDed, as on Legislation and in the Fact Bank: a row must bear on every one picked).
    if (wrap) wrap.addEventListener('click', e => {
      const b = e.target.closest ? e.target.closest('button[data-topic]') : null;
      if (!b || b.disabled) return;
      const id = b.getAttribute('data-topic');
      if (id === 'all') enfView.topics.clear(); else if (enfView.topics.has(id)) enfView.topics.delete(id); else enfView.topics.add(id);
      enfFiltersChanged();
    });
    // Sort is one setting for the tab (legView.sort); changing it here leaves the bills' menu to catch up the next time Legislation is drawn (legFilterBar sets it from legView.sort).
    const sort = document.getElementById('enfSort');
    if (sort) sort.addEventListener('change', () => { legView.sort = sort.value; enfFiltersChanged(); });
    // A refresh means the data changed under the page (a late load, or a test): build the pills again and redraw.
    area.addEventListener('enforcement:refresh', () => { enfPillsFor = null; enfRender(); });
  })();
