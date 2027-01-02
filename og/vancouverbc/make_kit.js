// Vancouver BC Facebook cover, newsletter header, link preview and profile picture. Run after raindrop_scene.js:
// node og/vancouverbc/make_kit.js ["50+ venues in all"]
const {chromium}=require('playwright');const fs=require('fs');const R=require('path').join(__dirname,'../../');
const b64=f=>fs.readFileSync(R+f).toString('base64');const ROOMS=process.argv[2]||'50+ venues in all';
const INK='#eef8f5',D="M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z";
const stars=(w,h,n,seed,clear)=>{let o='',sd=seed;const R=()=>(sd=(sd*16807)%2147483647)/2147483647;for(let i=0;i<n;i++){const x=R()*w*1.1,y=R()*h*.86,l=18+R()*26;if(clear.some(c=>x>c[0]&&x<c[2]&&y+l>c[1]&&y<c[3]))continue;o+=`<line x1="${x}" y1="${y}" x2="${x-l*.28}" y2="${y+l}" stroke="#7cc0bf" stroke-width="3" stroke-linecap="round" opacity=".55"/>`}return o};   // rain
const sky=(w,h)=>`<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f8a8c"/><stop offset=".35" stop-color="#1d6a75"/><stop offset="1" stop-color="#072736"/></linearGradient></defs><rect width="${w}" height="${h}" fill="url(#g)"/>`;
// the North Shore mountains with dark treed slopes under it, 1640 wide, standing on y=0
const range=`<path d="M-20 0V-64L70 -112L128 -84L232 -168L282 -138L372 -214L430 -176L470 -196L566 -112L640 -136L742 -74L836 -120L900 -92L1012 -186L1068 -150L1120 -172L1236 -88L1322 -128L1420 -206L1476 -170L1512 -186L1660 -84V0Z" fill="#2c6f86"/>
<path d="M232 -168L282 -138L262 -122L242 -138L222 -118L206 -146ZM372 -214L430 -176L470 -196L506 -164L482 -168L462 -146L440 -164L414 -140L390 -170L366 -146L340 -176L330 -178ZM1012 -186L1068 -150L1120 -172L1154 -148L1130 -150L1108 -130L1084 -144L1056 -124L1030 -152L1006 -134L982 -160ZM1420 -206L1476 -170L1512 -186L1550 -160L1524 -162L1500 -142L1476 -156L1452 -136L1424 -168L1398 -148L1378 -172Z" fill="#e9f7f3"/>
<path d="M-20 0V-34Q200 -64 420 -36T860 -40T1280 -34T1660 -48V0Z" fill="#0d3f4e"/>`;
const two=range+`<g transform="translate(1630 0)">${range}</g>`;
const hills=(y,k,w,h)=>`<g transform="translate(0 ${y}) scale(${k})">${two}</g><path d="M0 ${y-34*k}Q${w*.2} ${y-64*k} ${w*.45} ${y-30*k}T${w} ${y-44*k}V${h}H0Z" fill="#062530"/>`;
const fonts=`<style>@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}@font-face{font-family:B;src:url(data:font/ttf;base64,${b64('assets/BarlowCondensed-SemiBold.ttf')})}body{margin:0;background:#072736}</style>`;
const drop=(x,y,k)=>`<image href="data:image/png;base64,${b64('og/vancouverbc/drop.png')}" x="${x-246*k}" y="${y}" width="${492*k}" height="${658*k}"/>`;
const cover=`${fonts}<svg width="1640" height="720" style="display:block">${sky(1640,720)}${stars(1640,720,110,7,[[560,130,1560,420],[0,470,1640,720]])}${hills(672,1,1640,720)}${drop(330,66,.85)}
<g fill="${INK}" font-family="B"><text x="600" y="200" font-family="A" font-size="60">Rain Or Shows Vancouver BC</text><text x="600" y="282" font-size="58">Every night of live music, plus comedy</text><text x="600" y="346" font-size="40">Commodore · Rickshaw · The Pearl · Fox Cabaret</text><text x="600" y="396" font-size="40">Orpheum · Little Mountain Gallery · ${ROOMS}</text></g></svg>`;
const mast=fs.readFileSync(R+'mast/vancouverbc.svg','utf8'),[mw,mh]=mast.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/).slice(1).map(Number);
const name=(x,y,h)=>mast.replace(/<svg[^>]*>/,`<svg x="${x}" y="${y}" width="${mw*h/mh}" height="${h}" viewBox="0 0 ${mw} ${mh}">`);
// the header in layers, so og/newsletter/make_moving.js can move the sky between them
const parts={back:sky(1200,420)+hills(396,.5,1200,420),sky:stars(1200,420,70,7,[[430,60,1180,290],[0,300,1200,420]]),band:'',ring:'',
 words:`<text x="448" y="150" font-family="A" font-size="88" fill="${INK}">Rain Or Shows</text>${name(452,176,88)}`};
const header=`${fonts}<svg width="1200" height="420" style="display:block">${parts.back}${parts.sky}${drop(236,18,.56)}${parts.words}</svg>`;
module.exports={parts,fonts};
const link=`${fonts}<svg width="1200" height="630" style="display:block">${sky(1200,630)}${stars(1200,630,80,7,[[410,70,1180,400],[0,440,1200,630]])}${hills(592,.74,1200,630)}${drop(215,56,.66)}
<g fill="${INK}" font-family="B"><text x="425" y="150" font-family="A" font-size="76">Rain Or Shows</text>${name(428,174,92)}<text x="425" y="326" font-size="50">Live music and comedy, every night</text><text x="425" y="378" font-size="36">Commodore · Rickshaw · The Pearl · Fox Cabaret</text></g></svg>`;
// the same badge every city uses
const badge=`${fonts}<svg width="1080" height="1080" style="display:block"><rect width="1080" height="1080" fill="#0c2c52"/><circle cx="540" cy="540" r="380" fill="#eef8f5"/><path d="${D}" transform="translate(${540-540*.525} ${358-176*.56}) scale(.525 .56)" fill="#1d6a75"/></svg>`;
if(require.main===module)(async()=>{const b=await chromium.launch();const go=async(h,w,hh,out)=>{const p=await b.newPage({viewport:{width:w,height:hh}});await p.setContent(h);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:R+out,type:'jpeg',quality:94});await p.close()};
 await Promise.all([go(cover,1640,720,'og/vancouverbc/facebook-cover.jpg'),go(header,1200,420,'og/newsletter/header-vancouverbc.jpg'),go(link,1200,630,'og/vancouverbc/og-vancouverbc.jpg'),go(badge,1080,1080,'og/vancouverbc/profile-picture.jpg')]);await b.close()})();
