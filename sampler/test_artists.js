// Artist-resolver regression cases (Sep 21 2026). node sampler/test_artists.js
const R = require('./artist-resolver.js');
const cases = require('./artist-cases.json');
let bad = 0;
for (const [title, venue, want] of cases) {
  const d = R.deriveArtist(title, venue);
  const got = d.isArtist ? d.artist : null;
  const ok = (got || null) === (want || null);
  if (!ok) { bad++; console.log(`  FAIL ${JSON.stringify(title)} -> ${JSON.stringify(got)} (want ${JSON.stringify(want)}; ${d.reason})`); }
}
console.log(bad ? `${bad} ARTIST FAILURE(S) of ${cases.length}` : `ARTISTS ALL PASS (${cases.length})`);
// Band pages (Dec 11 2026): every act on a bill, and act identity.
const bills = require('./bill-cases.json');
let billBad = 0;
for (const [title, venue, want] of bills) {
  const got = R.billActs(title, venue);
  if (JSON.stringify(got) !== JSON.stringify(want)) { billBad++; console.log(`  FAIL bill ${JSON.stringify(title)} -> ${JSON.stringify(got)} (want ${JSON.stringify(want)})`); }
}
if (R.actSlug('Heather Christie & The Starlettes') !== 'heather-christie' || R.actSlug('The Last Argonauts') !== 'last-argonauts') { billBad++; console.log('  FAIL actSlug'); }
// Moderator edits teach (Dec 11 2026): a trimmed sideman is trimmed elsewhere.
R.setEdits({'steve wilkinson grant cumpston': {name: 'Steve Wilkinson'}});
if (JSON.stringify(R.billActs('Jodi Stevens & Grant Cumpston', '')) !== '["Jodi Stevens"]') { billBad++; console.log('  FAIL learned trim'); }
if (JSON.stringify(R.billActs('Steve Wilkinson & Grant Cumpston', '')) !== '["Steve Wilkinson"]') { billBad++; console.log('  FAIL edit rename'); }
R.setEdits({'willy vlautin wonderly': {name: 'Willy Vlautin + Wonderly'}});
if (JSON.stringify(R.billActs('Anna Tivel, Willy Vlautin & Wonderly Accompanied by 45th Parallel String Quartet', '')) !== '["Anna Tivel","Willy Vlautin","Wonderly","45th Parallel String Quartet"]') { billBad++; console.log('  FAIL split edit'); }
R.setEdits({});
console.log(billBad ? `${billBad} BILL FAILURE(S) of ${bills.length}` : `BILLS ALL PASS (${bills.length})`);
bad += billBad;
process.exit(bad ? 1 : 0);
