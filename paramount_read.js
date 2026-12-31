// The Paramount and State theatres (Austin) sell from a page that turns automatic readers away, so its public list is
// read by hand in Chrome, like Comedy Mothership's (Dec 31 2026).
// 1. Open https://tickets.austintheatre.org/events in the server's Chrome.
// 2. Run this on that page. It answers "started"; it reads each show's page once, three at a time (about a minute).
// 3. Read window._out (string pieces of under 1,000 letters) one piece at a time: window._out[0], [1], ...
//    Join them, split on "|", and save as the "rows" of austin/paramount.json with today's date as "read".
// A row: yymmdd~time~where~show/night numbers~title~picture. where: S State Theatre, P Paramount, A ACL Live, B Bass
// Concert Hall, L Long Center, ? anywhere else (left out); then "c" when its write-up calls it comedy, "!" if sold out.
window._out = null;
(async () => {
  const base = 'https://paramount-theatre.s3.us-east-2.amazonaws.com/wp-content/uploads/';
  const queue = [...document.querySelectorAll('li.tn-prod-list-item')].flatMap(li => [...li.querySelectorAll('li.tn-prod-list-item__perf-list-item')].map(p => [li, p]));
  const rows = [], day = /(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day, \w+ \d+, \d{4}/;
  const work = async () => {
    while (queue.length) {
      const [li, p] = queue.shift(), href = p.querySelector('a').getAttribute('href');
      const page = new DOMParser().parseFromString(await fetch(href).then(r => r.text()), 'text/html');
      page.querySelectorAll('script,style,nav,header,footer').forEach(e => e.remove());
      const text = page.body.textContent.replace(/\s+/g, ' '), about = (text.split('Description')[1] || '').split('Full Details')[0];
      const near = (text.match(new RegExp('.{0,30} ' + day.source, 'g')) || []).join(' ');
      const where = /State Theatre/.test(near) ? 'S' : /Paramount Theatre/.test(near) ? 'P' : /at ACL Live/.test(about) ? 'A'
        : /Bass Concert Hall/.test(about) ? 'B' : /Long Center/.test(about) ? 'L' : '?';
      const d = new Date(p.querySelector('.tn-prod-list-item__perf-date').textContent);
      rows.push([d.toLocaleDateString('en-CA').slice(2).replace(/-/g, ''), p.querySelector('.tn-prod-list-item__perf-time').textContent.trim(),
        where + (/\bcomed(y|ian|ic)|stand-?up/i.test(about) ? 'c' : '') + (/sold out/i.test(p.textContent) ? '!' : ''),
        href.split('/').slice(-2).join('/'), li.querySelector('h4').textContent.trim(), (li.querySelector('img')?.src || '').replace(base, '')].join('~'));
    }
  };
  await Promise.all([work(), work(), work()]);
  window._out = rows.sort().join('|').match(/[\s\S]{1,950}/g);
})();
'started'
