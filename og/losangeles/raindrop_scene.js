// Los Angeles raindrop pictures: palms, the sun and downtown, drawn by assets/live-drop.js (losangelesArt), so the still and moving
// drops always match. Run: node og/losangeles/raindrop_scene.js   writes raindrop-bg.jpg, raindrop-big.jpg, tonight-bg.jpg, drop.png and assets/drop-lax.png
const {chromium}=require('playwright');const fs=require('fs');const R=require('path').join(__dirname,'../../');
const b64=f=>fs.readFileSync(R+f).toString('base64');
const CR='#efe2c4',BG='#170f33',SKY='linear-gradient(180deg,#d4568c 0,#a8428a 300px,#64317d 640px,#321f5c 960px,#170f33 1350px)',RAIN='#dbeaf3',INK=CR;
// stars, not rain: they stay clear of the drop and the words
const rain=top=>{let o='',sd=23;const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;
 for(let i=0;i<150;i++){const x=rnd()*1080,y=rnd()*1190,b=rnd(),c=i%5?'#fff':'#ffe2b0';if((y<190&&x<620)||(y>top&&x>60&&x<1020))continue;const L=i%9?0:12+b*16;
  o+=L?`<path d="M${x} ${y-L}Q${x} ${y} ${x+L} ${y}Q${x} ${y} ${x} ${y+L}Q${x} ${y} ${x-L} ${y}Q${x} ${y} ${x} ${y-L}Z" fill="${c}" opacity="${.6+b*.4}"/>`:`<circle cx="${x}" cy="${y}" r="${1.6+b*2.6}" fill="${c}" opacity="${.35+b*.6}"/>`}return o};
const page=(drop,k,cy)=>`<style>@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}@font-face{font-family:B;src:url(data:font/ttf;base64,${b64('assets/BarlowCondensed-SemiBold.ttf')})}body{margin:0;background:${SKY};color:${CR};font-family:B}.a{position:absolute}.s{font-family:A}</style>
<svg class=a width=1080 height=1350>${rain(k==1?830:505)}</svg>${drop?`<svg class=a width=1080 height=1350><path d="M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z" transform="translate(${540-540*k} ${cy-176*k}) scale(${k})" fill="none" stroke="none" stroke-width="${14/k}" stroke-linejoin="round"/></svg><img class=a src="${drop}" style="left:${540-246*k}px;top:${cy}px;width:${492*k}px">`:''}
<img class=a src="data:image/png;base64,${b64('logo_raindrop.png')}" style="left:72px;top:72px;width:76px"><div class="a s" style="left:166px;top:88px;font-size:36px;color:${INK}">RAIN OR SHOWS</div>
<div class="a s" style="left:72px;top:1226px;font-size:36px">GO SEE LIVE MUSIC!</div><div class=a style="right:72px;top:1232px;font-size:36px">rainorshows.com/losangeles</div>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350}});
 await p.setContent('<body></body>');await p.addScriptTag({content:fs.readFileSync(R+'assets/live-drop.js','utf8')});
 const drop=await p.evaluate(async()=>{const L=window.LiveDrop,A=L.art('lax',3);await A.wait;const c=document.createElement('canvas');c.width=1476;c.height=1974;const g=c.getContext('2d');g.scale(3,3);L.paint(g,'lax',492,658,{cx:.5,cy:.5,h:1,rain:0,clear:1},2,1,A);return c.toDataURL()});
 const small=async(w,out)=>{const u=await p.evaluate(async([d,w])=>{const i=new Image();i.src=d;await i.decode();const c=document.createElement('canvas');c.width=w;c.height=Math.round(w*658/492);const g=c.getContext('2d');g.imageSmoothingQuality='high';g.drawImage(i,0,0,c.width,c.height);return c.toDataURL()},[drop,w]);fs.writeFileSync(R+out,Buffer.from(u.split(',')[1],'base64'))};
 const shot=async(h,out)=>{await p.setContent(h);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:R+out,type:'jpeg',quality:93})};
 await small(496,'og/losangeles/drop.png');await small(248,'assets/drop-lax.png');
 await shot(page(drop,.56,140),'og/losangeles/raindrop-bg.jpg');await shot(page(drop,1,176),'og/losangeles/raindrop-big.jpg');await shot(page('',0,0),'og/losangeles/tonight-bg.jpg');
 await b.close()})();
