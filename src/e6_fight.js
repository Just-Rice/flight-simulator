/* ================= combat flights =================
   Five kinds of flight with enemies in them, all from the carrier. This file says who comes, when it is won, and what it is worth;
   e4_guns.js does the shooting and e5_pilots.js the thinking. Every other flight in the game stays peaceful. */
const KINDS={
  targets:{name:'Target practice',note:'Learn to shoot',best:'Best score #'}, duel:{name:'Dogfight',note:'Pick your enemy',best:'Best score #'}, waves:{name:'Waves',note:'Hold out',best:'Best score #'},
  defend:{name:'Defend the field',note:'Stop the bombers',best:'Best score #'}, ladder:{name:'Ace ladder',note:'Five rivals',best:'# of 5 beaten'}
};
const WORTH={drone:50,scout:100,enemy:200,interceptor:250,gunship:300,bomber:400,ace:500};
// five rivals, each with a plane and a way of flying. They only think faster towards the end, their planes stay what they are
const RIVALS=[
  {name:'Sparrow',plane:'scout',style:'aggressive',say:'Turns tighter than you. Stay fast and do not follow every turn.'},
  {name:'Old Stone',plane:'gunship',style:'aggressive',say:'Slow and tough. Keep away from its tail, where the gunner sits.'},
  {name:'Comet',plane:'interceptor',style:'aggressive',say:'Dives in, shoots and climbs away. Turn towards it as it comes.'},
  {name:'Magpie',plane:'enemy',style:'cautious',up:1,say:'The same plane as yours, flown with patience.'},
  {name:'Night Heron',plane:'ace',style:'aggressive',up:1,say:'The best there is. Save your speed for the moment that counts.'}
];
const WAVE=[['scout'],['scout','scout'],['enemy','scout'],['enemy','enemy'],['interceptor','enemy'],['gunship','scout','scout'],['interceptor','interceptor','enemy'],['bomber','enemy','enemy'],['gunship','enemy','interceptor','scout'],['ace','enemy','enemy']];
const waveOf=n=>n<=WAVE.length?WAVE[n-1]:[...WAVE[(n-1)%5+5],...['enemy','interceptor','ace','scout'].slice(0,Math.min(3,Math.floor((n-1)/5)-1))].slice(0,7);
const COMBAT=['props/combat','props/ordnance'];

const fight={on:false, borrowed:'', looking:false, kind:'duel', setup:{foe:'scout',n:1,mates:0,from:'deck'}, target:null, over:false, score:0, kills:0, fired:0, hits:0, wave:0, step:0, rest:0, field:100, rival:0, log:[], ran:0,
  // the planes a kind of flight brings along, so they can be fetched first
  planes(){ const s=this.setup; return this.kind==='targets'?['drone']:this.kind==='duel'?[s.foe,...(s.mates?['fighter']:[])]:this.kind==='waves'?['scout','enemy','interceptor','gunship','bomber','ace']:this.kind==='defend'?['bomber','enemy','interceptor','fighter']:[RIVALS[this.rival].plane]; },
  foes(){ return aircraft.filter(a=>a.team===1&&shootable(a)&&a!==hangar.plane); },
  mates(){ return aircraft.filter(a=>a!==S&&a.team===0&&shootable(a)&&a!==hangar.plane); },
  // somewhere to fly round while there is nobody to fight
  patrol(a){ if(!a.mind.ring){ const c=this.center, r=rnd(1900,1300), t=rnd(6.28), h=rnd(900,550); a.mind.ring=[0,1,2,3,4].map(i=>[c[0]+Math.sin(t+i*1.257)*r,h,c[2]+Math.cos(t+i*1.257)*r]); } return a.mind.ring; },
  scored(g,by){       // a target that is not a plane
    if(by===S){ this.score+=g.worth||25; toast(g.say||'Hit'); } this.pick();
  },
  fell(a,by,how){     // a plane is beaten
    if(a===S) return; if(a.team===1){ const mine=by===S||a.byMe; if(mine){ this.kills++; this.score+=WORTH[a.plane]||100; } this.log.push(a.plane);
      toast((a.name||'The '+a.def.name.toLowerCase())+(how==='ran'?' ran for home':mine?' is down':' was shot down by a wingman')); if(by===S) sound.ding(); }
    else toast('Your wingman is down'); if(this.target===a) this.pick();
  },
  // the next enemy to follow: the closest to the middle of the view, or with `on` the one after this
  pick(on){
    const list=[...this.foes(),...targets.filter(g=>!g.gone)], f=attitude(S.q).f, worth=b=>{ const d=sub(b.pos,S.pos), L=len(d); return L/900-dot(mul(d,1/(L||1)),f)*1.5; }; list.sort((a,b)=>worth(a)-worth(b));
    if(on&&this.target&&list.length>1){ const i=list.indexOf(this.target); this.target=list[(i+1)%list.length]; } else this.target=list[0]||null;
    return this.target;
  }
};
const fighting=mode=>mode==='fight'||mode==='fightair';

