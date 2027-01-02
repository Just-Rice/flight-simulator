/* ================= the other pilots =================
   They fly the same planes by the same rules: stick, rudder and throttle go through the same flight model, so they can stall, overshoot
   and run out of speed like anyone. Difficulty changes only how well they think: how soon they react, how straight they shoot, how hard
   they dare to pull, and how many of them attack at once. They know only what they could have seen. */
const SKILLS={       // react and rest in seconds, aim and cone in degrees, pull: share of the limit they dare to use, range in metres, gunner: how far a gunner's bullets stray, track: how well they follow a target that moves across,
                     // lapse: after so many seconds of turning they lose sight, and fly straight on for so many
  rookie:{lapse:[5,11],track:.35,react:1.5,most:1,aim:2.6,pull:.5,range:270,cone:3.4,burst:.5,rest:2.4,dodge:.25,gunner:.03},
  trained:{lapse:[12,6],track:.75,react:.9,most:2,aim:1.2,pull:.68,range:340,cone:2.6,burst:.75,rest:1.4,dodge:.55,gunner:.02},
  skilled:{lapse:[16,4],track:.9,react:.5,most:3,aim:.8,pull:.86,range:420,cone:1.9,burst:1,rest:.7,dodge:.85,gunner:.014},
  expert:{lapse:[20,3],track:1,react:.3,most:99,aim:.45,pull:1,range:470,cone:1.5,burst:1.3,rest:.4,dodge:1,gunner:.01}
};
const STYLES={cautious:{near:1.25,stay:.7,group:.5},aggressive:{near:.85,stay:1.4,group:.2},team:{near:1,stay:1,group:1}};
// scouts are flown by beginners and aces by the best: one step below and above the rest
const RANKS=Object.keys(SKILLS), skillOf=a=>SKILLS[a.mind.skill||RANKS[clamp(RANKS.indexOf(rules.enemies)+(a.def.brain&&a.def.brain.rank||0),0,3)]];
const G=AIR.g, flat=v=>norm([v[0],0,v[2]]), angleTo=(a,b)=>Math.acos(clamp(dot(a,b),-1,1));

function newMind(a,o={}){
  const b=a.def.brain||{kind:'fighter',cruise:a.def.speeds.cruise*.85,best:a.def.speeds.cruise*.75,fear:9};
  a.mind=Object.assign({kind:b.kind,best:(b.best||b.cruise)/KT,cruise:b.cruise/KT,fear:b.fear||9,style:'team',mode:'patrol',since:0,next:rnd(.3),target:null,seen:null,safe:null,check:rnd(.1),al:.03,wob:[rnd(9),rnd(9)],burst:0,rest:rnd(2),route:null,leg:0,slot:true,side:Math.random()<.5?-1:1,low:0},o);
  a.assist=false; return a;
}

