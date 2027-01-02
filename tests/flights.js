// Scripted flights. They run inside the game's own page, at the game's own 120 steps a second,
// and the result is compared with a recording. A change that alters how the plane flies shows up here.
// fly(t, S, h) returns what the pilot does: pitch, roll, yaw (-1 to 1), thr (0 to 1), flaps (0 to 2), brake.
'use strict';
const FLIGHTS=[
  { name:'takeoff and climbing turn', mode:'takeoff', seconds:90,
    fly:(t,S,h)=>({thr:1, flaps:t<30?1:0, yaw:S.onGround?h.keepCentre():0, pitch:S.onGround?(h.speed>29?.45:0):h.holdPitch(8), roll:t>35&&t<65?h.bank(25):0}) },
  { name:'landing to a full stop', mode:'landing', seconds:110, fly:(t,S,h)=>h.land() },
  { name:'landing with no help from the assist', mode:'landing', seconds:110, assist:false, fly:(t,S,h)=>({...h.land(), roll:h.bank(0)}) },
  { name:'landing on the East Strip', mode:'landing', seconds:110, from:{pos:[3100,160,-3800],hdg:90,speed:33}, fly:(t,S,h)=>h.landEast() },
  { name:'hands off', mode:'free', seconds:60, fly:()=>({thr:.62}) },
  { name:'hands off at no power', mode:'free', seconds:45, fly:()=>({thr:0}) },
  { name:'turns and power changes', mode:'free', seconds:70,
    fly:t=>({thr:t<20?1:t<40?.3:.8, roll:t<8?.5:t<16?-.5:t<30?1:0, yaw:t>45&&t<50?1:0, pitch:t>50&&t<53?.6:t>56&&t<58?-.5:0}) },
  { name:'stall and recovery', mode:'free', seconds:50, assist:false, from:{up:1200}, fly:t=>({thr:t<20?0:1, pitch:t<18?1:t<21?-.4:.12}) },
  { name:'stall with flaps and assist', mode:'free', seconds:40, from:{up:600}, fly:t=>({thr:0, flaps:2, pitch:1}) },
  { name:'loop and rolls', mode:'free', seconds:50, assist:false, from:{up:1500}, fly:t=>({thr:1, pitch:t<6?-.35:t<14?1:0, roll:t>20&&t<26?1:t>30&&t<36?-1:0}) },
  { name:'high altitude, full power', mode:'free', seconds:60, from:{up:5000}, fly:(t,S,h)=>({thr:1, pitch:h.holdPitch(6)}) },
  { name:'ring course', mode:'rings', seconds:400, until:(S,G)=>G.ringTime!=null, fly:(t,S,h)=>S.onGround&&h.game.ring===0?{thr:1, flaps:1, yaw:h.keepCentre(), pitch:h.speed>29?.45:0}:h.rings() },
  { name:'crash test', mode:'crash', seconds:12, fly:()=>({thr:1}) },
  { name:'dive into the ground', mode:'takeoff', seconds:60, fly:(t,S,h)=>({thr:1, flaps:1, pitch:S.onGround?(h.speed>29?.5:0):t<30?h.holdPitch(7):-.7}) },
  { name:'ditching in the sea', mode:'free', seconds:90, from:{pos:[0,120,-1700],hdg:0,speed:45}, fly:(t,S,h)=>({thr:.2, flaps:1, pitch:h.holdPitch(-2)}) },
  { name:'flying into a mountain', mode:'free', seconds:240, fly:(t,S,h)=>({thr:.8, ...h.steerTo(h.peak(),h.peak()[1]*.55)}) },
  { name:'flying into a hangar', mode:'free', seconds:20, from:{pos:[40,18,110],hdg:90,speed:50}, fly:(t,S,h)=>({thr:.7, ...h.steerTo([222,0,110],17)}) },
  { name:'clipping a tree', mode:'free', seconds:60, from:{pos:[60,22,500],hdg:270,speed:45}, fly:(t,S,h)=>({thr:.5, pitch:h.climbTo(18), roll:h.bank(0)}) },
  { name:'landing too hard', mode:'landing', seconds:30, from:{pos:[0,40,300],hdg:0,speed:36}, fly:(t,S,h)=>({thr:0, flaps:0, pitch:h.holdPitch(-7)}) },
  { name:'a wingtip on the runway', mode:'landing', seconds:30, from:{pos:[0,22,400],hdg:0,speed:36}, assist:false, fly:(t,S,h)=>({thr:.3, flaps:2, roll:h.bank(32), pitch:h.holdPitch(-1)}) },
  { name:'taxi into a parked plane', mode:'takeoff', seconds:110, fly:(t,S,h)=>h.taxiTo([117,0,81],7) },
  { name:'taxi into the trees', mode:'takeoff', seconds:60, fly:(t,S,h)=>h.taxiTo([-230,0,500],9) },
  { name:'taxi into the sea', mode:'takeoff', seconds:60, from:{pos:[0,null,-1330],hdg:0,speed:0}, fly:(t,S,h)=>({thr:h.speed<7?.3:0}) },
  { name:'overrun at full power', mode:'takeoff', seconds:60, fly:()=>({thr:1, pitch:-.2, brake:false}) },
];

