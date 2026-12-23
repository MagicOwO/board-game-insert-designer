(()=>{
'use strict';
const $=s=>document.getElementById(s),stage=$('stage'),canvas=$('view'),ctx=canvas.getContext('2d',{alpha:true});
const opts={mode:DB.start,key:Object.keys(DB.parts)[0]};
let scene,frame,zoom=1,yaw=-10,elev=60,panX=0,panY=0,fitZoom=1,selected='',waiting=false,settle=null;
const modesBtns=Array.from(document.querySelectorAll('button[data-mode]'));
const tags=DB.tags;
const mark=(el,on)=>el.setAttribute('aria-pressed',String(on));
const viewSize=()=>[Math.max(64,stage.clientWidth),Math.max(64,stage.clientHeight)];
const partMode=()=>opts.mode==='part';
const camera=()=>partMode()&&DB.parts[opts.key].angle||sceneSpec(opts).angle;
const txt=(key,fallback)=>DB.text[key]??fallback;
const mobileFocus=()=>{if(innerWidth<=900)document.querySelector('.viewport').scrollIntoView({block:'start'})};
function partInfo(){
 const k=opts.key,p=DB.parts[k],qty=p.qty,qtyLabel=qty+(qty===1?' pc':' pcs');
 $('parts').value=k;
 $('objectName').textContent=(selected?selected+' ':'')+p.name;
 const role=DB.instances[selected]?.role;
 $('partText').textContent=[role||p.hint,p.size+' mm',p.notes].filter(Boolean).join('. ');
 $('printHint').textContent=[p.printing,p.sample?'Optional':qtyLabel].filter(Boolean).join(' / ');
 $('get').hidden=!Object.hasOwn(DB.files,k);
 if(Object.hasOwn(DB.files,k))$('get').href=DB.files[k];
 if(partMode()){
    $('sceneName').textContent=p.name;
    $('measure').textContent=p.size+' mm';
    $('metric').textContent=txt('volume','Solid volume ')+p.vol+' cm³ · '+(p.sample?'Sample':'Qty '+qtyLabel);
 }
 $('one').textContent=partMode()?txt('all','Show all parts'):txt('isolate','Isolate part');
}
function stepbutton(text,lit,fn){
 const b=document.createElement('button');b.textContent=text;mark(b,lit);b.onclick=fn;$('path').appendChild(b)
}
function panel(){
 const mode=opts.mode,v=DB.views[mode],s=sceneSpec(opts);
 const nodes=partMode()?[{k:opts.key}]:s.nodes;
 const hasContents=nodes.some(n=>(n.children??DB.parts[n.k]?.children)?.length);
 modesBtns.forEach(b=>mark(b,b.dataset.mode===mode));
 $('serial').textContent=String(Object.keys(DB.views).indexOf(mode)+1).padStart(2,'0')+' / '+mode.toUpperCase();
 $('sceneName').textContent=s.title||v.label;
 $('summary').textContent=s.summary;
 $('measure').textContent=s.measure;
 $('measure').parentElement && ($('measure').parentElement.hidden=!(s.measure||s.detail||s.steps||partMode()));
 $('metric').textContent=s.detail;
 $('loaded').checked=opts.loaded;
 $('boards').checked=opts.boards;
 $('extra').checked=opts.extra;
 $('region').checked=opts.region;
 $('regionbox').hidden=!nodes.some(n=>n.marker);
 $('loadbox').hidden=!hasContents||!!s.hideContents;
 $('extrabox').hidden=!nodes.some(n=>n.highlight);
 $('namebox').hidden=partMode()||s.hideLabels;
 $('paperbox').hidden=!nodes.some(n=>n.board)||!nodes.some(n=>!n.board);
 $('framebox').hidden=!(s.outline&&DB.box);
 $('sliderbox').hidden=!(s.max||s.steps)||(s.requiresLoad&&!opts.loaded);
 $('how').hidden=!hasContents||!$('sliderbox').hidden;
 $('how').textContent=opts.loaded?txt('loaded','Illustrative contents'):txt('empty','Colors identify parts');
 $('path').hidden=!s.steps&&v.variants.length===1;
 $('path').replaceChildren();
 v.variants.forEach((q,i)=>{
   if(v.variants.length>1)stepbutton(q.choice||q.title,i===opts.variant,()=>navigate(mode,null,i));
 });
 if(s.steps){
   const stage=s.steps[opts.layer];
   const items=s.nodes.filter(n=>!n.board);
   $('summary').textContent=stage.summary;
   $('metric').textContent=txt('step','Step ')+(opts.layer+1)+' / '+s.steps.length+' · '+
      items.filter(a=>a.layer<=stage.level).length+' / '+items.length+txt('placed',' parts in place.');
   s.steps.forEach((q,i)=>stepbutton((i+1)+' '+q.label,i===opts.layer,()=>{opts.layer=i;selected='';rebuild()}));
 }
 if(s.requiresLoad&&!opts.loaded)$('metric').textContent=txt('require','Enable Contents to simulate removal.');
 if(s.ranges){
   const row=s.ranges.find(q=>q.until>opts.lift);
   if(row)$('metric').textContent=row.detail.replace('{remaining}',(row.until-opts.lift).toFixed(1));
 }
 const slider=$('slider');
 slider.max=s.steps?s.steps.length-1:s.max||0;
 slider.step=s.steps?1:s.step||0.1;
 slider.value=s.steps?opts.layer:opts.lift;
 $('level').textContent=s.steps?s.steps[opts.layer].label:(s.verb||'Gap')+' '+Number(opts.lift.toFixed(2))+' '+(s.unit||'mm');
 partInfo()
}
function wire(w,h,v){
 const svg=$('wire');
 if($('framebox').hidden||!$('outline').checked){svg.replaceChildren();return}
 const R=lens(scene,v.yaw,v.elev).R;
 const points=Array.from({length:8},(_,i)=>{
   const a=[i&1?DB.box[0]:0,i&2?DB.box[1]:0,i&4?DB.box[2]:0].map((n,j)=>(n-scene.mid[j])*v.zoom);
   return [0,1].map(k=>[w/2+v.x,h/2+v.y][k]+a[0]*R[k*3]+a[1]*R[k*3+1]+a[2]*R[k*3+2])
 });
 svg.setAttribute('viewBox','0 0 '+w+' '+h);
 let d='';
 points.forEach((p,i)=>{for(const j of [1,2,4])if(!(i&j))d+='M'+p.join(' ')+'L'+points[i+j].join(' ')});
 svg.innerHTML='<path d="'+d+'" fill="none" stroke="#344b48" opacity=".56" vector-effect="non-scaling-stroke" stroke-dasharray="5 5"/>'
}
$('outline').onchange=()=>queue();
function labelParts(w,h){
 const panel=$('labels');panel.replaceChildren();
 if(!$('showlabels').checked || $('namebox').hidden)return;
 const map=new Map(),arr=scene.objects.map(o=>{
   if(!map.has(o.id))map.set(o.id,{id:o.id,x:0,y:0,n:0});
   return map.get(o.id)
 });
 for(let y=1;y<frame.h;y+=4)for(let x=1;x<frame.w;x+=4){
    const a=arr[frame.ids[y*frame.w+x]-1];if(!a)continue;
    a.x+=x;a.y+=y;a.n++
 }
 const occupied=[];
 for(const a of [...map.values()].sort((a,b)=>b.n-a.n)){
   const x=a.x/a.n*w/frame.w,y=a.y/a.n*h/frame.h;
   if(a.n*16*w*h/(frame.w*frame.h)<410||x<22||x>w-22||y<14||y>h-24)continue;
   const tag=Object.hasOwn(tags,a.id)?tags[a.id]:a.id,width=tag.length*3.7+8;
   if(occupied.some(([u,v,r])=>Math.abs(x-u)<width+r+2&&Math.abs(y-v)<24))continue;
   if(x<width||x>w-width)continue;const el=document.createElement('span');el.textContent=tag;el.style.left=x+'px';el.style.top=y+'px';
   panel.appendChild(el);occupied.push([x,y,width])
 }
}
$('showlabels').onchange=()=>labelParts(...viewSize());
function draw(fast){
 const [cw,ch]=viewSize(),ratio=fast?Math.min(.94,Math.sqrt(370000/(cw*ch))):Math.min(2,Math.sqrt(1900000/(cw*ch)));
 const w=Math.round(cw*ratio),h=Math.round(ch*ratio);
 const v={yaw,elev,zoom:fitZoom*zoom*ratio,x:panX*ratio,y:panY*ratio,pick:selected};
 frame=render(scene,w,h,v,fast);
 if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
 const img=ctx.createImageData(w,h);img.data.set(frame.pixels);ctx.putImageData(img,0,0);
 wire(w,h,v);labelParts(cw,ch);
 $('scale').textContent=Math.round(zoom*100)+'%';$('poster').hidden=true;
}
function queue(){
 clearTimeout(settle);
 if(!waiting){
   waiting=true;requestAnimationFrame(()=>{waiting=false;draw(true)})
 }
 settle=setTimeout(()=>{if(!waiting)draw(false)},165)
}
function center(){
 const [w,h]=viewSize();fitZoom=fit(scene,w,h,yaw,elev);
 panX=panY=0;zoom=1;queue()
}
function orient(a,b){yaw=a;elev=b;center()}
function rebuild(focus=true){
 scene=compile(opts);panel();if(focus)center();else queue()
}
function navigate(mode,key,variant=0){
 const view=DB.views[mode];
 const spec=view.variants[variant];
 opts.mode=mode;opts.variant=variant;selected='';
 opts.key=key||spec.key;
 opts.loaded=!!spec.loaded;
 opts.boards=true;opts.extra=true;opts.region=false;
 opts.layer=0;opts.lift=spec.initial||0;
 if(history.replaceState){
   const suffix=partMode()?opts.key:spec.slug||(variant?String(variant+1):'');
   try{history.replaceState(null,"","#"+mode+(suffix?"-"+encodeURIComponent(suffix):""))}catch(_){}
 }
 [yaw,elev]=camera();rebuild()
}
for(const [k,p] of Object.entries(DB.parts)){
 const option=document.createElement('option');option.value=k;option.textContent=p.name===k?k:p.name+' · '+k;
 $('parts').appendChild(option)
}
for(const [k,t,col] of DB.chips){
 const b=document.createElement('button'),i=document.createElement('i');
 i.style.background='#'+(col||DB.parts[k].color);b.title=t;b.appendChild(i);b.append(t);
 b.onclick=()=>{navigate('part',k);mobileFocus()};$('chips').appendChild(b)
}
modesBtns.forEach(b=>b.onclick=()=>navigate(b.dataset.mode, b.dataset.mode==='part'?opts.key:null));
$('parts').onchange=e=>{navigate('part',e.target.value);mobileFocus()};
$('one').onclick=()=>{partMode()?navigate(DB.fallback):navigate('part',opts.key);mobileFocus()};
$('slider').oninput=e=>{
 if(sceneSpec(opts).steps)opts.layer=Number(e.target.value);else opts.lift=Number(e.target.value);
 selected='';rebuild()
};
for(const prop of ['loaded','boards','extra','region'])$(prop).onchange=e=>{
 opts[prop]=e.target.checked;selected='';rebuild()
};
$('home').onclick=()=>{selected='';partInfo();orient(...camera())};
$('up').onclick=()=>orient(0,90);$('front').onclick=()=>orient(0,0);
$('bottom').onclick=()=>orient(0,-90);$('turn').onclick=()=>orient(yaw+90,elev);
$('fit').onclick=center;
function mag(f,x=0,y=0){
 const next=Math.max(.23,Math.min(12,zoom*f));f=next/zoom;
 panX=x+(panX-x)*f;panY=y+(panY-y)*f;zoom=next;queue()
}
$('plus').onclick=()=>mag(1.24);$('minus').onclick=()=>mag(1/1.24);
canvas.addEventListener('wheel',e=>{
 e.preventDefault();const r=canvas.getBoundingClientRect();
 mag(Math.exp(-Math.max(-300,Math.min(300,e.deltaY*(e.deltaMode?20:1)))*.0015),e.clientX-r.left-r.width/2,e.clientY-r.top-r.height/2)
},{passive:false});
canvas.oncontextmenu=e=>e.preventDefault();
const pts=new Map();let moved=0,pan=false;
function pick(e){
 if(!frame)return null;
 const r=canvas.getBoundingClientRect();
 const u=Math.floor(frame.w*(e.clientX-r.left)/r.width),v=Math.floor(frame.h*(e.clientY-r.top)/r.height);
 return scene.objects[frame.ids[u+v*frame.w]-1]
}
canvas.onpointerdown=e=>{
 canvas.setPointerCapture(e.pointerId);pts.set(e.pointerId,[e.clientX,e.clientY]);moved=pts.size>1?20:0;pan=e.button!=0||e.shiftKey
};
canvas.onpointermove=e=>{
 if(!pts.has(e.pointerId))return;
 let [x,y]=pts.get(e.pointerId),dx=e.clientX-x,dy=e.clientY-y;
 moved+=Math.hypot(dx,dy);
 if(pts.size==2){
   const q=[...pts.entries()].find(([i])=>i!=e.pointerId)[1];
   mag(Math.hypot(e.clientX-q[0],e.clientY-q[1])/Math.max(1,Math.hypot(x-q[0],y-q[1])));
   panX+=dx*.5;panY+=dy*.5
 }else if(pan){panX+=dx;panY+=dy}
 else{yaw-=dx*.38;elev=Math.min(90,Math.max(-90,elev+dy*.34))}
 pts.set(e.pointerId,[e.clientX,e.clientY]);queue()
};
canvas.onpointerup=e=>{
 pts.delete(e.pointerId);if(moved>4||pan)return;
 const obj=pick(e);selected='';
 if(obj&&Object.hasOwn(DB.parts,obj.owner)){
   if(!partMode())selected=obj.id;
   if(!partMode())opts.key=obj.owner
 }
 partInfo();queue()
};
canvas.onpointercancel=e=>pts.delete(e.pointerId);
canvas.ondblclick=e=>{
 const obj=pick(e);if(obj&&Object.hasOwn(DB.parts,obj.owner))navigate('part',obj.owner);else navigate(DB.fallback)
};
canvas.onkeydown=e=>{
 const key=e.key;
 if(key=='ArrowLeft')yaw-=10;else if(key=='ArrowRight')yaw+=10;
 else if(key=='ArrowUp')elev=Math.min(90,elev+10);else if(key=='ArrowDown')elev=Math.max(-90,elev-10);
 else if(key=='+'||key=='=')mag(1.2);else if(key=='-')mag(1/1.2);
 else if(key=='Escape')navigate(DB.fallback);else if(key=='0')center();else return;
 e.preventDefault();queue()
};
window.addEventListener('resize',center);
if(window.ResizeObserver)new ResizeObserver(center).observe(stage);

function deepLink(){
 if(['#more','#top'].includes(location.hash)&&scene)return;
 const [,id='',raw='']=location.hash.match(/^#([a-zA-Z0-9_]+)(?:-(.*))?$/)||[];
 let slug='';
 try{slug=decodeURIComponent(raw)}catch(_){}
 const mode=Object.hasOwn(DB.views,id)?id:DB.start;
 const variant=DB.views[mode].variants.findIndex((v,i)=>slug===(v.slug||String(i+1)));
 const key=mode==='part'&&Object.hasOwn(DB.parts,slug)?slug:null;
 navigate(mode,key,Math.max(0,variant))
}
window.addEventListener('hashchange',deepLink);
deepLink()
})();
