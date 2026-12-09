#!/usr/bin/env node
/* ═══════════════════════════════════════════════════════════════════════════
   routes.js — snapshot every route's observable state, and fail on drift.

       node tests/routes.js            compare against the stored snapshot
       node tests/routes.js --write    re-record the snapshot

   WHY THIS EXISTS. Phase 1 of the src/ refactor could prove itself by being
   byte-identical to the file it replaced. The router refactor cannot: it
   deliberately rewrites the code. This is the substitute. It pins what a reader
   can actually observe -- which view is on, which tab is selected, which panel
   is visible, what the address bar says, whether the charts drew -- so a
   refactor that changes none of that is provably safe, and one that changes
   some of it has to say so out loud by re-recording.

   WHEN THE SNAPSHOT LEGITIMATELY CHANGES. Rebuilding a data contract moves the
   chart node counts, and adding a view or tab adds rows. Both are real changes:
   re-record with --write and let the diff show up in review. Do not re-record
   to make a red test go away without reading the diff first.
   ═══════════════════════════════════════════════════════════════════════════ */
const fs = require('fs');
const path = require('path');
const { load, settle, ROOT } = require('./dom.js');

const SNAP = path.join(__dirname, 'snapshots', 'routes.json');

/* Routes worth pinning: one per view, every tracker sub-tab, the chain, both
   legacy aliases, a parameterised route, and two that should not match. */
const ROUTES = [
  '', '#about', '#papers',
  '#sources',     // retired name of #papers (the address bar is rewritten)
  '#research',    // the older retired name of #papers (rewritten too)
  '#changelog',   // retired: the What's New feed was removed (the address bar is rewritten to #papers)
  '#fact-bank', '#policy',
  '#brief',        // Brief (an excerpt of Becky Chao's brief), first in the Policy group (called Agenda until 2026-11-19)
  '#agenda',       // the Brief's old name: lands on it, and the address bar is rewritten to #brief
  '#all',          // All, the last of the four sections in the Government action tab's switch (Legislation, Executive orders, Enforcement and cases, All): everything at once
  '#legislation',  // Legislation, the bills alone
  '#enforcement',  // Enforcement and cases, one list of the Government action tab (a placeholder until the data file has a row)
  '#cases',        // Cases, the old address of what is now the one Enforcement and cases section (2026-12-09): it lands there and the address bar is rewritten to #enforcement
  '#enforcement/federal', '#enforcement/texas', '#cases/texas',   // the section on a place, which it shares with Legislation (#cases/texas is rewritten to #enforcement/texas)
  '#enforcement/nowhere', '#cases/nowhere',                       // not a place: every jurisdiction, and the address is rewritten to the section's own (#enforcement)
  '#solutions',   // retired tab, now an alias of #policy (the address bar is rewritten)
  // Removed routes, pinned so their fall-through to About cannot regress
  // silently. The Economy tab (Data Tracker + Job Displacement) and its routes
  // were removed 2026-08; #adoption/#themes/#theme predate it (docs/adr/0005).
  '#job-displacement', '#tracker', '#tracker/jobs', '#tracker/btos/where',
  '#adoption', '#adoption/who', '#themes', '#theme/displacement',
  '#tracker/nonsense', '#nonsense',
  // The Landscape on Compare (2026-11-24, docs/adr/0007-compare-pair-addresses-push-history.md): the pair it opens with, a pair of two policies, and a pair that is not two
  // policies on the page (it opens on the first pair and the address is rewritten to name it). Appended last so that the rows above keep their places in a sliced run.
  '#compare', '#compare/ui-reform/guaranteed-income-ubi', '#compare/nowhere/ui-reform',
  // Every state at once as a place (the States button, 2026-11-24): the same sections on `states`, which the Show menu's All states entry and the map's States button also choose.
  '#enforcement/states', '#cases/states',   // (the second is the old address: rewritten to #enforcement/states)
  // The Landscape on Links (2026-11-24, docs/adr/0009-links-policy-addresses.md): the policy it opens with, a policy, and an id that is no policy on the page (it opens on the first policy and the address is rewritten to
  // name it). Appended last, as the Compare routes were, so that the rows above keep their places in a sliced run.
  '#links', '#links/ui-reform', '#links/nowhere',
  // All on one topic (2026-11-30, the "See them in Government action" link of a policy card's dialog): a topic of the page, and an id that is no topic (the section opens with none chosen and the address is
  // rewritten to #all). Appended last, as the Compare and Links routes were, so that the rows above keep their places in a sliced run.
  '#all/topic/bias', '#all/topic/nowhere',
  // Executive orders (2026-12-03, the owner's "Own section"): the fifth section of the Government action tab, second in its switch (the President's orders, written every day from the Federal Register into data/executive-orders.js), on a place, and on something that is
  // not a place (every jurisdiction, and the address is rewritten to #orders). Appended last, as the routes before were, so that the rows above keep their places in a sliced run.
  '#orders', '#orders/federal', '#orders/texas', '#orders/nowhere',
];

