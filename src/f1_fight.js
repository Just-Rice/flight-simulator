/* ================= what a fight shows, and its menu ================= */
const RED='#ff5a4f', FRIEND='#6fc3ff', SIGHT='#e8fff0';
const nameOf=b=>b.item?b.item==='balloon'?'Balloon':'Target boat':b.name||b.def.name;
const marked=b=>{ const m=rules.marks; return b.item?m!=='none':m==='always'||m==='near'&&len(sub(b.pos,S.pos))<1500; };
// out of ammunition or badly hit: time to land on the ship, or at the field
const needsHome=()=>fight.on&&!S.onGround&&(worst(S)>.6||S.def.arms&&S.rounds<=0);
// coming down to land in the middle of a fight, so the gates and the landing advice should show
const comingHome=ap=>ap&&ap.dist<3500&&(rules.handling!=='level'&&S.def.retract?!S.gearUp:needsHome()||fight.over||!fight.foes().length||shown(S)*KT<S.def.speeds.approachFast+12&&S.vel[1]<0);

function ringAt(x,y,r,col,w=2){ ctx.beginPath(); ctx.arc(x,y,r,0,7); ctx.strokeStyle='rgba(0,0,0,.55)'; ctx.lineWidth=w+2.5; ctx.stroke(); ctx.strokeStyle=col; ctx.lineWidth=w; ctx.stroke(); }
function dotAt(x,y,r,col){ ctx.beginPath(); ctx.arc(x,y,r+1.3,0,7); ctx.fillStyle='rgba(0,0,0,.55)'; ctx.fill(); ctx.beginPath(); ctx.arc(x,y,r,0,7); ctx.fillStyle=col; ctx.fill(); }
function wordAt(x,y,t,col,size=13){ ctx.font='800 '+size+'px -apple-system,Segoe UI,Roboto,sans-serif'; ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.lineWidth=3.5; ctx.strokeStyle='rgba(0,0,0,.6)'; ctx.lineJoin='round'; ctx.strokeText(t,x,y); ctx.fillStyle=col; ctx.fillText(t,x,y); }
// an arrow on a wide ring round the middle, towards something outside the view
function edgeArrow(p,col,size,label){
  const [sx,sy,w]=project(p); let dx=sx-W/2, dy=sy-Hh/2; if(w<0){ dx=-dx; dy=-dy; if(Math.abs(dx)<W*.1) dx=W*(dx<0?-.5:.5); }
  const a=Math.atan2(dy,dx), x=W/2+Math.cos(a)*Math.min(W*(document.body.classList.contains('touching')&&W<1000?.17:.28),300), y=Hh*.47+Math.sin(a)*Math.min(Hh*.2,190);
  ctx.save(); ctx.translate(x,y); ctx.rotate(a); ctx.beginPath(); ctx.moveTo(size,0); ctx.lineTo(-size*.7,-size*.8); ctx.lineTo(-size*.25,0); ctx.lineTo(-size*.7,size*.8); ctx.closePath(); ctx.fillStyle=col; ctx.strokeStyle='rgba(0,0,0,.6)'; ctx.lineWidth=2; ctx.stroke(); ctx.fill(); ctx.restore();
  if(label) wordAt(x-Math.cos(a)*(size+16),y-Math.sin(a)*(size+12),label,col);
}
const inView=(q,m=24)=>q[2]>0&&q[0]>m&&q[0]<W-m&&q[1]>m&&q[1]<Hh-m;
function fightMarks(at){
  const t=fight.target, mark=t&&marked(t), chase=cam.mode!==2;
  for(const b of aircraft){
    if(b===S||b===hangar.plane||!shootable(b)||b===t&&mark) continue; const ours=b.team===0; if(!ours&&!marked(b)||ours&&rules.marks==='none') continue;
    const q=project(add(b.pos,[0,b.model.size*.45,0])), d=len(sub(b.pos,S.pos)); if(inView(q,8)){ const y=q[1]-9, c=ours?FRIEND:RED; ctx.beginPath(); ctx.moveTo(q[0],y); ctx.lineTo(q[0]-6,y-10); ctx.lineTo(q[0]+6,y-10); ctx.closePath(); ctx.fillStyle=c; ctx.strokeStyle='rgba(0,0,0,.55)'; ctx.lineWidth=2; ctx.stroke(); ctx.fill(); if(ours&&d<700) wordAt(q[0],y-19,'Wingman',c,11); }
    else if(!ours&&chase) edgeArrow(b.pos,RED,9);
  }
  if(mark){
    const d=len(sub(t.pos,S.pos)), q=project(t.pos), col=t.item?'#ffd23f':RED;
    if(inView(q)){ const r=clamp((t.item?t.r*2.4:t.model.size)*Hh/2/Math.tan(view.fov/2)/Math.max(d,1)*.62,13,90), k=r*.45; ctx.beginPath(); for(const [u,v] of [[-1,-1],[1,-1],[1,1],[-1,1]]){ ctx.moveTo(q[0]+u*r,q[1]+v*(r-k)); ctx.lineTo(q[0]+u*r,q[1]+v*r); ctx.lineTo(q[0]+u*(r-k),q[1]+v*r); } ctx.strokeStyle='rgba(0,0,0,.55)'; ctx.lineWidth=4.5; ctx.stroke(); ctx.strokeStyle=col; ctx.lineWidth=2.2; ctx.stroke(); wordAt(q[0],q[1]+r+13,nameOf(t)+' '+km(d),col); }
    else if(chase) edgeArrow(t.pos,col,15,km(d));
  }
  if(!chase||S.onGround||!S.def.arms) return;
  // the gunsight stands where the bullets go; the lead marker where it has to be to hit
  const far=GUN.meet, q=project(add(S.pos,qRot(S.q,[0,0,-far]))); if(q[2]<0) return;
  let on=false;
  if(rules.aim!=='none'&&t&&(t.item?t.item!=='patrolboat':true)){ const l=leadOn(S,t.pos,t.vel||calm), d=len(l.to); if(d<1000){ const p=project(add(S.pos,mul(norm(l.to),far))); on=angleTo(norm(l.to),at.f)<Math.max(.9*DEG,Math.atan((t.item?t.r:t.model.size*.3)/d))&&d<520; if(inView(p,6)){ ctx.setLineDash([3,4]); ctx.beginPath(); ctx.moveTo(q[0],q[1]); ctx.lineTo(p[0],p[1]); ctx.strokeStyle='rgba(255,255,255,.35)'; ctx.lineWidth=1.5; ctx.stroke(); ctx.setLineDash([]); ringAt(p[0],p[1],on?12:9,on?'#4ce08f':'#ffd23f',2.6); } } }
  ringAt(q[0],q[1],19,on?'#4ce08f':SIGHT,1.8); dotAt(q[0],q[1],2,on?'#4ce08f':SIGHT);
  if(S.time-S.hitAt<.16){ ctx.beginPath(); for(const [u,v] of [[-1,-1],[1,-1],[1,1],[-1,1]]){ ctx.moveTo(q[0]+u*9,q[1]+v*9); ctx.lineTo(q[0]+u*17,q[1]+v*17); } ctx.strokeStyle='rgba(0,0,0,.6)'; ctx.lineWidth=5.5; ctx.stroke(); ctx.strokeStyle='#fff'; ctx.lineWidth=3; ctx.stroke(); }
  // hit from there
  if(S.foe&&S.time-S.alarm<1&&S.foe.pos){ const d=qRot(qConj(S.q),sub(S.foe.pos,S.pos)), a=Math.atan2(d[0],-d[2])-Math.PI/2; ctx.beginPath(); ctx.arc(W/2,Hh*.47,Math.min(W*.2,Hh*.24),a-.35,a+.35); ctx.strokeStyle='rgba(255,70,55,'+(1-(S.time-S.alarm)).toFixed(2)+')'; ctx.lineWidth=9; ctx.stroke(); }
}
// the lines under the map: what is left to do, what is left to shoot, and what is broken
function fightLines(){
  const f=fight, out=[], left=f.foes().length;
  if(f.kind==='targets') out.push(LESSONS[f.step].title+' \u00b7 '+(targets.filter(g=>!g.gone).length+left)+' left'); else if(f.kind==='waves') out.push('Wave '+f.wave+' \u00b7 '+left+' left'); else if(f.kind==='defend') out.push('Field '+Math.round(f.field)+'%'); else if(left>1) out.push(left+' enemies');
  if(S.def.arms){ const r=S.rounds, low=r<S.def.arms.rounds*.15, txt='Guns '+(r===Infinity?'\u221e':Math.max(0,Math.floor(r))); out.push((low?'<b>'+txt+'</b>':txt)+(S.def.arms.rockets?' \u00b7 Rockets '+(S.rockets===Infinity?'\u221e':S.rockets):'')); }
  const w=worst(S); if(w>.08){ const H=S.hurt, z=w===H.left?'Left wing':w===H.right?'Right wing':w===H.tail?'Tail':w===H.body?'Body':'Engine'; out.push('<b>'+z+' '+Math.min(100,Math.round(w*100))+'% hit</b>'); }
  return out;
}
// on the moving map
function mapDots(g,map,cx,cy,r){
  const dot=(p,c,s)=>{ let [x,y]=map(p[0],p[2]); const d=Math.hypot(x-cx,y-cy); if(d>r-5){ x=cx+(x-cx)*(r-5)/d; y=cy+(y-cy)*(r-5)/d; s*=.7; } g.beginPath(); g.arc(x,y,s,0,7); g.fillStyle=c; g.fill(); g.strokeStyle='rgba(0,0,0,.6)'; g.lineWidth=1.2; g.stroke(); };
  for(const t of targets) if(!t.gone) dot(t.pos,'#ffd23f',3.6);
  for(const b of aircraft) if(b!==S&&b!==hangar.plane&&shootable(b)&&(b.team===0||marked(b))) dot(b.pos,b.team?RED:FRIEND,b===fight.target?5:4);
}
// the instruction card during a fight; nothing to say means an empty sky, and a clear view
function fightCoach(ias,agl,ap,touching,c){
  const f=fight, guns=touching?'':hint(['Space'],'guns')+(S.def.arms&&S.def.arms.rockets?hint(['X'],'rocket'):'')+hint(['E'],'next')+(W<1100?'':hint(['Q'],'look')), t=f.target, d=t?len(sub(t.pos,S.pos)):0;
  if(S.downed) return c('Shot down','You are out \u00b7 watch the parachute');
  if(comingHome(ap)) return null;
  if(needsHome()) return c(S.rounds<=0?'Out of ammunition':'Badly hit','Land on the ship or at the field',S.def.retract&&rules.handling!=='level'&&!touching?hint(['L'],'wheels'):'','Once you stand still the plane is mended and loaded, and the fight goes on.');
  if(S.onGround||f.over) return null;
  if(f.kind==='targets'){ const l=LESSONS[f.step]; return c('Target practice \u00b7 '+(f.step+1)+' of 3',l.msg,guns,l.tip); }
  if(S.time-S.alarm<1.5) return c('Under fire','Turn hard, and keep turning',touching?'':FLY,'Turn towards whoever is behind you. Flying straight is the one thing not to do.');
  if(ias<S.def.speeds.slow+4&&agl>60) return c('Too slow to fight','Nose down, full power',touching?'':hint(['\u2191'],'nose down')+hint(['W'],'power'),'Speed is what lets you turn. Trade a little height for it.');
  if(f.t<16||f.kind==='waves'&&f.rest>0) return c(KINDS[f.kind].name,f.kind==='waves'&&f.rest?'The next wave is on its way':f.kind==='defend'?'Stop the bombers':t?'Find the '+nameOf(t).toLowerCase():'Look around',guns,f.kind==='defend'?'Leave their escort to your wingmen, and come at the bombers from the side.':f.kind==='ladder'?RIVALS[f.rival].say:'Point the nose ahead of the enemy and let it fly into your bullets.');
  return rules.help==='tips'&&t&&d<900&&S.hitAt<0?c('Close in',d>450?'Get closer before you shoot':'Put the circle on the yellow ring',guns,'The ring shows where the enemy will be when your bullets arrive.'):null;
}

