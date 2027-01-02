// Boise Facebook cover, newsletter header, link preview and profile picture. Run after raindrop_scene.js:
// node og/boise/make_kit.js ["20+ venues in all"]
const {chromium}=require('playwright');const fs=require('fs');const R=require('path').join(__dirname,'../../');
const b64=f=>fs.readFileSync(R+f).toString('base64');const ROOMS=process.argv[2]||'20+ venues in all';
const INK='#ffe2b8',D="M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z";
const S=require('../austin/sky.js');const stars=(w,h,n,seed,clear)=>S.svg(S.stars(w,h,n,seed,clear).filter(t=>t.y<h*.84));
const sky=(w,h)=>`<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a6fe0"/><stop offset=".4" stop-color="#0b3bb0"/><stop offset="1" stop-color="#07195a"/></linearGradient></defs><rect width="${w}" height="${h}" fill="url(#g)"/>`;
// snowy Shafer Butte ridge, the orange foothills in front of it and a line of trees, 1640 wide, standing on y=0
const range=`<path d="M0 0V-120L90 -168L190 -140L330 -206L440 -168L560 -222L690 -160L830 -192L960 -142L1090 -190L1210 -150L1340 -202L1470 -152L1640 -130V0Z" fill="#8c86b8"/>
<path d="M330 -206L440 -168L412 -164L380 -178L352 -158L322 -176L292 -164L272 -178ZM560 -222L690 -160L654 -162L622 -178L592 -158L560 -178L526 -162L490 -194ZM1090 -190L1210 -150L1176 -150L1142 -164L1112 -148L1078 -162L1046 -152L1030 -168ZM1340 -202L1470 -152L1430 -154L1396 -170L1362 -150L1330 -168L1296 -156L1276 -178Z" fill="#fff6e8"/>
<path d="M0 0V-92Q120 -142 260 -96T560 -98Q720 -150 880 -96T1200 -104Q1340 -146 1460 -100T1640 -92V0Z" fill="#e08a3c"/>
<path d="M0 0V-54Q160 -92 330 -52T700 -58Q880 -96 1060 -54T1400 -58T1640 -54V0Z" fill="#c96a2b"/>`;
const balloon=(x,y,k,a,b)=>`<g transform="translate(${x} ${y}) scale(${k})"><path d="M-9 47C-20 28 -42 12 -42 -12A42 42 0 0 1 42 -12C42 12 20 28 9 47Z" fill="${a}"/><path d="M-4 47C-10 20 -12 0 -11 -30Q-9 -52 0 -54Q9 -52 11 -30C12 0 10 20 4 47ZM-9 47C-20 28 -38 12 -38 -12Q-37 -32 -27 -44Q-32 -10 -9 47ZM9 47C20 28 38 12 38 -12Q37 -32 27 -44Q32 -10 9 47Z" fill="${b}"/><path d="M-8 47L-6 62M8 47L6 62" stroke="#4a2a1a" stroke-width="2"/><rect x="-8" y="61" width="16" height="12" rx="2" fill="#6b3a1e"/></g>`;
const two=range+`<g transform="translate(3279 0) scale(-1 1)">${range}</g>`;
const hills=(y,k,w,h)=>`<g transform="translate(0 ${y}) scale(${k})">${two}</g><path d="M0 ${y-34*k}Q${w*.2} ${y-64*k} ${w*.45} ${y-30*k}T${w} ${y-44*k}V${h}H0Z" fill="#123a3a"/>`;
const fonts=`<style>@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}@font-face{font-family:B;src:url(data:font/ttf;base64,${b64('assets/BarlowCondensed-SemiBold.ttf')})}body{margin:0;background:#07195a}</style>`;
const drop=(x,y,k)=>`<image href="data:image/png;base64,${b64('og/boise/drop.png')}" x="${x-246*k}" y="${y}" width="${492*k}" height="${658*k}"/>`;
const cover=`${fonts}<svg width="1640" height="720" style="display:block">${sky(1640,720)}${stars(1640,720,110,7,[[560,130,1560,420],[0,470,1640,720]])}${hills(672,1,1640,720)}${balloon(1490,170,1.15,'#d4430b','#ffd06a')}${balloon(1400,372,.62,'#f6ead0','#d4430b')}${drop(330,66,.85)}
<g fill="${INK}" font-family="B"><text x="600" y="200" font-family="A" font-size="68">Rain Or Shows Boise</text><text x="600" y="282" font-size="58">Every night of live music, plus comedy</text><text x="600" y="346" font-size="40">Knitting Factory · Treefort Music Hall · Neurolux</text><text x="600" y="396" font-size="40">Shrine Social Club · The Egyptian · ${ROOMS}</text></g></svg>`;
const mast=fs.readFileSync(R+'mast/boise.svg','utf8'),[mw,mh]=mast.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/).slice(1).map(Number);
const name=(x,y,h)=>mast.replace(/<svg[^>]*>/,`<svg x="${x}" y="${y}" width="${mw*h/mh}" height="${h}" viewBox="0 0 ${mw} ${mh}">`);
// the header in layers, so og/newsletter/make_moving.js can move the sky between them
const parts={back:sky(1200,420)+hills(396,.5,1200,420),sky:stars(1200,420,70,7,[[430,60,1180,290],[0,300,1200,420]]),band:'',ring:'',
 words:`<text x="448" y="150" font-family="A" font-size="88" fill="${INK}">Rain Or Shows</text>${name(452,176,88)}`};
const header=`${fonts}<svg width="1200" height="420" style="display:block">${parts.back}${parts.sky}${drop(236,18,.56)}${parts.words}</svg>`;
module.exports={parts,fonts};
const link=`${fonts}<svg width="1200" height="630" style="display:block">${sky(1200,630)}${stars(1200,630,80,7,[[410,70,1180,400],[0,440,1200,630]])}${hills(592,.74,1200,630)}${balloon(1090,120,.9,'#d4430b','#ffd06a')}${drop(215,56,.66)}
<g fill="${INK}" font-family="B"><text x="425" y="150" font-family="A" font-size="76">Rain Or Shows</text>${name(428,174,92)}<text x="425" y="326" font-size="50">Live music and comedy, every night</text><text x="425" y="378" font-size="36">Knitting Factory · Treefort Music Hall · Neurolux</text></g></svg>`;
// the same badge every city uses
const badge=`${fonts}<svg width="1080" height="1080" style="display:block"><rect width="1080" height="1080" fill="#0033a0"/><circle cx="540" cy="540" r="380" fill="#ffe2b8"/><path d="${D}" transform="translate(${540-540*.525} ${358-176*.56}) scale(.525 .56)" fill="#d4430b"/></svg>`;
if(require.main===module)(async()=>{const b=await chromium.launch();const go=async(h,w,hh,out)=>{const p=await b.newPage({viewport:{width:w,height:hh}});await p.setContent(h);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:R+out,type:'jpeg',quality:94});await p.close()};
 await Promise.all([go(cover,1640,720,'og/boise/facebook-cover.jpg'),go(header,1200,420,'og/newsletter/header-boise.jpg'),go(link,1200,630,'og/boise/og-boise.jpg'),go(badge,1080,1080,'og/boise/profile-picture.jpg')]);await b.close()})();