// Every nav button, in the header's order of ids: without Agenda, Enforcement and Legislation here the
// snapshot could not say which tab reads as current on their routes.
const NAV_IDS   = ['viewCards', 'viewFactBank', 'viewPolicy', 'viewAgenda', 'viewGovernment'];

const txt = el => (el ? (el.textContent || '').replace(/\s+/g, ' ').trim() : null);

/* Async because the page is not finished when parsing is. A route that
   triggers a lazy payload during init (any #tracker/btos/where deep link)
   makes the browser defer the remaining <script src> tags to the next tick,
   so reading synchronously catches the charts before they draw. Settle first
   and measure the state a reader would actually see. */
async function capture(hash) {
  const { w, d, errors } = load('index.html', hash);
  await settle(10);
  const on = (id, attr) => { const e = d.getElementById(id); return e ? e.getAttribute(attr) : null; };

  return {
    errors,
    bodyClasses: [...d.body.classList].sort(),
    // Which top nav button reads as current
    nav: NAV_IDS.filter(id => { const e = d.getElementById(id); return e && e.classList.contains('active'); }),
    navSelected: NAV_IDS.filter(id => on(id, 'aria-selected') === 'true'),
    panelLabelledBy: on('viewPanel', 'aria-labelledby'),
    announce: txt(d.getElementById('viewAnnounce')),
    // Address bar after the route settled
    hash: w.location.hash,
  };
}

async function main() {
  const write = process.argv.includes('--write');

  /* --slice a:b runs a contiguous chunk of ROUTES. Each capture parses the
     whole 393 KB document plus 2.3 MB of payloads, so the full sweep takes a
     couple of minutes; slicing keeps it inside a short command timeout and
     lets the halves run in parallel. Comparison is per-route, so a partial run
     checks the routes it covers and reports the rest as skipped. */
  const sliceArg = (process.argv.find(a => a.startsWith('--slice=')) || '').split('=')[1];
  const [lo, hi] = sliceArg ? sliceArg.split(':').map(Number) : [0, ROUTES.length];
  const subset = ROUTES.slice(lo, hi);

  const now = {};
  for (const r of subset) now[r || '(none)'] = await capture(r);

  if (write) {
    fs.mkdirSync(path.dirname(SNAP), { recursive: true });
    // A sliced --write updates only the routes it captured, so two half runs
    // compose into one complete snapshot.
    const merged = fs.existsSync(SNAP) && sliceArg
      ? Object.assign(JSON.parse(fs.readFileSync(SNAP, 'utf8')), now) : now;
    fs.writeFileSync(SNAP, JSON.stringify(merged, null, 2) + '\n');
    console.log(`routes.js: recorded ${Object.keys(now).length} routes -> tests/snapshots/routes.json`);
    return 0;
  }

  if (!fs.existsSync(SNAP)) {
    console.error('routes.js: no snapshot. Record one first:\n  node tests/routes.js --write');
    return 1;
  }

  const was = JSON.parse(fs.readFileSync(SNAP, 'utf8'));
  const keys = Object.keys(now);
  const skipped = Object.keys(was).filter(k => !(k in now));
  const diffs = [];
  for (const k of keys) {
    const a = JSON.stringify(was[k], null, 1), b = JSON.stringify(now[k], null, 1);
    if (a !== b) diffs.push(k);
  }

  // Errors are a hard failure even if the snapshot happens to match.
  const noisy = keys.filter(k => (now[k] || {}).errors && now[k].errors.length);

  for (const k of keys) {
    const bad = diffs.includes(k) || noisy.includes(k);
    console.log(`  ${bad ? 'CHANGED' : 'same   '}  ${k}`);
  }
  if (noisy.length) {
    console.error('\nroutes.js: console errors on ' + noisy.length + ' route(s):');
    for (const k of noisy) console.error(`  ${k}: ${now[k].errors[0]}`);
  }
  if (diffs.length) {
    console.error(`\nroutes.js: ${diffs.length} route(s) changed observable state.`);
    for (const k of diffs.slice(0, 4)) {
      console.error(`\n--- ${k}\n  was: ${JSON.stringify(was[k])}\n  now: ${JSON.stringify(now[k])}`);
    }
    console.error('\nIf every change above is intended, re-record:\n  node tests/routes.js --write');
  }
  if (!diffs.length && !noisy.length) {
    console.log(`\nroutes.js: ${keys.length} routes unchanged, no console errors.` +
                (skipped.length ? ` ${skipped.length} not in this slice.` : ''));
  }
  return (diffs.length || noisy.length) ? 1 : 0;
}

main().then(code => process.exit(code));
