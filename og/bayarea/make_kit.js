// Bay Area Facebook cover, newsletter header and link preview. Run after raindrop_scene.js: node og/bayarea/make_kit.js ["80+ rooms in all"]
const {chromium}=require('playwright');const fs=require('fs');const R=require('path').join(__dirname,'../../');
const b64=f=>fs.readFileSync(R+f).toString('base64');const ROOMS=process.argv[2]||'80+ rooms in all';
const BG='#0a2c4f',CR='#efe2c4',GOLD='#ffd36b',OR='#b34428',D="M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z";
const rain=(W,H,skip)=>{let sd=7,o='';const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;for(let i=0;i<95;i++){const x=rnd()*W*1.02,y=rnd()*H-20,l=28+rnd()*34;if(skip(x,y))continue;o+=`<line x1="${x}" y1="${y}" x2="${x-l*.28}" y2="${y+l}" stroke="#fff3d6" stroke-width="5" stroke-linecap="round" opacity=".35"/>`}return o};
const fog=(x,y,s)=>`<g fill="#dbe6ee" opacity=".9"><rect x="${x}" y="${y}" width="${120*s}" height="${20*s}" rx="${10*s}"/><rect x="${x+22*s}" y="${y-15*s}" width="${66*s}" height="${26*s}" rx="${13*s}"/></g>`;
// the bridge, side on, behind the words: two towers, the long cable, the deck
const INK='#00284f';   // words on the sunset's gold
const sky=(w,h)=>`<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e6ab33"/><stop offset=".5" stop-color="#e0a02f"/><stop offset=".72" stop-color="#cf7f3a"/><stop offset=".9" stop-color="#8f5245"/></linearGradient></defs><rect width="${w}" height="${h}" fill="url(#sky)"/>`;
const T=[820,1400],top=522,dk=650,main=x=>{const t=(x-(T[0]+T[1])/2)/((T[1]-T[0])/2);return 640-(640-top)*t*t},side=d=>top+d*.5;
const pts=(f,a,b)=>Array.from({length:41},(_,i)=>a+(b-a)*i/40).map(x=>x+','+f(x)).join(' ');
let h='';for(let x=T[0]+20;x<T[1]-8;x+=19)h+=`<path d="M${x} ${main(x)}V${dk}"/>`;for(let d=19;d<250;d+=19)h+=`<path d="M${T[0]-d} ${side(d)}V${dk}M${T[1]+d} ${side(d)}V${dk}"/>`;
const tower=c=>`<path d="M${c-17} 706V${top+34}h2V${top-6}h6V706ZM${c+17} 706V${top+34}h-2V${top-6}h-6V706Z" fill="${OR}"/>`+[0,38,76].map(y=>`<rect x="${c-10}" y="${top+y}" width="20" height="10" fill="${OR}"/>`).join('')+`<rect x="${c-27}" y="696" width="54" height="12" fill="#c9bfa8"/>`;
const hills=`<path d="M-300 584L0 584Q150 540 330 566T640 600T900 588Q1120 560 1290 552T1640 500V720H-300Z" fill="#1d5482"/><path d="M-300 640L0 640Q260 590 520 636T1000 640T1400 610T1640 590V720H-300Z" fill="#17466f"/>`;
const bridge=`<rect x="-300" y="690" width="1940" height="30" fill="#0f3a61"/><g stroke="${OR}" stroke-width="2.4" opacity=".85">${h}</g><g fill="none" stroke="${OR}" stroke-width="6"><polyline points="${pts(main,...T)}"/><polyline points="${pts(x=>side(T[0]-x),T[0]-256,T[0])}"/><polyline points="${pts(x=>side(x-T[1]),T[1],T[1]+256)}"/></g><rect x="480" y="${dk}" width="1160" height="9" fill="${OR}"/>${T.map(tower).join('')}`;
const fogs=`${fog(30,668,1.9)}${fog(600,676,1.7)}${fog(1010,682,1.5)}${fog(1480,672,1.8)}${fog(1200,690,1.2)}`;
const band=hills+bridge+fogs;
const fonts=`<style>@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}@font-face{font-family:B;src:url(data:font/ttf;base64,${b64('assets/BarlowCondensed-SemiBold.ttf')})}body{margin:0;background:${BG}}</style>`;
const drop=(x,y,k)=>`<path d="${D}" transform="translate(${x-540*k} ${y-176*k}) scale(${k})" fill="none" stroke="${BG}" stroke-width="22" stroke-linejoin="round"/><image href="data:image/png;base64,${b64('og/bayarea/drop.png')}" x="${x-246*k}" y="${y}" width="${492*k}" height="${658*k}"/>`;
const cover=`${fonts}<svg width="1640" height="720" style="display:block">${sky(1640,720)}${rain(1640,470,(x,y)=>(x>570&&x<1590&&y>105&&y<500)||(x>90&&x<570&&y>20))}${band}${drop(330,66,.85)}
<g fill="${INK}" font-family="B"><text x="600" y="216" font-family="A" font-size="66">Rain Or Shows Bay Area</text><text x="600" y="304" font-size="58">Every night of live music, plus comedy</text><text x="600" y="378" font-size="42">The Fillmore · Great American Music Hall · Fox Theater</text><text x="600" y="434" font-size="42">The Chapel · Yoshi’s · Cobb’s Comedy Club · ${ROOMS}</text></g></svg>`;
const mast=fs.readFileSync(R+'mast/bayarea.svg','utf8'),[mw,mh]=mast.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/).slice(1).map(Number);
// the newsletter header in layers, back to front (og/newsletter/make_moving.js animates it)
const parts={back:sky(1200,420),sky:`<g transform="translate(0 -26) scale(.7317)">${rain(1640,470,(x,y)=>x>140&&y>50&&x<1500)}</g>`,
 band:`<g transform="translate(150 -107) scale(.7317)">${hills}</g><rect y="398" width="1200" height="22" fill="#0f3a61"/><g transform="translate(372 24) scale(.55)">${bridge.replace(/<rect[^>]*>/,"")}</g>`,fogs:`<g transform="translate(372 24) scale(.55)">${fogs}</g>`,
 ring:`<path d="${D}" transform="translate(${236-540*.56} ${18-176*.56}) scale(.56)" fill="none" stroke="${BG}" stroke-width="22" stroke-linejoin="round"/>`,
 words:`<text x="448" y="172" font-family="A" font-size="88" fill="${INK}">Rain Or Shows</text>${mast.replace(/<svg[^>]*>/,`<svg x="452" y="206" width="${mw*96/mh}" height="96" viewBox="0 0 ${mw} ${mh}">`)}`};