// runs inside the page
function flyOne(f){
  // the same "random" numbers every time
  const chance=Math.random, luck=window.spared; if(luck) spared=()=>false;          // these were flown before a hit could be survived: with that off, everything else must be the same
  let seed=12345; Math.random=()=>{ seed=(Math.imul(seed,1103515245)+12345)&0x7fffffff; return seed/0x7fffffff; };
  const {S:_,ctl,step,start,attitude,RINGS}=sim, rad=Math.PI/180, lim=(v,a=-1,b=1)=>Math.max(a,Math.min(b,v));
  start(f.mode); paused=true; assist=f.assist!==false;
  const S=sim.S, G=sim.game||S, log=[], said=[]; let lastToast=''; toastMsg='';
  if(f.from){ const o=f.from, a=(o.hdg||0)*rad; if(o.up) S.pos[1]+=o.up; if(o.pos){ S.pos=[...o.pos]; if(o.pos[1]===null) S.pos[1]=sim.terrainHeight(o.pos[0],o.pos[2])+1.6; S.q=qEuler(a,0,0); S.vel=[Math.sin(a)*o.speed,0,-Math.cos(a)*o.speed]; if(S.safe) S.safe={pos:[...S.pos],q:[...S.q]}; } }
  let peak=null;
  const h={ game:G,
    get speed(){ return Math.hypot(...S.vel); }, get at(){ return attitude(S.q); },
    keepCentre:()=>lim(-(S.pos[0]*.02+h.at.hdg*2.5)),
    holdPitch:deg=>lim((deg*rad-h.at.pitch)*6-S.w[0]*1.5),
    bank:deg=>lim((deg*rad-h.at.roll)*1.5+S.w[2]*.4),
    climbTo(y){ const want=lim((y-S.pos[1])*.15,-7,5); return lim((want-S.vel[1])*.09-S.w[0]*1.2,-.6,.6); },
    steerTo(p,y){ const dx=p[0]-S.pos[0], dz=p[2]-S.pos[2], want=Math.atan2(dx,-dz), d=Math.atan2(Math.sin(want-h.at.hdg),Math.cos(want-h.at.hdg)); const bank=lim(d*1.6,-.75,.75); return {roll:lim((bank-h.at.roll)*2+S.w[2]*.5), pitch:h.climbTo(y)}; },
    rings(){ if(G.ring>=RINGS.length) return {thr:.62,...h.steerTo([0,0,-4000],200)}; const r=RINGS[G.ring], next=RINGS[G.ring+1]||r; const d=Math.hypot(r.p[0]-S.pos[0],r.p[2]-S.pos[2]), k=Math.min(d*.4,200), side=(S.pos[0]-r.p[0])*r.n[0]+(S.pos[2]-r.p[2])*r.n[2];
      if(side>5&&d>45) h.missed=G.ring; if(h.missed===G.ring){ if(side<-650) h.missed=-1; else return {thr:.62,...h.steerTo([r.p[0]-r.n[0]*900,0,r.p[2]-r.n[2]*900],r.p[1])}; }      // went past it: go round and try again
     
      return {thr:lim(.62+(48-h.speed)*.05,0,1), ...h.steerTo([r.p[0]-r.n[0]*k,0,r.p[2]-r.n[2]*k],r.p[1])}; },
    land:()=>h.approach(S.pos[2]-430,S.pos[0],12,0),
    landEast:()=>h.approach(5200-450+180-S.pos[0],S.pos[2]+3800,48,Math.PI/2),
    // dist to the touchdown point, off to the right of the centreline, height of the runway, its heading
    approach(dist,off,elev,hdg){
      const up=S.pos[1]-elev-1.6, at=h.at, dh=at.hdg-hdg;
      if(S.onGround) return {thr:0, flaps:2, brake:true, yaw:lim(-(off*.02+dh*2.5))};
      const flare=up<7, sink=flare?-Math.max(.7,up*.28):lim((Math.tan(3*rad)*Math.max(dist,0)-up)*.25,-1.5,1.5)-1.75;
      return {flaps:2, thr:flare?0:lim(.3+(33-h.speed)*.06,0,1), pitch:lim((sink-S.vel[1])*.16-S.w[0]*1.2,-.7,.7), roll:lim((-(off*.01+dh*1.2)-at.roll)*1.5)}; },
    taxiTo(p,v){ const dx=p[0]-S.pos[0], dz=p[2]-S.pos[2], want=Math.atan2(dx,-dz), d=Math.atan2(Math.sin(want-h.at.hdg),Math.cos(want-h.at.hdg)); return {thr:h.speed<v?.35:0, yaw:lim(d*2)}; },
    peak(){ if(!peak){ peak=[0,0,0]; for(let x=-9000;x<9000;x+=150) for(let z=-9000;z<9000;z+=150){ const y=sim.terrainHeight(x,z); if(y>peak[1]) peak=[x,y,z]; } } return peak; }
  };
  const r=v=>Math.round(v*1e6)/1e6;
  const snap=t=>log.push([t,...S.pos.map(r),...S.vel.map(r),...S.q.map(r),+S.onGround,+S.crashed,+S.stall,G.ring]);
  snap(0);
  const n=f.seconds*120; let end=0;
  for(let i=0;i<n;i++){
    const t=i/120, c=Object.assign({pitch:0,roll:0,yaw:0,thr:S.thr,flaps:S.flaps,brake:false},f.fly(t,S,h));
    ctl.pitch=c.pitch; ctl.roll=c.roll; ctl.yaw=c.yaw; S.thr=c.thr; S.flaps=c.flaps; S.brake=c.brake;
    step(1/120);
    if(toastMsg&&toastMsg!==lastToast){ lastToast=toastMsg; said.push(r(t)+' '+toastMsg); }
    if((i+1)%120===0) snap((i+1)/120);
    if(S.crashed||(S.landing&&S.landing.shown)||(f.until&&f.until(S,G))){ snap(r((i+1)/120)); end=1; break; }
  }
  const done=S.crashed||(S.landing&&S.landing.shown), title=document.getElementById('rTitle').textContent, text=document.getElementById('rText').textContent;
  toastMsg=''; paused=true; Math.random=chance; if(luck) spared=luck;
  return {name:f.name, end, outcome:done?title+': '+text:'still flying', said, log};
}
if(typeof module!=='undefined') module.exports={FLIGHTS,flyOne};