function spawn(id,team,pos,hdg,o={}){
  const a=newAircraft(id), d=a.def, V=(d.brain?d.brain.cruise:d.speeds.cruise*.85)/KT; a.team=team; a.name=o.name||(team?'':'Wingman'); a.pos=[...pos]; a.q=qEuler(hdg,.02,0); a.vel=[Math.sin(hdg)*V,0,-Math.cos(hdg)*V]; a.thr=.7; a.gearUp=true; a.gearAt=d.retract?1:0; a.airTime=10; a.flown=true; a.time=rnd(5);
  if(!team||d.brain&&d.brain.light) a.fuel=ration(a);          // most enemies have come a long way, with full tanks: heavier, so they turn a little wider than you. An ace travels light
  newMind(a,o.mind); arm(a); aircraft.push(a); return a;
}
// called by reset(), once the player is in place
function beginFight(){
  const f=fight, kind=f.kind, s=f.setup; clearGuns();
  Object.assign(f,{on:true,target:null,over:false,score:0,kills:0,fired:0,hits:0,wave:0,step:0,rest:0,field:100,log:[],ran:0,t:0,bombers:0,told:false,looking:false});
  S.team=0; S.name=''; if(S.def.arms) S.model=armed(MODELS[look(S.def)]); arm(S); if(!S.onGround){ S.gearUp=true; S.gearAt=S.def.retract?1:0; }
  const w=shipWay(), side=[ship.c,0,ship.s], at=(ahead,right,up)=>[ship.pos[0]+w[0]*ahead+side[0]*right,up,ship.pos[2]+w[2]*ahead+side[2]*right]; f.at=at; f.center=at(3200,500,0);
  const mates=kind==='duel'?s.mates:kind==='defend'?game.rank>1?2:1:0; for(let i=0;i<mates;i++){ const p=S.onGround?at(500+i*90,300+i*120,330+i*25):add(S.pos,add(mul(attitude(S.q).r,(i%2?-1:1)*(70+40*i)),[0,15,0])); spawn('fighter',0,p,ship.hdg,{mind:{skill:'skilled',lead:S,side:i%2?-1:1}}); }
  if(kind==='targets') lesson(0);
  else if(kind==='duel') squad(Array(s.n).fill(s.foe),6500);
  else if(kind==='waves') nextWave();
  else if(kind==='ladder'){ const r=RIVALS[f.rival], lv=Object.keys(SKILLS), i=Math.min(3,lv.indexOf(rules.enemies)+(r.up||0)); squad([r.plane],6000,{name:r.name,mind:{style:r.style,skill:lv[i],fear:9}}); toast(r.name+' is waiting'); }
  else {
    const home=fieldById('home'), n=game.rank>1?3:2; f.bombers=n; const near=at(-1500,-2200,620), to=[home.x,0,home.z], dir=flat(sub(to,near)), from=add(near,mul(dir,S.onGround?-5200:-2600)),          // far enough out that you are up to meet them
      side2=[-dir[2],0,dir[0]], hd=Math.atan2(dir[0],-dir[2]);
    for(let i=0;i<n;i++){ const p=add(add(from,mul(side2,(i-(n-1)/2)*70)),add(mul(dir,-i*40),[0,i*12,0])), goal=add([home.x,0,home.z],mul(side2,(i-(n-1)/2)*45)); spawn('bomber',1,p,hd,{mind:{kind:'bomber',route:[add(goal,[0,640,0]),add(add(goal,mul(dir,9000)),[0,900,0])],last:true,bombs:3}}); }
    for(let i=0;i<[1,2,2,3][game.rank];i++){ const b=f.foes()[i]; spawn(i%2?'interceptor':'enemy',1,add(b.pos,add(mul(side2,i%2?120:-120),[0,140,0])),hd,{mind:{lead:b,guard:b,side:i%2?-1:1}}); }
  }
  f.pick();
}
// a group arrives together, from ahead of the ship
function squad(list,far,o={}){
  const f=fight, turn=rnd(.5,-.5), c=f.at(Math.cos(turn)*far,Math.sin(turn)*far+600,0), me=S.onGround?f.center:S.pos, hd=Math.atan2(me[0]-c[0],-(me[2]-c[2])), styles=Object.keys(STYLES);
  list.forEach((id,i)=>{ const k=(i+1>>1)*(i%2?1:-1), p=[c[0]+Math.cos(hd)*k*90,Math.max(S.pos[1]+rnd(250,60),480)+i*25,c[2]+Math.sin(hd)*k*90]; p[1]=Math.max(p[1],surfaceHeight(p[0],p[2])+300); const a=spawn(id,1,p,hd,{...o,mind:{style:styles[(Math.random()*3)|0],...(o.mind||{})}}); a.mind.route=null; if(id==='bomber'){ a.mind.route=[[f.at(0,0,0)[0]+700,500,f.at(0,0,0)[2]],[ -2000,700,2000]]; a.mind.bombs=0; } });
}
function nextWave(){ const f=fight; f.wave++; f.rest=0; squad(waveOf(f.wave),5200); toast('Wave '+f.wave); if(f.wave>1) f.pick(); }

