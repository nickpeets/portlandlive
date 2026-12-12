// bill-keys.js -- act keys for the nightly build (Dec 11 2026).
// stdin: JSON [[title, venue], ...]  or  {rows: [[title, venue], ...], edits: {actKey: {name, hidden}}}   stdout: JSON [{a: [name...], k: [actKey...]}, ...]
// Same resolver the site runs (artist-resolver.js), so a band page, a
// follow and a new-show alert all agree on who an act is.
const R = require('./artist-resolver.js');
let buf = '';
process.stdin.on('data', d => buf += d);
process.stdin.on('end', () => {
  const inp = JSON.parse(buf || '[]');
  const rows = Array.isArray(inp) ? inp : (inp.rows || []);
  if (!Array.isArray(inp) && inp.edits) R.setEdits(inp.edits);   // moderator band edits
  const out = rows.map(([t, v]) => {
    try {
      const a = R.billActs(t || '', v || '');
      return {a: a, k: a.map(R.actKey)};
    } catch (_) { return {a: [], k: []}; }
  });
  process.stdout.write(JSON.stringify(out));
});
