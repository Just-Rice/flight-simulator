/* ================= hangar =================
   Where the player picks a plane and its colours. The plane stands on the apron of the first airfield and is drawn by the
   game itself, so it looks the same as in the air; only the camera is different. A flight that is paused stays as it was
   until another plane is really chosen. */
const SHOWROOM={field:'home',at:[150,190],heading:-35};
const FLEET=Object.keys(PLANES).filter(id=>!PLANES[id].draft&&!PLANES[id].enemy).sort((a,b)=>PLANES[a].order-PLANES[b].order);
const hangar={on:false, id:'', plane:null, turn:2.5, tilt:.2, zoom:1, touched:false, since:0, paint:0};
// how good each plane is at something, 0 to 1, and the number behind it
const STATS=[
  ['Top speed',t=>t.top,t=>t.top+' knots'],
  ['Climb',t=>t.climb,t=>t.climb.toLocaleString('en')+' ft/min'],
  ['Agility',t=>t.roll,t=>'Rolls '+t.roll+'° a second'],
  ['Short runways',t=>1/t.run,t=>'Needs '+t.run+' m']
];
const paintsOf=id=>PLANES[id].paints?PLANES[id].paints.list:[];
const paintOf=id=>{ const n=(saved.get('paints',{})[id])|0; return n>0&&n<paintsOf(id).length?n:0; };
// a colour from a plane file, which is light and not screen brightness, for the page
const cssOf=c=>'rgb('+c.map(v=>Math.round(255*Math.pow(clamp(v,0,1),1/2.2))).join()+')';