/* ---------- target practice ---------- */
const LESSONS=[
  {title:'Balloons',msg:'Pop the balloons',tip:'Put the small circle on the balloon and hold the trigger. Fire from about 400 metres.'},
  {title:'The drone',msg:'Shoot down the drone',tip:'It flies straight and never shoots. Come in from behind, and aim at the ring ahead of it, not at the plane.'},
  {title:'Rockets',msg:'Sink the target boats',tip:'Guns are too light for these. Dive gently, put the circle on a boat and fire a rocket from about 600 metres.'}
];
function lesson(n){
  const f=fight, turn=(u,s,y)=>f.at(u,s,y); f.step=n; targets.length=0;
  if(n===0) [[1500,-60,210],[1900,140,250],[2350,-120,240],[2800,80,300],[3300,-40,330]].forEach(([u,s,y])=>{ const p=turn(u,s,y); targets.push({item:'balloon',pos:p,at:sub(p,[0,0,0]),r:3.4,life:2,worth:25,say:'Pop!',turn:rnd(6.28),bob:rnd(6.28)}); });
  else if(n===1){ const d=flat(S.vel), p=add(S.pos,mul(d,1100)); p[1]=clamp(S.pos[1]+40,260,700); spawn('drone',1,p,Math.atan2(d[0],-d[2]),{}); }
  else if(n===2){ S.rockets=Math.max(S.rockets,6); [[0,0],[150,90],[-60,190]].forEach(([u,s])=>{ const p=add(f.at(2600,-700,0),[u,0,s]); targets.push({item:'patrolboat',soft:false,pos:add(p,[0,1.5,0]),at:p,r:7,life:30,worth:50,say:'Target boat hit',turn:rnd(6.28)}); }); }
  f.pick(); if(n) toast(LESSONS[n].title);
}

