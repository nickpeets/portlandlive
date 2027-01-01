// Bay Area raindrop pictures: the Golden Gate Bridge in the fog, drawn by assets/live-drop.js (bayArt), so the still and moving
// drops always match. Run: node og/bayarea/raindrop_scene.js   writes raindrop-bg.jpg, raindrop-big.jpg, tonight-bg.jpg, drop.png and assets/drop-bay.png
const {chromium}=require('playwright');const fs=require('fs');const R=require('path').join(__dirname,'../../');
const b64=f=>fs.readFileSync(R+f).toString('base64');
const CR='#efe2c4',BG='#0a2c4f',RAIN='#fff3d6',INK='#00284f';
// the sunset (Nick, Jan 1 2027): gold at the top, dusk behind the drop, navy by the time the words start. SUN for cards with a drop, SUN0 without one.
const SUN='linear-gradient(180deg,#e3a72f 0,#d9962a 200px,#b8693f 350px,#5b4459 500px,#1b3157 640px,#0a2c4f 760px)',SUN0='linear-gradient(180deg,#e3a72f 0,#dd9f2d 130px,#a2604a 240px,#57475a 340px,#1b3157 480px,#0a2c4f 600px)';
const rain=(keep)=>{let o='',sd=23;const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;
 for(let i=0;i<60;i++){const x=rnd()*1180,y=rnd()*1160,l=30+rnd()*40;if(x>20&&x<1060&&y>520)if(x>110&&x<985)continue;if(y<170&&x<500)continue;o+=`<line x1="${x}" y1="${y}" x2="${x-l*.28}" y2="${y+l}" stroke="${RAIN}" stroke-width="5" stroke-linecap="round" opacity=".28"/>`}return o};
const page=(drop,k,cy)=>`<style>@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}@font-face{font-family:B;src:url(data:font/ttf;base64,${b64('assets/BarlowCondensed-SemiBold.ttf')})}body{margin:0;background:${drop?SUN:SUN0};color:${CR};font-family:B}.a{position:absolute}.s{font-family:A}</style>
<svg class=a width=1080 height=1350>${rain()}</svg>${drop?`<svg class=a width=1080 height=1350><path d="M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z" transform="translate(${540-540*k} ${cy-176*k}) scale(${k})" fill="none" stroke="${BG}" stroke-width="${14/k}" stroke-linejoin="round"/></svg><img class=a src="${drop}" style="left:${540-246*k}px;top:${cy}px;width:${492*k}px">`:''}
<img class=a src="data:image/png;base64,${b64('logo_raindrop.png')}" style="left:72px;top:72px;width:76px"><div class="a s" style="left:166px;top:88px;font-size:36px;color:${INK}">RAIN OR SHOWS</div>
<div class="a s" style="left:72px;top:1226px;font-size:36px">GO SEE LIVE MUSIC!</div><div class=a style="right:72px;top:1232px;font-size:36px">rainorshows.com/bayarea</div>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350}});
 await p.setContent('<body></body>');await p.addScriptTag({content:fs.readFileSync(R+'assets/live-drop.js','utf8')});
 const drop=await p.evaluate(async()=>{const L=window.LiveDrop,A=L.art('bay',3);await A.wait;const c=document.createElement('canvas');c.width=1476;c.height=1974;const g=c.getContext('2d');g.scale(3,3);L.paint(g,'bay',492,658,{cx:.5,cy:.5,h:1,rain:0,clear:1},2,1,A);return c.toDataURL()});
 const small=async(w,out)=>{const u=await p.evaluate(async([d,w])=>{const i=new Image();i.src=d;await i.decode();const c=document.createElement('canvas');c.width=w;c.height=Math.round(w*658/492);const g=c.getContext('2d');g.imageSmoothingQuality='high';g.drawImage(i,0,0,c.width,c.height);return c.toDataURL()},[drop,w]);fs.writeFileSync(R+out,Buffer.from(u.split(',')[1],'base64'))};
 const shot=async(h,out)=>{await p.setContent(h);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:R+out,type:'jpeg',quality:93})};
 await small(496,'og/bayarea/drop.png');await small(248,'assets/drop-bay.png');
 await shot(page(drop,.56,140),'og/bayarea/raindrop-bg.jpg');await shot(page(drop,1,176),'og/bayarea/raindrop-big.jpg');await shot(page('',0,0),'og/bayarea/tonight-bg.jpg');
 await b.close()})();