/* ---------- the hands ---------- */
// Turn the nose towards a direction. Lift points where the path has to bend, gravity counts as part of the job, and the bank follows
// from that: level flight, turns, climbs and loops are all the same rule.
function steer(a,dir,pull,thr,dt,fine=0){
  const m=a.mind, d=a.def, at=attitude(a.q), va=a.wind?sub(a.vel,a.wind):a.vel, V=Math.max(len(va),15), f=at.f, real=modern(a), ctl=a.ctl;
  const c=clamp(dot(dir,f),-1,1), off=Math.acos(c); let e=sub(dir,mul(f,c)); const el=len(e); e=el>1e-4?mul(e,1/el):at.u;
  const qp=.5*airAt(a.pos[1])*V*V, W=massOfAny(a)*G, full=qp*d.wingArea*(d.lift.atZero+d.lift.perRadian*(d.lift.warnAngle-.02))/W;      // the hardest it could pull at this speed
  const most=Math.max(1.05,Math.min(d.shape.limits.g[1]*.93,d.handling.mostG||9,1+(full-1)*(.35+.65*pull)));
  const bend=Math.min(V*off*(fine?3.2:1.9),(most+.3)*G), down=sub([0,1,0],mul(f,f[1])); let L=add(mul(e,bend),mul(down,G));
  if(fine){       // keep up with a sight that moves: without this the nose would always trail behind it
    if(m.was){ const k=Math.min(1,dt*9); for(let i=0;i<3;i++) m.run[i]+=((dir[i]-m.was[i])/dt-m.run[i])*k; const u=sub(m.run,mul(f,dot(m.run,f))), w=len(u); L=add(L,mul(u,V*fine*Math.min(1,.6/(w||1)))); } else m.run=[0,0,0];
    m.was=[...dir];
  } else m.was=null;
  if(off<.4){ const u=dot(L,down); if(u<.25*G&&len(down)>.3) L=add(L,mul(down,(.25*G-u)/dot(down,down))); }          // a small way down: push gently instead of rolling over
  let phi=Math.atan2(dot(L,at.r),dot(L,at.u)); if(d.shape.wing.span>20) phi=clamp(at.roll+phi,-.95,.95)-at.roll;          // a big one rolls slowly, and is never laid right over
  const n=clamp(len(L)/G*Math.max(Math.cos(phi),-.1),0,most);
  // the wing's angle that gives this pull, found by watching what the wing does
  const slope=W/(qp*d.wingArea*d.lift.perRadian), top=d.lift.warnAngle-.02; m.al=clamp(m.al+clamp((n-a.gload)*slope*5,-.7,.7)*dt,-.1,real?.34:top);
  if(real&&a.margin<.07) m.al=Math.min(m.al,a.alpha+(a.margin-.05)*1.4);
  const turn=(n*G-down[1]*0-dot([0,G,0],at.u))/V, vr=V/d.handling.speed, eta=Math.min(vr*vr,d.handling.most), auth=real?Math.max(1.2,5.5*Math.min(1,qp/(d.shape.feel||2000))):d.handling.pitch*eta;
  const need=real?0:(d.handling.pitchStability*(a.alpha-d.handling.trimAngle)+d.handling.pitchDamping*Math.max(vr,d.handling.leastDamping)*a.w[0]/eta)/d.handling.pitch;
  const de=clamp(need+(16*(m.al-a.alpha)+5*(turn-a.w[0]))/auth,-1,1), p=-a.w[2], da=clamp(phi*(fine?2:2.4)-p*.42,-1,1), dr=fine&&off<.12?clamp(dot(e,at.r)*off*9,-.5,.5):0;
  const move=(k,v,r)=>{ ctl[k]+=clamp(v-ctl[k],-r*dt,r*dt); }; move('pitch',de,9); move('roll',da,9); move('yaw',dr,5);
  a.thr+=clamp(thr-a.thr,-.9*dt,.9*dt); m.off=off; return off;
}
// one that turns tighter but cannot keep up: fight it with speed, never in circles
const faster=(a,b)=>a.def.speeds.stall>b.def.speeds.stall*1.15&&a.def.speeds.cruise>b.def.speeds.cruise*1.15;
const massOfAny=a=>modern(a)?massOf(a):a.def.mass;

