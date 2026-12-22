function makeScene(options) {
  const normal=[1,0,0,0,1,0,0,0,1];
  return DB.parts.filter(p=>options.single?p.id===options.single:p.level<=options.level)
    .map(p=>({id:p.id,k:p.k,c:p.color,scale:null,
      r:normal,t:[0,0,options.single?0:p.level*options.lift]}));
}
