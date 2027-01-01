// Denver Facebook cover, newsletter header and link preview. Run after raindrop_scene.js: node og/denver/make_kit.js ["60+ venues in all"]
const {chromium}=require('playwright');const fs=require('fs');const R=require('path').join(__dirname,'../../');
const b64=f=>fs.readFileSync(R+f).toString('base64');const ROOMS=process.argv[2]||'60+ venues in all';
const BG='#1b6ca8',CR='#efe2c4',GOLD='#ffd66e',OR='#b34428',D="M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z";
const rain=(W,H,skip)=>{let sd=7,o='';const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;for(let i=0;i<95;i++){const x=rnd()*W*1.02,y=rnd()*H-20,l=28+rnd()*34;if(skip(x,y))continue;o+=`<line x1="${x}" y1="${y}" x2="${x-l*.28}" y2="${y+l}" stroke="#cfe6f5" stroke-width="5" stroke-linecap="round" opacity=".35"/>`}return o};
const fog=(x,y,s)=>`<g fill="#dbe6ee" opacity=".9"><rect x="${x}" y="${y}" width="${120*s}" height="${20*s}" rx="${10*s}"/><rect x="${x+22*s}" y="${y-15*s}" width="${66*s}" height="${26*s}" rx="${13*s}"/></g>`;
// the Front Range behind the words, red rocks at the right edge; the same colors as denverArt in assets/live-drop.js
const INK='#efe2c4';
const sky=(w,h)=>`<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a659e"/><stop offset=".62" stop-color="#2f80b9"/><stop offset="1" stop-color="#8fc3e2"/></linearGradient></defs><rect width="${w}" height="${h}" fill="url(#g)"/>`;
const hills=`<path d="M-300 720V600L0 596L90 540L170 572L290 470L350 510L420 486L520 566L640 530L760 590L880 500L960 540L1060 440L1130 486L1180 466L1290 560L1390 516L1500 590L1640 520V720H-300Z" fill="#4d5f78"/><path d="M290 470L350 510L420 486L452 512L428 508L404 528L376 506L352 536L322 508L296 530L262 500ZM1060 440L1130 486L1180 466L1222 502L1196 496L1170 520L1138 498L1106 530L1076 496L1046 520L1018 482ZM90 540L170 572L146 576L120 562L96 580L62 558ZM880 500L960 540L934 542L906 526L880 548L846 524Z" fill="#fff"/>
<path d="M-300 720V640Q60 590 300 628T760 626T1200 620T1640 630V720Z" fill="#35455c"/>`;
const bridge=`<path d="M-300 720V690Q300 664 820 686T1940 676V720Z" fill="#7a3322"/>`;
const rocks=`<path d="M1700 720L1622 470L1560 446L1534 486L1508 498L1420 720Z" fill="#c2502f"/><path d="M1560 446L1534 486L1508 498L1420 720H1476L1552 530Z" fill="#8f3320"/><path d="M1640 560L1572 540L1567 552L1644 576ZM1650 636L1552 612L1547 624L1654 652Z" fill="#dd7a4c"/>`;
const band=`<g transform="translate(60 16)">${hills}</g>`+bridge+rocks;   // a little low and right, clear of the words
const fonts=`<style>@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}@font-face{font-family:B;src:url(data:font/ttf;base64,${b64('assets/BarlowCondensed-SemiBold.ttf')})}body{margin:0;background:${BG}}</style>`;
const drop=(x,y,k)=>`<path d="${D}" transform="translate(${x-540*k} ${y-176*k}) scale(${k})" fill="none" stroke="none" stroke-width="22" stroke-linejoin="round"/><image href="data:image/png;base64,${b64('og/denver/drop.png')}" x="${x-246*k}" y="${y}" width="${492*k}" height="${658*k}"/>`;
const cover=`${fonts}<svg width="1640" height="720" style="display:block">${sky(1640,720)}${rain(1640,470,(x,y)=>(x>570&&x<1590&&y>105&&y<500)||(x>90&&x<570&&y>20))}${band}${drop(330,66,.85)}
<g fill="${INK}" font-family="B"><text x="600" y="216" font-family="A" font-size="66">Rain Or Shows Denver</text><text x="600" y="304" font-size="58">Every night of live music, plus comedy</text><text x="600" y="378" font-size="42">Red Rocks · Mission Ballroom · Bluebird · Ogden</text><text x="600" y="434" font-size="42">Cervantes' · Dazzle · Comedy Works · ${ROOMS}</text></g></svg>`;
const mast=fs.readFileSync(R+'mast/denver.svg','utf8'),[mw,mh]=mast.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/).slice(1).map(Number);
// the header in layers, so og/newsletter/make_moving.js can move the sky between them
const parts={back:sky(1200,420),sky:`<g transform="translate(0 -26) scale(.7317)">${rain(1640,470,(x,y)=>x>140&&y>50&&x<1500)}</g>`,
 band:`<g transform="translate(46 -56) scale(.7317)">${hills}</g><g transform="translate(0 -107) scale(.7317)">${rocks}</g><g transform="translate(0 -107) scale(.7317)">${bridge}</g>`,ring:'',
 words:`<text x="448" y="172" font-family="A" font-size="88" fill="${INK}">Rain Or Shows</text>${mast.replace(/<svg[^>]*>/,`<svg x="452" y="206" width="${mw*96/mh}" height="96" viewBox="0 0 ${mw} ${mh}">`)}`};
const header=`${fonts}<svg width="1200" height="420" style="display:block">${parts.back}${parts.sky}${parts.band}${drop(236,18,.56)}${parts.words}</svg>`;
module.exports={parts,fonts};
// the link preview (1200x630), in the cover's look
const link=`${fonts}<svg width="1200" height="630" style="display:block">${sky(1200,630)}${rain(1200,430,(x,y)=>(x>400&&y>90)||(x>30&&x<420&&y>30))}<g transform="translate(0 112) scale(.732)">${hills}</g><g transform="translate(0 112) scale(.732)">${bridge}${rocks}</g>${drop(215,56,.66)}
<g fill="${INK}" font-family="B"><text x="425" y="158" font-family="A" font-size="76">Rain Or Shows</text>${mast.replace(/<svg[^>]*>/,`<svg x="428" y="184" width="${mw*92/mh}" height="92" viewBox="0 0 ${mw} ${mh}">`)}<text x="425" y="342" font-size="50">Live music and comedy, every night</text><text x="425" y="404" font-size="36">Red Rocks · Bluebird · Cervantes' · Dazzle · Comedy Works</text></g></svg>`;
// the same badge every city uses, a red rock drop on Denver's sky
const badge=`${fonts}<svg width="1080" height="1080" style="display:block"><rect width="1080" height="1080" fill="#1b6ca8"/><circle cx="540" cy="540" r="380" fill="#f4ead6"/><path d="${D}" transform="translate(${540-540*.525} ${358-176*.56}) scale(.525 .56)" fill="#a63f26"/></svg>`;
if(require.main===module)(async()=>{const b=await chromium.launch();const go=async(h,w,hh,out)=>{const p=await b.newPage({viewport:{width:w,height:hh}});await p.setContent(h);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:R+out,type:'jpeg',quality:94});await p.close()};
 await go(cover,1640,720,'og/denver/facebook-cover.jpg');await go(header,1200,420,'og/newsletter/header-denver.jpg');await go(link,1200,630,'og/denver/og-denver.jpg');await go(badge,1080,1080,'og/denver/profile-picture.jpg');await b.close()})();
