/* The living raindrop (Dec 31 2026, Nick: "is it possible to put some movement in those moments?"). A show with no picture gets its
   city's raindrop, moving: rain falls behind it and splashes off it; Austin's bats pour out from under the bridge, Portland's swifts
   circle by the mountain, Seattle's ferry crosses. Loaded by index.html. The still picture (assets/drop-<city>.png) stays underneath,
   so if this file fails nothing is lost.
   It draws only what is on screen, 30 frames a second, and stops when the page is hidden or the phone asks for less motion.
   When the page itself rains (assets/page-rain.js), <html data-drop-rain="off"> keeps the scene moving but takes the rain out of it.
   A city whose sky has stars (its entry has sky:) gets its sunset and blinking stars there instead of rain; one with snow: gets light snow; one with fog: (its sunset) gets fog drifting through.
   On the site and in the app the weather is the city's real one (data-wx on <html>, from assets/page-sky.js); posts and videos keep the city's own look.
   A new city: add its colors and scene to CITY below (scenes are in 1080x1350 units, the drop is D).
   Scenes match og/austin/raindrop_scene.js and the Instagram cards. */
(function(){
'use strict';
if(window.LiveDrop || !window.Path2D || !window.IntersectionObserver) return;
var D = 'M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z', DP = new Path2D(D);
var TAU = Math.PI * 2, sin = Math.sin, cos = Math.cos, abs = Math.abs;
function rng(sd){ sd = (sd % 2147483646) + 1; return function(){ return (sd = (sd * 16807) % 2147483647) / 2147483647; }; }
function mod(a, n){ return ((a % n) + n) % n; }
function rect(x, y, w, h, f, r){ return '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" fill="' + f + '"' + (r ? ' rx="' + r + '"' : '') + '/>'; }
function path(d, f){ return '<path d="' + d + '" fill="' + f + '"/>'; }

/* ---- the drawn, still parts of each scene ---- */
function austinArt(){
  var W = 700, DK = 618, ST = '#efe2c4', SH = '#cdb48c', br = rect(280, DK, 520, 16, ST) + rect(280, DK - 9, 520, 4, ST), x, k;
  for(x = 284; x < 800; x += 13) br += rect(x, DK - 9, 3, 10, ST);
  for(k = -1; k < 4; k++){ var c = 402 + k * 142;
    br += path('M' + (c-71) + ' ' + (W+6) + 'V' + (DK+12) + 'H' + (c+71) + 'V' + (W+6) + 'H' + (c+62) + 'A62 58 0 0 0 ' + (c-62) + ' ' + (W+6) + 'Z', ST)
      + '<path d="M' + (c-62) + ' ' + (W+6) + 'A62 58 0 0 1 ' + (c+62) + ' ' + (W+6) + '" fill="none" stroke="' + SH + '" stroke-width="5"/>'; }
  for(k = -1; k < 5; k++){ x = 331 + k * 142; br += rect(x - 13, DK + 14, 26, W - DK, SH) + rect(x - 19, W + 4, 38, 12, ST); }
  return [ rect(280, 160, 520, 700, '#ffd9a0') + '<circle cx="540" cy="560" r="86" fill="#fff1cf"/>'
    + path('M280 640V570H318V540H346V584H372V512H402V566H420V548H446V590H470V498L484 480L498 498V590H530V556H566V584H590V520H622V574H648V536H682V580H706V552H738V590H800V640Z', '#bf5700')
    + path('M280 660V604Q400 580 540 600T800 592V702H280Z', '#7a3300') + rect(280, W, 520, 160, '#2f7480'), br ];
}
function denverArt(){   // the Front Range on a clear day between two leaning red rocks, downtown on the plain (Jan 2 2027); made-up rocks and plain towers, no named landmark
  var CAP = '#ffffff', FAR = '#8fa9c4', MID = '#56759a', x = 0, sk = '', R1 = '#c2502f', R2 = '#8f3320', R3 = '#dd7a4c';
  [[16,26],[14,44],[18,34],[12,62],[16,88],[14,58],[20,104],[14,74],[18,120],[16,66],[14,92],[18,54],[14,72],[16,40],[20,30],[14,20]].forEach(function(s){ sk += rect(412 + x, 668 - s[1], s[0] + .6, s[1] + 8, '#33405a'); x += s[0]; });
  function slab(d, f){ return path(d, f); }
  return [ rect(280, 160, 520, 700, '#a9d8f2') + '<circle cx="610" cy="440" r="54" fill="#ffd65c"/>'
      + path('M270 640V520L318 482L352 500L398 430L424 452L470 372L500 404L522 392L566 462L592 448L640 494L676 456L706 482L748 440L810 500V640Z', FAR)
      + path('M470 372L500 404L522 392L544 427L528 420L514 438L498 418L486 446L470 416L452 440L440 424ZM398 430L424 452L412 462L400 450L386 470L372 470ZM676 456L706 482L692 486L678 474L664 488L652 484ZM748 440L776 467L762 474L748 460L736 478L722 466Z', CAP),
    path('M270 668V590Q330 548 384 578T500 566T620 584T730 560T810 592V668Z', MID) + sk + path('M270 664Q540 648 810 664V730H270Z', '#6f7f4e'),
    slab('M262 742L280 470L330 452L352 486L372 498L440 742Z', R1) + slab('M330 452L352 486L372 498L440 742H396L338 520Z', R2) + path('M282 520L326 506L330 514L281 532ZM280 580L346 560L350 569L278 594ZM276 646L366 620L369 630L274 660Z', R3)
      + slab('M824 742L806 520L756 498L734 530L716 538L640 742Z', R1) + slab('M756 498L734 530L716 538L640 742H688L750 566Z', R2) + path('M800 560L760 548L756 557L802 572ZM806 622L742 604L738 614L808 636ZM812 682L722 660L718 670L814 696Z', R3)
      + path('M270 706Q400 690 540 712T810 704V860H270Z', '#4f6340') + path('M270 760Q420 738 560 762T810 752V860H270Z', '#3b4d33') ];
}
function bayArt(){   // the Golden Gate Bridge with the fog coming in (Jan 1 2027); no Transamerica Pyramid, its owners hold the trademark
  var OR = '#cf4a2c', DO = '#a5371f', W = 704, x, t, h = '', T = [[468, 322, 1], [694, 462, .56]];
  function deck(x){ return 646 - (x - 468) * .062; }
  function tower(c, top, k){ var w = 29 * k, l = 11 * k, o = '', i, y, b = W + 8, n = [0, .24, .46, .66];
    for(i = 0; i < 2; i++){ x = i ? c + w - l : c - w; o += path('M' + x + ' ' + b + 'V' + (top + 60 * k) + 'H' + (x + 1.5 * k) + 'V' + top + 'H' + (x + l - 1.5 * k) + 'V' + (top + 60 * k) + 'H' + (x + l) + 'V' + b + 'Z', OR); }
    for(i = 0; i < 4; i++){ y = top + 8 * k + (deck(c) - top) * n[i]; o += rect(c - w + l - 1, y, 2 * (w - l) + 2, 20 * k, OR) + rect(c - w + l + 2 * k, y + 6 * k, 2 * (w - l) - 4 * k, 3 * k, DO); }
    return o + rect(c - w - 9 * k, b - 6 * k, 2 * w + 18 * k, 16 * k, '#e9dcc0'); }
  function main(x){ t = (x - 468) / 226; return 322 + 140 * t + 4 * 128 * t * (1 - t); }
  function left(x){ return 322 + (468 - x) * 1.36 - (468 - x) * (468 - x) * .0011; }
  function right(x){ return 462 + (x - 694) * 1.22; }
  function poly(f, a, b){ var p = [], i; for(i = 0; i <= 30; i++){ x = a + (b - a) * i / 30; p.push(x.toFixed(1) + ',' + f(x).toFixed(1)); } return '<polyline points="' + p.join(' ') + '"/>'; }
  for(x = 484; x < 686; x += 13 - (x - 484) * .018) h += '<path d="M' + x.toFixed(1) + ' ' + main(x).toFixed(1) + 'V' + deck(x).toFixed(1) + '"/>';
  for(x = 452; x > 280; x -= 15) if(left(x) < deck(x)) h += '<path d="M' + x + ' ' + left(x).toFixed(1) + 'V' + deck(x).toFixed(1) + '"/>';
  return [ rect(280, 160, 520, 700, '#ffd58a') + '<circle cx="590" cy="520" r="74" fill="#fff0c4"/>',
    path('M280 700V600Q330 560 372 582T470 606T560 590Q640 520 708 516T800 548V700Z', '#5d8fb3') + path('M280 704V650Q380 622 470 654T640 640Q700 590 752 584T800 596V704Z', '#2f6690') + rect(280, W, 520, 160, '#14507f'),
    '<g stroke="' + OR + '" stroke-width="2.2">' + h + '</g><g fill="none" stroke="' + OR + '" stroke-width="6">' + poly(left, 468, 280) + poly(main, 468, 694) + poly(right, 694, 800) + '</g>' + path('M280 ' + deck(280) + 'L800 ' + deck(800) + 'V' + (deck(800) + 8) + 'L280 ' + (deck(280) + 15) + 'Z', DO) + tower.apply(null, T[1]) + tower.apply(null, T[0]) ];
}
function portlandArt(){
  var W = 694, DY = 640, RU = '#1f5a45', SG = '#a9c2ad', DK = '#22352b', CR = '#efe2c4', a = 418, b = 662, top = 508, low = 626, x, k, h = '';
  function fir(x, y, h, f){ var o = '', w = h * .42; for(var k = 0; k < 4; k++){ var t = y - h + k * h * .2, ww = w * (.38 + k * .2), bt = t + h * .36; o += path('M' + x + ' ' + t + 'L' + (x + ww/2) + ' ' + bt + 'H' + (x - ww/2) + 'Z', f); } return o + rect(x - h * .03, y - h * .08, h * .06, h * .1, f); }
  function main(x){ var t = (x - 540) / 122; return low - (low - top) * t * t; }
  function side(x){ return top + (DY - 6 - top) * Math.pow((a - x) / 150, .8); }
  function ln(x, y){ return '<path d="M' + x + ' ' + y + 'V' + DY + '"/>'; }
  function poly(f){ var p = []; for(var i = 0; i <= 30; i++) p.push(f(i / 30).join(',')); return '<polyline points="' + p.join(' ') + '"/>'; }
  for(x = a + 18; x < b - 10; x += 17) h += ln(x, main(x));
  for(k = 1; k < 8; k++) h += ln(a - 17 * k, side(a - 17 * k)) + ln(b + 17 * k, side(a - 17 * k));
  function tower(x){ return '<g transform="translate(' + x + ' 0)">' + path('M-17 702L-13 512V494L-9 470L-5 494V506H5V494L9 470L13 494V512L17 702H9L7 656A7 12 0 0 0 -7 656L-9 702Z', RU)
    + path('M-6 632V590Q-5 574 0 566Q5 574 6 590V632Z', SG) + path('M-5 552V534Q-4 524 0 519Q4 524 5 534V552Z', SG) + rect(-24, 696, 48, 14, CR) + '</g>'; }
  var trees = '', far = '';
  [[306,96],[330,74],[352,92],[374,62],[778,100],[752,78],[730,94],[708,60]].forEach(function(t){ trees += fir(t[0], W + 4, t[1], DK); });
  for(x = 390; x < 700; x += 15) far += fir(x, W + 2, 26 + ((x * 7) % 17), '#5c8670');
  return [ rect(280, 160, 520, 700, '#eba663') + path('M250 640L330 592L400 566L452 508L496 440L520 398L534 380L548 392L566 420L604 476L650 530L700 566L760 590L830 640Z', SG)
      + path('M534 380L548 392L566 420L604 476L622 498L598 488L586 506L566 470L556 500L540 462L522 496L512 466L490 492L478 468L496 440L520 398Z', '#fff'),
    path('M280 700V616Q340 588 400 606T520 612T640 604T800 612V700Z', '#7ea389') + far + rect(280, W, 520, 160, '#2f6f86'),
    trees + '<g fill="none" stroke="' + RU + '" stroke-width="7">' + poly(function(t){ return [a + 244 * t, main(a + 244 * t)]; }) + poly(function(t){ return [a - 150 * t, side(a - 150 * t)]; }) + poly(function(t){ return [b + 150 * t, side(a - 150 * t)]; })
      + '</g><g stroke="' + RU + '" stroke-width="2.6">' + h + '</g>' + rect(280, DY - 4, 520, 10, RU) + tower(a) + tower(b) ];
}
function seattleArt(){
  var LB = '#7a5cc0', x = 0, sk = '', w = '', NV = '#2a1a57', CR = '#efe2c4', RU = '#d9a441';
  [[70,40],[50,86],[64,60],[40,150],[56,96],[44,190],[66,120],[40,210],[60,130],[74,84],[50,110],[80,54],[60,30],[90,18],[120,10]].forEach(function(s){ sk += rect(270 + x * .6, 660 - s[1] * .55, (s[0] + 1) * .6, s[1] * .55, LB); x += s[0]; });
  function win(y, x0, n, g, ww, hh){ for(var i = 0; i < n; i++) w += rect(x0 + i * g, y, ww, hh, NV, 2); }
  win(-61, -176, 9, 41, 26, 15); win(-91, -146, 13, 23, 13, 12);
  return [ rect(280, 160, 520, 700, CR) + '<g transform="translate(560 430) scale(.66)">' + path('M-900 420L-620 372L-300 205L-220 232L-60 60L0 0L60 22L150 96L280 215L400 262L620 372L900 420Z', '#b9a5e0') + path('M-60 60L0 0L60 22L150 96L92 84L60 120L18 80L-22 126L-44 74Z', '#fff') + '</g>',
    sk + rect(280, 658, 520, 200, '#4b2e83'),
    '<g transform="translate(540 728) scale(.72)">' + path('M-214 -34H214L190 0H-190Z', NV) + rect(-206, -70, 412, 37, CR) + rect(-206, -40, 412, 7, RU) + rect(-160, -100, 320, 31, CR) + rect(-128, -120, 256, 21, CR)
      + path('M-122 -120L-116 -144H-72V-120Z', CR) + path('M122 -120L116 -144H72V-120Z', CR) + w + rect(-112, -138, 34, 9, NV) + rect(78, -138, 34, 9, NV) + rect(-22, -156, 44, 37, RU) + rect(-22, -163, 44, 8, NV) + '</g>' ];
}

/* ---- the moving parts ---- */
function bat(g, x, y, s, a, f){   // f: -1 wings down, 1 wings up
  var t = -12 * f, m = 1 - .12 * abs(f), i;
  g.save(); g.translate(x, y); g.rotate(a); g.scale(s, s); g.beginPath(); g.moveTo(0, -5); g.lineTo(3, -10); g.lineTo(5, -4);
  g.quadraticCurveTo(14, t * .7 - 6, 34 * m, t); g.quadraticCurveTo(26 * m, t * .6 + 4, 27 * m, t * .5 + 11); g.quadraticCurveTo(19, 1 + t * .3, 14, 6); g.quadraticCurveTo(9, 2, 0, 13);
  g.quadraticCurveTo(-9, 2, -14, 6); g.quadraticCurveTo(-19, 1 + t * .3, -27 * m, t * .5 + 11); g.quadraticCurveTo(-26 * m, t * .6 + 4, -34 * m, t); g.quadraticCurveTo(-14, t * .7 - 6, -5, -4); g.lineTo(-3, -10); g.closePath(); g.fill(); g.restore();
}
function bird(g, x, y, s, a, f){   // a swift or a gull: one curved stroke, thin at the tips
  var t = -9 * f; g.save(); g.translate(x, y); g.rotate(a); g.scale(s, s); g.beginPath(); g.moveTo(-24, t); g.quadraticCurveTo(-10, t * .5 - 8, 0, 0); g.quadraticCurveTo(10, t * .5 - 8, 24, t);
  g.quadraticCurveTo(10, t * .4 - 1, 0, 7); g.quadraticCurveTo(-10, t * .4 - 1, -24, t); g.fill(); g.restore();
}
function batsOut(g, t, r){   // each one leaves an arch, climbs in a loose S, and flies off past the tip of the drop
  for(var i = 0; i < 17; i++){
    var rr = rng(r * 31 + i * 977 + 5), life = 8.5 + rr() * 2, u = mod(t / life + (i + rr() * .6) / 17, 1), arch = [402, 544, 686][i % 3], way = rr() < .5 ? -1 : 1, k = rr();
    var at = function(u){ var e = Math.min(1, u * 1.6); return [ arch + (540 - arch) * e * .75 + sin(u * 5.2 + k * 3) * 62 * u * 1.3 + way * (u > .55 ? (u - .55) * (u - .55) * 950 : 0) + (k - .5) * 120 * sin(u * 3), 684 - 560 * Math.pow(u, .92) + sin(u * 11 + k * 9) * 9 ]; };
    var p = at(u), q = at(u + .012), s = (.28 + 1.0 * Math.min(1, u * 1.7)) * (.7 + k * .42);
    g.globalAlpha = Math.min(1, u * 14, (1 - u) * 7);
    bat(g, p[0], p[1], s, Math.max(-.6, Math.min(.6, (q[0] - p[0]) * .05)), sin(t * (11 + k * 4) + i * 2));
  }
  g.globalAlpha = 1;
}
function swifts(g, t, r){   // a turning funnel of swifts, wide at the top
  for(var i = 0; i < 24; i++){
    var rr = rng(r * 17 + i * 613 + 3), h = rr(), dir = 1, a = t * (.62 + h * .3) * dir + i * TAU / 24 * 5 + rr(), R = 34 + 120 * (1 - h) * (.75 + .25 * sin(t * .4 + i)), x = 556 + cos(a) * R + sin(t * .25) * 16, y = 318 + h * 172 + sin(a) * R * .3 + sin(t * .7 + i) * 5;
    var near = .5 + .5 * sin(a), flap = sin(t * 13 + i * 3) * (sin(t * .9 + i * 1.7) > -.1 ? 1 : .12);
    g.globalAlpha = .62 + .38 * near; bird(g, x, y, .3 + .3 * near, -sin(a) * .5 * dir + .1, .3 + flap * .7);
  }
  g.globalAlpha = 1;
}
function gulls(g, t, r){
  for(var i = 0; i < 6; i++){
    var rr = rng(r * 13 + i * 401 + 7), k = rr(), x = 250 + mod(k * 640 + i * 107 + t * (17 + k * 12), 640), y = 372 + i * 27 + sin(t * .8 + i * 2) * 13;
    bird(g, x, y, .62 + k * .5, sin(t * .8 + i * 2 + 1.5) * .16, .35 + sin(t * (4.5 + k * 2) + i) * (sin(t * .6 + i * 2.1) > -.2 ? .65 : .1));
  }
}
function pill(g, x, y, w, h){ g.beginPath(); if(g.roundRect) g.roundRect(x, y, w, h, h / 2); else g.rect(x, y, w, h); g.fill(); }
function cloud(g, x, y, s){ pill(g, x, y, 120 * s, 20 * s); pill(g, x + 22 * s, y - 15 * s, 66 * s, 26 * s); }
function clouds(g, t, c, o){ g.fillStyle = c; g.globalAlpha = o; cloud(g, 230 + mod(300 + t * 7, 640), 470, .8); cloud(g, 230 + mod(20 + t * 5, 640), 418, .55); cloud(g, 230 + mod(500 + t * 9, 640), 530, .62); g.globalAlpha = 1; }
function water(g, t, c, L){ g.fillStyle = c; L.forEach(function(l, i){ var w = l[2] * (.82 + .18 * sin(t * 1.1 + i * 1.9)); pill(g, l[0] + sin(t * .55 + i * 1.7) * 15 + (l[2] - w) / 2, l[1] + sin(t * .9 + i) * 1.5, w, 6); }); }
function glint(g, t, r){   // headlights over the St. Johns
  for(var i = 0; i < 5; i++){ var v = i % 2 ? -1 : 1, x = 270 + mod(v * t * (30 + i * 4) + i * 137 + r * 50, 540); g.fillStyle = v > 0 ? '#ffe9a8' : '#e0653a'; pill(g, x, 629, 9, 5); }
}
function losangelesArt(){   // the sun going down behind downtown and the hills, the ocean in front; made-up towers, no named landmark (Jan 1 2027)
  var x = 0, sk = '', T = '#8c2f63';
  [[22,40],[18,62],[24,52],[16,96],[22,128],[14,84],[24,156],[6,176],[22,148],[18,104],[24,134],[16,78],[22,98],[20,60],[24,44]].forEach(function(b){ sk += rect(394 + x, 650 - b[1], b[0] + .6, b[1] + 12, T); x += b[0]; });
  return [ rect(280, 160, 520, 200, '#ffd9b0') + rect(280, 340, 520, 90, '#ffc59e') + rect(280, 430, 520, 80, '#ffab8f') + rect(280, 510, 520, 200, '#fb8d86') + '<circle cx="540" cy="520" r="104" fill="#fff0c4"/>',
    path('M270 660V566Q340 528 404 560T520 590T640 574T736 540T810 560V670Z', '#c9527a') + sk + path('M270 668V620Q360 596 450 626T640 628T810 606V672Z', '#6a2a62'),
    rect(280, 660, 520, 200, '#5c3c94') + rect(280, 660, 520, 8, '#ffb58f') + path('M270 776Q420 748 560 768T810 750V870H270Z', '#f0a07c') ];
}
function saltlakeArt(){   // snowy Wasatch peaks at the head of a canyon, pale granite cliffs either side, the town below; plain towers, no named landmark (Nick's pick, Jan 2 2027)
  var B = 780, x = 0, sk = '', lt = ''; function op(o, s){ return '<g opacity="' + o + '">' + s + '</g>'; }
  [[16,20],[14,34],[18,28],[12,56],[18,44],[14,80],[20,62],[16,98],[18,54],[14,72],[20,40],[16,54],[18,28],[14,36],[18,18]].forEach(function(b, i){ sk += rect(417 + x, B - b[1], b[0] + .6, b[1] + 10, '#3a2a3f'); for(var k = 0; k < b[1] / 12 - 1; k++) lt += rect(421 + x + (i * 5 + k * 7) % 8, B - b[1] + 6 + k * 12, 3, 4, '#ffd98f'); x += b[0]; });
  return [ rect(280, 160, 520, 200, '#8fb4bd') + rect(280, 330, 520, 80, '#c9cfc4') + rect(280, 400, 520, 90, '#f0c9a6') + rect(280, 480, 520, 380, '#f3ab8b'),
    path('M262 800V560L392 500L448 408L482 440L530 352L566 398L596 376L650 462L690 440L760 510L818 470V800Z', '#d9786b')
    + op(.55, path('M530 352L566 398L552 470L584 560L520 720L500 560L516 470ZM448 408L482 440L470 520L490 620L430 700L424 560ZM650 462L690 440L676 540L700 640L640 690Z', '#a84a58'))
    + path('M530 352L566 398L596 376L628 426L608 420L594 440L576 418L558 446L542 408L524 432L506 404ZM448 408L482 440L472 454L456 440L440 462L424 448ZM690 440L724 474L706 470L692 484L674 458Z', '#fff3ea'),
    path('M270 870V430L322 448L352 500L372 508L392 566L418 590L430 648L462 690L476 760L500 870Z', '#e3d3c2')
    + op(.75, path('M352 500L372 508L392 566L418 590L430 648L462 690L476 760L500 870H430L408 740L384 690L378 610L352 570ZM300 440L322 448L330 560L316 640L338 720L320 860H296L304 700L290 600Z', '#a98f8c'))
    + path('M810 870V410L766 436L738 488L712 500L694 560L664 588L652 650L622 694L606 762L584 870Z', '#d6c3b3')
    + op(.72, path('M766 436L738 488L712 500L694 560L664 588L652 650L622 694L606 762L584 870H640L664 748L690 700L696 620L724 572L732 500ZM790 424L776 560L792 640L770 730L786 870H760L744 730L764 640L752 560Z', '#98807f'))
    + '<path d="M330 520L344 640M356 600L366 720M402 640L410 740M740 560L728 660M706 620L698 720M676 650L664 760" fill="none" stroke="#7d6668" stroke-width="3" opacity=".6"/>'
    + path('M270 870V760Q380 738 460 766T640 764T810 752V870Z', '#5d3a4d') + sk + lt + path('M270 870V792Q400 772 540 788T810 784V870Z', '#33222f') ];
}
function boiseArt(){   // first light on the foothills, the town in its trees, the river in front; the balloons are drawn moving. Plain towers and a made-up dome (Jan 2 2027)
  var x = 0, sk = '', lt = '', tr = '', R = rng(41), i, c, T = '#27408a';
  [[18,26],[16,44],[20,34],[14,66],[20,92],[16,58],[22,112],[16,70],[0,0],[58,0],[18,58],[20,86],[14,48],[20,70],[16,38],[18,52],[16,28]].forEach(function(b){ if(b[1]){ sk += rect(366 + x, 672 - b[1], b[0] + .6, b[1] + 20, T); for(var k = 0; k < b[1] / 14 - 1; k++) lt += rect(370 + x + (k * 7) % 9, 680 - b[1] + k * 14, 3, 4, '#ffd98f'); } x += b[0]; });
  c = 544; sk += rect(c - 25, 634, 50, 40, '#f3e3c6') + rect(c - 17, 618, 34, 18, '#f3e3c6') + path('M' + (c - 17) + ' 619C' + (c - 17) + ' 596 ' + (c - 8) + ' 588 ' + c + ' 586C' + (c + 8) + ' 588 ' + (c + 17) + ' 596 ' + (c + 17) + ' 619Z', '#f3e3c6') + rect(c - 3, 574, 6, 14, '#f3e3c6');
  for(i = -20; i < 20; i += 9) sk += rect(c + i, 642, 3, 30, '#c9a987');
  for(i = 0; i < 46; i++) tr += '<circle cx="' + (276 + i * 11.7).toFixed(1) + '" cy="' + (676 + R() * 16).toFixed(1) + '" r="' + (11 + R() * 11).toFixed(1) + '" fill="' + ['#1f5a4a', '#2a6b52', '#184a44', '#3a7a55'][i % 4] + '"/>';
  return [ rect(280, 160, 520, 200, '#ffb35c') + rect(280, 350, 520, 70, '#ffc273') + rect(280, 410, 520, 70, '#ffd28c') + rect(280, 470, 520, 390, '#ffe2ab') + '<circle cx="662" cy="520" r="62" fill="#fff4d2"/>'
      + path('M262 640V540L330 506L372 522L448 474L496 500L560 462L622 506L676 490L742 528L810 500V640Z', '#8c86b8') + path('M448 474L496 500L480 506L462 496L446 508L426 500L408 508L414 496ZM560 462L622 506L604 504L588 494L572 506L552 492L532 502L520 492Z', '#fff6e8'),
    path('M262 680V566Q318 540 366 562Q404 520 462 548Q506 574 548 548Q606 514 662 552Q716 580 758 548L810 530V680Z', '#e08a3c')
      + path('M262 690V604Q330 576 392 606Q452 580 506 608Q566 632 628 596Q690 572 744 606L810 590V690Z', '#c96a2b')
      + '<path d="M366 562Q376 590 358 610M462 548Q470 580 492 602M662 552Q654 580 634 596M758 548Q748 580 752 604M418 538Q420 566 406 596M606 530Q606 566 590 602" fill="none" stroke="#a8501f" stroke-width="3" opacity=".55"/>' + sk + lt + tr,
    path('M262 690Q400 676 540 690T818 684V870H262Z', '#16433f') + path('M262 742Q400 712 520 726T700 716L818 706V786Q700 776 600 796T262 812Z', '#2f74d0') + path('M262 806Q440 788 600 796T818 784V870H262Z', '#123a3a') ];
}
// A hot-air balloon: stripes, a basket, a flame now and then.
function balloon(g, x, y, k, a, b, t){
  g.save(); g.translate(x, y); g.rotate(sin(t * .5 + x) * .03); g.scale(k, k); g.beginPath(); g.moveTo(-9, 47); g.bezierCurveTo(-20, 28, -42, 12, -42, -12); g.arc(0, -12, 42, Math.PI, 0); g.bezierCurveTo(42, 12, 20, 28, 9, 47); g.closePath(); g.fillStyle = a; g.fill(); g.save(); g.clip(); g.fillStyle = b;
  [-31, 0, 31].forEach(function(q){ g.beginPath(); g.ellipse(q, -12, q ? 7 : 11, 62, 0, 0, TAU); g.fill(); }); g.restore();
  g.strokeStyle = '#4a2a1a'; g.lineWidth = 1.6; g.beginPath(); g.moveTo(-8, 47); g.lineTo(-6, 62); g.moveTo(8, 47); g.lineTo(6, 62); g.stroke(); g.fillStyle = '#6b3a1e'; g.beginPath(); g.roundRect(-8, 61, 16, 12, 2); g.fill();
  if(sin(t * .8 + x * .05) > .55){ g.fillStyle = '#ffe27a'; g.beginPath(); g.ellipse(0, 52, 3, 7, 0, 0, TAU); g.fill(); } g.restore();
}
// A palm: its trunk leans, its crown sways a little in the wind.
function palm(g, x, y, h, lean, k, t){
  var w = sin(t * .9 + x) * 5 * k, tx = x + lean + w, ty = y - h; g.lineCap = 'round'; g.lineWidth = 9 * k; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + lean * .2, y - h * .55, tx, ty); g.stroke();
  for(var i = 0; i < 8; i++){ var a = -Math.PI * (1.12 - i * .177) + sin(t * 1.5 + i + x) * .05, L = (62 - abs(i - 3.5) * 2) * k, ex = tx + cos(a) * L, ey = ty + sin(a) * L * .62 + 20 * k * abs(cos(a)) + 4 * k, mx = tx + cos(a) * L * .55, my = ty + sin(a) * L * .95 - 8 * k;
    g.beginPath(); g.moveTo(tx, ty); g.quadraticCurveTo(mx, my - 6 * k, ex, ey); g.quadraticCurveTo(mx, my + 13 * k, tx, ty); g.fill(); }
}
var CITY = {
  pdx: { bg: '#2f4539', rain: '#6f9482', out: '#8fb39f', art: portlandArt, fly: swifts, flyc: '#22352b', draw: function(g, t, L, r){
    L(0); clouds(g, t, '#f8e3c0', .8); L(1); glint(g, t, r); L(2); water(g, t, '#a9c2ad', [[500,728,84],[340,744,60],[664,748,70],[430,776,50],[560,782,90]]); } },
  sea: { bg: '#33206b', rain: '#7a5cc0', art: seattleArt, draw: function(g, t, L, r){
    L(0); clouds(g, t, '#ffffff', .75); L(1); g.fillStyle = '#2a1a57'; gulls(g, t, r);
    water(g, t, '#b9a5e0', [[340,684,60],[680,686,60]]);
    var x = 440 - mod(t * 15 + 440 + r * 0, 880), y = sin(t * 1.3) * 2.6;   // starts in the middle, sails left, comes back from the right
    g.save(); g.translate(540 + x, 728 + y); g.rotate(sin(t * 1.05) * .008); g.translate(-540, -728); L(2); g.restore();
    g.fillStyle = '#e4dcf3'; for(var i = 0; i < 4; i++){ g.globalAlpha = .9 - i * .2; pill(g, 540 + x + 132 + i * 46 + mod(t * 22, 46), 723 + i * 1.5, 30 - i * 4, 5); } g.globalAlpha = 1;
    water(g, t, '#b9a5e0', [[392 + x * .12,741,296],[400,752,50],[640,756,60],[470,786,120]]); } },
  bay: { fog: ['#a2604a', '#57475a', '#26395c', '#0a2c4f'], bg: '#26395c', rain: '#3f74a3', art: bayArt, draw: function(g, t, L){   // fog slides in off the ocean, behind the bridge and in front of it
    L(0); L(1); g.fillStyle = '#fff6e2'; g.globalAlpha = .7; cloud(g, 200 + mod(420 + t * 6, 660), 604, 1.5); cloud(g, 200 + mod(90 + t * 8, 660), 566, 1); g.globalAlpha = 1;
    L(2); g.fillStyle = '#fff6e2'; g.globalAlpha = .92; cloud(g, 180 + mod(40 + t * 9, 700), 684, 1.7); cloud(g, 180 + mod(330 + t * 9, 700), 692, 1.3); cloud(g, 180 + mod(560 + t * 9, 700), 680, 1.5); g.globalAlpha = 1;
    water(g, t, '#7fb0d3', [[500,744,84],[346,752,60],[660,756,70],[430,786,50],[560,796,90]]); } },
  den: { snow: 1, bg: '#1f6698', rain: '#6fa9cf', out: '#d9ecf7', art: denverArt, draw: function(g, t, L, r){   // thin clouds along the peaks, two hawks turning on the warm air
    L(0); clouds(g, t, '#fff6e6', .8); L(1); g.fillStyle = '#4a2018';
    for(var i = 0; i < 2; i++){ var a = t * (.34 + i * .07) + i * 2.6; bird(g, 520 + i * 54 + cos(a) * 74, 318 + i * 44 + sin(a) * 20, 1.15 - i * .3, -sin(a) * .35, .25 + .12 * sin(t * 2 + i)); }
    L(2); } },
  slc: { sky: ['#56808f', '#264653', '#122730'], bg: '#1f3f4c', rain: '#7fa3af', art: saltlakeArt, draw: function(g, t, L, r){   // clouds drift behind the peaks, a hawk turns between the cliffs
    L(0); clouds(g, t, '#fff0e2', .7); L(1); g.fillStyle = '#45283f'; var a = t * .34; bird(g, 545 + cos(a) * 52, 300 + sin(a) * 14, 1.05, -sin(a) * .35, .25 + .12 * sin(t * 2)); L(2); } },
  boi: { sky: ['#3a6fe0', '#0b3bb0', '#07195a'], bg: '#0b3bb0', rain: '#7fa3f0', art: boiseArt, draw: function(g, t, L, r){   // balloons rise slowly over the foothills at first light
    L(0); clouds(g, t, '#fff3dc', .6); L(1);
    balloon(g, 640 + sin(t * .11) * 16, 408 + sin(t * .23) * 9, .78, '#0033a0', '#f6e7c8', t); balloon(g, 430 + sin(t * .13 + 1) * 14, 462 + sin(t * .27 + 2) * 8, .58, '#f6e7c8', '#d64309', t + 3);
    balloon(g, 536 + sin(t * .1 + 2) * 18, 340 + sin(t * .2 + 1) * 11, 1.12, '#d64309', '#ffd06b', t + 6); balloon(g, 716 + sin(t * .12 + 4) * 10, 512 + sin(t * .25) * 6, .36, '#a3245c', '#ffd06b', t + 9); balloon(g, 352 + sin(t * .12 + 5) * 9, 540 + sin(t * .22 + 3) * 6, .32, '#0033a0', '#ffd06b', t + 1);
    L(2); water(g, t, '#a9ccff', [[470,748,84],[330,764,60],[640,738,70],[420,782,50],[560,770,90]]); } },
  aus: { sky: ['#a04a12', '#53290f', '#21130b'], bg: '#53290f', rain: '#8a5230', out: '#c0621f', art: austinArt, fly: batsOut, flyc: '#3b1a05', draw: function(g, t, L){
    L(0); L(1); water(g, t, '#a9cfd2', [[500,738,84],[346,746,60],[660,752,70],[430,782,50],[560,790,90]]); } },
  lax: { sky: ['#a8428a', '#4a2570', '#170f33'], bg: '#4a2570', rain: '#c987b4', art: losangelesArt, draw: function(g, t, L, r){   // palms sway, gulls drift home, the sun lies on the water
    L(0); clouds(g, t, '#fff3dc', .7); L(1); L(2); g.fillStyle = '#5b2358'; gulls(g, t, r);
    water(g, t, '#ffb58f', [[540,684,150],[540,700,110],[540,716,74],[420,708,50],[668,712,56],[540,734,44]]);
    g.fillStyle = g.strokeStyle = '#1f1240'; palm(g, 352, 800, 330, 22, 1.15, t); palm(g, 408, 800, 232, -14, .95, t + 2); palm(g, 716, 800, 290, -20, 1.1, t + 4); } }
};

/* ---- one picture ---- */
var EDGE = null;   // how high the drop's shoulder is at each x, so rain can hit it
function edge(){ if(EDGE) return EDGE; EDGE = {}; var g = document.createElement('canvas').getContext('2d');
  for(var x = 296; x <= 784; x += 4) for(var y = 176; y < 700; y += 3) if(g.isPointInPath(DP, x, y)){ EDGE[x] = y; break; } return EDGE; }
var ART = {};
function art(c, px){   // the still layers, painted once per size and shared by every card
  var key = c + px; if(ART[key]) return ART[key];
  var A = ART[key] = { ready: 0, im: [] }; A.wait = Promise.all(CITY[c].art().map(function(s, i){ return new Promise(function(ok, no){
    var im = new Image(); im.onload = function(){ var k = document.createElement('canvas'); k.width = Math.round(520 * px); k.height = Math.round(690 * px); k.getContext('2d').drawImage(im, 0, 0, k.width, k.height); A.im[i] = k; ok(); }; im.onerror = no;
    im.src = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="' + 520 * px + '" height="' + 690 * px + '" viewBox="280 160 520 690">' + s + '</svg>'); }); })).then(function(){ A.ready = 1; });
  return A;
}
// A star city's card: its own sunset with blinking stars, and no rain (the page's stars are assets/page-stars.js).
function night(g, sky, w, h, t, bare){
  var b = g.createLinearGradient(0, 0, 0, h); sky.forEach(function(c, k){ b.addColorStop(k / (sky.length - 1), c); });
  g.fillStyle = b; g.fillRect(0, 0, w, h); if(!bare) stars(g, w, h, t);
}
function stars(g, w, h, t){
  var R = rng(77), n = Math.min(150, w * h / 2400), i;
  for(i = 0; i < n; i++){
    var x = R() * w, y = R() * h, a = .5 + .5 * sin(t * TAU / [2, 3, 3, 6][i % 4] + R() * TAU), s = .9 + R() * 1.2, L; a *= a; L = 4 + 7 * a;
    g.globalAlpha = .2 + .75 * a; g.fillStyle = i % 5 ? '#fff' : '#ffe2b0'; g.beginPath(); g.arc(x, y, s, 0, TAU); g.fill();
    if(i % 8 === 0){ g.beginPath(); g.moveTo(x, y - L); g.quadraticCurveTo(x, y, x + L, y); g.quadraticCurveTo(x, y, x, y + L); g.quadraticCurveTo(x, y, x - L, y); g.quadraticCurveTo(x, y, x, y - L); g.fill(); }
  }
  g.globalAlpha = 1;
}
// A snow city has light snow in place of rain (the page's is assets/page-snow.js). much: 1 = normal. loop: seconds; then each flake comes as a
// column of equal ones that step into each other's place, so the last frame meets the first.
function snow(g, w, h, t, r, much, loop){
  var R = rng(r * 7919 + 11), n = Math.min(150, w * h / 2400) * much, run = h + 12, i, j; g.fillStyle = '#fff';
  for(i = 0; i < n;){ var z = R(), x0 = R() * w, y0 = R() * run, p = R() * TAU, v = 16 + z * 34, c = loop ? Math.max(1, Math.round(run / (v * loop))) : 1, f = .5 + z * .5;
    if(loop){ v = run / c / loop; f = TAU / loop * Math.max(1, Math.round(f * loop / TAU)); }
    g.globalAlpha = .35 + z * .5; var x = mod(x0 + sin(t * f + p) * (8 + z * 10), w);
    for(j = 0; j < c; j++, i++){ g.beginPath(); g.arc(x, mod(y0 + j * run / c + t * v, run) - 6, 1 + z * 2.1, 0, TAU); g.fill(); } }
  g.globalAlpha = 1;
}
// A fog city has soft banks sliding past each other in place of rain (the page's is assets/page-fog.js, same noise). loop: seconds; then the
// end of the clip melts into its start.
var HAZE = null;
function haze(seed){
  var W = 256, T = 96, c = document.createElement('canvas'), g = c.getContext('2d'), im, n = [], r = rng(seed), o, x, y; c.width = W; c.height = T; im = g.createImageData(W, T);
  for(o = 0; o < 4; o++){ var nx = 3 << o, v = []; for(x = 0; x < nx * ((3 << o) + 2); x++) v.push(r()); n.push(v); }
  for(y = 0; y < T; y++) for(x = 0; x < W; x++){ var s = 0, a = .53, e = sin(Math.PI * y / T);
    for(o = 0; o < 4; o++){ var m = 3 << o, fx = x / W * m, fy = y / T * m, ix = fx | 0, iy = fy | 0, u = fx - ix, q = fy - iy, j = (ix + 1) % m, p = n[o], k = iy * m; u *= u * (3 - 2 * u); q *= q * (3 - 2 * q);
      s += a * ((p[k + ix] * (1 - u) + p[k + j] * u) * (1 - q) + (p[k + m + ix] * (1 - u) + p[k + m + j] * u) * q); a *= .5; }
    var d = Math.max(0, Math.min(1, (s + .22 * e - .5) / .36)), i = (y * W + x) * 4; im.data[i] = 216; im.data[i + 1] = 226; im.data[i + 2] = 236; im.data[i + 3] = 255 * d * d * (3 - 2 * d) * Math.min(1, e * 1.6); }
  g.putImageData(im, 0, 0); return c;
}
function fog(g, w, h, t, r, much, loop){
  HAZE = HAZE || [haze(7), haze(1234)]; var u = loop ? mod(t, loop) / loop : 0;
  function at(t, a){ if(a <= 0) return; [[0, -.1, .6, 6, .42], [1, .2, .55, 10, .38], [0, .48, .6, 14, .44], [1, .66, .5, 20, .4]].forEach(function(b, i){
    var bh = b[2] * h, bw = Math.max(bh * 2.7, w * .9); g.globalAlpha = b[4] * Math.min(1, much) * a; for(var x = mod(t * b[3] + i * 97 + r * 61, bw) - bw; x < w; x += bw) g.drawImage(HAZE[b[0]], x, b[1] * h, bw, bh); }); }
  if(loop){ t = mod(t, loop); at(t, 1 - u); at(t - loop, u); } else at(t, 1); g.globalAlpha = 1;
}
// A sunny or a cloudy sky behind the drop, on the site and in the app only (the page's are in assets/page-sky.js).
function shine(g, w, h, t, sun, r){
  var i;
  if(!sun){ g.fillStyle = '#fff'; for(i = 0; i < 3; i++){ var s = w / 360 * (.8 + i * .2), W = w + 130 * s; g.globalAlpha = .09; cloud(g, mod((i + .5) / 3 * W + t * (4 + i), W) - 125 * s, h * [.1, .46, .24][i], s); } g.globalAlpha = 1; return; }
  if(window.PageRain && PageRain.sunny) PageRain.sunny(g, w, h, t, r);   // the city's own sunny day
}
// Lightning behind the drop, once every 9 seconds: one soft glow that rises and fades, never a strobe.
function bolt(g, w, h, t, r){
  var u = mod(t, 9), R = rng(r + Math.floor(t / 9) * 131), x = w * (R() < .5 ? .06 + R() * .16 : .78 + R() * .16), y = 0, a = u < .09 ? u / .09 : Math.pow(Math.max(0, 1 - (u - .09) / 1), 2), p = [[x, 0]], i; if(u > 1.09) return;
  while(y < h * .62){ y += h * (.03 + R() * .05); x += (R() - .5) * w * .1; p.push([x, y]); }
  g.globalAlpha = a * .24; g.fillStyle = '#e2e8ff'; g.fillRect(0, 0, w, h); g.lineJoin = g.lineCap = 'round';
  [[11, 'rgba(190,205,255,.3)'], [3.2, '#fffdf2']].forEach(function(l){ g.globalAlpha = a; g.lineWidth = l[0]; g.strokeStyle = l[1]; g.beginPath(); for(i = 0; i < p.length; i++) g.lineTo(p[i][0], p[i][1]); g.stroke(); });
}
// w, h: css px. o: { cx, cy, h } where the drop sits (0-1 of the box, h = its height); for social videos also
// clear (nothing behind the drop), rain (1 = normal amount) and loop (seconds, so the rain ends where it began). t: seconds. r: a seed, so two cards differ. wx: another weather than the city's own look.
function paint(g, city, w, h, o, t, r, A){
  var C = CITY[city], k = h * o.h / 658, ox = w * o.cx - 540 * k, oy = h * o.cy - 505 * k, E = edge(), i, rr = rng(r * 7919 + 11), W = o.wx || (C.snow ? 'snow' : C.fog ? 'fog' : C.sky && !o.clear ? 'stars' : 'rain'), ice = W === 'hail', n = o.rain === 0 || !/rain|storm|hail/.test(W) ? 0 : Math.round(w * h / (W === 'storm' ? 1000 : ice ? 2200 : 1500) * (o.rain || 1)), S = Math.max(.75, Math.min(1.3, w / 360));
  if(o.clear) g.clearRect(0, 0, w, h); else if(C.sky) night(g, C.sky, w, h, t, W !== 'stars'); else if(C.fog){ var b = g.createLinearGradient(0, 0, 0, h); C.fog.forEach(function(c, i){ b.addColorStop(i / (C.fog.length - 1), c); }); g.fillStyle = b; g.fillRect(0, 0, w, h); } else { g.fillStyle = C.bg; g.fillRect(0, 0, w, h); }
  if(W === 'stars' && !C.sky && !o.clear) stars(g, w, h, t);
  if(/sun|clouds/.test(W) && o.rain !== 0) shine(g, w, h, t, W === 'sun', r);
  if(W === 'snow' && o.rain !== 0) snow(g, w, h, t, r, o.rain || 1, o.loop);
  if(W === 'fog' && o.rain !== 0) fog(g, w, h, t, r, o.rain || 1, o.loop);
  g.strokeStyle = g.fillStyle = ice ? '#fff' : C.rain; g.lineCap = 'round';
  for(i = 0; i < n; i++){
    var z = rr(), l = (11 + z * 13) * S, v = (120 + z * 130) * S * (ice ? 1.8 : W === 'storm' ? 1.5 : 1), run = h + 90; if(o.loop) v = Math.max(1, Math.round(v * o.loop / run)) * run / o.loop; var d = mod(rr() * run + t * v, run), x0 = rr() * (w + h * .3), y = d - 40, x = x0 - y * .27;
    var ux = Math.round((x - ox) / k / 4) * 4, hit = E[ux], hy = hit === undefined ? 1e9 : hit * k + oy;
    if(z > .45 && y > hy - 2){ // it reached the drop: a small splash, then gone
      var a = (y - hy) / (26 * S); if(a < 1 && hit < 560){ g.globalAlpha = (1 - a) * .95; for(var j = -1; j < 2; j++){ g.beginPath(); g.arc(x + (y - hy) * .27 + j * 9 * a * S, hy - 3 * S - sin(a * Math.PI) * (j ? 7 : 11) * S, 1.5 * S, 0, TAU); g.fill(); } }
      continue; }
    g.globalAlpha = .35 + z * .5; if(ice){ g.globalAlpha *= .35; g.lineWidth = (1.6 + z * 2.4) * S; g.beginPath(); g.moveTo(x, y); g.lineTo(x + l * .3, y - l * 1.6); g.stroke(); g.globalAlpha = .5 + z * .5; g.beginPath(); g.arc(x, y, (1.4 + z * 2) * S, 0, TAU); g.fill(); continue; } g.lineWidth = (1.2 + z * 1.1) * S; g.beginPath(); g.moveTo(x, y); g.lineTo(x + l * .27, y - l); g.stroke();
  }
  if(W === 'storm' && n && !calm.matches) bolt(g, w, h, t, r);
  g.globalAlpha = 1; g.save(); g.translate(ox, oy); g.scale(k, k);
  if(C.fly && C.out){ g.fillStyle = C.out; C.fly(g, t, r); }   // where the flock leaves the drop it turns pale
  g.save(); g.clip(DP); C.draw(g, t, function(i){ g.drawImage(A.im[i], 280, 160, 520, 690); }, r);
  if(C.fly){ g.fillStyle = C.flyc; C.fly(g, t, r); }
  g.restore(); g.restore();
}

/* ---- the ones on the page ---- */
var KINDS = [['.px .list:not(.plain) .s-tile', { cx: .5, cy: .5, h: .86 }], ['.sw-art.is-drop', { cx: .5, cy: .37, h: .56 }], ['.ad-drop', { cx: .5, cy: .5, h: .9 }],
  ['.sp-drop', { cx: .5, cy: .5, h: .84, clear: 1, rain: 0 }], ['.rp-drop', { cx: .5, cy: .5, h: .94, clear: 1, rain: 0 }]];
var calm = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false }, on = new Map(), raf = 0, last = 0, t0 = performance.now();
function city(){ var c = 'pdx'; try{ c = currentCity(); }catch(_){} return CITY[c] ? c : null; }
function covered(el){ var im = el.parentNode && el.parentNode.querySelector('img'); return !!(im && !im.classList.contains('s-img--broken')); }
function still(el){ var c = el.closest('.sw-card'); return calm.matches || !!(c && !c.classList.contains('is-top')); }
var io = new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting) start(e.target); else stop(e.target); }); }, { rootMargin: '40px' });
function start(el){
  if(on.has(el) || !el.isConnected || !el.matches(el._sel) || covered(el)) return; var w = el.clientWidth, h = el.clientHeight, c = city(); if(!c || w < 40 || h < 40) return;
  var o = el._drop, dpr = Math.min(2, window.devicePixelRatio || 1), cv = document.createElement('canvas'), g = cv.getContext('2d'); if(!g) return;
  cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); cv.className = 'live-drop'; cv.setAttribute('aria-hidden', 'true'); g.scale(cv.width / w, cv.height / h);
  var s = { cv: cv, g: g, w: w, h: h, o: o, c: c, seed: el._seed, A: art(c, Math.round(h * o.h / 658 * dpr * 20) / 20 || .05), done: 0 }; on.set(el, s);
  if(o.clear){ var k = h * o.h / 658, ox = w * o.cx - 540 * k, oy = h * o.cy - 505 * k, E = edge(); el._edge = function(x){ var y = E[Math.round((x - ox) / k / 4) * 4]; return y === undefined || y > 560 ? 1e9 : y * k + oy; }; }   // the page's rain lands on its shoulders
  s.A.wait.then(function(){ if(on.get(el) !== s) return; el.appendChild(cv); draw(el, s, now()); el.classList.add('has-drop'); go(); }).catch(function(){ on.delete(el); });
}
function stop(el){ var s = on.get(el); if(!s) return; on.delete(el); s.cv.remove(); s.cv.width = 0; el.classList.remove('has-drop'); }
function now(){ return (performance.now() - t0) / 1000; }
function draw(el, s, t){ var R = document.documentElement, o = Object.assign({ wx: R.getAttribute('data-wx') }, s.o); if(R.getAttribute('data-drop-rain') === 'off') o.rain = 0; paint(s.g, s.c, s.w, s.h, o, t + s.seed % 40 * (s.c === 'sea' ? 0 : 1), s.seed, s.A); s.done = 1; }
function go(){ if(!raf && !document.hidden) raf = requestAnimationFrame(tick); }
function tick(ts){
  raf = 0; var any = false, due = ts - last > 31; if(due) last = ts;
  on.forEach(function(s, el){ if(!el.isConnected || covered(el)){ stop(el); return; } if(still(el)) return; any = true; if(due && s.A.ready) draw(el, s, now()); });
  if(any) go();
}
var due = 0;
function scan(){ due = 0; KINDS.forEach(function(K){ document.querySelectorAll(K[0]).forEach(function(el){
    if(!el._drop){ el._drop = K[1]; el._sel = K[0]; el._seed = 1 + Math.floor(Math.random() * 9000); io.observe(el); } else if(!on.has(el) && !covered(el)){ io.unobserve(el); io.observe(el); } }); });
  go(); }
function soon(){ if(!due) due = setTimeout(scan, 60); }
new MutationObserver(function(ms){ for(var i = 0; i < ms.length; i++) if(!(ms[i].target.classList && ms[i].target.classList.contains('has-drop'))){ soon(); return; } }).observe(document.body, { childList: true, subtree: true });
// The Photos / Short list switch only changes a class on <html>.
new MutationObserver(function(){ on.forEach(function(s, el){ if(!el.matches(el._sel)) stop(el); }); soon(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
document.addEventListener('error', function(e){ if(e.target && e.target.tagName === 'IMG') soon(); }, true);
document.addEventListener('visibilitychange', function(){ if(!document.hidden) go(); });
if(calm.addEventListener) calm.addEventListener('change', go);
var rz = 0; window.addEventListener('resize', function(){ clearTimeout(rz); rz = setTimeout(function(){ on.forEach(function(s, el){ if(el.clientWidth !== s.w || el.clientHeight !== s.h) stop(el); }); scan(); }, 200); });
window.LiveDrop = { paint: paint, art: art, CITY: CITY, active: on, scan: soon };
scan();
})();