/* ---------- the menu ---------- */
const picks={foe:'scout',n:'1',mates:'0',from:'deck',plane:'fighter',kind:'duel',rival:0};
const ABOUT={targets:'Balloons, then a drone that only flies, then boats for your rockets. Nobody shoots back.',duel:'Choose who you meet, and how many.',waves:'One wave after another, each harder than the last. Land to mend and fill up.',defend:'Bombers are on their way to Home Field, with an escort. Your wingmen help.',ladder:''};
const beaten=()=>Math.min(RIVALS.length,bests('ladder',rankOf(rules,true))[picks.plane]||0);
function showCombat(){
  const rank=rankOf(rules,true), done=beaten(); picks.rival=Math.min(picks.rival,done,RIVALS.length-1);
  document.querySelectorAll('[data-fight]').forEach(b=>{ const k=b.dataset.fight, v=bests(k,rank)[picks.plane]||0; b.setAttribute('aria-pressed',k===picks.kind); b.querySelector('i').textContent=v?KINDS[k].best.replace('#',v):KINDS[k].note; });
  for(const k of ['foe','n','mates','from','plane','rival']) $('f-'+k).value=String(picks[k]);
  for(const k of ['foe','n','mates']) $('f-'+k).parentNode.hidden=picks.kind!=='duel'; $('f-rival').parentNode.hidden=picks.kind!=='ladder';
  [...$('f-rival').options].forEach((o,i)=>{ o.disabled=i>done; o.textContent=(i+1)+'. '+RIVALS[i].name+(i<done?' \u2713':i>done?' (locked)':''); });
  const r=RIVALS[picks.rival]; $('fAbout').textContent=picks.kind==='ladder'?r.name+' flies the '+PLANES[r.plane].name.toLowerCase()+'. '+r.say:ABOUT[picks.kind];
  $('fLevel').textContent=LEVEL_NAMES[level]+': '+{rookie:'beginners',trained:'trained pilots',skilled:'skilled pilots',expert:'expert pilots'}[rules.enemies]+', '+{strong:'strong help with aiming',light:'some help with aiming',lead:'a marker for aiming',none:'a plain gunsight'}[rules.aim]+', '+LINES.hits.say[rules.hits]+' damage. Scores \u00d7'+SCORE[rank]+'.';
  $('fNote').textContent='';
}
function openCombat(){ $('menu').classList.add('hidden'); $('combat').classList.remove('hidden'); showCombat(); }
// everything fetched, and the plane for it: the one flown elsewhere comes back afterwards
async function startFight(){
  const id=picks.plane, note=$('fNote'), mine=fetching={}; saved.set('combat',Object.assign({},picks));
  if(!MODELS[look(PLANES[id])]) note.textContent='Getting the planes\u2026';
  try{ await loadPlane(id); }catch(e){ if(fetching===mine) note.textContent='No connection. Try again'; return; }
  if(fetching!==mine) return;
  if(S.plane!==id){ const own=fight.borrowed||S.plane; become(S,id); S.paint=paintOf(id); started=false; fight.borrowed=own===id?'':own; }
  Object.assign(fight,{kind:picks.kind,rival:picks.rival}); Object.assign(fight.setup,{foe:picks.foe,n:+picks.n,mates:+picks.mates,from:picks.from});
  start(picks.from==='air'?'fightair':'fight');
}
// back to the plane from before the fight
function giveBack(){ const id=fight.borrowed; fight.borrowed=''; if(id&&S.plane!==id){ become(S,id); S.paint=paintOf(id); } }
const ownPlane=()=>fight.borrowed||S.plane;
function nextRival(){ picks.rival=fight.rival=Math.min(RIVALS.length-1,fight.rival+1); saved.set('combat',Object.assign({},picks)); start(game.mode); }
function bindCombat(){
  Object.assign(picks,saved.get('combat',{})); if(!KINDS[picks.kind]) picks.kind='duel'; if(!PLANES[picks.foe]||!PLANES[picks.foe].enemy) picks.foe='scout'; if(!PLANES[picks.plane]||!PLANES[picks.plane].arms) picks.plane='fighter';
  const fill=(k,list)=>{ const s=$('f-'+k); for(const [v,t] of list) s.add(new Option(t,v)); s.onchange=()=>{ picks[k]=k==='rival'?+s.value:s.value; showCombat(); }; };
  fill('foe',['drone','scout','enemy','interceptor','gunship','bomber','ace'].map(id=>[id,PLANES[id].name])); fill('n',[1,2,3,4].map(n=>[n,n])); fill('mates',[0,1,2,3].map(n=>[n,n||'None']));
  fill('from',[['deck','On the ship'],['air','In the air']]); fill('plane',FLEET.filter(id=>PLANES[id].arms).map(id=>[id,PLANES[id].name])); fill('rival',RIVALS.map((r,i)=>[i,r.name]));
  document.querySelectorAll('[data-fight]').forEach(b=>b.onclick=()=>{ b.blur(); picks.kind=b.dataset.fight; if(picks.kind==='ladder') picks.rival=Math.min(beaten(),RIVALS.length-1); showCombat(); });
  $('bCombat').onclick=e=>{ e.currentTarget.blur(); openCombat(); };
  $('fBack').onclick=e=>{ e.currentTarget.blur(); fetching=null; $('combat').classList.add('hidden'); $('menu').classList.remove('hidden'); };
  $('fGo').onclick=e=>{ e.currentTarget.blur(); startFight(); };
}
