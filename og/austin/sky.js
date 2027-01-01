// Austin's sky for every still and moving picture: the site's burnt orange sunset with stars, no rain (Nick's pick, Jan 1 2027).
// Same colors as sky: in assets/live-drop.js. clear: [x0,y0,x1,y1] boxes (the words) that keep only faint stars.
const SKY=['#a04a12','#53290f','#21130b'];
const stars=(w,h,n,seed,clear=[])=>{let s=seed;const r=()=>(s=(s*16807)%2147483647)/2147483647,o=[];
 for(let i=0;i<n;i++){const x=r()*w,y=r()*h,q=r(),big=i%7===0,busy=clear.some(c=>x>c[0]&&x<c[2]&&y>c[1]&&y<c[3]);if(busy&&big)continue;
  o.push({x,y,big,r:(1.4+q*1.9)*(big?1.3:1),warm:i%5===0,a:(busy?.25:.35+r()*.6)*Math.min(1,.45+y/h),p:r()*6.28,k:1+i%2})}return o};
const glint=(x,y,L)=>`M${x} ${y-L}Q${x} ${y} ${x+L} ${y}Q${x} ${y} ${x} ${y+L}Q${x} ${y} ${x-L} ${y}Q${x} ${y} ${x} ${y-L}Z`;
const back=(w,h,id='sky')=>`<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">${SKY.map((c,i)=>`<stop offset="${i/2}" stop-color="${c}"/>`).join('')}</linearGradient></defs><rect width="${w}" height="${h}" fill="url(#${id})"/>`;
const svg=list=>list.map(t=>`<g fill="${t.warm?'#ffe2b0':'#fff'}" opacity="${t.a.toFixed(2)}"><circle cx="${t.x.toFixed(1)}" cy="${t.y.toFixed(1)}" r="${t.r.toFixed(1)}"/>${t.big?`<path d="${glint(+t.x.toFixed(1),+t.y.toFixed(1),8+t.r*3)}"/>`:''}</g>`).join('');
// a gap around the drop in the sky's own colors, so it shows only where the drop sits on the skyline and the water
const ring=(D,h,x,y,k)=>`<linearGradient id="ring" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="${-y/k}" y2="${(h-y)/k}">${SKY.map((c,i)=>`<stop offset="${i/2}" stop-color="${c}"/>`).join('')}</linearGradient><path transform="translate(${x} ${y}) scale(${k})" d="${D}" fill="none" stroke="url(#ring)" stroke-width="24" stroke-linejoin="round"/>`;
module.exports={SKY,stars,back,svg,ring};