// Never into the ground. A pilot plays the next seconds through in his head, with the speed, bank, roll rate and pull the plane really has:
// if I carry on for another second, can I still get out? As long as one way works there is nothing to do. If none does, he takes the best one now.
// A way out is a heading and the side to turn to
const LEFT=[0,.5,-.5,1,-1,1.6,-1.6,2.4,-2.4];
function wayOut(o,f,V,stall){
  const g=flat(f), up=clamp((V-stall*1.25)/(stall*1.6),-.1,.6); if(g[0]*o.h[0]+g[2]*o.h[2]>.35||f[1]<-.5) return norm([o.h[0],up,o.h[2]]);
  return norm([-g[2]*o.side+g[0]*.3,clamp(up,-.1,.3),g[0]*o.side+g[2]*.3]);          // it lies behind: round in a turn, never over the top
}
function lookOut(a,dir){
  const d=a.def, m=a.mind, at=attitude(a.q), here=surfaceHeight(a.pos[0],a.pos[2]); if(a.pos[1]-here>1500) return null;
  const big=d.shape.wing.span>20, room=(big?85:60)+m.low, stall=d.speeds.stall/KT, mass=massOfAny(a), area=d.wingArea, rho=airAt(a.pos[1]), top=d.lift.atZero+d.lift.perRadian*(d.lift.warnAngle-.02), most=Math.min(d.shape.limits.g[1]*.93,d.handling.mostG||9)*.66;
  const rate=big?.24:Math.min(1.3,(d.targets&&d.targets.roll||60)*DEG*.7), E=d.engine, D=d.drag, H=.3;
  // the least room to spare on the way: first on as before, then out
  const play=(want,o)=>{
    let p=a.pos, v=a.vel, l=at.u, n=clamp(a.gload,0,most), least=80;
    for(let t=0;t<(big?13:9);t+=H){
      const V=Math.max(len(v),15), f=mul(v,1/V), to=want&&t<1.1?want:wayOut(o,f,V,stall), c=clamp(dot(to,f),-1,1), q=.5*rho*V*V*area/mass, full=Math.min(most,Math.max(1.02,q*top/G*.95));
      let e=sub(to,mul(f,c)); const el=len(e); e=el>1e-3?mul(e,1/el):l;
      const L=add(mul(e,Math.min(V*Math.acos(c)*1.9,(full+.3)*G)),[-f[0]*f[1]*G,(1-f[1]*f[1])*G,-f[2]*f[1]*G]);
      l=norm(sub(l,mul(f,dot(l,f)))); const s=cross(f,l), off=Math.atan2(dot(L,s),dot(L,l)), turn=clamp(off,-rate*H,rate*H); l=add(mul(l,Math.cos(turn)),mul(s,Math.sin(turn)));
      n+=(clamp(len(L)/G*Math.max(0,Math.cos(off-turn)),0,full)-n)*.6; const cl=n*G/q, slow=q*(D.atZero+D.induced*cl*cl), push=(a.out?0:Math.min(E.thrust,E.power/V)/mass);
      v=add(v,add(mul(l,n*G*H),add(mul(f,(push-slow)*H),[0,-G*H,0]))); p=add(p,mul(v,H));
      const near=ship.on&&Math.abs(p[0]-ship.pos[0])<150&&Math.abs(p[2]-ship.pos[2])<150?45:0, spare=p[1]-surfaceHeight(p[0],p[2])-near-room*Math.min(1,.25+t*.3);
      if(spare<least) least=spare; if(spare<-room) return -900+t*60;
    }
    return least;
  };
  const way=flat(a.vel), hd=Math.atan2(way[0],-way[2]), was=m.safe, list=LEFT.map(t=>({h:[Math.sin(hd+t),0,-Math.cos(hd+t)],side:t<0?-1:1,cost:Math.abs(t)*5})); if(was) list.unshift({h:was.h,side:was.side,cost:-9});
  for(const o of list) if(play(dir,o)>(was?22:0)) return null;          // once on the way out, not back to the very edge of it
  let best=null, top_=-1e9; for(const o of list){ const r=play(null,o)-o.cost; if(r>top_){ top_=r; best=o; } }
  return best;
}
// far out over the sea there is nothing to do: everyone turns back
const EDGE=HALF*1.25;
function keepHome(a,dir){ const x=a.pos[0], z=a.pos[2], r=Math.hypot(x,z); if(r<EDGE) return dir; const k=clamp((r-EDGE)/1500,0,1); return norm(add(mul(dir,1-k),mul([-x/r,0,-z/r],k*1.5))); }

