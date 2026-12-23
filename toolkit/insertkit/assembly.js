/* Compose local meshes, attached contents and optional world-space motion.
   Each scene compilation starts from immutable packed transforms. */
function transformVector(r, v) {
  return [0,1,2].map(i=>r[3*i]*v[0]+r[3*i+1]*v[1]+r[3*i+2]*v[2]);
}
function multiply(a,b) {
  return I.map((_,i)=>{
    const row=i-i%3,col=i%3;
    return a[row]*b[col]+a[row+1]*b[col+3]+a[row+2]*b[col+6];
  });
}
function movePose(row, n, value) {
  if (!value) return;
  const add=v=>row.t=row.t.map((x,i)=>x+value*v[i]);
  if (n.travel) add(n.travel);
  const m=n.motion;
  if (!m) return;
  if (m.type==='translate') return add(m.axis);
  const [x,y,z]=m.axis, a=value*RAD, c=Math.cos(a),s=Math.sin(a),u=1-c;
  const r=[c+x*x*u,x*y*u-z*s,x*z*u+y*s, y*x*u+z*s,c+y*y*u,y*z*u-x*s,
           z*x*u-y*s,z*y*u+x*s,c+z*z*u];
  row.r=multiply(r,row.r);
  row.t=transformVector(r,row.t.map((v,i)=>v-m.pivot[i])).map((v,i)=>v+m.pivot[i]);
}
function sceneSpec(o) {
  const views=DB.views[o.mode||DB.start].variants;
  return views[o.variant??0];
}
function makeScene(o) {
  const spec=sceneSpec(o), result=[];
  const nodes=o.mode==='part'?[{k:o.key,id:o.key,t:[0,0,0]}]:spec.nodes;
  const step=spec.steps?.[o.layer??0];
  const lift=o.lift??spec.initial??0;
  for(const n of nodes) {
    if(step && n.layer>step.level || n.board && o.boards===false && nodes.some(q=>!q.board&&(!step||q.layer<=step.level)) ||
       n.highlight && o.extra===false || o.region && !n.marker) continue;
    const p=DB.parts[n.k], id=n.id, owner=n.owner??n.k;
    const row={id,k:n.k,t:n.t,r:n.r||I,c:n.c||p?.color||'ac936e',scale:n.scale||null,owner};
    movePose(row,n,lift);
    result.push(row);
    if(!(o.loaded??spec.loaded))continue;
    for(const child of n.children??p?.children??[]) {
      const t=transformVector(row.r,child.t).map((v,i)=>row.t[i]+v);
      const item={id,k:child.k,t,c:child.c||DB.parts[child.k]?.color||row.c,
        r:child.r?multiply(row.r,child.r):row.r,scale:child.scale||null,owner};
      movePose(item,child,lift);
      result.push(item);
    }
  }
  if(!result.length)throw Error("No visible objects in this scene");
  return result;
}
