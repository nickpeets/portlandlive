// Comedy Mothership turns automatic readers away, so its list is read by hand in Chrome (Dec 31 2026).
// 1. Open https://comedymothership.com/shows in the server's Chrome.  2. Run this on that page.
// 3. Save what it returns as austin/mothership.json (read, titles, art, rows; join the pieces of `rows`), then run the Austin build.
// It reads the club's public list, seven pages, once. "Kill Tony in the FAT MAN Room" shows up as "Kill Tony".
const titles = [], art = [], rows = [];   // art: each title's own picture (a Filepicker id), '' when the club shows its stock one
for (let i = 1; i < 12; i++) {
  const page = new DOMParser().parseFromString(await fetch('/shows?page=' + i).then(r => r.text()), 'text/html');
  const cards = [...page.querySelectorAll('div[class*="EventCard_eventCard"]')];
  if (!cards.length) break;
  for (const c of cards) {
    const t = c.querySelector('h3').textContent.trim();
    if (!titles.includes(t)) { titles.push(t); art.push(''); }
    const pic = decodeURIComponent(c.querySelector('img')?.getAttribute('src') || '').match(/api\/file\/(\w+)/);
    if (pic && !art[titles.indexOf(t)]) art[titles.indexOf(t)] = pic[1];
    // The club leaves the year off dates in its current year ("Friday, Jan 1"), which a browser reads as 2001. Everything
    // it lists is still to come, so a date with no year is the next one, counting from yesterday (found Jan 1 2027).
    let when = c.querySelector('.h6').textContent;
    if (!/\d{4}/.test(when)) { const y = new Date().getFullYear();
      when += ', ' + [y - 1, y, y + 1].find(n => new Date(when + ', ' + n) > Date.now() - 2 * 864e5); }
    const d = new Date(when), li = [...c.querySelectorAll('li')].map(x => x.textContent);
    const m = li[0].match(/(\d+):(\d+) (.)M/), id = c.querySelector('a[href*="/shows/"]').getAttribute('href').match(/shows\/(\d+)/)[1];
    rows.push([String(d.getFullYear() % 100) + String(d.getMonth() + 1).padStart(2, '0') + String(d.getDate()).padStart(2, '0'),
      m[1] + m[2] + m[3], li[1][0], titles.indexOf(t), id].join(',') + (/sold out/i.test(c.textContent) ? 's' : ''));
  }
}
const day = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Chicago' });
[day, String(rows.length), titles.join('|'), art.join('|'), ...rows.join(' ').match(/[\s\S]{1,950}/g)]
