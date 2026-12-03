  /* ── Policy cards: the Government action section of a card's dialog ─────────────────────────────────────────────
     What a policy card points at in the Government action tab, WORKED OUT IN THE PAGE from the card's own words and from the Legislation data, each time a card's dialog opens (the owner, 2026-11-30: policy cards linked
     to Government action, "done automatically without the sheet": a Sheet tab of links was built first and dropped, because she wants no list to keep, in the Sheet or in the repo; ../docs/adr/0011). Nothing is stored. A new card,
     a new bill, an edited topic word or new Doc text for a card changes the section on the next reload, with no tool, no sync and no generated file. The card's own words are only read, never changed, and the section is a block
     of its own, never inside them. Three things can be in it, in this order:
       - NAMED rows: each bill, enforcement action or key case the card names in its own words that the Government action lists hold (polGovNamed): a bill by its number (S.3108, H.R. 5511, "California's SB 53", "New Jersey's S.1840") or, for
         a federal bill, by its short title ("CREATE AI Act"); an action or a case by its matter. A line with the bill's number and title, or the matter, linked to its own source page, with its place and stage, or its kind, who
         acted and its outcome, beneath it in plain text. A number that names no bill in the lists is left alone: the lists are AI bills only, and a card may well cite a bill about something else.
       - a TOPIC line for each topic the card is about (polGovTopics, the strongest first): how many bills, enforcement actions and key cases the Government action tab has on it, and a link into the tab on that topic
         (#all/topic/<id>, govOpenTopic in 60-legislation.js). The counts are what the tab shows for the topic with nothing else chosen (legGet.listed, legTopicsOf, enfRowsOf), so the card and the tab agree, and a test holds them to it.
       - when the card has neither, "No AI legislation tracked": the bill list is about AI only, so a bill that does not name AI is not counted, and the section says so. It means nothing was linked to the card, which is what the
         owner chose to say (the sketch she approved said it of the Wealth Tax); it is not a claim that no such bill exists.
     WHICH TOPICS. The topics are the Legislation filter's, and the words that find them are the same ones (LEGISLATION_TOPICS in data/legislation-data.js, compiled by legTopicRules): the owner's own mechanism, so a topic that lands on a
     card it should not is mended by editing that topic's words, and no list of cards is kept anywhere. But a card is not a bill, and the bills' rule (a topic when a word is in the title, or two different words are in the summary) is far
     too loose for it: on the cards it put "Health care and insurance" on Unemployment Insurance Reform and on Wage Insurance, off the word "insurance". A card is about a topic only when BOTH hold. (1) The card is about it: a word of the
     topic is in the card's title or in the first sentence of its summary, which says what the card is. (2) It speaks of it where it speaks of AI: at least two different words of the topic are in the title and in the clauses of the summary and of
     the challenge (the card's own two paragraphs; a semicolon ends a clause, so a list is read one item at a time) that name AI (or an algorithm, automation, a frontier model), since the bills listed here are AI bills, and a card on wage insurance can say "workers" without being about the AI bills on work.
     Cards of every area may carry topics (POL_GOV_AREAS): the first build left out Economic Security and AI Market Shaping, because the words alone cannot tell a rule about AI at work from an income program for workers, and the owner turned them on the same evening, 2026-11-30, once shown what that adds ("Hiring and work" on eight income and jobs cards, "Studies, task forces and funding" on Public AI Compute). The
     rule, and the measure it was tuned on (every card on the site, read by hand), are in docs/adr/0011-policy-cards-point-at-government-action.md.
     The bills (data/legislation-bills.js, the largest data file) are asked for through legWhenBills (60-legislation.js) when a card is opened: once, whoever asks first, since a card's counts and the bills it names both need them. */
  const POL_GOV_NONE = 'No AI legislation tracked for this idea.';
  const POL_GOV_NONE_TOPIC = 'No AI legislation tracked for this topic.';
  const POL_GOV_AI_ONLY = 'Our list covers bills about AI only, so a bill that does not name AI is not counted.';
  // The areas of the Landscape whose cards may carry topic lines (keys of MERGED_POLICY_CATEGORIES): all four since the owner turned on, on 2026-11-30, the two that were first left off, Economic Security and AI Market Shaping. The bills here
  // regulate conduct (hiring tools, bias, privacy, chatbots, safety), and a card about money (an income or benefits program, a tax, a fund, ownership or competition) can share words with them ("workers", "insurance", "jobs") without
  // being about them: with the two areas off that could not happen, and with them on only the rule's two conditions stand in the way. Take an area's key out of this list to turn its cards' topic lines off again.
  const POL_GOV_AREAS = ['economic-security', 'labor-worker-rights', 'ai-governance', 'mitigating-harms'];
  // What says a sentence is about AI: the words the page's own topics use for it (chatbots, frontier models) and the plain ones.
  const POL_GOV_AI = /\b(?:ai|artificial intelligence|algorithm\w*|automated|automation|machine learning|generative|chatbots?|frontier|foundation models?|language models?)\b/i;
  const POL_GOV_PROSE = ['summary', 'rationale', 'landscape', 'strengths', 'risks'];   // where a card names its bills: every paragraph the author wrote

  /* A card's field as plain text: tags, {{cite}} tokens and entities gone (a document that is not part of the page, so nothing in it runs or loads), a list's items and a paragraph's ends as the ends of sentences. */
  function polGovPlain(html) {
    const s = (Array.isArray(html) ? html.join(' . ') : String(html == null ? '' : html)).replace(/\{\{[^}]*\}\}/g, ' ').replace(/<\/?(?:li|ul|ol|p|br|div)\b[^>]*>/gi, '. ');
    return new DOMParser().parseFromString(s, 'text/html').body.textContent.replace(/\s+/g, ' ').replace(/(?:\.\s*){2,}/g, '. ').replace(/^[\s.]+/, '').trim();   // (the ends the tags made run together: ". . ." is one end, and a text that opens on a tag does not open on a stop)
  }
  /* The sentences of a text; with `fine`, its clauses: a semicolon ends one too, so the items of a list are read one at a time (a colon does not end either: what follows it goes on with the sentence). A full stop, a question
     mark or an exclamation mark ends a sentence only before a capital letter, a digit or a bracket, and not after an abbreviation (U.S., H.R., Sen.), so "S.3108" and "H.R. 5511" stay whole. (No lookbehind: older browsers
     fail a whole script on one.) */
  function polGovClauses(text, fine) {
    const out = [], rx = fine ? /(?:[.!?]\s+(?=[A-Z0-9("'“])|;\s+)/g : /[.!?]\s+(?=[A-Z0-9("'“])/g;
    let start = 0, m;
    while ((m = rx.exec(text)) !== null) {
      const head = text.slice(start, m.index + 1);
      if (m[0][0] === '.' && /(?:^|\s)(?:[A-Z]|[A-Z]\.[A-Z]|Sen|Rep|Dr|Mr|Mrs|Ms|St|No|vs|Inc|Corp|Co|Jr|Sr|Gov|Sec|Dept)\.$/.test(head)) continue;
      out.push(head);
      start = m.index + m[0].length;
    }
    out.push(text.slice(start));
    return out.map(c => c.trim()).filter(Boolean);
  }

  /* The topics a card is about, the strongest first, and the page's own order among equals (see WHICH TOPICS above): [{ id, n }], n the number of different words of the topic that the card speaks of where it speaks of AI.
     A card in an area that is not in POL_GOV_AREAS has none. */
  function polGovTopics(p) {
    if (POL_GOV_AREAS.indexOf(CATEGORY_MERGE_MAP[p.category]) < 0) return [];
    const title = polGovPlain(p.title), summary = polGovPlain(p.summary), challenge = polGovPlain(p.rationale);
    const about = title + ' ' + (polGovClauses(summary)[0] || ''), evidence = title + ' ' + polGovClauses(summary, true).concat(polGovClauses(challenge, true)).filter(c => POL_GOV_AI.test(c)).join(' ');
    return legTopicRules().rules.map((r, i) => ({ id: r.id, i, n: r.any.test(about) ? legDistinctHits(r.each, evidence, 99) : 0 }))
      .filter(t => t.n >= 2).sort((a, b) => b.n - a.n || a.i - b.i).map(t => ({ id: t.id, n: t.n }));
  }

  /* What the tab holds on a topic with nothing else chosen: the bills it lists (and how many of them are law), the enforcement actions and the key cases whose topics include it. */
  const polGovKind = kind => ENF_KINDS.find(k => k.kind === kind);
  function polGovCounts(topic) {
    const bills = legGet.listed().filter(b => legTopicsOf(b).indexOf(topic) >= 0), n = kind => enfRowsOf(polGovKind(kind)).filter(a => (a.uses || []).indexOf(topic) >= 0).length;
    return { bills: bills.length, enacted: bills.filter(b => b.stage === 'enacted').length, actions: n('enforcement'), cases: n('case') };
  }
  const polGovMany = (n, one, many) => `${legNum(n)} ${n === 1 ? one : many}`;
  // "29 bills (2 enacted), 2 enforcement actions and 1 key case": a kind with none is left out, except that bills say "no bills" when something else is there, so a missing count is never read as a missing list. '' when all are none.
  function polGovCountsText(c) {
    if (!c.bills && !c.actions && !c.cases) return '';
    return legJoin([c.bills ? polGovMany(c.bills, 'bill', 'bills') + (c.enacted ? ` (${legNum(c.enacted)} enacted)` : '') : 'no bills']
      .concat(c.actions ? [polGovMany(c.actions, 'enforcement action', 'enforcement actions')] : [], c.cases ? [polGovMany(c.cases, 'key case', 'key cases')] : []));
  }

  /* The bills, enforcement actions and key cases a card names in its own words, in the order it names them: [{ at, kind: 'bill' | 'action', row }]. A bill by its NUMBER: a designation (S.3108, H.R. 5511, SB 53, "Senate Bill 53",
     A 4981) read in the card's words, ignored when a number, a percent or a length of time follows it ("A 32-hour workweek") and, for a federal one, when its Congress is given and is not the 119th (the lists hold the 119th's, and a
     number starts again every Congress). It is a state's bill when that state's USPS code is just before it or its name is earlier in the same clause (within 300 characters, back to the last semicolon or the end of the
     sentence before: "New Jersey's S.1840", "California's Transparency in Frontier Artificial Intelligence Act (SB 53)", "New Jersey's guidance ... and its S.1840"), else a federal one; and it counts only if it IS a bill the
     tab lists, which is the check against a number that means something else. A federal bill also by its SHORT TITLE, written as the Act is
     ("CREATE AI Act", matching capitals: state bills have no short title in the data, only a subject, and a subject such as "Artificial intelligence safety" is words any card may use). An action or a case by its MATTER, any capitals. */
  let polGovStateMemo = null;
  function polGovStates() {
    if (polGovStateMemo) return polGovStateMemo;
    const map = legGet.map(), places = legGet.places(), names = {};
    Object.keys(map ? map.states : {}).forEach(c => { names[String(map.states[c].name).toLowerCase()] = c; });
    Object.keys(places).forEach(c => { names[String(places[c]).toLowerCase()] = c; });
    const keys = Object.keys(names).sort((a, b) => b.length - a.length);   // longest first: "West Virginia" is not "Virginia"
    polGovStateMemo = { names, codes: new Set(keys.map(k => names[k])), rx: new RegExp('\\b(?:' + keys.map(k => k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')\\b', 'gi') };
    return polGovStateMemo;
  }
  function polGovStateBefore(text, at) {
    const st = polGovStates(), before = text.slice(Math.max(0, at - 300), at).split(/;|[.!?]\s+(?=[A-Z])/).pop(), code = /(?:^|[\s(])([A-Z]{2})\s?$/.exec(before);
    if (code && st.codes.has(code[1])) return code[1];
    let m, last = null;
    st.rx.lastIndex = 0;
    while ((m = st.rx.exec(before)) !== null) last = m;
    return last ? st.names[last[0].toLowerCase()] : null;
  }
  // A bill number with spaces, full stops and capitals ignored: "H.R. 5511" and "HR 5511" are one bill. A federal row that merges two identical companions names both ("H.R. 1615; S. 753"), and either finds it.
  const polGovKey = s => String(s || '').toUpperCase().replace(/[^A-Z0-9-]/g, '');
  const polGovBillKeys = b => legLevel(b) === 'federal' ? String(b.bill || '').split(';').map(polGovKey) : [polGovKey(b.bill)];
  const POL_GOV_DESIGNATION = /(^|[^A-Za-z.\d])(Assembly Bill|Senate Bill|House Bill|H\.?\s?R\.?|H\.?\s?J\.?\s?Res\.?|S\.?\s?J\.?\s?Res\.?|S\.?\s?B\.?|A\.?\s?B\.?|H\.?\s?B\.?|L\.?\s?D\.?|S\.?|A\.?|H\.?)\s?(\d{1,5}(?:-\d{1,4})?)(?!\d|-[A-Za-z]|\s?(?:%|percent|hours?|weeks?|days?|months?|years?|million|billion))/g;
  const POL_GOV_FEDERAL = ['HR', 'S', 'HJRES', 'SJRES'];   // the designations a federal bill has (and "S" is a state's too: the state beside it decides)
  const polGovOtherCongress = (text, end) => { const m = /\b(\d{2,3})(?:st|nd|rd|th) Congress\b/i.exec(text.slice(end, end + 40).split(/[;)]/)[0]); return !!m && m[1] !== '119'; };
  const polGovBoundary = (text, i, len) => !/[A-Za-z]/.test(text.charAt(i - 1)) && !/[A-Za-z]/.test(text.charAt(i + len));
  function polGovNamed(p, withBills) {
    const text = POL_GOV_PROSE.map(f => polGovPlain(p[f])).join(' . '), found = [], seen = new Set(), add = (at, kind, row) => { if (row && !seen.has(row)) { seen.add(row); found.push({ at, kind, row }); } };
    if (withBills) {
      const listed = legGet.listed(), word = { 'assembly bill': 'AB', 'senate bill': 'SB', 'house bill': 'HB' };
      let m;
      POL_GOV_DESIGNATION.lastIndex = 0;
      while ((m = POL_GOV_DESIGNATION.exec(text)) !== null) {
        const at = m.index + m[1].length, end = m.index + m[0].length, designation = word[m[2].toLowerCase()] || m[2].replace(/[^A-Za-z]/g, '').toUpperCase(), key = designation + m[3], state = polGovStateBefore(text, at);
        let row = state ? listed.find(b => legLevel(b) !== 'federal' && b.state === state && polGovBillKeys(b).indexOf(key) >= 0) : null;
        if (!row && POL_GOV_FEDERAL.indexOf(designation) >= 0 && !polGovOtherCongress(text, end)) row = listed.find(b => legLevel(b) === 'federal' && polGovBillKeys(b).indexOf(key) >= 0);
        add(at, 'bill', row);
      }
      listed.forEach(b => {
        const title = String(b.title || '').replace(/[“”"]/g, '').replace(/\s+of\s+20\d\d$/i, '').trim(), i = legLevel(b) === 'federal' && /\sAct$/.test(title) && title.split(/\s+/).length >= 2 ? text.indexOf(title) : -1;
        if (i >= 0 && polGovBoundary(text, i, title.length)) add(i, 'bill', b);
      });
    }
    const lower = text.toLowerCase();
    enfRows().forEach(a => { const t = String(a.title || '').toLowerCase(), i = t.length >= 8 ? lower.indexOf(t) : -1; if (i >= 0 && polGovBoundary(lower, i, t.length)) add(i, 'action', a); });
    return found.sort((a, b) => a.at - b.at);
  }

  const polGovLink = (url, text) => { const u = legSafeUrl(url); return u ? `<a href="${escapeHTML(u)}" target="_blank" rel="noopener">${escapeHTML(text)}</a>` : escapeHTML(text); };
  const polGovItem = (main, note, full) => `<li class="pol-gov-item"><div class="pol-gov-title"${full ? ` title="${escapeHTML(full)}"` : ''}>${main}</div><div class="pol-gov-note">${note}</div></li>`;
  function polGovBillRow(b) {
    const text = [b.bill, b.title].filter(Boolean).join(', '), stage = legGet.stages()[b.stage];
    return polGovItem(polGovLink(b.source && b.source.url, text), escapeHTML([`${legJur(b)} bill`, stage ? stage.label : ''].filter(Boolean).join(' · ')), text);
  }
  function polGovActionRow(a) {
    const k = polGovKind(a.kind), status = [a.outcome, a.asOf ? `checked ${legDateLong(a.asOf) || a.asOf}` : ''].filter(Boolean).join(', ');
    return polGovItem(polGovLink(a.url, a.title || a.id), escapeHTML([k ? capitalizeFirst(k.one) : '', a.body, status].filter(Boolean).join(' · ')), a.title || a.id);
  }
  function polGovTopicLine(id) {
    const label = escapeHTML(legTopicLabel(id)), text = polGovCountsText(polGovCounts(id));
    if (!text) return `<p class="pol-modal-text pol-gov-topic">${label}: ${POL_GOV_NONE_TOPIC} ${POL_GOV_AI_ONLY}</p>`;
    return `<p class="pol-modal-text pol-gov-topic">${label}: ${text}. <a href="#all/topic/${encodeURIComponent(id)}" data-gov-topic="${escapeHTML(id)}">See them in Government action</a></p>`;
  }

  /* The section's body for a card, once what it needs is known: bills is 'ready', or 'failed' when the bills could not be loaded (the enforcement actions and key cases do not need them, so a card's are shown either way; what needs
     the bills, a bill it names and the counts by topic, is replaced by one line that says so, and the "none" line is not said, since it could not be known). */
  function polGovBody(p, bills) {
    const ok = bills === 'ready', named = polGovNamed(p, ok), items = named.map(n => n.kind === 'bill' ? polGovBillRow(n.row) : polGovActionRow(n.row)), topics = ok ? polGovTopics(p).map(t => polGovTopicLine(t.id)) : [];
    if (ok && !items.length && !topics.length) return `<p class="pol-modal-text muted">${POL_GOV_NONE} ${POL_GOV_AI_ONLY}</p>`;
    return (items.length ? `<ul class="pol-modal-list pol-gov-list">${items.join('')}</ul>` : '') + topics.join('') +
      (ok ? '' : '<p class="pol-modal-text muted">The bills could not be loaded, so the bills this card names and the counts by topic are not shown here.</p>');
  }

  /* The section for openPolModal. It draws at once when the bills are in, and otherwise says they are loading and draws when they arrive, unless the dialog has moved on by then (a cross-link swaps one policy for another
     without closing it, and the section of the one left is no longer in the page). A section that cannot be worked out (a card with data this file does not expect) is left out, with a console warning, and the dialog opens as
     it always did. The link of a topic line, read through one listener on the section because the line is drawn again, closes the dialog and opens the tab on that topic. */
  function polGovSection(p) {
    const sec = document.createElement('div');
    sec.className = 'pol-modal-section pol-modal-gov';
    sec.innerHTML = '<div class="pol-modal-label">Government action</div><div class="pol-gov-body"></div>';
    const body = sec.querySelector('.pol-gov-body'), state = legView.bills;
    const draw = late => { try { body.innerHTML = polGovBody(p, late); } catch (e) { sec.hidden = true; console.warn('[tracker] government action section left out for ' + p.id + ': ' + e.message); } };
    if (state === 'ready' || state === 'failed') draw(state);
    else {
      body.innerHTML = '<p class="pol-modal-text muted">Loading the bills.</p>';
      legWhenBills(late => { if (sec.isConnected) draw(late); });
    }
    sec.addEventListener('click', e => {
      const a = e.target && e.target.closest ? e.target.closest('a[data-gov-topic]') : null;
      if (!a) return;
      e.preventDefault();
      document.getElementById('polModalClose').click();   // the dialog's own close button: it puts the address and the focus back as it always does
      govOpenTopic(a.getAttribute('data-gov-topic'));
      window.scrollTo(0, 0);   // the tab opens at its top, whatever the Landscape was scrolled to
      const here = document.getElementById('govSwitchAll');   // and the keyboard, which was in the dialog that has closed, goes to the section's own button, which says where the reader is
      if (here) here.focus({ preventScroll: true });
    });
    return sec;
  }
