// Denver's light snow for every still picture, in place of rain (Nick's pick, Jan 1 2027). clear: [x0,y0,x1,y1] boxes (the words) that stay empty.
// k scales the flakes. The moving snow is in assets/live-drop.js and assets/page-snow.js.
module.exports=(w,h,n,seed,clear=[],k=1)=>{let s=seed,o='';const r=()=>(s=(s*16807)%2147483647)/2147483647;
 for(let i=0;i<n;i++){const x=r()*w,y=r()*h,z=r();if(clear.some(c=>x>c[0]&&x<c[2]&&y>c[1]&&y<c[3]))continue;
  o+=`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${((2.2+z*4.6)*k).toFixed(1)}" fill="#fff" opacity="${(.35+z*.5).toFixed(2)}"/>`}return o};
