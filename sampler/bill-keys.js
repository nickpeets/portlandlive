// bill-keys.js -- act keys for the nightly build (Dec 11 2026).
// stdin: JSON [[title, venue], ...]   stdout: JSON [{a: [name...], k: [actKey...]}, ...]
// Same resolver the site runs (artist-resolver.js), so a band page, a
// follow and a new-show alert all agree on who an act is.
const R = require('./artist-resolver.js');
let buf = '';
process.stdin.on('data', d => buf += d);
process.stdin.on('end', () => {
  const rows = JSON.parse(buf || '[]');
  const out = rows.map(([t, v]) => {
    try {
      const a = R.billActs(t || '', v || '');
      return {a: a, k: a.map(R.actKey)};
    } catch (_) { return {a: [], k: []}; }
  });
  process.stdout.write(JSON.stringify(out));
});