const header=`${fonts}<svg width="1200" height="420" style="display:block">${parts.back}${parts.sky}${parts.band}${parts.fogs}${drop(236,18,.56)}${parts.words}</svg>`;
// the link preview (1200x630), in the cover's look
const link=`${fonts}<svg width="1200" height="630" style="display:block">${sky(1200,630)}${rain(1200,430,(x,y)=>(x>400&&y>90)||(x>30&&x<420&&y>30))}<g transform="translate(0 50) scale(.81)">${hills}</g><g transform="translate(150 158) scale(.66)">${bridge}${fogs}</g>${drop(215,56,.66)}
<g fill="${INK}" font-family="B"><text x="425" y="158" font-family="A" font-size="76">Rain Or Shows</text>${mast.replace(/<svg[^>]*>/,`<svg x="428" y="184" width="${mw*92/mh}" height="92" viewBox="0 0 ${mw} ${mh}">`)}<text x="425" y="342" font-size="50">Live music and comedy, every night</text><text x="425" y="404" font-size="36">The Fillmore · The Chapel · Fox Theater · Yoshi’s · Cobb’s</text></g></svg>`;
module.exports={parts,fonts};
if(require.main===module)(async()=>{const b=await chromium.launch();const go=async(h,w,hh,out)=>{const p=await b.newPage({viewport:{width:w,height:hh}});await p.setContent(h);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:R+out,type:'jpeg',quality:94});await p.close()};
 await go(cover,1640,720,'og/bayarea/facebook-cover.jpg');await go(header,1200,420,'og/newsletter/header-bayarea.jpg');await go(link,1200,630,'og/bayarea/og-bayarea.jpg');await b.close()})();