/* ---------- the eyes ---------- */
// Could the pilot of a see b? Not behind and below the tail, not through a hill, and not against the sun
function sees(a,b){
  const d=sub(b.pos,a.pos), L=len(d), at=attitude(a.q), u=mul(d,1/(L||1)), big=b.def.shape.wing.span>20?1.7:1; if(L>4200*big||b.crashed) return false;
  if(L<90) return true;
  const back=dot(u,at.f), under=dot(u,at.u); if(back<-.72&&under<.18&&L>160) return false;         // hidden by its own tail
  if(back<.2&&L>2600*big) return false;
  if(L>350&&dot(u,TIME.sun)>.985) return false;
  if(Math.min(a.pos[1],b.pos[1])<900) for(const k of [.2,.4,.6,.8]) if(a.pos[1]+d[1]*k<terrainHeight(a.pos[0]+d[0]*k,a.pos[2]+d[2]*k)) return false;
  return true;
}
// what a pilot knows of the others: where each was last seen. Friends call out what they see
function lookAround(a){
  const m=a.mind, know=m.know||(m.know=new Map());
  for(const b of aircraft){ if(!foes(a,b)||b===hangar.plane) continue; if(!shootable(b)){ know.delete(b); continue; }
    if(sees(a,b)||a.foe===b&&a.time-a.alarm<2) know.set(b,a.time); else if(b.struck>b.time-1&&len(sub(a.pos,b.pos))<500) know.set(b,a.time); }          // tracers give the shooter away
  for(const b of aircraft) if(b!==a&&b.team===a.team&&b.mind&&b.mind.know&&len(sub(a.pos,b.pos))<2500) for(const [c,t] of b.mind.know) if(b.time-t<.6&&!know.has(c)) know.set(c,a.time-skillOf(a).react);
  for(const [b,t] of know) if(a.time-t>9||b.crashed||b.downed||!aircraft.includes(b)) know.delete(b);
}

