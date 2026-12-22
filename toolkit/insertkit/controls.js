(()=>{
const $=s=>document.getElementById(s);
const cv=document.querySelector('canvas'),ctx=cv.getContext('2d');
document.querySelector('h1').textContent=document.title=DB.title;
for (const p of DB.parts) $('part').appendChild(new Option(p.id,p.id));
const level=$('level'),lift=$('lift'),part=$('part');
const levels=[...new Set(DB.parts.map(p=>p.level))].sort((x,y)=>x-y);
level.max=level.value=levels.length-1;
lift.max=DB.spacing;
let sc,frame,drag=null,pending=false;
const view={yaw:-26,elev:42,zoom:1};
let zoom=1;
function draw(){
  pending=false;
  const ratio=Math.min(2,Math.sqrt(1400000/Math.max(1,cv.clientWidth*cv.clientHeight)));
  const w=cv.width=Math.max(1,Math.round(cv.clientWidth*ratio));
  const h=cv.height=Math.max(1,Math.round(cv.clientHeight*ratio));
  view.zoom=fit(sc,w,h,view.yaw,view.elev)*zoom;
  frame=render(sc,w,h,view,!!drag);
  const pixels=ctx.createImageData(w,h);pixels.data.set(frame.pixels);ctx.putImageData(pixels,0,0);
}
function request(){if(!pending){pending=true;requestAnimationFrame(draw)}}
function rebuild(){
  const index=Number(level.value);
  level.disabled=lift.disabled=!!part.value||levels.length===1;
  $('num').textContent=part.value?'—':(index+1)+' / '+levels.length;
  $('mm').textContent=part.value?'—':lift.value+' mm';
  sc=compile({level:levels[index],lift:+lift.value,single:part.value});
  $('size').textContent=sc.hi.map((n,i)=>+(n-sc.lo[i]).toFixed(2)).join(' × ')+' mm';
  zoom=1;request();
}
part.onchange=level.oninput=lift.oninput=rebuild;
function turn(x,y){view.yaw=x;view.elev=Math.max(-90,Math.min(90,y));request()}
function mag(k){zoom=Math.min(8,Math.max(.25,zoom*k));request()}
$('top').onclick=()=>turn(0,90);$('bottom').onclick=()=>turn(0,-90);
$('reset').onclick=()=>{level.value=level.max;lift.value=0;part.value='';turn(-26,42);rebuild()};
$('minus').onclick=()=>mag(.8);$('plus').onclick=()=>mag(1.25);
cv.onwheel=e=>{e.preventDefault();mag(Math.exp(-.001*e.deltaY))};
cv.onpointerdown=e=>{drag=[e.clientX,e.clientY];cv.setPointerCapture(e.pointerId)};
cv.onpointermove=e=>{if(drag){turn(view.yaw-(e.clientX-drag[0])*.4,view.elev+(e.clientY-drag[1])*.4);drag=[e.clientX,e.clientY]}};
cv.onpointerup=cv.onpointercancel=()=>{drag=null;request()};
cv.ondblclick=e=>{
  const r=cv.getBoundingClientRect(),x=Math.floor((e.clientX-r.left)*frame.w/r.width),y=Math.floor((e.clientY-r.top)*frame.h/r.height);
  part.value=sc.objects[frame.ids[x+y*frame.w]-1]?.id||'';rebuild();
};
cv.onkeydown=e=>{if(e.key.startsWith('Arrow')){
  e.preventDefault();turn(view.yaw+10*((e.key==='ArrowRight')-(e.key==='ArrowLeft')),view.elev+10*((e.key==='ArrowUp')-(e.key==='ArrowDown')));
}};
window.addEventListener('resize',request);rebuild()
})();
