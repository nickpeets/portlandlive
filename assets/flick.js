/* One flick, one show (Jan 1 2027, Nick, on an iPhone: "The scrolling was weird ... It should probably just be a flick up to go to
   the next show"). The browser's own snapping let a hard flick skip shows and a soft one spring back, so on phone photo listings the
   page follows the finger and then glides to exactly the next (or last) show. Loaded on the website only, never in the apps.
   It steps in only when a full-screen show is on screen and there is one to go to; everything else scrolls as usual. */
(function(){
  if(window.RosFlick || !('ontouchstart' in window)) return;
  var root = document.documentElement, phone = matchMedia('(max-width:600px)'), calm = matchMedia('(prefers-reduced-motion:reduce)');
  var STOPS = '.px .list:not(.plain)>.scard,.px .feed-extra,.px .nlb';
  var t = null, goal = null, raf = 0, GAP = 10, MS = 300;
  function jump(y){ window.scrollTo({ top: y, behavior: 'instant' }); }
  // The header, plus the search row that hangs under it once you are past the top.
  function mast(){ var m = document.getElementById('siteHeader'), f = document.getElementById('mastSearch'); return m ? m.offsetHeight + (f ? f.offsetHeight || 50 : 0) : 0; }
  // Where the page rests for each thing you can land on, near what is on screen. The first show of a day brings its date along.
  function stops(){
    var y = window.scrollY, h = window.innerHeight, top = mast() + GAP, a = [], els = document.querySelectorAll(STOPS);
    for(var i = 0; i < els.length; i++){
      var r = els[i].getBoundingClientRect(); if(!r.height || r.bottom < -2 * h) continue; if(r.top > 3 * h) break;
      var at = r.top, head = els[i] === els[i].parentNode.firstElementChild && els[i].parentNode.previousElementSibling;
      if(head && head.offsetHeight && /dayhead|hoodhead|bp-sec|pf-section-head/.test(head.className)) at = head.getBoundingClientRect().top;
      if(els[i].matches('.promo')) at -= 30;                          // its golden ticket sticks out above it
      a.push({ y: Math.max(0, Math.round(at + y - top)), end: r.bottom + y, big: els[i].matches('.scard:not(.promo)') });
    }
    return a;
  }
  // The place one flick away from `from`, or null to leave the scrolling to the browser.
  function next(from, dir){
    var a = stops(), h = window.innerHeight, max = root.scrollHeight - h, i, s = null, here = null;
    if(dir < 0 && from <= 12) return null;                           // the top: pull to refresh still works
    // A banner that loads late nudges the page a little: still the same show, so the flick isn't spent on lining it up.
    if(from > 12) for(i = 0; i < a.length; i++) if(Math.abs(a[i].y - from) <= 40){ from = a[i].y; break; }
    for(i = 0; i < a.length; i++) if(a[i].y <= from + 12 && a[i].end > from + h * .3) here = a[i];
    if(dir > 0){
      for(i = 0; i < a.length && !s; i++) if(a[i].y > from + 12) s = a[i];
      // At the top of the page the first show is already showing under its date: go past it, to the second.
      if(s && from < 12 && s.end - from <= h + 12){ here = s; for(i = a.indexOf(s) + 1, s = null; i < a.length && !s; i++) if(a[i].y > here.y + 12) s = a[i]; }
      if(!s) return null;                                            // past the last show: the browser's own scrolling
      if(s.y - from > h * 1.25) return here && here.end - from > h ? null : s.y;
      if(!s.big && !(here && here.big)) return null;
      return Math.min(s.y, max);
    }
    for(i = a.length - 1; i >= 0 && !s; i--) if(a[i].y < from - 12) s = a[i];
    if(s && from - s.y <= h * 1.25 && (s.big || (here && here.big))){
      return s.y < h * .6 && s === a[0] ? 0 : s.y;                   // the page's own top already shows the first show
    }
    return !s && here && here.big && from <= h ? 0 : null;
  }
  function stop(){ cancelAnimationFrame(raf); raf = 0; }
  function glide(to){
    stop(); goal = to;
    var from = window.scrollY, d = to - from, t0 = 0, ms = calm.matches ? 1 : Math.max(160, Math.min(MS, 140 + Math.abs(d) * .35));
    raf = requestAnimationFrame(function f(now){
      t0 = t0 || now; var k = Math.min(1, (now - t0) / ms), e = 1 - Math.pow(1 - k, 3);
      jump(k < 1 ? from + d * e : to);
      if(k < 1) raf = requestAnimationFrame(f); else { raf = 0; goal = null; }
    });
  }
  function off(target){
    return !phone.matches || !root.classList.contains('px') || (window.visualViewport && visualViewport.scale > 1.01)
      || !target.closest('#results') || target.closest('input,textarea,select,[role=dialog]');
  }
  addEventListener('touchstart', function(e){
    if(e.touches.length !== 1){ if(t && t.on) glide(t.base); t = null; return; }
    if(off(e.target)){ t = null; if(raf){ stop(); goal = null; } return; }
    var was = goal; if(raf) stop();
    t = { x: e.touches[0].clientX, y: e.touches[0].clientY, at: window.scrollY, base: was == null ? window.scrollY : was, caught: was != null, on: false, dy: 0, log: [] };
  }, { passive: true });
  addEventListener('touchmove', function(e){
    if(!t || e.touches.length !== 1) return;
    var x = e.touches[0].clientX - t.x, y = e.touches[0].clientY - t.y;
    if(!t.on){
      if(Math.abs(x) + Math.abs(y) < 3) return;
      if(Math.abs(x) > Math.abs(y) || !e.cancelable){ if(t.caught) glide(t.base); t = null; return; }
      t.dir = y < 0 ? 1 : -1; t.down = next(t.base, 1); t.up = next(t.base, -1);
      if((t.dir > 0 ? t.down : t.up) == null){ t = null; goal = null; return; }
      t.on = true;
    }
    if(e.cancelable) e.preventDefault();
    t.dy = y; t.log.push([e.timeStamp, y]); if(t.log.length > 6) t.log.shift();
    // The page goes with the finger, but never past the one show.
    var to = t.at - y, lo = t.up == null ? t.base : t.up, hi = t.down == null ? t.base : t.down;
    to = Math.max(Math.min(lo, t.at), Math.min(Math.max(hi, t.at), to));
    if(!t.q){ t.q = true; var me = t; requestAnimationFrame(function(){ me.q = false; if(t === me) jump(me.to); }); }
    t.to = to;
  }, { passive: false });
  function done(e){
    var d = t; t = null; if(!d) return;
    if(!d.on){ if(d.caught){ if(e.cancelable) e.preventDefault(); glide(d.base); } return; }   // a tap that only caught the glide opens nothing
    if(e.cancelable) e.preventDefault();
    var l = d.log, a = l[0], b = l[l.length - 1], v = b[0] > a[0] && e.timeStamp - b[0] < 90 ? (b[1] - a[1]) / (b[0] - a[0]) : 0;
    var go = d.base;
    if(e.type === 'touchend'){
      // A flick counts however short, and so does a slow drag of a finger's width. Pulling back before letting go cancels it.
      if((d.dy < -22 && v < .15 || d.dy < -6 && v < -.15) && d.down != null) go = d.down;
      else if((d.dy > 22 && v > -.15 || d.dy > 6 && v > .15) && d.up != null) go = d.up;
    }
    glide(go);
  }
  addEventListener('touchend', done, { passive: false });
  addEventListener('touchcancel', done, { passive: false });
  window.RosFlick = { next: next, stops: stops };
})();
