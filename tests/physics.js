// node tests/physics.js
// The flight model that works from the shape of the plane, and the difficulty settings: performance against the targets in the
// plane's file, spins, landings, fuel, wind, damage, and changing the difficulty in the middle of a flight.
'use strict';
const fs=require('fs'), path=require('path'), {open,ROOT}=require('./browser.js');
let bad=0; const check=(ok,what,more='')=>{ console.log((ok?'  ok   ':'  FAIL ')+what+(ok?'':'  '+(typeof more==='string'?more:JSON.stringify(more)))); if(!ok) bad++; };
const page=path.join(ROOT,'index.html');

// helpers that run inside the game's page
const INSIDE=()=>{
  window.FLYER={};
  // the same wind every time, however many pictures were drawn before. The recorded flights bring their own dice, so these are put back each time
  let seed=7; const dice=()=>{ seed=(Math.imul(seed,1103515245)+12345)&0x7fffffff; return seed/0x7fffffff; }; FLYER.seed=n=>{ seed=n; Math.random=dice; }; FLYER.seed(7);
  FLYER.lim=(v,a=-1,b=1)=>Math.max(a,Math.min(b,v));
  // most tests want to know when a hit happens, so the luck that softens it is off. `Hits` turns it on and checks what follows
  const luck=spared; FLYER.luck=on=>{ spared=on?luck:()=>false; }; FLYER.luck(false);
  FLYER.go=(mode,lv,own={})=>{ setLevel(lv); for(const k in own) setRule(k,own[k]); start(mode); paused=true; };
  FLYER.calm={wind:'none',failures:'never'};
  // flies with fn(t) giving the controls; stops at a crash, or when fn says stop
  FLYER.fly=(sec,fn)=>{ for(let i=0;i<sec*120;i++){ const c=fn(i/120)||{}; ctl.pitch=c.pitch||0; ctl.roll=c.roll||0; ctl.yaw=c.yaw||0; if(c.thr!=null) S.thr=c.thr; if(c.flaps!=null) S.flaps=c.flaps; S.brake=!!c.brake; step(1/120); if(S.crashed||c.stop) return i/120; } return sec; };
  FLYER.kt=()=>len(S.wind?sub(S.vel,S.wind):S.vel)*KT;
  // steady flight worked out from the plane's file: stall, climb, top speed and ceiling
  FLYER.numbers=id=>{ const d=PLANES[id], v0=d.targets.top/KT*.75, top=d.flaps.length-1;
    const sweep=(from,to,by,o,fn)=>{ let g=null; for(let s=from;by>0?s<=to:s>=to;s+=by){ const r=steady(d,{speed:s,guess:g,...o}); if(r.ok) g=r; if(fn(s,r)===false) break; } };
    const climb=h=>{ let b=-99; const fn=(s,r)=>{ if(!r.ok||r.margin<.02) return false; b=Math.max(b,s*Math.sin(r.climb)*196.85); }; sweep(v0,v0*.3,-.5,{height:h,thr:1},fn); sweep(v0,v0*2,.5,{height:h,thr:1},fn); return b; };
    const stall=f=>{ let b=NaN; sweep(v0,8,-.1,{flaps:f,thr:0},(s,r)=>{ if(!r.ok||r.margin<-.05||r.elev>1) return false; b=s*KT; }); return b; };
    let fast=0, high=0; sweep(v0,v0*2.2,.2,{},(s,r)=>{ if(!r.ok||r.thr>1) return false; fast=s*KT; }); for(let h=0;h<14000;h+=100) if(climb(h)>=100) high=h*FT; else break;
    return {want:d.targets,got:{stall:stall(0),stallFlaps:stall(top),climb:climb(0),top:fast,ceiling:high}}; };
  // how fast it rolls with the stick hard over, and how much runway it needs, flown on Hard
  FLYER.hands=()=>{ const o={}; FLYER.go('free','hard',FLYER.calm); FLYER.fly(4,()=>({thr:.8,pitch:FLYER.lim(-S.vel[1]*.05),roll:FLYER.lim(-attitude(S.q).roll*2)})); let most=0; FLYER.fly(1.5,()=>{ most=Math.max(most,-S.w[2]/DEG); return {thr:.8,roll:1}; }); o.roll=most;
    FLYER.go('takeoff','hard',FLYER.calm); const go=S.def.speeds.liftOff, z=S.pos[2], f=S.def.flaps.length>1?1:0; S.flaps=f; S.flapAng=S.def.flaps[f].deg*DEG;
    FLYER.fly(40,()=>{ const at=attitude(S.q), V=FLYER.kt(); return {thr:1,flaps:f,pitch:V>go-4?.45:0,yaw:FLYER.lim(-(S.pos[0]*.05+at.hdg*3-S.w[1])),stop:!S.onGround&&S.airTime>.5}; }); o.run=Math.abs(S.pos[2]-z); o.up=!S.onGround; return o; };
  // flies the five figures of the aerobatic box, one after the other
  FLYER.show=lv=>{ FLYER.go('box',lv,FLYER.calm); let phase='fly', n=0, t0=0, say=[], dir=null; const lim=FLYER.lim;
    const end=FLYER.fly(240,t=>{ const s=game.show, at=attitude(S.q), V=len(S.vel), up=at.u[1], f=at.f, bank=at.roll; if(s.n>=FIGURES.length) return {stop:true};
      if(s.n!==n){ n=s.n; phase='fly'; t0=t; say.push(t.toFixed(0)); }
      const level=y=>({thr:1,pitch:lim((lim((y-S.pos[1])*.1,-12,12)-S.vel[1])*.04-S.w[0]*.6,-.55,.55),roll:lim(-bank*1.5+S.w[2]*.3,-.55,.55)});
      const back=Math.atan2(BOX.at[0]-S.pos[0],-(BOX.at[1]-S.pos[2])), turn=Math.atan2(Math.sin(back-at.hdg),Math.cos(back-at.hdg)), far=Math.hypot(BOX.at[0]-S.pos[0],BOX.at[1]-S.pos[2]), g=S.def.shape.limits.g[1];
      const pull=()=>lim(Math.min((S.margin-.05)*8,1,modern(S)?(5-S.gload)*.5+.5:1),.2,1);
      if(phase==='fly'){ const need=n===1||n===3?68:62, y=n===4?620:n===3?350:450;
        if(t-t0>2&&V>need&&Math.abs(bank)<.1&&Math.abs(f[1])<.12&&Math.abs(S.pos[1]-y)<90&&(far<420||Math.abs(turn)<.5)){ phase='go'; t0=t; }
        else if(far>350&&Math.abs(turn)>.35){ const want=lim(turn*1.5,-1,1); return {thr:1,pitch:lim((modern(S)?.28:0)+(lim((y-S.pos[1])*.15,-12,12)-S.vel[1])*.05-S.w[0]*.3,-.5,.6),roll:lim((want-bank)*1.2+S.w[2]*.3,-.55,.55)}; }
        else return level(y); }
      const roundTo=(target,k=2)=>lim(Math.atan2(Math.sin(target-bank),Math.cos(target-bank))*k+S.w[2]*.35);
      if(n===0) return t-t0<.6?{thr:1,pitch:.35}:{thr:1,pitch:up<0?-.12:0,roll:Math.abs(s.roll)<5.6?1:roundTo(0)};
      if(n===1) return {thr:1,pitch:s.loop<5.6?pull():lim(-f[1]*2-S.w[0]),roll:0};
      if(n===2){ const over=Math.abs(s.roll)>2.6||s.over>0; return {thr:1,pitch:over?lim(f[1]*2.5+S.vel[1]*.03-S.w[0]*.6-.15,-.8,.3):0,roll:over?roundTo(Math.PI):1}; }
      if(n===3) return s.loop<2.75?{thr:1,pitch:pull(),roll:0}:up<.9?{thr:1,pitch:0,roll:Math.abs(s.roll)<2.2?1:roundTo(0)}:level(S.pos[1]);
      if(!s.flat||s.least>-.2&&Math.abs(s.roll)<2.7) return {thr:.3,pitch:0,roll:Math.abs(s.roll)<2.4?1:roundTo(Math.PI)};
      return s.least>-.8||f[1]<-.15?{thr:.1,pitch:pull(),roll:0}:level(S.pos[1]); });
    return {points:game.show.points,out:+game.show.out.toFixed(1),sec:Math.round(end),crashed:S.crashed,why:S.crashed?$('rText').textContent:'',at:S.pos.map(Math.round),phase,say,title:$('rTitle').textContent,score:$('rScore').textContent,broken:S.broken,strain:+S.strain.toFixed(2)}; };
  // an engine failure over the sea: glide, slow down just above the water, and put it on gently
  FLYER.ditch=(lv,until=99)=>{ FLYER.go('free',lv,FLYER.calm); S.pos=[-6000,160,7000]; S.q=qEuler(Math.PI,0,0); S.w=[0,0,0]; S.vel=[0,-2,S.def.speeds.approach*.95/KT]; if(S.def.retract){ S.gearUp=true; S.gearAt=1; } takeOver(S); S.out='failed'; let wet=null, say=new Set();
    const go=S.def.speeds.approach*.85/KT; FLYER.fly(150,t=>{ if(S.afloat){ wet=wet??t; return {stop:S.landing.shown||t-wet>until}; } const at=attitude(S.q), up=S.pos[1]-S.def.gearHeight*(S.gearAt>.5?.6:1), V=len(S.vel); const c=coaching(FLYER.kt(),up,null); if(c) say.add(c.msg);
      if(up>9) return {thr:0,pitch:FLYER.lim(((-4+(V-go)*1.1)*DEG-at.pitch)*3-S.w[0]*1.2,-.6,.7),roll:FLYER.lim(-at.roll*2+S.w[2]*.4)};
      const sink=-Math.max(.45,up*.3); return {thr:0,pitch:FLYER.lim((sink-S.vel[1])*.3-S.w[0]*1.2,-.5,.9),roll:FLYER.lim(-at.roll*2+S.w[2]*.4)}; });
    return {title:$('rTitle').textContent,text:$('rText').textContent,score:$('rScore').textContent,crashed:S.crashed,afloat:!!S.afloat,slid:S.landing?Math.round(Math.hypot(S.pos[0]-S.landing.from[0],S.pos[2]-S.landing.from[1])):0,wait:wet,say:[...say],y:+S.pos[1].toFixed(2)}; };
  // a person with a keyboard: keys are on or off, and everything is seen and decided late. "lets go": hands off everything, and the brakes only five seconds later
  FLYER.person=(lv,style,n)=>{ const A=S.def.speeds.approach, late=.28-.1*(n%3), top=S.def.flaps.length-1, seen=[], key={p:0,r:0,y:0}, c={p:0,r:0,y:0}; let next=0, td=null, rolled=0; FLYER.seed(n*977+13); FLYER.go('landing',lv,{failures:'never'});
    const move=(a,t)=>{ const rate=(t===0||t*a<0?6:2.6)/120; return a+Math.max(-rate,Math.min(rate,t-a)); }, press=(e,d)=>Math.abs(e)<d?0:Math.sign(e);
    FLYER.fly(150,T=>{ const at=attitude(S.q), up=S.pos[1]-surfaceHeight(S.pos[0],S.pos[2])-S.def.gearHeight; seen.push({T,roll:at.roll/DEG,hdg:at.hdg/DEG,x:S.pos[0],z:S.pos[2],vx:S.vel[0],vy:S.vel[1],kt:FLYER.kt(),up,down:S.onGround}); while(seen.length>1&&seen[1].T<=T-late) seen.shift(); const o=seen[0]; if(td==null&&S.landing) td=S.landing.fpm;
      if(T>=next){ next=T+.12; if(td==null||(!o.down&&o.up>.6)){ const path=-Math.max(.2,Math.min(5,(S.pos[1]-17.6)/Math.max(60,o.z-380)*len(S.vel))), want=o.up<5?-.9:o.z<600?Math.min(path,-1.1):path; key.p=press((want-o.vy)*1.6+(o.up>12?(o.kt-A*.95)*.25:0)-S.w[0]/DEG*.35,1.4); key.r=press((o.up<4?0:Math.max(-12,Math.min(12,-(o.x*.12+o.vx*1.3))))-o.roll+S.w[2]/DEG*.3,3); key.y=0; }
        else { key.p=style==='holds the nose up'&&o.kt>30?1:0; key.r=0; key.y=style==='steers and brakes'?press(-(o.hdg+o.x*.4),3):0; } }
      c.p=move(c.p,key.p); c.r=move(c.r,key.r); c.y=move(c.y,key.y); return {pitch:c.p,roll:c.r,yaw:c.y,thr:o.up<5||td!=null?0:Math.max(0,Math.min(o.z<600?.45:.8,.35+(A*.95-o.kt)*.05)),flaps:o.up<150?top:0,brake:td!=null&&S.onGround&&(/brakes/.test(style)||style==='lets go'&&(rolled+=1/120)>5),stop:td!=null&&len(S.vel)<2}; });
    return {lv,style,n,fpm:td,end:S.crashed?$('rText').textContent:len(S.vel)<2?'fine':'still rolling'}; };
  // off the ship: full power, and a steady climb once it has left the deck. pull: degrees of nose up, 0 for no hands at all
  FLYER.launch=pull=>{ const o={low:99,off:null}; FLYER.fly(16,()=>{ const s=shipSide(S.pos)[1], at=attitude(S.q); if(s<DECK.bow){ if(o.off===null) o.off=Math.round(FLYER.kt()); o.low=Math.min(o.low,S.pos[1]-S.def.gearHeight); }
      return {thr:1,pitch:pull&&s<DECK.bow+8?FLYER.lim((pull*DEG-at.pitch)*3-S.w[0]*1.2,-.3,.6):0,roll:pull?FLYER.lim(-at.roll*2+S.w[2]*.4):0,stop:S.crashed||S.afloat}; });
    o.up=Math.round(S.pos[1]); o.end=S.crashed?$('rText').textContent:S.afloat?'afloat':'flying'; return o; };
  // down to the ship: no flare, power off over the deck, and the wire does the rest
  FLYER.aboard=()=>{ const speed=S.def.speeds.approach*.8/KT, say=new Set(); let miss=0, far=null;
    FLYER.fly(300,t=>{ const at=attitude(S.q), [off,s]=shipSide(S.pos), dist=s-ship.field.len/2+ship.field.touch, up=S.pos[1]-DECK.top-S.def.gearHeight, V=FLYER.kt()/KT, side=S.vel[0]*ship.c+S.vel[2]*ship.s, along=dot(S.vel,shipWay())-ship.v;
      if(Math.round(t*120)%60===0){ const m=coaching(FLYER.kt(),Math.max(0,S.pos[1]-floorFor(S)-S.def.gearHeight),approach(at)); if(m){ say.add(m.title.replace(/[\d.]+ k?m/,'#')+': '+m.msg); if(dist>150&&/Power off|Wheels up/.test(m.msg)) far=m.msg; } }
      if(S.onGround) return {thr:0,brake:!S.wire,stop:S.crashed||S.landing&&S.landing.shown};
      const low=Math.tan(3*DEG)*Math.max(dist,0)-up; miss=FLYER.lim(miss+low*.001,-1.2,1.2); const sink=FLYER.lim(low*.25+miss,-1.5,1.5)-Math.tan(3*DEG)*Math.max(8,along), bank=FLYER.lim(-(off*.012+side*.05),-.3,.3), pull=FLYER.lim((sink-S.vel[1])*.12-S.w[0]*1.2,-.6,.6);
      if(rules.handling==='real'&&up>45&&Math.abs(pull)>.15) S.trim+=FLYER.lim(pull,-.3,.3)*.2/120; if(dist<1500) S.gearUp=false;
      return {flaps:Math.min(2,S.def.flaps.length-1),thr:dist<40?0:FLYER.lim(.35+(speed-V)*.08,0,1),pitch:pull,roll:FLYER.lim((bank-at.roll)*2+S.w[2]*.4),stop:S.crashed||S.afloat}; });
    return {end:S.crashed||S.afloat?$('rText').textContent:S.landing&&S.landing.shown?'aboard':'still flying',wire:S.landing&&S.landing.wire||0,fpm:S.landing&&S.landing.fpm,title:$('rTitle').textContent,text:$('rText').textContent,next:$('rCont').textContent,far,say:[...say]}; };
  // the same with a keyboard, seen and decided late
  FLYER.deckhand=(lv,n)=>{ const A=S.def.speeds.approach, late=.28-.1*(n%3), top=S.def.flaps.length-1, seen=[], key={p:0,r:0}, c={p:0,r:0}; let next=0, round=false; FLYER.seed(n*977+13); FLYER.go('trap',lv,{failures:'never'});
    const move=(a,t)=>{ const rate=(t===0||t*a<0?6:2.6)/120; return a+Math.max(-rate,Math.min(rate,t-a)); }, press=(e,d)=>Math.abs(e)<d?0:Math.sign(e);
    FLYER.fly(300,T=>{ const at=attitude(S.q), [x,s]=shipSide(S.pos), up=S.pos[1]-DECK.top-S.def.gearHeight; seen.push({T,roll:at.roll/DEG,x,d:s-ship.field.len/2+ship.field.touch,vx:S.vel[0]*ship.c+S.vel[2]*ship.s,vy:S.vel[1],kt:FLYER.kt(),up}); while(seen.length>1&&seen[1].T<=T-late) seen.shift(); const o=seen[0];
      if(T>=next){ next=T+.12; const V=len(S.vel)-ship.v, way=.06; if(!S.wire&&o.d<-45&&!S.crashed) round=true; const path=round?3:-way*V+Math.max(-1.6,Math.min(2.2,(way*(o.d+10)-o.up)*.3)); key.p=press((path-o.vy)*1.6+(o.up>6?(o.kt-A*.92)*.2:0)-S.w[0]/DEG*.35,1.4); key.r=press(Math.max(-12,Math.min(12,(Math.max(-3,Math.min(3,-o.x*.1))-o.vx)*4))-o.roll+S.w[2]/DEG*.3,2); if(S.onGround) key.p=key.r=0; }
      c.p=move(c.p,key.p); c.r=move(c.r,key.r); const aboard=S.landing&&S.onGround; return {pitch:c.p,roll:c.r,thr:round?1:o.d<35||aboard?0:Math.max(0,Math.min(.8,.35+(A*.92-o.kt)*.05)),flaps:top,brake:aboard&&!S.wire&&!round,stop:S.crashed||S.afloat||S.landing&&S.landing.shown||round&&o.up>40}; });
    return {lv,n,wire:S.landing&&S.landing.wire||0,fpm:S.landing&&S.landing.fpm,end:S.crashed||S.afloat?$('rText').textContent:S.landing&&S.landing.shown?S.landing.wire?'wire':'no wire':round&&S.pos[1]>50?'went round':'still flying'}; };
  // slows to a stall, holds full back stick and full rudder, then recovers the way a pilot is taught
  FLYER.spin=(hand,dir)=>{ FLYER.go('free','normal',{handling:hand}); S.pos[1]+=3000; const y=S.pos[1], o={most:0,turn:0,alpha:0}; let kick=null, n=0;
    FLYER.fly(64,t=>{ const at=attitude(S.q); if(kick===null&&(S.margin<.01||S.stall||t>40)) kick=t;
      if(kick===null){ const want=FLYER.lim((y-S.pos[1])*.1-S.vel[1]*.35,-6,16); return {thr:0,pitch:FLYER.lim(((Math.max(at.pitch/DEG,-5)+want)*DEG-at.pitch)*4-S.w[0]*1.5,-.3,1),roll:FLYER.lim(-at.roll*2+S.w[2]*.5),yaw:FLYER.lim(S.slip*3)}; }
      if(t-kick>12){ n++; o.turn+=len(S.w)/DEG; o.alpha+=S.alpha/DEG; } return {thr:0,pitch:1,yaw:dir,stop:t-kick>22}; });
    o.turn/=n; o.alpha/=n; o.after=null;
    FLYER.fly(12,t=>{ if(o.after===null&&Math.abs(S.w[1])<15*DEG&&Math.abs(S.w[2])<25*DEG&&S.alpha<14*DEG) o.after=t; return {thr:0,pitch:t<.8?0:o.after===null?-.6:.3,yaw:o.after===null?-dir:0}; });
    o.crashed=S.crashed; return o; };
  // lands on the main runway: down the slope, flare, brake. Slips into a crosswind
  // on one engine: rudder against the turn, a little faster, and the wheels and the last flaps only when the runway is sure
  FLYER.land=(ap=fieldById('home'))=>{ const one=!!S.dead, speed=S.def.speeds.approach*(one?.86:.78)/KT+(weather.on?weather.speed*.1:0), ground=S.def.shape.wheels; let widest=0;
    FLYER.fly(one?220:140,t=>{ const at=attitude(S.q), dist=S.pos[2]-ap.z-ap.len/2+touchZone(ap), off=S.pos[0]-ap.x, up=S.pos[1]-ap.elev-S.def.gearHeight, V=FLYER.kt()/KT; if(S.onGround) widest=Math.max(widest,Math.abs(off));
      if(S.onGround) return {thr:0,brake:V*KT<60,pitch:ground[0].brake?.6:.15,yaw:FLYER.lim(-(off*.03+at.hdg*2.5+S.vel[0]*.1)),roll:S.wind?FLYER.lim(-S.wind[0]*.08):0,stop:S.landing&&S.landing.shown};
      const flare=up<6, sink=flare?-Math.max(.5,up*.3):FLYER.lim((Math.tan(3*DEG)*Math.max(dist,0)-up)*.25,-1.5,1.5)-Math.tan(3*DEG)*Math.max(8,-S.vel[2]), bank=FLYER.lim(-(off*.012+S.vel[0]*.05),-.3,.3);
      const pull=FLYER.lim((sink-S.vel[1])*(flare?.3:.12)-S.w[0]*1.2,-.6,flare?.9:.6); if(rules.handling==='real'&&up>45&&Math.abs(pull)>.15) S.trim+=FLYER.lim(pull,-.3,.3)*.2/120;      // trims away a steady push, like anyone would
      if(one){ if(dist<1500) S.gearUp=false; }
      return {flaps:one?dist<900?1:0:Math.min(2,S.def.flaps.length-1),thr:flare?0:FLYER.lim(.35+(speed-V)*.08,0,1),pitch:pull,roll:FLYER.lim((bank-at.roll)*2+S.w[2]*.4),yaw:up<12?FLYER.lim(-at.hdg*3+S.w[1]):one?FLYER.lim(S.slip*6+S.w[1]*.5):0}; });
    return {crashed:S.crashed,why:$('rText').textContent,fpm:S.landing&&S.landing.fpm,stopped:!!(S.landing&&S.landing.shown),widest,score:$('rScore').textContent,rank:game.rank}; };
  // puts it down on the runway at a given sink rate
  FLYER.drop=fpm=>{ S.pos=[0,13.7,300]; S.q=qEuler(0,6*DEG,0); S.w=[0,0,0]; S.vel=[0,-fpm/196.85,-31]; S.airTime=10; S.onGround=false; let hops=0, was=false, high=0;
    FLYER.fly(8,()=>{ if(S.onGround&&!was) hops++; was=S.onGround; if(hops) high=Math.max(high,S.pos[1]-13.6); return {thr:0,flaps:2}; }); return {crashed:S.crashed,hops,high,why:$('rText').textContent}; };
};