/* ---------- the head ---------- */
// a player on the deck, just off it, or slow and low near a runway is left alone: starting and landing are hard enough
function sparesS(){ if(S.onGround||S.shoe||S.away>0||S.afloat) return true; const low=S.pos[1]-floorAt(S.pos); if(S.flown&&S.time<9&&fight.setup.from!=='air'&&low<260) return true; if(low>170||len(S.vel)*KT>S.def.speeds.approachFast+22) return false; const f=nearestField(S.pos); return Math.hypot(f.x-S.pos[0],f.z-S.pos[2])<2200; }
const attackersOf=b=>aircraft.filter(a=>a.mind&&a.mind.target===b&&a.mind.slot&&!a.crashed&&!a.downed&&a.mind.kind!=='bomber'&&a.mind.kind!=='drone');
function setMode(m,mode,time=0){ if(m.mode!==mode){ m.mode=mode; m.since=0; } m.stay=time; }
function decide(a){
  const m=a.mind, sk=skillOf(a), st=STYLES[m.style], at=attitude(a.q); lookAround(a);
  if(m.kind==='drone'||m.kind==='bomber') return setMode(m,'route');
  // whom to go for: near, in front, not already taken by friends; a wingman helps whoever is being chased
  let best=null, most=-1e9;
  for(const [b] of m.know){ if(b===S&&sparesS()) continue; const d=sub(b.pos,a.pos), L=len(d); let v=-L*st.near/700+dot(mul(d,1/(L||1)),at.f)*1.3-attackersOf(b).filter(x=>x!==a).length*(b===S?.5:.9)+(b===m.target?1.1:0)+(b===m.prey?2:0);
    if(a.team===0&&b.mind&&b.mind.target===S&&b.mind.mode==='attack') v+=1.2; if(m.guard&&b.mind&&b.mind.target===m.guard) v+=2; if(b.mind&&b.mind.kind==='bomber') v+=a.team===0?1:0; if(v>most){ most=v; best=b; } }
  if(best!==m.target){ m.target=best; m.seen=null; m.rest=Math.max(m.rest,sk.react*.5); }
  if(worst(a)>m.fear) return setMode(m,'retreat');
  if(m.stay>0&&m.since<m.stay&&!(m.mode==='lost'&&a.time-a.alarm<1)) return;          // in the middle of a figure
  if(sk.lapse&&m.target&&len(sub(m.target.pos,a.pos))<700&&(m.mode==='attack'||m.mode==='evade')&&(m.busy=(m.busy||0)+.25)>sk.lapse[0]){ m.busy=rnd(2,-2); return setMode(m,'lost',sk.lapse[1]*rnd(1.2,.8)); }
  // somebody on the tail?
  let danger=null; for(const [b,t] of m.know){ if(!b.def.arms||a.time-t>1.5) continue; const d=sub(a.pos,b.pos), L=len(d), u=mul(d,1/(L||1)), bf=attitude(b.q).f; if(L<850&&dot(u,at.f)>.3&&dot(u,bf)>.94&&(!danger||L<danger.L)) danger={b,L}; }
  if(!danger&&a.time-a.alarm<1.2&&a.foe&&shootable(a.foe)) danger={b:a.foe,L:300};
  if(danger){ m.worry=(m.worry||0)+.25; if(m.worry>sk.react&&m.kind!=='gunship'){ m.worry=0; m.from=danger.b; m.trick=faster(a,danger.b)&&sk.dodge>.5?'run':Math.random()<sk.dodge?a.pos[1]>900&&Math.random()<.25?'dive':Math.random()<.35?'jink':'break':Math.random()<.5?'break':'turn'; m.side=dot(sub(danger.b.pos,a.pos),at.r)>0?1:-1; return setMode(m,'evade',m.trick==='dive'?3.5:m.trick==='run'?6:rnd(4,2.2)); } } else m.worry=Math.max(0,(m.worry||0)-.25);
  if(!m.target) return setMode(m,m.lead&&shootable(m.lead)?'regroup':'patrol');
  const near=attackersOf(m.target).filter(x=>x!==a), first=near.filter(x=>len(sub(x.pos,m.target.pos))<len(sub(a.pos,m.target.pos))).length; m.slot=first<(a.team===0?99:sk.most);
  if(!m.slot) return setMode(m,'wait');
  const L=len(sub(m.target.pos,a.pos)); if(m.mode==='extend') return L>1400||m.since>11?setMode(m,'chase'):0;
  setMode(m,L>900?'chase':'attack');
}
function think(a,dt){
  const m=a.mind, sk=skillOf(a), d=a.def; m.since+=dt; a.firing=false;
  if(a.downed) return;
  if((m.next-=dt)<0){ m.next=.25; decide(a); }
  // nobody flies the same circle for ever: every few seconds another idea, higher or lower, harder or easier
  if((m.idea=(m.idea||0)-dt)<0){ m.idea=rnd(9,4); m.plan={up:[0,0,.28,-.24,-.12][(Math.random()*5)|0]*(.5+sk.dodge*.5),pull:Math.random()<.3?rnd(.75,.45):rnd(1.45,1)}; if(Math.random()<.18*sk.dodge&&m.mode==='attack') m.side=-m.side; }
  const V=len(a.vel), at=attitude(a.q), stall=d.speeds.stall/KT; let dir=at.f, pull=sk.pull*(d.brain&&d.brain.pull||1), thr=1, fine=0;
  const b=m.target; if(b){       // what the eye follows runs behind what the target does, by the time it takes to react
    if(!m.seen) m.seen={v:[...b.vel]}; const k=1-Math.exp(-dt/(sk.react*.45)); for(let i=0;i<3;i++) m.seen.v[i]+=(b.vel[i]-m.seen.v[i])*k; }
  const r=b?sub(b.pos,a.pos):null, L=b?len(r):0, to=b?mul(r,1/(L||1)):null;
  if(m.mode==='route'||m.mode==='patrol'){
    const list=m.route||fight.patrol(a), p=list[m.leg%list.length], g=sub(p,a.pos); if(Math.hypot(g[0],g[2])<Math.max(260,V*4)&&(m.route?!m.last||m.leg<list.length-1:true)) m.leg++;
    const h=flat(g), climb=clamp(g[1]*.0035,-.25,.22); dir=norm([h[0],climb,h[2]]); pull=m.kind==='bomber'?.35:.4; thr=clamp(.55+(m.cruise-V)*.05+climb*1.6,.12,1);
  } else if(m.mode==='regroup'){
    const q=m.lead, place=add(add(q.pos,mul(qRot(q.q,[1,0,0]),m.side*55)),add(mul(attitude(q.q).f,-60),[0,12,0])), g=sub(place,a.pos), far=len(g), want=norm(add(mul(attitude(q.q).f,60+V*1.2),g)); dir=far>260?norm(g):want;
    const ahead=dot(g,attitude(q.q).f); thr=clamp(.55+(len(q.vel)-V)*.06+ahead*.012,0,1); pull=.5;
  } else if(m.mode==='retreat'){
    const away=b?flat(mul(to,-1)):flat(a.vel); dir=norm([away[0],a.pos[1]<250?.1:-.04,away[2]]); pull=.8; if(b&&L<700) dir=norm(add(dir,mul(at.r,Math.sin(a.time*1.7)*.5)));
    if(!b||L>3500) m.gone=true;
  } else if(m.mode==='wait'){          // not its turn: keeps an eye on the fight from above
    const c=b.pos, h=flat(sub(a.pos,c)), R=900, side=[-h[2]*m.side,0,h[0]*m.side], w=Math.hypot(a.pos[0]-c[0],a.pos[2]-c[2]); dir=norm([side[0]-h[0]*clamp((w-R)/400,-1,1),clamp((c[1]+260-a.pos[1])*.003,-.2,.25),side[2]-h[2]*clamp((w-R)/400,-1,1)]); thr=.75; pull=.55;
  } else if(m.mode==='evade'){
    const from=m.from&&shootable(m.from)?flat(sub(m.from.pos,a.pos)):mul(at.r,m.side), side=flat(mul(at.r,m.side));
    if(m.trick==='dive'){ dir=norm([-at.f[0]*.5+side[0]*.5,m.since<2?-1:-.2,-at.f[2]*.5+side[2]*.5]); pull=Math.max(pull,.8); }
    else if(m.trick==='run'){ const f=flat(a.vel), D=m.from?len(sub(m.from.pos,a.pos)):900, w=D<380?Math.sin(m.since*1.7+m.side)*.16:0; dir=norm(add(add(f,mul([-f[2],0,f[0]],w)),[0,a.pos[1]>260?-.16:.02,0])); pull=Math.max(pull,.6); if(m.from&&len(sub(m.from.pos,a.pos))>800) setMode(m,'extend'); }          // straight away from a slower one
    else if(m.trick==='jink'){ const s=Math.sin(m.since*3.1+m.side); dir=norm(add(add(at.f,mul(at.r,s*1.1)),[0,Math.cos(m.since*2.3)*.5,0])); pull=Math.max(pull,.75); }
    else if(m.trick==='break'){ dir=norm(add(from,[0,V<m.best*.9?-.22:.03,0])); pull=Math.max(pull,.8); }        // hard round, to meet whoever is behind
    else dir=norm(add(add(flat(at.f),mul(side,.9)),[0,.02,0]));
  } else if(m.mode==='lost'){          // looking round for the one it was after
    const f=flat(a.vel); dir=norm([f[0],a.pos[1]>500?-.03:.05,f[2]]); pull=.4; thr=clamp(.6+(m.cruise-V)*.04,.3,1);
  } else if(m.mode==='extend'){
    const f=flat(a.vel); dir=norm([f[0],V<m.best*1.25?-.06:.25,f[2]]); pull=.6; if(b&&a.pos[1]>b.pos[1]+500) dir=norm([f[0],.02,f[2]]);
  } else if(b){ const o=attackDir(a,b,r,L,to,dt); dir=o.dir; pull=o.pull; thr=o.thr; fine=o.fine; }
  // somebody well behind: round after them in a flat turn, a little upwards with speed to spare and downwards without. A climb straight over would end with no speed at all
  if((m.mode==='attack'||m.mode==='chase'||m.trick==='break'&&m.mode==='evade')&&dot(dir,at.f)<.1){
    const rh=norm([-at.f[2],0,at.f[0]]), s=dot(dir,rh); if(Math.abs(s)>.25) m.side=Math.sign(s); const up=clamp((V-m.best*1.05)/m.best*1.4,-.22,.5)+(m.plan?m.plan.up:0); if(m.plan) pull=Math.min(1,pull*m.plan.pull); dir=norm([rh[0]*m.side+at.f[0]*.15,up,rh[2]*m.side+at.f[2]*.15]);
  }
  else if(m.mode!=='evade'&&!fine){ const f=flat(at.f), h=flat(dir); if(f[0]*h[0]+f[2]*h[2]<.2){ const rh=[-f[2],0,f[0]], s=dot(h,rh); if(Math.abs(s)>.25) m.side=Math.sign(s); dir=norm([rh[0]*m.side+f[0]*.2,clamp(dir[1],-.12,.15),rh[2]*m.side+f[2]*.2]); } }          // the same on the way from place to place: round, not over the top
  // speed is life: below the speed where it turns well the nose goes down, and a fighter pilot saves some pull
  const soon=V-G*Math.max(0,at.f[1])*2; if(soon<stall*1.6) dir=norm([dir[0],Math.min(dir[1],lerp(-.3,.5,clamp((soon-stall*1.1)/(stall*.5),0,1))),dir[2]]);          // and it looks two seconds ahead in a climb
  if(!fine&&V<m.best*.85) pull*=clamp(.45+.55*(V-stall)/(m.best*.85-stall),.35,1);
  // keep clear of the others
  for(const o of aircraft) if(o!==a&&!o.crashed&&o!==hangar.plane){ const g=sub(o.pos,a.pos), D=len(g), rel=sub(o.vel,a.vel), vv=dot(rel,rel)||1, t=clamp(-dot(g,rel)/vv,0,2.2), miss=add(g,mul(rel,t)), R=(d.shape.wing.span+o.def.shape.wing.span)*.5+16; if(D<300&&len(miss)<R&&t>0){ const u=len(miss)>.5?mul(norm(miss),-1):at.u; dir=norm(add(dir,mul(add(u,[0,.25,0]),1.1*(1-t/2.6)))); fine=0; pull=Math.max(pull,.8); } }
  dir=keepHome(a,dir);
  if((m.check-=dt)<0){ m.check=.1; m.safe=lookOut(a,dir); }
  if(m.safe){ dir=wayOut(m.safe,at.f,V,stall); pull=1; fine=0; thr=V>m.best*1.3?.3:1; }
  steer(a,dir,pull,thr,dt,fine);
}
// The fight itself. Gives the direction to fly, how hard to pull and how much power; fires when the sight is on
function attackDir(a,b,r,L,to,dt){
  const m=a.mind, sk=skillOf(a), at=attitude(a.q), V=len(a.vel), bf=norm(b.vel), behind=dot(to,bf), closing=-dot(sub(b.vel,a.vel),to), stall=a.def.speeds.stall/KT; let thr=1, pull=sk.pull*(a.def.brain&&a.def.brain.pull||1), fine=0;
  m.wob[0]+=dt*1.3; m.wob[1]+=dt*.9; const stray=sk.aim*DEG*(1+Math.min(2,a.gload/5)), wob=add(mul(at.r,Math.sin(m.wob[0])*stray),mul(at.u,Math.sin(m.wob[1]*1.7+1)*stray*.8));
  const lead=leadOn(a,b.pos,m.seen.v), aim=norm(add(norm(lead.to),wob)), off=angleTo(aim,at.f), real=angleTo(norm(lead.to),at.f);
  let dir=aim;
  if(m.kind==='diver'){        // height first, then down through them, one burst, and away again
    const high=a.pos[1]-b.pos[1]; if(L>1000&&high<350&&!m.going){ const f=flat(r); return {dir:norm([f[0]*.6+(-f[2])*m.side*.5,.3,f[2]*.6+f[0]*m.side*.5]),pull:.5,thr:1,fine:0}; }
    m.going=true; if(L<130||L<800&&dot(to,at.f)<.55||closing<-5&&L<700){ m.going=false; m.side=-m.side; setMode(m,'extend'); return {dir:flat(a.vel),pull:.4,thr:1,fine:0}; }
  } else if(m.kind==='gunship'){      // no dogfighter: comes straight at them, and lets its gunner do the rest
    pull=Math.min(pull,.7); if(L<150){ dir=norm(add(at.f,mul(at.r,m.side*.6))); thr=.8; }
  } else {
    if(L>700) dir=norm(add(sub(add(b.pos,mul(m.seen.v,clamp(L/(V+60),0,3.5))),a.pos),[0,Math.min(120,L*.06),0]));         // cut the corner
    else if(behind>.2&&closing>38&&L<closing*3.4){ dir=norm(add(sub(add(b.pos,mul(bf,-90)),a.pos),[0,closing*1.1,0])); thr=closing>60?0:.35; }        // too fast behind a slower one: up and over, not past it
    else if(behind<-.3&&L<420&&off>.35) dir=norm(add(to,[0,V>m.best?.35:-.12,0]));         // passed head-on: round after them, upwards with speed to spare
    // a lighter plane wins every turning contest: keep the speed, go past, and come back for another go
    if(faster(a,b)&&L<650&&off>1&&V<m.best*1.12&&sk.dodge>.5){ setMode(m,'extend'); return {dir:flat(a.vel),pull:.4,thr:1,fine:0}; }
    if(behind>.6&&L<260&&closing>12) thr=Math.min(thr,clamp(.9-closing*.03,0,1));
  }
  // nose to nose: never straight down the other's sights. Come past a little to one side, and swing about on the way
  if(m.kind!=='diver'&&!faster(a,b)&&behind<-.3&&-dot(to,attitude(b.q).f)>.94&&L<1500&&L>110&&m.burst<=0){ const w=Math.sin(a.time*1.9+m.wob[0]*.2), o=clamp(L*.16,50,110)*(.3+sk.dodge*.7); dir=norm(add(r,add(mul(at.r,m.side*o*(1+.5*w)),[0,o*(.35+.6*Math.cos(a.time*1.3)),0]))); return {dir,pull,thr,fine:0}; }
  if(off<.25&&L<sk.range*1.5) fine=sk.track;
  // the trigger: short bursts, near enough, with the sight close to the right spot
  m.rest-=dt; if(m.burst>0){ m.burst-=dt; a.firing=a.rounds>0&&real<sk.cone*DEG*2.2; if(m.burst<=0) m.rest=sk.rest*rnd(1.3,.8); }
  else if(m.rest<0&&L<sk.range&&L>25&&off<(sk.cone+Math.min(3,400/L))*DEG&&real<(sk.cone+sk.aim+1)*DEG&&a.rounds>0&&a.def.arms&&a.def.arms.guns.length&&!friendAhead(a,at.f,L)) m.burst=sk.burst*rnd(1.3,.7);
  return {dir,pull,thr,fine};
}
const friendAhead=(a,f,L)=>aircraft.some(o=>{ if(o===a||o.team!==a.team||o.crashed) return false; const g=sub(o.pos,a.pos), k=dot(g,f); return k>0&&k<L&&len(sub(g,mul(f,k)))<14; });
// The model they fly by: the same as the player's when they are close, and the light one further away, where nobody can tell
function modelFor(a){
  const want=modern(S)&&len(sub(a.pos,S.pos))<(a.handling==='standard'?4600:4000)?'standard':'easy'; if(a.handling===want) return; const was=modern(a); a.handling=want; if(modern(a)!==was) takeOver(a);
}
function pilots(dt){ for(const a of aircraft) if(a.mind&&!a.crashed&&!a.afloat){ modelFor(a); if(a.downed) falling(a,dt); else think(a,dt); } if(S.downed&&!S.crashed) falling(S,dt); }
