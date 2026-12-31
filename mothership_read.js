// Comedy Mothership turns automatic readers away, so its list is read by hand in Chrome (Dec 31 2026).
// 1. Open https://comedymothership.com/shows in the server's Chrome.  2. Run this on that page.
// 3. Save what it returns as austin/mothership.json (join the pieces of `rows`), then run the Austin build.
// It reads the club's public list, seven pages, once. "Kill Tony in the FAT MAN Room" shows up as "Kill Tony".
const titles = [], rows = [];
for (let i = 1; i < 12; i++) {
  const page = new DOMParser().parseFromString(await fetch('/shows?page=' + i).then(r => r.text()), 'text/html');
  const cards = [...page.querySelectorAll('div[class*="EventCard_eventCard"]')];
  if (!cards.length) break;
  for (const c of cards) {
    const t = c.querySelector('h3').textContent.trim();
    if (!titles.includes(t)) titles.push(t);
    const d = new Date(c.querySelector('.h6').textContent), li = [...c.querySelectorAll('li')].map(x => x.textContent);
    const m = li[0].match(/(\d+):(\d+) (.)M/), id = c.querySelector('a[href*="/shows/"]').getAttribute('href').match(/shows\/(\d+)/)[1];
    rows.push([String(d.getFullYear() % 100) + String(d.getMonth() + 1).padStart(2, '0') + String(d.getDate()).padStart(2, '0'),
      m[1] + m[2] + m[3], li[1][0], titles.indexOf(t), id].join(',') + (/sold out/i.test(c.textContent) ? 's' : ''));
  }
}
const day = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Chicago' });
[day, String(rows.length), titles.join('|'), ...rows.join(' ').match(/[\s\S]{1,950}/g)]
