/* Local, dependency-free orthographic CAD viewer. Geometry is the actual triangle mesh.
   All working coordinates in mm, x right, y toward the observer, z up. */
const I=[1,0,0,0,1,0,0,0,1], RAD=Math.PI/180;
function decode(s,T){
 const chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/',lut=new Uint8Array(128);
 for(let i=0;i<64;i++)lut[chars.charCodeAt(i)]=i;
 const b=new Uint8Array(s.length/4*3-(s.endsWith('==')?2:s.endsWith('=')?1:0));
 for(let j=0,i=0;i<s.length;i+=4){
  let v=(lut[s.charCodeAt(i)]<<18)|(lut[s.charCodeAt(i+1)]<<12)|(lut[s.charCodeAt(i+2)]<<6)|lut[s.charCodeAt(i+3)];
  b[j++]=v>>16;b[j++]=v>>8;b[j++]=v;
 }
 return new T(b.buffer)
}
const geo={};
for(const [k,p] of Object.entries(DB.meshes)){
 geo[k]={v:decode(p[0],Float32Array),f:decode(p[1],Uint16Array)}
}