async function numbers(p){
  for(const id of await p.evaluate(()=>FLEET)){
    const r=await p.evaluate(async id=>{ await loadPlane(id); become(S,id); const o=FLYER.numbers(id), h=FLYER.hands(); become(S,DATA.first); return {...o,...{got:{...o.got,roll:h.roll,run:h.run}}}; },id), name={stall:'stall speed',stallFlaps:'stall speed with flaps',climb:'climb rate',top:'top speed',ceiling:'ceiling',roll:'roll rate',run:'takeoff run'};
    for(const k in name){ const off=r.got[k]/r.want[k]-1; check(Math.abs(off)<(k==='roll'||k==='run'?.15:.1),`${id}: ${name[k]} ${Math.round(r.got[k])}, target ${r.want[k]} (${off>0?'+':''}${Math.round(off*100)}%)`); }
  }
}
async function flying(p){
  for(const [hand,name] of [['standard','Standard'],['real','Realistic']]){
    const r=await p.evaluate(hand=>{ const o={}; FLYER.go('takeoff','normal',{handling:hand}); let roll=0, up=null, wide=0;
      FLYER.fly(60,t=>{ const at=attitude(S.q), V=FLYER.kt(); if(S.onGround){ roll=Math.abs(S.pos[2]-o.z0||0); wide=Math.max(wide,Math.abs(S.pos[0])); } else if(up===null) up=t; return {thr:1,pitch:S.onGround?(V>S.def.speeds.liftOff-4?.45:0):FLYER.lim((9*DEG-at.pitch)*2-S.w[0]),roll:S.onGround?0:FLYER.lim(-at.roll*2),yaw:S.onGround?FLYER.lim(-(S.pos[0]*.05+at.hdg*3+S.w[1]*-1)):0}; });
      o.up=up; o.wide=wide; o.high=S.pos[1]; o.crashed=S.crashed;
      FLYER.go('free','normal',{handling:hand}); const y=S.pos[1]; FLYER.fly(60,()=>{}); const at=attitude(S.q); o.hands={crashed:S.crashed,bank:Math.abs(at.roll)/DEG,drop:Math.abs(S.pos[1]-y),finite:S.pos.every(Number.isFinite)}; return o; },hand);
    check(!r.crashed&&r.up<30&&r.high>100&&r.wide<12,name+': takes off and climbs away',r); check(!r.hands.crashed&&r.hands.bank<15&&r.hands.drop<200&&r.hands.finite,name+': flies a minute hands off',r.hands);
  }
  for(const dir of [1,-1]){ const r=await p.evaluate(dir=>FLYER.spin('real',dir),dir); check(r.turn>70&&r.alpha>25&&r.after!==null&&r.after<4&&!r.crashed,'Realistic: spins to the '+(dir>0?'right':'left')+' ('+Math.round(r.turn)+' degrees a second) and recovers in '+(r.after===null?'-':r.after.toFixed(1))+' s',r); }
  for(const h of ['level','easy','standard']){ const r=await p.evaluate(h=>[FLYER.spin(h,1),FLYER.spin(h,-1)],h); check(r.every(x=>x.turn<60&&x.alpha<24),({level:'Relaxed',easy:'Easy',standard:'Standard'})[h]+': cannot be made to spin',r); }
  const d=await p.evaluate(()=>['standard','real'].map(h=>{ FLYER.go('takeoff','normal',{handling:h}); FLYER.fly(60,()=>({thr:1,flaps:1,pitch:S.onGround?(FLYER.kt()>55?.45:0):FLYER.lim((8*DEG-attitude(S.q).pitch)*2-S.w[0]),roll:S.onGround?0:FLYER.lim(-attitude(S.q).roll*2),yaw:S.onGround?FLYER.lim(-(S.pos[0]*.05+attitude(S.q).hdg*3-S.w[1])):0,stop:S.pos[1]>90})); FLYER.fly(2.5,()=>({thr:1,pitch:-.6})); return S.vel[1]; })); check(d.every(v=>v<-1),'pushing the stick brings the nose down at full power after takeoff',d);
  const g=await p.evaluate(()=>{ FLYER.go('free','normal',{handling:'real'}); const a=FLYER.kt(); S.trim+=.1; FLYER.fly(25,()=>{}); const slow=FLYER.kt(), y=attitude(S.q).pitch; return {a,slow,y}; }); check(g.slow<g.a-3,'Realistic: trimming nose up slows it down',g);
}
async function landings(p){
  for(const h of ['level','easy','standard','real']){ const r=await p.evaluate(h=>{ FLYER.go('landing','normal',{handling:h}); return FLYER.land(); },h); check(!r.crashed&&r.stopped&&r.fpm<600&&r.widest<8,'lands and stops: '+h+' ('+r.fpm+' ft/min)',r); }
  for(const [h,w] of [['standard',10],['standard',18],['real',10],['real',18]]){ const r=await p.evaluate(([h,w])=>{ FLYER.go('landing','hard',{handling:h,landing:1080,failures:'never'}); weather.from=90*DEG; weather.speed=w/KT; weather.gust=.2; return FLYER.land(); },[h,w]); check(!r.crashed&&r.stopped,`lands in a ${w} knot crosswind: ${h}`,r); }
  for(const [lv,ok,no] of [['relaxed',1300,1500],['normal',1000,1180],['hard',700,900],['expert',600,800]]){
    const r=await p.evaluate(([lv,ok,no])=>[ok,no].map(f=>{ FLYER.go('landing',lv,FLYER.calm); return FLYER.drop(f); }),[lv,ok,no]); check(!r[0].crashed&&r[1].crashed&&/too hard/.test(r[1].why),`${lv}: survives ${ok} ft/min, not ${no}`,r); }
  const b=await p.evaluate(()=>{ FLYER.go('landing','normal',{handling:'real'}); return FLYER.drop(950); }); check(!b.crashed&&b.high<1.5,'the springs soak up a hard landing without throwing it back up',b);
  // what is drawn must settle onto the wheels: no sudden change in how fast it sinks, pitches or banks, and no wheel deep in the runway
  const snap=(h,[pitch,roll,sink],plain)=>p.evaluate(([h,pitch,roll,sink,plain])=>{
    FLYER.go('landing','normal',{handling:h}); weather.on=false; S.wind=null; S.pos=[0,12+S.def.gearHeight+.55,300]; S.q=qEuler(0,pitch*DEG,roll*DEG); S.vel=[0,-sink,-30]; S.w=[0,0,0]; S.flaps=2; S.thr=0;
    const seen=plain?a=>a:poseOf, top=[0,0,0]; let was=null, v=null, deep=0, touched=false;
    FLYER.fly(3,()=>{ const o=seen(S), at=attitude(o.q), q=[o.pos[1],at.pitch/DEG,at.roll/DEG], u=was&&q.map((x,k)=>(x-was[k])*120); touched=touched||S.onGround; for(const w of S.def.shape.wheels) deep=Math.max(deep,12-o.pos[1]-qRot(o.q,w.at)[1]);
      if(v&&S.time>.1) u.forEach((x,k)=>top[k]=Math.max(top[k],Math.abs(x-v[k]))); was=q; v=u; return {}; });
    const o=seen(S); return {top:top.map(x=>+x.toFixed(2)),deep:+deep.toFixed(3),touched,crashed:S.crashed,left:Math.hypot(o.pos[1]-S.pos[1],...o.q.map((x,k)=>x-S.q[k]))}; },[h,pitch,roll,sink,plain]);
  const fine=r=>r.touched&&!r.crashed&&r.top[0]<.5&&r.top[1]<6&&r.top[2]<6&&r.deep<.16;
  for(const h of ['level','easy','standard','real']) for(const [name,c] of [['with no flare',[-4,0,1.9]],['after a flare',[6,0,.8]],['on one wheel',[3,7,1.3]]]){ const r=await snap(h,c); check(fine(r)&&r.left<.01,`touches down smoothly ${name}: ${h}`,r); }
  const raw=await snap('easy',[-4,0,1.9],true); check(!fine(raw),'and that check does notice a snap',raw);
}
// every finished plane, at every level: leaves the runway, flies hands off, lands, and does its own challenge
async function planes(p){
  for(const id of await p.evaluate(()=>FLEET)){ const r=await p.evaluate(async id=>{ await loadPlane(id); become(S,id); const o={real:[1,-1].map(d=>FLYER.spin('real',d)),hard:[1,-1].map(d=>FLYER.spin('standard',d)),easy:FLYER.spin('easy',1)}; become(S,DATA.first); return o; },id);
    check(r.real.every(x=>x.turn>60&&x.alpha>24&&x.after!==null&&x.after<5&&!x.crashed),`${id}: on Expert it spins both ways and recovers`,r.real); check([...r.hard,r.easy].every(x=>x.turn<60&&x.alpha<25&&x.after!==null),`${id}: on the easier levels it cannot be made to spin`,[r.hard,r.easy]); }
  const ids=await p.evaluate(()=>FLEET.filter(id=>id!==DATA.first)); check(ids.length>0,'there are more planes than the first');
  for(const id of ids){ const name=await p.evaluate(async id=>{ await loadPlane(id); become(S,id); return S.def.name; },id);
    for(const lv of ['relaxed','normal','hard','expert']){ const r=await p.evaluate(([id,lv])=>{ const o={}; become(S,id); FLYER.seed(7); FLYER.go('takeoff',lv,FLYER.calm); let up=null, wide=0; const go=S.def.speeds.liftOff;
        FLYER.fly(45,()=>{ const at=attitude(S.q), V=FLYER.kt(); if(S.onGround) wide=Math.max(wide,Math.abs(S.pos[0])); else if(up===null&&S.pos[1]>12+S.def.gearHeight+2) up=660-S.pos[2]; return {thr:1,flaps:S.def.flaps.length>1&&S.time<20?1:0,pitch:S.onGround?(V>go-4?.45:0):FLYER.lim((9*DEG-at.pitch)*2-S.w[0]),roll:S.onGround?0:FLYER.lim(-at.roll*2),yaw:S.onGround?FLYER.lim(-(S.pos[0]*.05+at.hdg*3-S.w[1])):0}; });
        o.takeoff={ran:up&&Math.round(up),wide,high:S.pos[1],crashed:S.crashed};
        FLYER.go('free',lv,FLYER.calm); const y=S.pos[1]; FLYER.fly(45,()=>({})); const at=attitude(S.q); o.hands={crashed:S.crashed,bank:Math.abs(at.roll)/DEG,drop:Math.abs(S.pos[1]-y),margin:S.margin};
        FLYER.go('landing',lv,FLYER.calm); o.land=FLYER.land(); return o; },[id,lv]);
      check(!r.takeoff.crashed&&r.takeoff.ran<600&&r.takeoff.high>90&&r.takeoff.wide<12,`${name}, ${lv}: takes off (${r.takeoff.ran} m)`,r.takeoff); check(!r.hands.crashed&&r.hands.bank<25&&r.hands.drop<260,`${name}, ${lv}: flies hands off`,r.hands); check(!r.land.crashed&&r.land.stopped&&r.land.fpm<480&&r.land.widest<9,`${name}, ${lv}: lands (${r.land.fpm} ft/min)`,r.land); }
    if(await p.evaluate(id=>PLANES[id].special&&PLANES[id].special.mode==='strip',id)) for(const lv of ['relaxed','normal','hard','expert']){
      const r=await p.evaluate(([id,lv])=>{ become(S,id); FLYER.seed(7); FLYER.go('strip',lv); const o=FLYER.land(fieldById('pine')); o.title=$('rTitle').textContent; o.best=bests('strip',game.rank)[id]; return o; },[id,lv]); check(!r.crashed&&/^Stopped in \d+ m$/.test(r.title)&&r.best===+r.title.match(/\d+/)[0]&&r.best<220,`${name}, ${lv}: lands on the dirt strip. ${r.title}`,r); } }
  await p.evaluate(()=>become(S,DATA.first));
}
async function rulesWork(p){
  const r=await p.evaluate(()=>{ const o={};
    FLYER.go('free','hard',FLYER.calm); S.pos[1]+=3000; o.broke=FLYER.fly(60,t=>({thr:1,pitch:t<5?-.6:t<15?-.1:1,stop:S.broken})); o.broken=S.broken; o.gone=[...S.lost]; o.loose=FX.loose.length; frameOnce(); const y=S.pos[1]; let most=0; o.fell=FLYER.fly(90,()=>{ most=Math.max(most,FLYER.kt()); }); o.most=most; o.down=S.crashed; o.lights=lightsOf(S).map(l=>l.kind+(l.p[0]<-1?'L':l.p[0]>1?'R':'')); o.side=o.gone.includes('wingL')?'L':'R'; o.pieces=S.wreck&&S.wreck.bodies.map(b=>b.name).filter(n=>o.gone.includes(n)).length; frameOnce(); o.gl=gl.getError();
    FLYER.go('free','normal'); S.pos[1]+=3000; let warned=false; FLYER.fly(40,t=>{ warned=warned||!!S.over; return {thr:1,pitch:t<5?-.6:t<16?-.1:1}; }); o.normal={warned,broken:S.broken}; o.clean=FX.loose.length===0;
    FLYER.go('free','relaxed'); S.pos[1]+=3000; warned=false; FLYER.fly(40,t=>{ warned=warned||!!S.over; return {thr:1,pitch:t<5?-.6:t<16?-.1:1}; }); o.relaxed={warned,broken:S.broken};
    FLYER.go('free','hard',FLYER.calm); let bad=0; FLYER.fly(60,()=>{ if(S.over) bad++; const at=attitude(S.q); return {thr:.9,pitch:.3,roll:FLYER.lim((45*DEG-at.roll)*2)}; }); o.turns={bad,strain:S.strain,crashed:S.crashed}; return o; });
  check(r.broken&&r.gone.length>1&&r.loose===r.gone.length-0||r.broken&&r.loose>0,'Hard: diving too fast and pulling hard breaks a wing',r); check(r.down&&r.most<260&&r.pieces===0,'a plane without a wing falls, and the wreck does not grow it back',r);
  check(r.lights.length===3&&r.lights.every(l=>!l.endsWith(r.side))&&r.lights.includes('beacon'),'the lights on a broken wing go out, the others stay on',[r.side,r.lights]);
  // a fair warning: a dive far past the red line with full stick, held or let go half a second after the message
  for(const lv of ['hard','expert']) for(const lets of [false,true]){ const w=await p.evaluate(([lv,lets])=>{ FLYER.go('free',lv,{wind:'none',failures:'never'}); S.wind=null; S.pos[1]+=2500; S.q=qEuler(0,-.5,0); S.vel=attitude(S.q).f.map(v=>v*175/KT); let on=null, text='', none=true;
      FLYER.fly(lets?6:20,t=>{ if(on===null&&S.over){ on=t; } if(on!==null&&!text&&t-on>.1){ frameOnce(); none=$('warn').classList.contains('hidden'); text=$('warn').textContent; } return {thr:1-(lets&&on!==null&&t-on>.5),pitch:lets&&on!==null&&t-on>.5?0:1,stop:S.broken}; }); return {lv,lets,broken:S.broken,after:S.time-on,text,none}; },[lv,lets]);
    check(!w.none&&/TOO (FAST|HARD)|WING/.test(w.text),`${lv}: the warning is on the screen`,w); check(lets?!w.broken:w.broken&&w.after>1.2,lets?`${lv}: letting go saves the wing`:`${lv}: holding on breaks it, after ${w.after.toFixed(1)} s`,w); }
  check(r.normal.warned&&!r.normal.broken,'Normal: the same dive only warns',r.normal); check(!r.relaxed.warned&&!r.relaxed.broken,'Relaxed: the same dive is ignored',r.relaxed); check(!r.turns.bad&&!r.turns.strain&&!r.turns.crashed,'steep turns in the cruise do no harm',r.turns); check(!r.gl&&r.clean,'pieces are drawn, and cleared for the next flight',r);
  const f=await p.evaluate(()=>{ const o={}, level=()=>({thr:.65,pitch:FLYER.lim(-S.vel[1]*.03),roll:FLYER.lim(-attitude(S.q).roll*2)});
    FLYER.go('free','hard',FLYER.calm); o.start=S.fuel; FLYER.fly(120,level); o.after=S.fuel; S.fuel=.02; FLYER.fly(30,()=>({thr:1,pitch:0,roll:FLYER.lim(-attitude(S.q).roll*2)})); o.out=S.out; o.slow=S.vel[1]; o.toast=$('toast').textContent;
    FLYER.go('free','normal'); const y=S.fuel; FLYER.fly(60,level); o.free=S.fuel===y;
    FLYER.go('free','expert',{wind:'none'}); game.failAt=3; FLYER.fly(8,level); o.failed=S.out; const v=S.vel[1]; FLYER.fly(10,level); o.sinks=S.vel[1]<.5&&!S.crashed;
    let n=0; setLevel('expert'); for(let i=0;i<400;i++){ game.failAt=0; setFailure(); if(game.failAt) n++; } o.rate=n/400; setLevel('normal'); n=0; for(let i=0;i<200;i++){ setFailure(); if(game.failAt) n++; } o.never=n===0; return o; });
  check(f.start>f.after&&f.start-f.after<f.start*.15&&f.free,'fuel burns on Hard and not on Normal',f); check(f.out==='fuel'&&f.slow<0,'with no fuel the engine stops',f); check(f.failed==='failed'&&f.sinks,'an engine failure leaves a glider',f); check(f.rate>.1&&f.rate<.3&&f.never,'engine failures are possible on Expert and never happen on Normal',f);
  const w=await p.evaluate(()=>{ const o={}; FLYER.go('free','hard',{wind:'moderate',failures:'never'}); weather.from=270*DEG; weather.speed=12/KT; weather.gust=0; weather.waves=[0,1,2,3].map(()=>[]); S.vel=[weather.speed,0,-50]; S.pos[1]=300; const x=S.pos[0]; FLYER.fly(30,()=>({thr:.65,pitch:FLYER.lim(-S.vel[1]*.05),roll:FLYER.lim(-attitude(S.q).roll*2)})); o.drift=S.pos[0]-x; o.turned=Math.abs((attitude(S.q).hdg+Math.PI)%(2*Math.PI)-Math.PI)/DEG;
    FLYER.go('takeoff','hard'); FLYER.fly(20,()=>({})); o.stays=Math.hypot(S.pos[0],S.pos[2]-DATA.world.starts.takeoff.at[1])<1.5||Math.hypot(S.vel[0],S.vel[2])<.2; const heads=[]; for(let i=0;i<60;i++){ setLevel(i%2?'hard':'expert'); newWeather(0); heads.push([Math.cos(weather.from),weather.speed*KT]); } o.ahead=heads.every(h=>h[0]>-.01); o.most=Math.max(...heads.map(h=>h[1])); setLevel('normal'); newWeather(0); o.calm=!weather.on; return o; });
  check(w.drift>140&&w.drift<260&&w.turned<10,'a wind from the left carries the plane to the right',w); check(w.stays&&w.ahead&&w.most<=22.1&&w.calm,'a parked plane stays put, the wind never starts from behind, and Normal is calm',w);
  const t=await p.evaluate(()=>{ const o={}; let at=null; for(const c of treeChunks) for(let i=0;i<c.n&&!at;i++){ const [x,y,z,s]=c.data.slice(i*8,i*8+4); let clear=y>5&&s>8; for(let k=-150;k<=60&&clear;k+=10) if(terrainHeight(x,z+k)>y+1||terrainHeight(x+12,z+k)>y+2||k>12&&treesNear(x,z+k,9,()=>true)) clear=false; if(clear) at=[x,y,z,s]; }
    const [X,Y,Z,H]=at, aim=lv=>{ FLYER.go('free',lv); let hit=false; S.pos=[X,Y+H*.8,Z+50]; S.q=qEuler(0,0,0); S.vel=[0,0,-45]; S.airTime=10; FLYER.fly(4,()=>{ if(S.lastBump>0) hit=true; }); return {crashed:S.crashed,hit,why:$('rText').textContent}; }; FLYER.luck(true); o.relaxed=aim('relaxed'); FLYER.luck(false); o.normal=aim('normal'); return o; });
  check(t.relaxed.hit&&!t.relaxed.crashed&&t.normal.crashed&&/tree/.test(t.normal.why),'a treetop counts as a hit, and Relaxed bounces off it',t);
}
async function difficulty(b){
  const p=b.page, r=await p.evaluate(()=>{ const o={}; setLevel('normal'); o.ranks=LEVELS.map((n,i)=>{ setLevel(n); return rankOf(rules)===i; });
    setLevel('expert'); setRule('fuel','free'); o.mixed=[level,rankOf(rules)]; setRule('fuel','burns'); o.back=level; setLevel('expert'); setRule('knocks','any'); o.easiest=rankOf(rules);
    saved.set('rings',{classic:95.4}); FLYER.go('rings','expert',FLYER.calm); game.rank=3; saveBest('rings',3,80); chooseLevel('normal'); o.normal=$('bestRings').textContent; chooseLevel('expert'); o.expert=$('bestRings').textContent; chooseLevel('hard'); o.hard=$('bestRings').textContent;
    // in the middle of a flight, both ways
    FLYER.go('free','expert',FLYER.calm); FLYER.fly(5,()=>({thr:.65})); const pos=[...S.pos], time=S.time; o.changes=[]; for(const lv of ['hard','normal','relaxed','expert','hard','relaxed','normal','expert']){ chooseLevel(lv); weather.on=false; S.wind=null; game.failAt=0; const v=[...S.vel], y=S.pos[1]; FLYER.fly(6,()=>({thr:.65,roll:FLYER.lim(-attitude(S.q).roll)})); o.changes.push([lv,+len(sub(S.vel,v)).toFixed(1),+(S.pos[1]-y).toFixed(0),S.crashed]); }
    o.rank=game.rank; o.same=S.time>time+40&&!S.crashed; 
    // on the ground too
    FLYER.go('takeoff','normal'); o.ground=[]; for(const lv of ['hard','expert','normal','expert','relaxed']){ chooseLevel(lv); weather.on=false; S.wind=null; FLYER.fly(3,()=>({})); o.ground.push([lv,S.crashed,S.onGround,+(S.pos[1]-12).toFixed(2),+len(S.vel).toFixed(2)]); } return o; });
  check(r.ranks.every(Boolean)&&r.mixed[0]==='custom'&&r.mixed[1]===1&&r.back==='expert'&&r.easiest===0,'the easiest line decides what a mix counts as',r); check(/1:35\.4/.test(r.normal)&&/1:20\.0/.test(r.expert)&&!/\d/.test(r.hard),'best times are kept apart for each difficulty',[r.normal,r.expert,r.hard]);
  check(r.same&&r.changes.every(c=>c[1]<16&&Math.abs(c[2])<70),'difficulty can change in the air without a jolt or a restart',r.changes); check(r.rank===0,'and the flight counts at the lowest level it was flown at',r.rank); check(r.ground.every(c=>!c[1]&&c[2]&&c[4]<.5),'and on the ground',r.ground);
  await p.evaluate(()=>{ for(const k of ['rings','rings-expert','landings']) saved.set(k,{}); saved.set('offered',false); crashes=0; }); await p.evaluate(()=>openMenu(true)); await p.click('[data-level="custom"]'); await p.selectOption('#set-wind','moderate'); await p.selectOption('#set-landing','700'); await p.click('#cDone');
  await p.reload(); await p.waitForFunction(()=>window.frameOnce,null,{polling:100}); const k=await p.evaluate(()=>({level,wind:rules.wind,landing:rules.landing,easy:rules.handling,note:$('levelNote').textContent,pressed:document.querySelector('[data-level=custom]').getAttribute('aria-pressed')})); check(k.level==='custom'&&k.wind==='moderate'&&k.landing===700&&k.easy==='easy'&&k.pressed==='true','a custom difficulty comes back after a reload',k);
  await p.evaluate(INSIDE); const c=await p.evaluate(async()=>{ const o=[]; chooseLevel('hard'); for(let i=0;i<5;i++){ start('free'); paused=true; crash(S,'test'); o.push(!$('rEasier').hidden); } o.push($('rEasier').textContent,level); return o; }); check(JSON.stringify(c.slice(0,5))==='[false,false,true,false,false]'&&/Normal/.test(c[5])&&c[6]==='hard','after three crashes in a row it offers an easier level, once, and never changes it by itself',c);
  const h=await p.evaluate(()=>{ const o={}; for(const lv of LEVELS){ chooseLevel(lv); start('landing'); paused=true; S.pos[1]+=5; drawHud(); const on=id=>getComputedStyle($(id)).display!=='none'&&$(id).offsetParent!==null; o[lv]=[on('coach'),on('map'),$('coachTip').textContent!=='',on('spd'),/Fuel/.test($('sys').textContent),/Trim/.test($('sys').textContent)].map(Number).join(''); } return o; });
  check(h.relaxed==='111100'&&h.normal==='110100'&&h.hard==='010110'&&h.expert==='000111','each level shows its own amount of help',h);
  const gate=await p.evaluate(()=>LEVELS.map(lv=>{ chooseLevel(lv); start('landing'); paused=true; weather.on=false; let n=0; const was=gl.bufferData; gl.bufferData=function(t,d,u){ if(u===gl.DYNAMIC_DRAW) n++; return was.call(gl,t,d,u); }; frameOnce(); delete gl.bufferData; return n; })); check(gate.join()==='1,1,0,0','the landing gates show on Relaxed and Normal only',gate);
  // trimming with the keys
  await p.evaluate(()=>{ chooseLevel('expert'); start('free'); weather.on=false; window.t0=S.trim; }); await p.keyboard.down('t'); await p.waitForFunction(()=>S.trim>t0+.02,null,{timeout:20000}); await p.keyboard.up('t'); check(true,'the T key trims the nose up');
}
// the aerobatic box: a pilot who flies every figure gets a good score, and one who only flies straight gets nothing
async function routines(p){
  for(const lv of ['relaxed','normal','hard','expert']){ const r=await p.evaluate(async lv=>{ await loadPlane('aero'); become(S,'aero'); const o=FLYER.show(lv); o.kept=bests('box',rankOf(rules)).aero; FLYER.go('box',lv,FLYER.calm); FLYER.fly(15,()=>({thr:.7})); o.idle=game.show.n; become(S,DATA.first); return o; },lv);
    check(!r.crashed&&!r.broken&&r.points.length===5&&Math.min(...r.points)>70&&r.out<30&&/Score \d/.test(r.score)&&r.kept>0&&r.idle===0,`aerobatic box, ${lv}: all five figures flown (${r.points.join(', ')})`,r); }
}
// retractable wheels and the loss of one engine
async function twins(p){
  const r=await p.evaluate(async()=>{ await loadPlane('twin'); become(S,'twin'); const o={};
    for(const lv of ['relaxed','normal','hard','expert']){ FLYER.go('engine',lv,FLYER.calm); const q=o[lv]={dead:S.dead.join(),up:S.gearAt}; Object.assign(q,FLYER.land()); q.title=$('rTitle').textContent; q.best=bests('engine',game.rank).twin;
      // nobody on the rudder: how far the nose swings in five seconds of full power
      FLYER.go('engine',lv,FLYER.calm); const h=attitude(S.q).hdg; FLYER.fly(5,()=>({thr:1,roll:FLYER.lim(-attitude(S.q).roll*2)})); q.swing=(h-attitude(S.q).hdg)/DEG;
      // the wheels: on Relaxed by themselves, elsewhere by hand. Landing on the belly is a crash
      FLYER.go('landing',lv,FLYER.calm); S.gearUp=true; S.gearAt=1; paused=false; const was=S.gearUp; moveWheels(); q.moved=was!==S.gearUp; S.gearUp=true; paused=true; let warned=false; if(lv!=='relaxed'){ FLYER.fly(140,()=>{ warned=warned||wheelsForgotten(); const c={}; const at=attitude(S.q); return {thr:.2,pitch:FLYER.lim((-2.2-S.vel[1])*.12-S.w[0]),roll:FLYER.lim(-at.roll*2)}; }); q.belly={warned,why:$('rText').textContent,crashed:S.crashed}; } else { FLYER.land(); q.belly={own:S.gearAt===0&&!S.crashed}; } }
    FLYER.go('takeoff','normal',FLYER.calm); paused=false; moveWheels(); o.ground=S.gearUp; paused=true;
    // the same flight with the wheels up is faster
    for(const up of [false,true]){ FLYER.go('free','hard',FLYER.calm); S.gearUp=up; S.gearAt=+up; FLYER.fly(50,()=>({thr:1,pitch:FLYER.lim(-S.vel[1]*.06-S.w[0]),roll:FLYER.lim(-attitude(S.q).roll*2)})); o[up?'fast':'slow']=FLYER.kt(); }
    // a failure takes one engine, not both
    FLYER.go('free','hard',{wind:'none',failures:'possible'}); game.failAt=.5; FLYER.fly(2,()=>({thr:.7})); o.fail={dead:S.dead&&S.dead.reduce((a,b)=>a+b,0),out:S.out,spin:S.model.info.props.map((_,i)=>running(S,i)).join()}; frameOnce(); o.gl=gl.getError();
    become(S,DATA.first); return o; });
  for(const lv of ['relaxed','normal','hard','expert']){ const q=r[lv]; check(q.dead==='0,1'&&q.up===1&&!q.crashed&&q.stopped&&q.title==='Home on one engine'&&q.best>0,`light twin, ${lv}: home on one engine (${q.fpm} ft/min, ${q.score})`,q);
    check(q.swing>(lv==='relaxed'?.5:4)&&q.swing<(lv==='relaxed'?12:70),`light twin, ${lv}: the dead engine pulls the nose round (${q.swing.toFixed(0)}° in 5 s)`,q.swing); check(lv==='relaxed'?q.belly.own:q.moved&&q.belly.warned&&q.belly.crashed&&/wheels were still up/.test(q.belly.why),lv==='relaxed'?'its wheels look after themselves on Relaxed':`light twin, ${lv}: a warning, then a crash, if the wheels stay up`,q.belly); }
  check(!r.ground,'the wheels cannot be folded on the ground'); check(r.fast>r.slow+12,`it is faster with the wheels up (${r.fast.toFixed(0)} against ${r.slow.toFixed(0)} knots)`); check(r.fail.dead===1&&!r.fail.out&&!r.gl,'a failure takes one engine and leaves the other',r.fail);
}
// what follows a hit: knocked clear, down but alive, or a wreck
async function hits(p){
  const LV=['relaxed','normal','hard','expert']; await p.evaluate(()=>{ FLYER.luck(true);
    // drop it on open ground with a given speed into it, and watch for a while
    FLYER.strike=(id,lv,sink,{roll=0,pitch=2,kt=75,at=[70,300],sec=12}={})=>{ FLYER.seed(5); become(S,id); FLYER.go('landing',lv,FLYER.calm); $('rTitle').textContent=''; $('rText').textContent=''; const g=surfaceHeight(...at); S.pos=[at[0],g+S.def.gearHeight+.6,at[1]]; S.q=qEuler(0,pitch*DEG,roll*DEG); S.vel=[0,-sink,-kt/KT]; S.airTime=8; S.flown=true; S.onGround=false; S.safe=null; takeOver(S);
      let deep=9, ended=0, jump=0, q=attitude(S.q); FLYER.fly(sec,t=>{ const a=attitude(S.q); jump=Math.max(jump,Math.abs(a.roll-q.roll),Math.abs(a.pitch-q.pitch)); q=a; if(!S.crashed) deep=Math.min(deep,S.pos[1]-floorAt(S.pos)); if(!ended&&S.landing&&S.landing.shown) ended=t; return {thr:.8,stop:S.landing&&S.landing.shown}; });
      const o={end:S.crashed?'wreck':S.landing&&S.landing.down?'down':S.onGround?'rolling':'flying',knocks:S.knocks,title:$('rTitle').textContent,text:$('rText').textContent,deep:+deep.toFixed(2),ended:+ended.toFixed(1),jump:+(jump/DEG).toFixed(1),bank:Math.round(attitude(S.q).roll/DEG),fine:S.pos.every(Number.isFinite)}; frameOnce(); o.gl=gl.getError(); return o; }; });
  const tiers={relaxed:[20,45,0],normal:[13,40,75],hard:[8,30,60],expert:[6,22,50]};
  for(const id of await p.evaluate(()=>FLEET)){ const r=await p.evaluate(async([id,T])=>{ await loadPlane(id); const o={}; for(const lv in T) o[lv]=T[lv].map(s=>s&&FLYER.strike(id,lv,s,{sec:s===T[lv][0]?1.5:40})); become(S,DATA.first); return o; },[id,tiers]);
    check(LV.every(lv=>{ const [a,b,c]=r[lv]; return a.knocks>0&&(a.end==='flying'||a.end==='rolling')&&Math.abs(a.bank)<12&&b.end==='down'&&b.title==='You walked away'&&b.ended>0&&(!c||c.end==='wreck'); }),`${id}: a knock flies on, a hard hit is walked away from, and only a dive is a wreck, at every level`,r);
    check(LV.every(lv=>r[lv].every(x=>!x||x.fine&&!x.gl&&x.deep>.1&&x.jump<9)),`${id}: it never sinks into the ground or snaps round`,r); }
  const r=await p.evaluate(()=>{ const o={}; 
    // a wingtip on the runway, then the same again and again until it has had enough
    o.wing=FLYER.strike('classic','normal',1.5,{roll:45,at:[0,200],sec:3}); o.many={}; for(const lv of LEVELS){ FLYER.go('free',lv,FLYER.calm); let n=0; for(;n<12&&!S.afloat&&!S.crashed;n++){ S.time=100+n*2; S.pos[1]=surfaceHeight(S.pos[0],S.pos[2])+5; S.vel=[0,-3,-50]; crash(S,'again'); } o.many[lv]=n; }
    FLYER.go('free','expert',FLYER.calm); S.knocks=2; S.lastHit=0; S.time=45; S.vel=[0,-3,-50]; crash(S,'later'); o.healed=S.knocks;
    // into the sea, into a tower, without a wing, shot down, and the crash test
    const sea=(lv,v)=>{ FLYER.go('free',lv,FLYER.calm); S.pos=[-6000,3,7000]; S.q=qEuler(0,-.1,0); S.vel=v; S.airTime=8; $('rTitle').textContent=''; FLYER.fly(40,()=>({thr:0,stop:S.landing&&S.landing.shown})); return [S.crashed,S.knocks,$('rTitle').textContent,+(S.pos[1]).toFixed(1)]; }; o.sea=[sea('normal',[0,-25,-45]),sea('hard',[0,-70,-45])];
    const s=solids.find(s=>s.hw>6&&s.hd>6), into=(dx,lv)=>{ FLYER.go('free',lv,FLYER.calm); S.pos=[s.x+dx,surfaceHeight(s.x,s.z+s.hd+30)+6,s.z+s.hd+25]; S.q=qEuler(0,0,0); S.vel=[0,0,-38]; S.airTime=8; $('rText').textContent=''; FLYER.fly(8,()=>({thr:.6,stop:S.landing&&S.landing.shown})); return [S.crashed,S.knocks,$('rText').textContent,!!insideSolid(...S.pos,0)]; }; o.wall=into(0,'normal'); o.corner=into(s.hw+4.2,'normal');
    FLYER.go('free','hard',FLYER.calm); S.broken=true; S.pos[1]=surfaceHeight(S.pos[0],S.pos[2])+2; S.vel=[0,-60,-30]; crash(S,'x'); o.broken=[S.crashed,$('rText').textContent]; FLYER.go('crash','relaxed'); FLYER.fly(20,()=>({thr:1})); o.test=S.crashed;
    const e=place(newAircraft('classic'),DATA.world.starts.free); aircraft.push(e); crash(e,'x'); o.other=e.crashed; 
    FLYER.go('free','normal'); const was=t=>{ const q={...rulesFor(3),trees:t}; delete q.knocks; setLevel('custom',q); }; was('crash'); o.old=[rules.knocks,rankOf(rules)]; was('bounce'); o.soft=rules.knocks; setLevel('normal'); return o; });
  check(r.wing.knocks===1&&r.wing.end!=='wreck'&&Math.abs(r.wing.bank)<6,'a wingtip on the runway is only a knock',r.wing); check(r.many.relaxed===12&&r.many.normal===7&&r.many.hard===5&&r.many.expert===4&&r.healed<=1,'harder levels take fewer knocks, and clean flying makes them good again',[r.many,r.healed]);
  check(!r.sea[0][0]&&r.sea[0][2]==='You walked away'&&r.sea[0][3]<2&&r.sea[1][0],'the sea: a hard hit floats, a dive does not',r.sea); check(!r.wall[0]&&/building/.test(r.wall[2])&&!r.wall[3]&&!r.corner[0]&&r.corner[1]>0&&!r.corner[3],'a wall stops it, and a corner only turns it aside',[r.wall,r.corner]);
  check(r.broken[0]&&/parachute/.test(r.broken[1])&&r.test&&r.other,'a broken wing means a parachute, and the crash test and other planes have no such luck',r); check(r.old[0]==='few'&&r.old[1]===3&&r.soft==='any','difficulties saved before keep their meaning',[r.old,r.soft]);
  // crash landings all over the island: always an end, never under the ground
  const all=await p.evaluate(()=>{ let seed=3; const R=()=>(seed=(seed*16807)%2147483647)/2147483647, o=[]; for(let n=0;n<40;n++){ const x=(R()-.5)*9000, z=(R()-.5)*9000, h=R()*6.28, f=attitude(qEuler(h,0,0)).f; FLYER.go('free','normal',FLYER.calm); S.pos=[x,Math.max(0,terrainHeight(x,z))+1.2,z]; S.q=qEuler(h,-.2,R()-.5); S.vel=[f[0]*42,-30,f[2]*42]; S.airTime=8; let deep=9, t=0; FLYER.fly(60,T=>{ t=T; deep=Math.min(deep,S.pos[1]-landAt(S.pos)); return {stop:S.landing&&S.landing.shown}; }); o.push({at:[Math.round(x),Math.round(z)],end:S.crashed?'wreck':S.landing&&S.landing.shown?'down':'lost',t:Math.round(t),deep:+deep.toFixed(2)}); } return o; });
  check(all.every(x=>x.end!=='lost'&&x.deep>-.6)&&all.filter(x=>x.end==='down').length>30,'a crash landing anywhere on the island comes to rest',all.filter(x=>x.end!=='down'||x.deep<-.6));
  await p.evaluate(()=>{ FLYER.luck(false); setLevel('normal'); });
}
// landing with a keyboard in the full weather of Hard and Expert: an ordinary touchdown must not end the flight
async function keyboard(p){
  for(const [id,lv,winds] of [['classic','expert',5],['classic','hard',3],['bush','expert',3],['twin','expert',3],['fighter','expert',5],['fighter','hard',3]]){ const r=await p.evaluate(async([id,lv,winds])=>{ await loadPlane(id); become(S,id); const o=[]; let n=3; for(const style of ['lets go','brakes','steers and brakes','holds the nose up']) for(let k=0;k<winds;k++) o.push(FLYER.person(lv,style,n++)); become(S,DATA.first); return o; },[id,lv,winds]);
    check(r.every(x=>x.end==='fine'),`${id}, ${lv}: lands with a keyboard in ${winds*4} winds, however it is held after touchdown`,r.filter(x=>x.end!=='fine')); }
  const smooth=await p.evaluate(()=>{ const o=[]; for(const lv of ['hard','expert']) for(const style of ['lets go','brakes','steers and brakes']) for(const x of [0,12]) for(let n=1;n<5;n++){ FLYER.seed(n*977); FLYER.go('landing',lv,{failures:'never'}); const V=65/KT, t=steady(S.def,{speed:V,height:14,climb:-.02,mass:massOf(S),gear:1}), w=S.wind||[0,0,0]; S.flaps=0; S.pos=[x,14.4,300]; S.q=qEuler(0,t.alpha-.02,0); S.trim=t.elev; S.w=[0,0,0]; S.vel=[w[0],-.7,w[2]-V]; S.onGround=false; S.airTime=5; S.flown=true; S.landing=null;
      let rolled=0; FLYER.fly(40,()=>{ const on=!!S.landing; return {thr:0,brake:on&&(/brakes/.test(style)||style==='lets go'&&(rolled+=1/120)>5),yaw:on&&/steers/.test(style)?FLYER.lim(-Math.sign(attitude(S.q).hdg/DEG+S.pos[0]*.4)):0,stop:on&&len(S.vel)<2}; }); o.push({lv,style,n,x,fpm:S.landing&&S.landing.fpm,end:S.crashed?$('rText').textContent:'fine'}); } return o; });
  check(smooth.every(x=>x.end==='fine'),'a smooth touchdown at 65 knots in a crosswind stays on its wheels',smooth.filter(x=>x.end!=='fine'));
  const old=await p.evaluate(()=>{ setLevel('custom',{landing:600}); const a=rules.landing; setLevel('normal'); return a; }); check(old===700,'a saved limit of 600 ft/min becomes the new one',old);
}
// an emergency on the water: done well it ends with a floating plane, done badly it is still a crash
async function seas(p){
  for(const id of await p.evaluate(()=>FLEET)){ const r=await p.evaluate(async id=>{ await loadPlane(id); become(S,id); FLYER.seed(7); const o=['relaxed','normal','hard','expert'].map(lv=>FLYER.ditch(lv)); frameOnce(); o.push(gl.getError()); become(S,DATA.first); return o; },id);
    check(r.pop()===0&&r.every(x=>x.afloat&&!x.crashed&&x.title==='Safe on the water'&&x.slid>50&&x.slid<300&&/\d/.test(x.score)),`${id}: lands on the water and floats at every level`,r); check(r.every(x=>x.say.some(m=>/Nose a little up/.test(m))),`${id}: it says how`,r.map(x=>x.say)); }
  const bad=await p.evaluate(async()=>{ const o={}; await loadPlane('twin');
    const hit=(id,lv,{sink=1,kt=null,pitch=5,bank=0,gear=1})=>{ become(S,id); FLYER.go('free',lv,FLYER.calm); const v=(kt||S.def.speeds.liftOff)/KT; S.gearUp=!!gear; S.gearAt=S.def.retract?gear:0; $('rText').textContent='never touched'; S.pos=[-6000,(S.def.retract&&gear?S.def.belly:S.def.gearHeight)+.08,7000]; S.q=qEuler(Math.PI,pitch*DEG,bank*DEG); S.w=[0,0,0]; S.vel=[0,-sink,v]; S.airTime=10; S.flown=true; takeOver(S); FLYER.fly(.5,()=>({})); return S.afloat?'afloat':$('rText').textContent; };
    for(const lv of ['normal','hard']){ o[lv]={gentle:hit('classic',lv,{}),steep:hit('classic',lv,{sink:5}),fast:hit('classic',lv,{kt:110,pitch:-1,sink:1.6}),banked:hit('classic',lv,{bank:25}),nose:hit('classic',lv,{pitch:-9}),twin:hit('twin',lv,{}),wheels:hit('twin',lv,{gear:0})}; }
    become(S,DATA.first); return o; });
  for(const lv of ['normal','hard']){ const q=bad[lv]; check(q.gentle==='afloat'&&/gently/.test(q.steep)&&/Slow down/.test(q.fast)&&/wings level|wingtip/i.test(q.banked)&&/nose/i.test(q.nose),`${lv}: too hard, too fast, banked or nose first is a crash`,q); check(q.twin==='afloat'&&(lv==='normal'?q.wheels==='afloat':/wheels dug/.test(q.wheels)),`${lv}: the twin should keep its wheels up`,q); }
  // from open water into the shore: up a gentle beach, broken by a steep one, never into the ground
  const shore=await p.evaluate(async()=>{ const o=[]; await loadPlane('twin'); let seed=11; const R=()=>(seed=(seed*16807)%2147483647)/2147483647;
    for(const id of ['classic','twin']){ become(S,id); for(let n=0,tries=0;n<10&&tries<4000;tries++){ const sx=(R()-.5)*12000, sz=(R()-.5)*12000, hd=R()*6.28, f=attitude(qEuler(hd,0,0)).f, off=[20,45,80,120][n%4]; if(terrainHeight(sx,sz)>-3) continue;
      let m=0; while(m<1500&&terrainHeight(sx+f[0]*m,sz+f[2]*m)<0) m+=2; if(m>=1500||m<off) continue; n++;
      FLYER.go('free','normal',FLYER.calm); const v=S.def.speeds.liftOff/KT, wheels=!S.def.retract; S.gearUp=!wheels; S.gearAt=wheels?0:1; S.pos=[sx+f[0]*(m-off),(wheels?S.def.gearHeight:S.def.belly)+.08,sz+f[2]*(m-off)]; S.q=qEuler(hd,4*DEG,0); S.w=[0,0,0]; S.vel=[f[0]*v,-1,f[2]*v]; S.airTime=10; S.flown=true; takeOver(S); let deep=-9;
      FLYER.fly(25,()=>{ if(S.crashed) return {stop:1}; deep=Math.max(deep,terrainHeight(S.pos[0],S.pos[2])-S.pos[1]); return {stop:S.landing&&S.landing.shown}; });
      o.push({id,off,end:S.crashed?$('rText').textContent:S.landing&&S.landing.shown?S.landing.beached?'beached':'afloat':'lost',deep:+deep.toFixed(2)}); } }
    become(S,DATA.first); return o; });
  check(shore.length===20&&shore.every(x=>x.deep<-.5&&x.end!=='lost')&&shore.some(x=>x.end==='beached')&&shore.some(x=>/shore/.test(x.end)),'it slides up a gentle beach, and a steep shore breaks it up',shore);
  const kept=await p.evaluate(()=>{ const before=JSON.stringify(LEVELS.map((l,i)=>bests('landings',i))); FLYER.ditch('normal'); return [before,JSON.stringify(LEVELS.map((l,i)=>bests('landings',i))),$('rScore').textContent]; });
  check(kept[0]===kept[1]&&!/best/.test(kept[2]),'a landing on water is no record for a runway',kept);
  const end=await p.evaluate(async()=>{ FLYER.ditch('normal'); const a={thr:S.thr,y:S.pos[1]}; FLYER.fly(20,()=>({thr:1,pitch:1})); const o={still:len(S.vel)<1,y:Math.abs(S.pos[1]-a.y)<.3,cont:$('rCont').classList.contains('hidden')}; start('takeoff'); paused=true; o.again=!S.afloat&&!S.out&&S.onGround; return o; });
  check(end.still&&end.y&&end.cont&&end.again,'it stays afloat with no way to take off again, and a new flight starts afresh',end);
}
async function course(p){
  await p.evaluate(fs.readFileSync(path.join(__dirname,'flights.js'),'utf8')+';window.FLIGHTS=FLIGHTS;window.flyOne=flyOne;');
  const r=await p.evaluate(()=>{ chooseLevel('hard'); const o=flyOne(FLIGHTS.find(f=>f.name==='ring course')); return {ring:game.ring,time:game.ringTime,said:o.said.slice(-1),kept:bests('rings',2).classic}; }); check(r.ring===10&&r.time<400&&Math.abs(r.kept-r.time)<.02,'the ring course can be flown on Hard, in wind',r);
}
// every warning must fit on the screen, clear of the map, the readouts and the buttons. So must the menu and the hangar
async function aboard(p){          // planes are flown onto a deck without a flare: 600 to 850 ft/min in the gusts, where the wheels take about 1400
  const LV=['relaxed','normal','hard','expert']; await p.evaluate(()=>loadModel(SHIP.model));
  for(const id of await p.evaluate(()=>FLEET)){
    const r=await p.evaluate(async([id,LV])=>{ await loadPlane(id); await loadModel(id); become(S,id); const o={off:[],free:[],on:[],hand:[]}; for(const still of [false,true]){ ship.still=still;
      for(const [i,lv] of LV.entries()){ FLYER.seed(21+i); FLYER.go('deck',lv,{failures:'never'}); o.off.push(FLYER.launch(8)); if(i<2){ FLYER.go('deck',lv); o.free.push(FLYER.launch(0)); }
        FLYER.seed(31+i); FLYER.go('trap',lv,{failures:'never'}); o.on.push(FLYER.aboard()); if(id!=='aero'&&!still) for(let n=1;n<=2;n++) o.hand.push(FLYER.deckhand(lv,n)); } }
      ship.still=false; become(S,DATA.first); return o; },[id,LV]);
    check(r.off.every(x=>x.end==='flying'&&x.low>16.5&&x.up>30),`${id}: the launcher gets it flying at every level, sailing and standing still`,r.off); check(r.free.every(x=>x.end==='flying'&&x.low>16.5&&x.up>22),`${id}: hands off on Relaxed and Normal too`,r.free);
    check(r.on.every(x=>x.end==='aboard'&&x.wire>0&&x.fpm<1000&&x.title==='Back aboard'&&/caught wire/.test(x.text)&&x.next==='Take off again'),`${id}: lands on the ship and catches a wire at every level, sailing and standing still`,r.on); check(r.on.every(x=>!x.far),`${id}: no early word to cut the power`,r.on.map(x=>x.say));
    if(r.hand.length) check(r.hand.every(x=>x.wire>0||x.end==='went round')&&r.hand.filter(x=>!x.wire).length<2,`${id}: lands on it with a keyboard at every level, and misses the wires at most once`,r.hand); }          // missing them and going round is no failure: over 40 winds on Expert the fighter does so 7 times and never crashes
  const bad=await p.evaluate(LV=>{ const o={}, from=(u,y,s)=>add([u*ship.c-s*ship.s,y,u*ship.s+s*ship.c],mul(shipWay(),ship.v)), at=(lv,u,s,up,vel,hdg=0)=>{ FLYER.seed(3); FLYER.go('trap',lv,FLYER.calm); S.pos=shipSpot(u,s,DECK.top+S.def.gearHeight+up); S.q=qEuler(ship.hdg+hdg*DEG,3*DEG,0); S.vel=from(...vel); S.thr=0; S.deckS=null; $('rText').textContent='nothing'; }, end=()=>S.crashed?$('rText').textContent:S.afloat?'afloat':'flying';
    for(const lv of LV){ const q=o[lv]={};
      at(lv,0,150,-5,[0,0,-32]); FLYER.fly(4,()=>({thr:.5})); q.stern=end(); at(lv,20,60,4,[0,0,-32]); FLYER.fly(4,()=>({thr:.5})); q.tower=end(); at(lv,60,60,-14,[-30,0,0],-90); FLYER.fly(3,()=>({thr:.5})); q.side=end();
      at(lv,0,-90,0,[0,0,-8]); FLYER.fly(9,()=>({thr:0})); q.bow=end();
      at(lv,0,lv==='relaxed'?-26:5,.3,[0,-1,-30]); FLYER.fly(14,t=>({thr:t>.5?1:0,pitch:t>2?FLYER.lim((7*DEG-attitude(S.q).pitch)*3-S.w[0]*1.2,-.3,.6):0})); q.round=end()+(S.pos[1]>25&&!S.wire?'':' low'); }
    return o; },LV);
  for(const lv of LV){ const q=bad[lv]; check(/ship/.test(q.stern)&&/hit the ship/.test(q.tower)&&/hit the ship/.test(q.side)&&/off the front/.test(q.bow)&&q.round==='flying',`${lv}: what goes wrong at the ship is called by its name, and past the wires you can go round`,q); }
  const end=await p.evaluate(()=>{ const o={}; FLYER.seed(5); FLYER.go('trap','normal',FLYER.calm); try{ localStorage.clear(); }catch(e){} const r=FLYER.aboard(); o.wire=r.wire; o.best=+(bests('ship',1)[S.plane]||0); showBest(); o.menu=$('bestShip').textContent; o.land=bests('landings',1)[S.plane]||0;
    S.fuel*=.5; const low=S.fuel; $('rCont').click(); paused=true; o.again=!!S.shoe&&S.onGround&&S.fuel>low&&Math.abs(shipSide(S.pos)[1]-DECK.track[0])<1; o.off=FLYER.launch(8).end; FLYER.go('landing','normal'); o.gone=!ship.on&&!overDeck([SHIP.at[0],20,SHIP.at[1]]);
    FLYER.go('trap','normal',FLYER.calm); S.pos=shipSpot(0,60,DECK.top+12); S.vel=[0,-25,-20]; S.q=qEuler(ship.hdg,-60*DEG,0); FLYER.fly(3,()=>({})); for(let i=0;i<600;i++) FX.update(1/60,1/60); o.wreck=S.crashed&&overDeck([S.wreck.impact[0],S.wreck.impact[1]+.5,S.wreck.impact[2]]); return o; });
  check(end.wire&&end.best>0&&end.menu==='Best score '+end.best&&!end.land,'the landing score is kept for the ship alone and shown in the menu',end); check(end.again&&end.off==='flying','"Take off again" puts the plane back on the launcher, with full tanks',end); check(end.gone,'there is no ship in the other flights',end); check(end.wreck,'a crash on the deck stays on the deck',end);
}
async function screens(){
  for(const [w,h] of [[320,568],[375,667],[390,844],[430,932],[667,375],[844,390],[1180,820]]){
    const b=await open(page,{width:w,height:h,context:{hasTouch:true,isMobile:true}}), r=await b.page.evaluate(()=>{ const out=[]; document.head.append(Object.assign(document.createElement('style'),{textContent:'*{animation:none!important}'}));
      for(const lv of ['hard','expert']){ chooseLevel(lv); start('free'); paused=true; weather.on=false; S.wind=null; S.pos[1]+=900; toastUntil=0; document.body.classList.add('touching');
        for(const [over,st] of [['TOO FAST',0],['TOO HARD',0],['TOO FAST',.7],['TOO HARD',.7],['',.7]]){ S.over=over; S.strain=st; ui.over=null; drawHud(); const q=$('warn').getBoundingClientRect(), say=lv+' '+$('warn').textContent;
          if($('warn').classList.contains('hidden')||q.left<4||q.right>innerWidth-4||q.top<0||q.bottom>innerHeight) out.push(say+' off the screen '+[q.left,q.right].map(Math.round));
          for(const e of document.querySelectorAll('#map,#mapLbl,.gauge,#top button,#stick,.rud,.trm,.act')){ const k=e.getBoundingClientRect(); if(k.width&&q.left<k.right-1&&q.right>k.left+1&&q.top<k.bottom-1&&q.bottom>k.top+1) out.push(say+' over '+(e.id||e.className||e.textContent)); } } }
      return [...new Set(out)]; });
    check(!r.length,`the warnings fit a ${w} x ${h} touch screen`,r);
    const g=await b.page.evaluate(async()=>{ const out=[]; openMenu(); for(const id of FLEET){ S.def=PLANES[id]; showBest(); const c=document.querySelector('#menu .card'); for(const e of c.querySelectorAll('button,h1,span,b')) if(e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline') out.push(id+' menu: '+e.textContent.trim().slice(0,30)); if(c.getBoundingClientRect().right>innerWidth) out.push('menu too wide'); } S.def=PLANES[S.plane];
      openHangar(); const card=$('hCard').getBoundingClientRect(), back=$('hBack').getBoundingClientRect(); if(back.right>card.left&&back.bottom>card.top) out.push('Back is under the card'); if(card.left<0||card.right>innerWidth||card.top<0||card.bottom>innerHeight+1) out.push('the card leaves the screen');
      for(const id of FLEET){ browse(id); const go=$('hGo').getBoundingClientRect(); if(go.bottom>innerHeight||go.top<card.top||go.height<30) out.push(id+': the button is out of sight'); for(const e of document.querySelectorAll('#hPicks button,#hStats span,#hStats b,#hCard h2,#hList li')) if(e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline'||e.getBoundingClientRect().right>card.right) out.push(id+': '+e.textContent); }
      const c=hangarCamera(0), free=(W*Hh-card.width*card.height)/(W*Hh); if(free<.35) out.push('no room for the plane'); closeHangar(); return [...new Set(out)]; });
    check(!g.length,`the menu and the hangar fit it too`,g); await b.close(); }
}
async function cost(p){
  const r=await p.evaluate(()=>{ const time=h=>{ FLYER.go('free','normal',{handling:h}); const t=performance.now(); for(let i=0;i<6000;i++) step(1/120); return (performance.now()-t)/6000; }; time('real'); return {easy:time('easy'),real:time('real')}; });
  check(r.real*2<1.2,`a picture at 60 a second needs ${(r.real*2).toFixed(2)} ms of Realistic flight (Easy ${(r.easy*2).toFixed(2)} ms)`,r);
}

(async()=>{
  const b=await open(page); await b.page.evaluate(()=>loadModel('bush')); await b.page.evaluate(INSIDE);
  const only=(process.argv[2]||'').toLowerCase().split(',').filter(Boolean);          // e.g. node tests/physics.js landing,rules
  for(const [name,fn] of [['Performance',()=>numbers(b.page)],['Flying',()=>flying(b.page)],['Landing',()=>landings(b.page)],['Planes',()=>planes(b.page)],['Rules',()=>rulesWork(b.page)],['Difficulty',()=>difficulty(b)],['Ring course',()=>course(b.page)],['Aerobatic box',()=>routines(b.page)],['Twin',()=>twins(b.page)],['Water',()=>seas(b.page)],['Ship',()=>aboard(b.page)],['Keyboard landings',()=>keyboard(b.page)],['Hits',()=>hits(b.page)],['Screens',()=>screens()],['Cost',()=>cost(b.page)]]){ if(only.length&&!only.includes(name.toLowerCase())) continue; console.log(name); await fn(); }
  check(!b.errors.length,'no errors in the page',b.errors.join(' | ')); await b.close();
  console.log(bad?bad+' failed':'all passed'); process.exit(bad?1:0);
})().catch(e=>{ console.error(e); process.exit(1); });
