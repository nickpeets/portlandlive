// The bar along the bottom (Jan 1 2027, Nick: "a floating like radio... like Spotify has the like what's playing now at the
// very bottom of their web player"; then, after a video version: "I just thought having a player down there might be cool").
// Sound only, no video: it holds Bandcamp's own thin player, a band at a time, for bands with a show here this month. It keeps
// going from page to page, because the site never reloads between pages. Albums: assets/radio/<city>.json.
// Bandcamp's player can't be worked from outside, so its play button is THE play button, and a new band needs a fresh press.
(function(){
  'use strict';
  var root = document.documentElement, list = [], at = -1, bar, L, mo = null;
  var esc = function(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return '&#' + c.charCodeAt(0) + ';'; }); };
  var key = function(n){ return ArtistResolver.actKey(n); };
  var I = { next: 'M6 5v14l9-7zM16 5h3v14h-3z', note: 'M9 18V5l11-2v12.5a3 3 0 1 1-2-2.8V7.4L11 8.9V18a3 3 0 1 1-2-2.8z', list: 'M4 6h16v2H4zM4 11h16v2H4zM4 16h10v2H4z', x: 'M6.4 5 12 10.6 17.6 5 19 6.4 13.4 12 19 17.6 17.6 19 12 13.4 6.4 19 5 17.6 10.6 12 5 6.4z' };
  var ic = function(k){ return '<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="' + I[k] + '"/></svg>'; };
  // On a big screen everything sits together in the middle, with one close button (Nick, Jan 1: pieces in both corners were confusing).
  var css = 'html{--rh:64px}#rdo{--rbot:0px;position:fixed;left:0;right:0;bottom:var(--rbot);height:var(--rh);z-index:44;box-sizing:border-box;display:flex;align-items:center;gap:12px;padding:0 max(20px,calc(50% - 480px));background:color-mix(in srgb,var(--water-dd) 45%,#0b0d0c);color:#f6ecd6;box-shadow:0 -3px 14px rgba(0,0,0,.35);font-family:Bitter,Georgia,serif}'
    + '#rdo button{border:0;background:none;color:inherit;width:44px;height:44px;padding:0;display:flex;align-items:center;justify-content:center;cursor:pointer;border-radius:50%;flex:none}'
    + '#rdo button.ls{width:auto;border-radius:20px;height:40px;padding:0 14px 0 10px;gap:6px;border:1.5px solid rgba(246,236,214,.45);font:500 15px Oswald,sans-serif;letter-spacing:.5px;text-transform:uppercase}#rdo button.ls[aria-expanded=true]{background:#f6ecd6;color:#22352c}#rdo button:focus-visible,#rdo a:focus-visible{outline:3px solid #f2b46a;outline-offset:1px}'
    + '#rdoB{flex:0 1 360px;min-width:0;height:42px;border-radius:6px;overflow:hidden;background:#333}#rdoB iframe{display:block;width:100%;height:42px;border:0}'
    + '#rdo .tx{flex:1 1 200px;margin:0;min-width:0;text-align:left;color:inherit;text-decoration:none}#rdo .tx b,#rdo .tx span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
    + '#rdo .tx b{font:400 18px/1.25 "Alfa Slab One",serif}#rdo .tx span{font-size:15px;line-height:1.3;opacity:.9}#rdo .tx em{display:none}#rdo .tx em,#rdo .tx u{font-style:normal;text-decoration:none}#rdo .go{color:#fff;background:var(--rust);text-decoration:none;font:500 15px Oswald,sans-serif;letter-spacing:.5px;text-transform:uppercase;border-radius:20px;padding:0 16px;height:40px;display:flex;align-items:center;white-space:nowrap}'
    + '#rdoO{--rbot:0px;position:fixed;right:16px;bottom:calc(var(--rbot) + 16px);z-index:44;width:52px;height:52px;border-radius:50%;border:2px solid #f6ecd6;padding:0;display:flex;align-items:center;justify-content:center;cursor:pointer;background:color-mix(in srgb,var(--water-dd) 45%,#0b0d0c);color:#f6ecd6;box-shadow:0 4px 14px rgba(0,0,0,.4)}#rdoO:focus-visible{outline:3px solid #f2b46a;outline-offset:2px}html.ros-thread #rdoO{display:none}'
    + '#rdoL[hidden]{display:none}#rdoL{--rbot:0px;position:fixed;z-index:43;right:max(20px,calc(50% - 480px));bottom:calc(var(--rbot) + var(--rh) + 10px);width:380px;max-height:min(60vh,520px);overflow:auto;box-sizing:border-box;padding:14px;background:color-mix(in srgb,var(--water-dd) 45%,#0b0d0c);color:#f6ecd6;border-radius:12px;box-shadow:0 8px 26px rgba(0,0,0,.5);font-family:Bitter,Georgia,serif}'
    + '#rdoL h2{font:400 20px/1.2 "Alfa Slab One",serif;margin:2px 4px 10px;color:inherit}#rdoL button{display:flex;gap:12px;width:100%;text-align:left;align-items:center;border:0;background:none;color:inherit;padding:8px 6px;min-height:52px;cursor:pointer;border-radius:8px;font:inherit}#rdoL button[aria-current]{background:rgba(246,236,214,.16)}#rdoL b,#rdoL span{display:block}#rdoL b{font-size:17px}#rdoL span{font-size:15px;opacity:.85}#rdoL i{font:500 14px/1.15 Oswald,sans-serif;width:48px;flex:none;text-align:center;text-transform:uppercase;color:#f2b46a}'
    + 'html.rdo body{padding-bottom:calc(var(--rh) + 12px)}html.ros-app.rdo body{padding-bottom:calc(var(--tabbar) + var(--rh) + 12px)}'
    + 'html.ros-app :is(#rdo,#rdoL){--rbot:var(--tabbar)}html.ros-app.ros-detail:not(.ros-peek) :is(#rdo,#rdoL){--rbot:calc(56px + var(--tabpad))}'
    + 'html.ros-thread :is(#rdo,#rdoL){display:none}html.ros-app.rdo .sw-ov{bottom:calc(var(--tabbar) + var(--rh))}'
    + '@media(max-width:699px){html{--rh:82px}#rdo{display:grid;grid-template-columns:1fr 40px 40px 40px;grid-template-rows:44px 26px;gap:0;align-content:center;padding:0 4px 0 10px}#rdo .go,#rdo .tx b{display:none}#rdoB{margin-right:4px}#rdo button,#rdo button.ls{width:40px;padding:0;border:0}#rdo .ls span{display:none}#rdo .tx{order:9;grid-column:1/-1}#rdo .tx em{display:inline}#rdo .tx span{font-size:16px;line-height:26px}#rdoL{left:8px;right:8px;width:auto;bottom:calc(var(--rbot) + var(--rh) + 6px)}'
    // The phone listings show one show per screen; its words move up by --bar, so they clear this bar too.
    + 'html.px.rdo{--bar:calc(100lvh - 100svh + 74px)}html.px.rdo:has(#a2hsBar:not([hidden])){--bar:calc(100lvh - 100svh + 126px)}'
    + 'html:has(#a2hsBar:not([hidden])) :is(#rdo,#rdoL,#rdoO){--rbot:52px}}';

  // Only bands with a show still to come this month; each one carries that show.
  function build(rows){
    var t = cityToday(), end = t.slice(0, 7) + '-31', next = {};
    var up = sortShows(state.shows.filter(function(s){ return s.date >= t && s.date <= end; }));
    up.forEach(function(s){ showActs(s).forEach(function(a){ var k = key(a); if(!next[k]) next[k] = s; }); });
    // "The Briefs & The Drowns" can be read as one act, so a longer name is also looked for inside the titles.
    var inTitle = function(n){ n = n.toLowerCase(); return n.length > 9 && n.indexOf(' ') > 0 && up.find(function(s){ return (' ' + s.title.toLowerCase().replace(/[^a-z0-9]+/g, ' ') + ' ').indexOf(' ' + n + ' ') >= 0 && !/tribute|music of/i.test(s.title); }); };
    return rows.map(function(r){ var s = next[key(r[0])] || inTitle(r[0]); return s ? { band: r[0], id: r[1], show: s } : null; }).filter(Boolean);
  }
  function when(s){ var d = new Date(s.date + 'T12:00:00'); return s.date === cityToday() ? 'Tonight' : d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }); }
  function href(s){ return '#/show/' + encodeURIComponent(s._slug || makeSlug(s)); }
  function go(i){
    at = (i + list.length) % list.length; var x = list[at], w = when(x.show) + ', ' + x.show.venue;
    // A new frame each time, not a new address in the old one, so the Back button keeps working.
    bar.querySelector('#rdoB').innerHTML = '<iframe title="' + esc(x.band) + ' on Bandcamp" allow="autoplay" src="https://bandcamp.com/EmbeddedPlayer/' + x.id + '/size=small/bgcol=333333/linkcol=f2b46a/transparent=true/"></iframe>';
    bar.querySelector('.tx b').textContent = x.band; bar.querySelector('.tx em').textContent = x.band + ' · '; bar.querySelector('.tx u').textContent = w;
    bar.querySelector('.tx').href = bar.querySelector('.go').href = href(x.show);
    L.innerHTML = '<h2>Playing ' + esc(cityThe()) + ' this month</h2>' + list.map(function(s, i){ var d = new Date(s.show.date + 'T12:00:00'); return '<button type="button" data-i="' + i + '"' + (i === at ? ' aria-current="true"' : '') + '><i>' + d.toLocaleDateString('en-US', { month: 'short' }) + '<br>' + d.getDate() + '</i><div><b>' + esc(s.band) + '</b><span>' + esc(s.show.venue) + '</span></div></button>'; }).join('');
  }
  function hush(){ if(bar) go(at); }   // the only way to stop Bandcamp's player from here is to load it again
  // Closing it leaves a small button in the corner that brings it back (Nick, Jan 1: "how do you get it back"). It stays closed on later visits.
  function keep(v){ try{ if(v) localStorage.setItem('ros:radio', 'off'); else localStorage.removeItem('ros:radio'); }catch(_){} }
  function shut(){
    keep(true); if(mo) mo.disconnect(); if(bar){ bar.remove(); L.remove(); } bar = mo = null; root.classList.remove('rdo');
    var b = document.createElement('button'); b.type = 'button'; b.id = 'rdoO'; b.setAttribute('aria-label', 'Open the music player'); b.title = 'Music'; b.innerHTML = ic('note');
    b.onclick = function(){ keep(false); b.remove(); mount(); bar.querySelector('.nx').focus({ preventScroll: true }); };
    document.body.append(b);
  }
  function mount(){
    bar = document.createElement('section'); bar.id = 'rdo'; bar.setAttribute('aria-label', 'Music player');
    bar.innerHTML = '<div id="rdoB"></div><button type="button" class="nx" aria-label="Next band">' + ic('next') + '</button><a class="tx"><b></b><span><em></em><u></u></span></a><a class="go">See the show</a>'
      + '<button type="button" class="ls" aria-label="All the bands" aria-expanded="false">' + ic('list') + '<span>Bands</span></button><button type="button" class="cl" aria-label="Close the player">' + ic('x') + '</button>';
    L = document.createElement('div'); L.id = 'rdoL'; L.hidden = true;
    document.body.append(L, bar); root.classList.add('rdo');
    var ls = bar.querySelector('.ls'), open = function(on){ L.hidden = !on; ls.setAttribute('aria-expanded', String(on)); };
    bar.addEventListener('click', function(e){
      var b = e.target.closest('button'); if(!b) return;
      if(b.classList.contains('nx')) go(at + 1);
      else if(b === ls) open(L.hidden);
      else shut();
    });
    L.addEventListener('click', function(e){ var b = e.target.closest('[data-i]'); if(b){ go(+b.dataset.i); open(false); } });
    // A chat has its typing box where the bar sits, so the bar steps out and the music stops with it.
    var inChat = false; mo = new MutationObserver(function(){ var c = root.classList.contains('ros-thread'); if(c && !inChat) hush(); inChat = c; }); mo.observe(root, { attributes: true, attributeFilter: ['class'] });
    go(at < 0 ? Math.floor(Date.parse(cityToday()) / 864e5) : at);   // a different band first each day
  }
  window.ROS_RADIO = { hush: hush };   // Listen, elsewhere on the site, quiets the bar first
  (async function(){
    if(root.classList.contains('ros-app')) return;   // website only for now; not yet tried inside the phone apps
    var off = false; try{ off = localStorage.getItem('ros:radio') === 'off'; }catch(_){}
    for(var i = 0; i < 80 && !(typeof state !== 'undefined' && state.shows && state.shows.length); i++) await new Promise(function(r){ setTimeout(r, 250); });
    try{ var r = await fetch('/assets/radio/' + currentCity() + '.json?v=' + Math.floor(Date.now() / 600000)); if(!r.ok) return; list = build((await r.json()).bands); if(list.length < 3) return; var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st); if(off) shut(); else mount(); }catch(e){ console.warn('[radio]', e); }
  })();
})();
