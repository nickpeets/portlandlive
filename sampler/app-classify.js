// app-classify.js -- the site's own show classifier and band-page act list,
// run outside the browser (Dec 14 2026, for eval_kinds.py).
//
// The classifier lives in index.html (classifyType / classifyByKeyword and
// the FORCE_MUSIC / FORCE_NON_MUSIC pins); this file reads those pieces out
// of index.html as they are, so the eval measures exactly what a visitor
// sees, and nothing is copied that could drift. The act list is showActs()
// from index.html: billActs() from artist-resolver.js for a music row, the
// one-name rule for stage rooms, then Ticketmaster's verified acts (actsV).
//
// stdin:  {"rows": [{title, venue, venueUrl, contentType, actsV:[{n}]}], "feed": [same shape]}
//         feed = every row of the city's listings (for the stage-room rule); defaults to rows
// stdout: [{"kind": "music"|"comedy"|"other"|"trivia", "acts": [name, ...]}]
const fs = require('fs');
const path = require('path');
const R = require('./artist-resolver.js');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
function grab(startRe, endRe){
  const m = startRe.exec(html);
  if (!m) throw new Error('index.html: not found ' + startRe);
  const rest = html.slice(m.index);
  const e = endRe.exec(rest);
  if (!e) throw new Error('index.html: no end for ' + startRe);
  return rest.slice(0, e.index + e[0].length);
}
const src = [
  grab(/^const FORCE_MUSIC = \[/m, /^\];/m),
  grab(/^const FORCE_NON_MUSIC = \[/m, /^\];/m),
  grab(/^function _normTitle\(/m, /\n/),
  grab(/^function classifyType\(s\)\{/m, /^\}\n(?=\nfunction classifyByKeyword)/m),
  grab(/^function classifyByKeyword\(s\)\{/m, /^\}\n(?=function classifyAll)/m),
].join('\n');
const window = {sampleFor: R.sampleFor};   // the browser has it as a global
const api = new Function('window', src + '\nreturn {classifyType: classifyType};')(window);

let buf = '';
process.stdin.on('data', d => buf += d);
process.stdin.on('end', () => {
  const inp = JSON.parse(buf || '{}');
  const rows = inp.rows || [];
  const feed = inp.feed || rows;
  const kindOf = s => { try { return api.classifyType(s); } catch (_) { return 'music'; } };
  // stageRooms(): rooms with 4+ shows where 95%+ aren't music, plus Funhouse Lounge.
  const v = {};
  feed.forEach(s => { const o = v[s.venue] = v[s.venue] || {n: 0, x: 0}; o.n++; if (kindOf(s) !== 'music') o.x++; });
  const stage = new Set(Object.keys(v).filter(k => v[k].n >= 4 && v[k].x / v[k].n >= 0.95).concat(['Funhouse Lounge']));
  const out = rows.map(s => {
    const kind = kindOf(s);
    let a = [];
    if (kind === 'music') {
      try { a = R.billActs(s.title || '', s.venue || ''); } catch (_) { a = []; }
      if (a.length === 1 && stage.has(s.venue)) a = [];
    }
    if (Array.isArray(s.actsV) && s.actsV.length) {
      const have = new Set(a.map(n => R.actKey(n)));
      s.actsV.forEach(x => { const k = R.actKey(x.n); if (x.n && !have.has(k)) { a.push(x.n); have.add(k); } });
    }
    if (Array.isArray(s.actsAdd) && s.actsAdd.length) {
      const have2 = new Set(a.map(n => R.actKey(n)));
      s.actsAdd.forEach(n => { const k = R.actKey(n); if (n && !have2.has(k)) { a.push(n); have2.add(k); } });
    }
    return {kind: kind, acts: a};
  });
  process.stdout.write(JSON.stringify(out));
});
