/* ================= files and saved data =================
   The build puts two things in the page: DATA (every plane definition and the world) and either
   FILES (website: file name -> [checksum, size], fetched when needed) or EMBEDDED (download: file name -> contents). */
const EMBED=typeof EMBEDDED==='undefined'?null:EMBEDDED;
const b64=s=>{ const bin=atob(s), a=new Uint8Array(bin.length); for(let i=0;i<bin.length;i++) a[i]=bin.charCodeAt(i); return a; };
const fileUrl=name=>name+'?v='+FILES[name][0].replace(/\W/g,'').slice(0,12);      // a changed file gets a new address, so an old copy is never mixed in
const loading={want:0,got:0};
async function bytes(name){
  if(EMBED){ if(!EMBED[name]) throw new Error(name+' is not in this download.'); return b64(EMBED[name]); }
  if(!FILES[name]) throw new Error(name+' is not part of the game.');
  const [sum,size]=FILES[name]; loading.want+=size;
  for(let n=0;;n++) try{
    const r=await fetch(fileUrl(name),{integrity:'sha256-'+sum,cache:n?'reload':'default'});
    if(!r.ok) throw new Error(r.status);
    const a=new Uint8Array(await r.arrayBuffer()); loading.got+=size; return a;
  }catch(e){
    if(n>2) throw new Error(navigator.onLine===false?'no internet connection, and this part of the game is not saved on your device yet.':'part of the game could not be downloaded. Reload to try again.');
    await new Promise(r=>setTimeout(r,300*3**n));
  }
}
async function unz(name){
  if(typeof DecompressionStream==='undefined') throw new Error('This browser is too old. Update Safari, Chrome or Firefox and try again.');
  return new Response(new Blob([await bytes(name)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}
const readJson=async name=>JSON.parse(new TextDecoder().decode(await bytes(name)));
async function loadImg(name){
  const src=EMBED?'data:image/webp;base64,'+EMBED[name]:URL.createObjectURL(new Blob([await bytes(name)],{type:'image/webp'}));
  const im=new Image();
  await new Promise((res,rej)=>{ im.onload=res; im.onerror=()=>rej(new Error('Could not decode '+name)); im.src=src; });
  if(!EMBED) URL.revokeObjectURL(src);
  return im;
}

// Settings, best times and the last plane. Saved with a version number: an older save is brought up to date here,
// and one written by a newer version of the game is read but never overwritten. Without storage the game just forgets.
const saved={
  key:'flight-simulator', version:1, data:{}, locked:false,
  load(){
    try{
      const d=JSON.parse(localStorage.getItem(this.key)||'null');
      if(!d||typeof d!=='object'||!(d.version>=1)) return;
      this.locked=d.version>this.version; this.data=d;
    }catch(_){}
  },
  get(k,otherwise){ const v=this.data[k]; return typeof v===typeof otherwise ? v : otherwise; },
  set(k,v){
    if(this.data[k]===v) return; this.data[k]=v;
    if(!this.locked) try{ localStorage.setItem(this.key,JSON.stringify(Object.assign({},this.data,{version:this.version}))); }catch(_){}
  }
};
saved.load();