function openHangar(){
  Object.assign(hangar,{on:true,turn:2.5,tilt:.2,zoom:1,touched:false}); $('menu').classList.add('hidden'); $('hangar').classList.remove('hidden');
  browse(S.plane);
}
const takeAway=()=>{ const i=aircraft.indexOf(hangar.plane); if(i>0) aircraft.splice(i,1); hangar.plane=null; };
function closeHangar(){
  hangar.on=false; takeAway(); $('hangar').classList.add('hidden'); openMenu();
}
// look at a plane without choosing it
async function browse(id){
  const d=PLANES[id]; hangar.id=id; hangar.paint=paintOf(id);
  document.querySelectorAll('#hPicks button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.plane===id));
  $('hName').textContent=d.name; $('hAbout').textContent=d.about;
  $('hStats').replaceChildren(...STATS.map(([name,good,say])=>{
    const row=document.createElement('div'), most=Math.max(...FLEET.map(k=>good(PLANES[k].targets))), at=k=>Math.round(good(PLANES[k].targets)/most*100)+'%', mine=S.plane!==id;
    row.innerHTML='<span>'+name+'</span><b>'+say(d.targets)+'</b><div class="meter"><i style="width:'+at(id)+'"></i>'+(mine?'<em style="left:'+at(S.plane)+'"></em>':'')+'</div>'; return row; }));
  $('hMark').textContent=S.plane===id?'This is the plane you fly now.':'The white line is your '+S.def.name.toLowerCase()+'.';
  $('hList').replaceChildren(...d.checklist.map(t=>{ const li=document.createElement('li'); li.textContent=t; return li; }));
  $('hOwn').textContent=d.special?'Its own challenge: '+d.special.name+'. '+d.special.note+'.':''; $('hOwn').hidden=!d.special;
  swatches(); goLabel(); $('hCard').scrollTop=0;
  const say=t=>{ $('hNote').textContent=t; $('hNote').hidden=!t; };
  if(!MODELS[d.model]) say('Fetching the '+d.name.toLowerCase()+'…');
  try{ await loadModel(d.model); }catch(e){ if(hangar.id===id) say('It could not be downloaded. Check your connection.'); return; }
  if(!hangar.on||hangar.id!==id) return;
  say(''); takeAway();
  hangar.plane=place(newAircraft(id),SHOWROOM); hangar.plane.paint=hangar.paint; hangar.since=performance.now(); aircraft.push(hangar.plane);
}
function swatches(){
  const d=PLANES[hangar.id], list=paintsOf(hangar.id);
  $('hPaints').replaceChildren(...list.map(([name,c],i)=>{ const b=document.createElement('button'); b.style.background=cssOf(c||d.paints.key); b.title=name; b.setAttribute('aria-label',name); b.setAttribute('aria-pressed',i===hangar.paint);
    b.onclick=()=>{ hangar.paint=i; if(hangar.plane) hangar.plane.paint=i; saved.set('paints',Object.assign({},saved.get('paints',{}),{[hangar.id]:i})); if(S.plane===hangar.id) S.paint=i; swatches(); }; return b; }));
  $('hPaint').textContent=list.length?list[hangar.paint][0]:'';
}
const goLabel=()=>{ $('hGo').textContent=hangar.id===S.plane?'Keep this plane':'Fly this plane'; };
async function choosePlane(){
  const id=hangar.id, b=$('hGo'); if(b.disabled) return;
  if(id!==S.plane){
    b.disabled=true; b.textContent='One moment…';
    try{ await setPlane(id); }catch(_){ $('hNote').textContent='It could not be downloaded. Check your connection.'; $('hNote').hidden=false; return; }finally{ b.disabled=false; goLabel(); }
  }
  if(hangar.on) closeHangar();
}
// The camera walks around the plane. The picture is shifted so that the plane stands in the part of the screen the card leaves free
function hangarCamera(dt){
  const h=hangar, a=h.plane, f=fieldById(SHOWROOM.field), size=a?a.model.info.size:[11,3,8], R=Math.max(size[0],size[2])*.5, still=matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(!h.touched&&!still) h.turn+=dt*.16;
  if(a){       // the pilot tries the controls, once
    const t=(performance.now()-h.since)/1000, w=still?0:smooth(.4,.7,t)*(1-smooth(3.3,3.6,t)), s=(t-.5)*Math.PI*2; Object.assign(a.ctl,t<1.5?{roll:w*Math.sin(s),pitch:0,yaw:0}:t<2.5?{roll:0,pitch:w*Math.sin(s),yaw:0}:{roll:0,pitch:0,yaw:w*Math.sin(s)});
  }
  const r=$('hCard').getBoundingClientRect(), tall=r.width>W*.8, top=52, free=tall?[0,top,W,r.top]:[0,0,r.left,Hh], fw=Math.max(80,free[2]-free[0]), fh=Math.max(80,free[3]-free[1]);
  const target=[f.x+SHOWROOM.at[0],f.elev+size[1]*.48,f.z+SHOWROOM.at[1]], dist=R*3.7, c=Math.cos(h.tilt), out=[Math.sin(h.turn)*c,Math.sin(h.tilt),Math.cos(h.turn)*c];
  const eye=add(target,mul(out,dist)), fit=Math.min(fw/Hh,fh/Hh*1.9); eye[1]=Math.max(eye[1],f.elev+.7);
  view.shift=[((free[0]+free[2])/W-1),1-(free[1]+free[3])/Hh];
  return {eye,fwd:norm(sub(target,eye)),up:[0,1,0],fov:clamp(2*Math.atan(R*1.22/dist/fit/h.zoom),8*DEG,100*DEG)};
}
function bindHangar(){
  $('bHangar').onclick=e=>{ e.currentTarget.blur(); openHangar(); };
  $('hBack').onclick=()=>closeHangar(); $('hGo').onclick=e=>{ e.currentTarget.blur(); choosePlane(); };
  for(const id of FLEET){ const b=document.createElement('button'); b.dataset.plane=id; b.textContent=PLANES[id].name; b.onclick=()=>{ b.blur(); browse(id); }; $('hPicks').append(b); }
  // one finger or the mouse turns it, two fingers or the wheel bring it closer
  const v=$('hView'), at=new Map(); let gap=0;
  const spread=()=>{ const [a,b]=[...at.values()]; return Math.hypot(a[0]-b[0],a[1]-b[1]); };
  v.addEventListener('pointerdown',e=>{ at.set(e.pointerId,[e.clientX,e.clientY]); try{ v.setPointerCapture(e.pointerId); }catch(_){} if(at.size===2) gap=spread(); hangar.touched=true; });
  v.addEventListener('pointermove',e=>{ const was=at.get(e.pointerId); if(!was) return; at.set(e.pointerId,[e.clientX,e.clientY]);
    if(at.size===1){ hangar.turn-=(e.clientX-was[0])*.0085; hangar.tilt=clamp(hangar.tilt+(e.clientY-was[1])*.006,.02,1.2); }
    else if(at.size===2){ const g=spread(); hangar.zoom=clamp(hangar.zoom*g/Math.max(gap,1),.7,2.6); gap=g; } });
  for(const n of ['pointerup','pointercancel']) v.addEventListener(n,e=>at.delete(e.pointerId));
  v.addEventListener('wheel',e=>{ e.preventDefault(); hangar.touched=true; hangar.zoom=clamp(hangar.zoom*Math.exp(-e.deltaY*.0015),.7,2.6); },{passive:false});
}
// keys while the hangar is open; true if the key was for it
function hangarKey(code){
  if(!hangar.on) return false;
  const step=code==='ArrowRight'?1:code==='ArrowLeft'?-1:0;
  if(step) browse(FLEET[(FLEET.indexOf(hangar.id)+step+FLEET.length)%FLEET.length]);
  if(code==='Escape') closeHangar();
  return true;
}
