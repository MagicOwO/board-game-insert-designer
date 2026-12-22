function compile(opts){
 const objects=makeScene(opts),lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
 for(let o of objects){
   const geom=geo[o.k],r=o.r, sz=o.scale||[1,1,1],v=geom.v, out=new Float32Array(v.length);
   o.f=geom.f;o.pos=out;o.rgb=[0,2,4].map(i=>parseInt(o.c.slice(i,i+2),16));
   o.low=[1e4,1e4,1e4];o.high=[-1e4,-1e4,-1e4];
   for(let i=0;i<v.length;i+=3){
     const x=v[i]*sz[0],y=v[i+1]*sz[1],z=v[i+2]*sz[2];
     for(let j=0;j<3;j++){
       const t=out[i+j]=x*r[3*j]+y*r[3*j+1]+z*r[3*j+2]+o.t[j];
       if(t<o.low[j])o.low[j]=t;if(t>o.high[j])o.high[j]=t
     }
   }
   for(let j=0;j<3;j++){lo[j]=Math.min(lo[j],o.low[j]);hi[j]=Math.max(hi[j],o.high[j])}
   o.buf=new Float32Array(out.length)
 }
 return {objects,lo,hi,mid:lo.map((a,i)=>(a+hi[i])*.5)}
}
function lens(scene,yaw,elev){
 let a=yaw*RAD,b=elev*RAD,c=Math.cos(a),s=Math.sin(a),u=Math.sin(b),v=Math.cos(b);
 const R=[c,s,0,-s*u,c*u,-v,-s*v,c*v,u],m=scene.mid;
 let w=0,h=0,span=0;
 for(let o of scene.objects){
   const x=o.pos;
   for(let i=0;i<x.length;i+=3){
     let dx=x[i]-m[0],dy=x[i+1]-m[1],dz=x[i+2]-m[2];
     w=Math.max(w,Math.abs(c*dx+s*dy));h=Math.max(h,Math.abs(R[3]*dx+R[4]*dy-v*dz));span=Math.max(span,Math.abs(R[6]*dx+R[7]*dy+u*dz))
   }
 }
 return {R,w:2*w,h:2*h,span}
}
function fit(sc,W,H,yaw,elev){
 const v=lens(sc,yaw,elev);return Math.min(W/v.w,H/v.h)*.90
}
// Orthographic z-buffer. Every pixel stores the frontmost part for picking.
function render(sc,w,h,view,fast=false){
 const n=w*h, pixels=new Uint8ClampedArray(4*n),ids=new Uint16Array(n),dep=new Float32Array(n),shade=new Float32Array(n);
 const nx=new Float32Array(n),ny=new Float32Array(n);
 dep.fill(-1e6);
 const a=view.yaw*RAD,b=view.elev*RAD,c=Math.cos(a),s=Math.sin(a),u=Math.sin(b),v=Math.cos(b);
 const scale=view.zoom,xc=w*.5+(view.x||0),yc=h*.5+(view.y||0),m=sc.mid;
 for(let num=0;num<sc.objects.length;num++){
   const o=sc.objects[num],p=o.pos,g=o.buf,f=o.f;
   for(let i=0;i<p.length;i+=3){
     const x=(p[i]-m[0])*scale,y=(p[i+1]-m[1])*scale,z=(p[i+2]-m[2])*scale,r=-s*x+c*y;
     g[i]=xc+c*x+s*y;g[i+1]=yc+u*r-v*z;g[i+2]=v*r+u*z
   }
   for(let j=0;j<f.length;j+=3){
     const i=f[j]*3,k=f[j+1]*3,l=f[j+2]*3;
     const x=g[i],y=g[i+1],z=g[i+2],bx=g[k],by=g[k+1],ex=g[l],ey=g[l+1];
     const ax=bx-x,ay=by-y,dx=ex-x,dy=ey-y,det=ax*dy-ay*dx;
     if(det<=.000001)continue;
     const x0=Math.max(0,Math.ceil(Math.min(x,bx,ex))),x1=Math.min(w-1,Math.floor(Math.max(x,bx,ex)));
     const y0=Math.max(0,Math.ceil(Math.min(y,by,ey))),y1=Math.min(h-1,Math.floor(Math.max(y,by,ey)));
     if(x0>x1||y0>y1)continue;
     const az=g[k+2]-z,dz=g[l+2]-z,xx=ay*dz-dy*az,yy=dx*az-ax*dz;
     const len=1/Math.sqrt(xx*xx+yy*yy+det*det),X=xx*len,Y=yy*len,Z=det*len;
     const light=.58+.31*Math.max(0,-.53*X-.52*Y+.67*Z)+.21*Math.abs(-v*Y+u*Z)+.07*Math.max(0,.88*X-.4*Y+.1*Z);
     const zx=-xx/det,zy=-yy/det;
     for(let row=y0;row<=y1;row++){
       let t1=(x0-x)*dy-(row-y)*dx,t2=(row-y)*ax-(x0-x)*ay,D=z+zx*(x0-x)+zy*(row-y),ii=w*row+x0;
       for(let col=x0;col<=x1;col++,ii++,t1+=dy,t2-=ay,D+=zx){
         if(t1<-.00002||t2<-.00002||t1+t2>det+.00002||D<dep[ii])continue;
         ids[ii]=num+1;dep[ii]=D;shade[ii]=light;nx[ii]=X;ny[ii]=Y
       }
     }
   }
 }
 const step=Math.max(1,Math.round(Math.min(w,h)/860)), samples=[];
 for(let r of [2,5,12,25]){
   for(let j=0;j<8;j++){
     const u=Math.round(r*step*Math.cos(j*.785398)),v=Math.round(r*step*Math.sin(j*.785398));
     samples.push([v*w+u,u,v,1/(r*step)])
   }
 }
 const colors=sc.objects.map(t=>view.pick===t.id?[255,181,86]:t.rgb);
 for(let i=0,j=0;i<n;i++,j+=4){
   let id=ids[i];if(!id)continue;
   let factor=shade[i],edge=0,hilite=0;
   if(!fast){
     const d=dep[i],X=nx[i],Y=ny[i],Z=Math.sqrt(Math.max(0,1-X*X-Y*Y));
     let oc=0;
     for(let n=0;n<samples.length;n++){
       const [off,dx,dy,iv]=samples[n],o=i+off,dd=dep[o]-d;
       if(!ids[o]){if(n<8)edge+=.035;continue}
       if(n<8&&(ids[o]!=id||Math.abs(dd)>6*step||Math.abs(X-nx[o])+Math.abs(Y-ny[o])>.25)){
         if(dd<0)hilite+=.036;else edge+=.042
       }
       if(dd>0&&dd*iv<18){
         let occ=(X*dx+Y*dy+Z*dd)*iv;
         if(occ>.12)oc+=Math.min(1,occ*.68)/(1+dd*iv*.10)
       }
     }
     factor*=1-.035*oc-edge
   }
   const rgb=colors[id-1];
   pixels[j]=rgb[0]*factor+hilite*147;pixels[j+1]=rgb[1]*factor+hilite*142;pixels[j+2]=rgb[2]*factor+hilite*125;pixels[j+3]=255
 }
 return {pixels,ids,w,h}
}