/* ---------- winning and losing ---------- */
const accuracy=()=>fight.fired?fight.hits/fight.fired:0;
function fightTick(dt){
  const f=fight; if(!f.on) return; f.t+=dt;
  for(const g of targets) if(g.bob!=null&&!g.gone){ g.pos[1]+=Math.sin(f.t*.8+g.bob)*.35*dt; g.at=[...g.pos]; }
  for(let i=aircraft.length-1;i>0;i--){ const a=aircraft[i]; if(a===hangar.plane) continue; if(a.crashed){ a.goneFor=(a.goneFor||0)+dt; if(a.goneFor>1) aircraft.splice(i,1); } else if(a.mind&&a.mind.gone&&!a.downed&&len(sub(a.pos,S.pos))>3000){ a.downed={t:9,how:'ran'}; f.ran++; f.fell(a,a.byMe?S:null,'ran'); aircraft.splice(i,1); } else if(a.afloat){ if(!a.downed) down(a,a.foe,'engine'); aircraft.splice(i,1); } }
  for(const a of aircraft) if(a.team===1&&a.foe===S&&!a.byMe&&a.hurt) a.byMe=true;
  if(!f.target||f.target.gone||f.target.def&&(!shootable(f.target)||!aircraft.includes(f.target))) f.pick();
  if(f.over||S.crashed||S.downed) return;
  const left=f.foes().length;
  if(f.kind==='targets'){ if(!left&&!targets.some(g=>!g.gone)){ f.rest+=dt; if(f.rest>1.5){ f.rest=0; f.step<2&&(f.step<1||S.def.arms.rockets)?lesson(f.step+1):won('All targets down',`You hit with ${Math.round(accuracy()*100)}% of your shots, in ${fmt(f.t)}.`,Math.round(accuracy()*300+Math.max(0,300-f.t))); } } }
  else if(f.kind==='waves'){ if(!left){ if(!f.rest){ f.score+=50*f.wave; toast('Wave '+f.wave+' cleared'); } f.rest+=dt; if(f.rest>12||f.rest>3&&S.pos[1]>120&&f.wave<3) nextWave(); } }
  else if(f.kind==='defend'){
    for(const a of aircraft) if(a.mind&&a.mind.kind==='bomber'&&!a.downed) raid(a);
    const b=aircraft.filter(a=>a.plane==='bomber'&&shootable(a)&&!(a.mind.leg>0&&a.mind.bombs<1)).length, flying=rockets.some(r=>r.bomb);
    if(!b&&!flying){ f.rest+=dt; if(f.rest>2) f.field>0?won(f.field>=100?'The field is untouched':'The field still stands',(f.field>=100?'Not one bomb fell.':Math.round(f.field)+'% of it is left.')+' '+f.kills+(f.kills===1?' plane':' planes')+' shot down.',Math.round(f.field*5)):lost('The field is lost','Every bomb hit home. Meet the bombers earlier, out over the sea.'); }
  } else if(!left){ f.rest+=dt; if(f.rest>2.2){ if(f.kind==='ladder'){ const r=RIVALS[f.rival], done=bests('ladder',game.rank)[S.plane]||0; if(f.rival+1>done) saveBest('ladder',game.rank,f.rival+1); won(r.name+' is beaten',f.rival+1<RIVALS.length?'Next is '+RIVALS[f.rival+1].name+'. '+RIVALS[f.rival+1].say:'That was the last of them. Nobody is left to beat on this level.',0); }
    else { const all=f.ran===f.log.length&&f.ran>0; won(f.log.length===1?all?'It ran for home':'You won':all?'They ran for home':'All of them are down',`${f.kills} of ${f.log.length} by you, with ${Math.round(accuracy()*100)}% of your shots on target, in ${fmt(f.t)}.`,Math.round(accuracy()*200+Math.max(0,1-worst(S))*100)); } } }
}
function won(title,text,bonus){
  const f=fight; f.over=true; crashes=0; sound.ding(); if(f.kind==='ladder'){ showBest(); f.next=f.rival+1<RIVALS.length; return showResult(title,text,true,'',f.next?'Fight '+RIVALS[f.rival+1].name:'Keep flying'); }
  const pts=Math.round((f.score+bonus)*SCORE[game.rank]), old=bests(f.kind,game.rank)[S.plane]||0; if(pts>old) saveBest(f.kind,game.rank,pts); showBest(); f.next=false;
  showResult(title,text,true,'Score '+pts+(pts>old?old?' \u00b7 your best yet':'':' \u00b7 best '+old));
}
function lost(title,text){ fight.over=true; fight.next=false; showResult(title,text,true); }
// what the crash card says after a fight, and the score of a run that could only end this way
function fightEnd(why){
  const f=fight; if(f.over||f.kind!=='waves') return ['Shot down',why,'']; f.over=true;
  const pts=Math.round(f.score*SCORE[game.rank]), old=bests('waves',game.rank)[S.plane]||0; if(pts>old) saveBest('waves',game.rank,pts); showBest();
  return ['Wave '+f.wave,why+' '+f.kills+(f.kills===1?' plane':' planes')+' shot down.','Score '+pts+(pts>old?old?' \u00b7 your best yet':'':' \u00b7 best '+old)];
}
// bombs away over the field
function raid(a){
  const m=a.mind, home=fieldById('home'); if(m.bombs<1) return; const t=Math.sqrt(2*Math.max(10,a.pos[1]-home.elev)/G), hit=[a.pos[0]+a.vel[0]*t*.94,0,a.pos[2]+a.vel[2]*t*.94], f=flat(a.vel);
  m.wait=(m.wait||0)-1/120; if(m.wait>0||Math.hypot(hit[0]-home.x+f[0]*60*(m.bombs-2),hit[2]-home.z+f[2]*60*(m.bombs-2))>190) return;
  m.wait=.55; m.bombs--; if(m.bombs===0) m.leg=1; rockets.push({bomb:true,p:add(a.pos,[0,-2,0]),v:[...a.vel],d:norm(a.vel),t:0,by:a,smoke:9}); if(!fight.told){ fight.told=true; toast('Bombs are falling on the field'); }
}
function fieldHit(p){ const home=fieldById('home'); if(Math.hypot(p[0]-home.x,p[2]-home.z)<900) fight.field=Math.max(0,fight.field-100/(fight.bombers*3)); }
// landed in the middle of a fight: mended, loaded and off again. True when the fight takes care of it
function aboard(l){
  const f=fight; if(!f.on||f.over||!l.rw) return false;
  if(l.rw.ship){ showResult('Back aboard','Mended, fuelled and loaded. '+(f.foes().length?'The fight goes on.':'The next ones are on their way.'),true,'','Take off again'); return true; }
  mend(S); refuel(S); if(rules.fuel==='burns') S.fuel=ration(S); toast('Mended and loaded \u00b7 take off again'); S.landing=null; return true;
}

/* ---------- one tick ---------- */
function combat(dt){ if(!fight.on) return; for(const a of aircraft) if(a!==hangar.plane) guns(a,dt); weapons(dt); fightTick(dt); }
