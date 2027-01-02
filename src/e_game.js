/* ================= input ================= */
const keys={};
const touch={x:0,y:0,active:false,rud:0,brake:false,trim:0,fire:false};
const $=id=>document.getElementById(id);
let paused=true, started=false;

addEventListener('keydown',e=>{
  if(e.metaKey||e.ctrlKey||e.altKey) return;      // leave browser shortcuts such as Cmd+R alone
  if(!paused && ['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Space'].includes(e.code)) e.preventDefault();
  keys[e.code]=true;
  if(e.repeat||hangarKey(e.code)) return;
  if(e.code==='Escape'||e.code==='KeyP'){ paused&&started&&!S.crashed ? resume() : openMenu(); }
  if(e.code==='KeyC') nextCam();
  if(e.code==='KeyR' && started) start(game.mode);
  if(e.code==='KeyM') toggleMute();
  if(e.code==='KeyF') setFlaps(1);
  if(e.code==='KeyV') setFlaps(-1);
  if(e.code==='KeyL') moveWheels();
  if(e.code==='KeyX') shootRocket();
  if(e.code==='KeyE'||e.code==='KeyT'&&rules.handling!=='real') nextTarget();
});
const inFight=()=>fight.on&&!paused&&!S.crashed;
const shootRocket=()=>{ if(inFight()&&!launchRocket(S)&&S.def.arms&&!S.onGround) toast(S.def.arms.rails?'No rockets left':'This plane carries no rockets'); };
const nextTarget=()=>{ if(inFight()) fight.pick(true); };
addEventListener('keyup',e=>{
  if(e.key==='Meta'){ for(const k in keys) keys[k]=false; }   // macOS drops other key releases while Cmd is held
  else keys[e.code]=false;
});
addEventListener('blur',()=>{ for(const k in keys) keys[k]=false; });
document.addEventListener('visibilitychange',()=>{
  if(!document.hidden) return sound.wake();
  if(started && !paused) openMenu();
  sound.sleep();             // frames stop in the background, so nothing else would turn the engine down
});

function setFlaps(d){
  if(paused||S.crashed) return;
  const all=S.def.flaps, n=clamp(S.flaps+d,0,all.length-1);
  if(n!==S.flaps){ S.flaps=n; toast('Flaps '+all[n].deg+'°'); }
}
function drag(el,fn,end){
  let id=null;
  el.addEventListener('pointerdown',e=>{ e.preventDefault(); id=e.pointerId; try{el.setPointerCapture(id);}catch(_){} fn(e); });
  el.addEventListener('pointermove',e=>{ if(e.pointerId===id) fn(e); });
  const up=e=>{ if(e.pointerId!==id) return; id=null; end&&end(); };
  el.addEventListener('pointerup',up); el.addEventListener('pointercancel',up);
  el.addEventListener('lostpointercapture',up);      // the control can be hidden while a finger is still on it
}
// A browser only sends a click for the first finger down. With one on the stick, a second finger
// tapping a button gets none, so act on its release instead.
function tap(id,fn){
  const el=$(id); let finger=null, done=-1e9;
  el.addEventListener('pointerdown',e=>{ if(!e.isPrimary){ e.preventDefault(); finger=e.pointerId; } });
  el.addEventListener('pointerup',e=>{
    if(e.pointerId!==finger) return; finger=null;
    const r=el.getBoundingClientRect();
    if(e.clientX>=r.left-8 && e.clientX<=r.right+8 && e.clientY>=r.top-8 && e.clientY<=r.bottom+8){ done=performance.now(); fn(); }
  });
  el.addEventListener('pointercancel',e=>{ if(e.pointerId===finger) finger=null; });
  el.addEventListener('click',()=>{ el.blur(); if(performance.now()-done>400) fn(); });
}
drag($('stick'), e=>{
  const r=$('stick').getBoundingClientRect();
  let x=(e.clientX-r.left-r.width/2)/(r.width*.38), y=(e.clientY-r.top-r.height/2)/(r.height*.38);
  const l=Math.hypot(x,y); if(l>1){ x/=l; y/=l; }
  touch.x=x; touch.y=y; touch.active=true;
  $('knob').style.transform=`translate(${x*(r.width-64)/2}px,${y*(r.width-64)/2}px)`;
}, ()=>{ touch.x=touch.y=0; touch.active=false; $('knob').style.transform=''; });
drag($('thr'), e=>{ const r=$('thr').getBoundingClientRect(); if(!S.crashed) S.thr=clamp((r.bottom-e.clientY-8)/(r.height-16),0,1); });
function hold(id,on,off){ const el=$(id); drag(el,()=>{ el.classList.add('on'); on(); },()=>{ el.classList.remove('on'); off(); }); }
hold('rudL',()=>touch.rud=-1,()=>touch.rud=0);
hold('rudR',()=>touch.rud=1,()=>touch.rud=0);
hold('trmU',()=>touch.trim=1,()=>touch.trim=0);
hold('trmD',()=>touch.trim=-1,()=>touch.trim=0);
hold('bBrake',()=>touch.brake=true,()=>touch.brake=false);
hold('bFire',()=>touch.fire=true,()=>touch.fire=false);
tap('bRocket',shootRocket);
// a tap takes the next target, holding it looks at this one
let lookFrom=0; hold('bNext',()=>{ touch.look=true; lookFrom=performance.now(); },()=>{ touch.look=false; if(performance.now()-lookFrom<260) nextTarget(); });
tap('bFlapD',()=>setFlaps(1));
tap('bFlapU',()=>setFlaps(-1));
tap('bWheels',moveWheels);
if(matchMedia('(pointer: coarse)').matches) document.body.classList.add('touching');
addEventListener('touchstart',()=>document.body.classList.add('touching'),{passive:true});
document.addEventListener('gesturestart',e=>e.preventDefault());

const padsSeen=new Set(), padWas={};
function readControls(dt){
  const k=c=>keys[c]?1:0;
  let tp=k('ArrowDown')-k('ArrowUp'), tr=k('ArrowRight')-k('ArrowLeft'), ty=k('KeyD')-k('KeyA');
  const air=fight.on&&!S.onGround;          // Space is the brake on the ground and the trigger in the air
  let brake=!!(keys.KeyB||keys.Space&&!air||touch.brake), fire=air&&!!(keys.Space||touch.fire), gaze=!!keys.KeyQ||touch.look&&performance.now()-lookFrom>=260;
  let thr=k('KeyW')-k('KeyS'), trim=k('KeyT')-k('KeyG')+touch.trim;
  const expo=v=>Math.sign(v)*Math.pow(Math.abs(v),1.5);
  let direct=false;
  if(touch.active){ tp=expo(touch.y); tr=expo(touch.x); direct=true; }
  if(touch.rud) ty=touch.rud;
  const pads=navigator.getGamepads ? [...navigator.getGamepads()].filter(p=>p) : [];
  const pad=pads.find(p=>p.mapping==='standard')||pads[0];
  // some devices report themselves as controllers with an axis stuck off centre: wait until the stick has read centred
  if(pad && Math.abs(pad.axes[0]||0)<.12 && Math.abs(pad.axes[1]||0)<.12) padsSeen.add(pad.id);
  if(pad && padsSeen.has(pad.id)){
    const std=pad.mapping==='standard';   // otherwise the other axes and buttons could be anything
    const dz=v=>Math.abs(v||0)<.12?0:v;
    if(dz(pad.axes[0])||dz(pad.axes[1])){ tr=expo(dz(pad.axes[0])); tp=expo(dz(pad.axes[1])); direct=true; }
    if(std && dz(pad.axes[3])) thr=-dz(pad.axes[3]);
    if(std && pad.buttons[4]&&pad.buttons[4].pressed) ty=-1;
    if(std && pad.buttons[5]&&pad.buttons[5].pressed) ty=1;
    if(std) trim+=(pad.buttons[13]&&pad.buttons[13].pressed?1:0)-(pad.buttons[12]&&pad.buttons[12].pressed?1:0);      // the cross: down is nose up, like the stick
    if(pad.buttons[0]&&pad.buttons[0].pressed) brake=true;
    if(std&&fight.on){
      const on=i=>!!(pad.buttons[i]&&(pad.buttons[i].pressed||pad.buttons[i].value>.4)), tapped=i=>{ const was=padWas[i]; padWas[i]=on(i); return padWas[i]&&!was; };
      if(air&&on(7)) fire=true; if(on(3)) gaze=true; if(tapped(1)) shootRocket(); if(tapped(2)) nextTarget();
    }
  }
  const move=(c,t)=>{ const rate=direct?12:(t===0||t*c<0?6:2.6); return c+clamp(t-c,-rate*dt,rate*dt); };
  if(!empty(S)){ ctl.pitch=move(ctl.pitch,tp); ctl.roll=move(ctl.roll,tr); ctl.yaw=move(ctl.yaw,ty); }
  if(!S.crashed&&!empty(S)) S.thr=clamp(S.thr+thr*.55*dt,0,1);
  if(trim&&modern(S)&&rules.handling==='real') S.trim=clamp(S.trim+clamp(trim,-1,1)*.14*dt,-.9,.9);
  S.brake=brake; S.firing=fire&&!S.crashed&&!S.downed; fight.looking=fight.on&&gaze;
}

/* ================= sound ================= */
const sound={
  ac:null, muted:false,
  init(){
    if(this.ac){ this.ac.resume(); return; }
    const AC=window.AudioContext||window.webkitAudioContext; if(!AC) return;
    const ac=this.ac=new AC();
    const comp=ac.createDynamicsCompressor(); comp.threshold.value=-12; comp.ratio.value=8;
    // soft limiter after the compressor, so a close explosion saturates instead of crackling
    const pre=ac.createGain(); pre.gain.value=.5; const lim=ac.createWaveShaper(), curve=new Float32Array(2049);
    for(let i=0;i<curve.length;i++){ const x=(i/1024-1)*2, a=Math.abs(x); curve[i]=a<.7?x:Math.sign(x)*(.7+.27*Math.tanh((a-.7)/.27)); }
    lim.curve=curve; comp.connect(pre); pre.connect(lim); lim.connect(ac.destination);
    const out=this.out=ac.createGain(); out.gain.value=this.muted?0:.55; out.connect(comp);
    const lp=this.lp=ac.createBiquadFilter(); lp.type='lowpass'; lp.frequency.value=420;
    this.eg=ac.createGain(); this.eg.gain.value=0; lp.connect(this.eg); this.eg.connect(out);
    this.o1=ac.createOscillator(); this.o1.type='sawtooth'; this.o1.connect(lp); this.o1.start();
    this.o2=ac.createOscillator(); this.o2.type='square'; this.o2.connect(lp); this.o2.start();
    const noise=(sec,fn)=>{ const b=ac.createBuffer(1,ac.sampleRate*sec,ac.sampleRate), d=b.getChannelData(0); for(let i=0;i<d.length;i++) d[i]=fn(i,d.length); return b; };
    this.noise=noise(4,()=>Math.random()*2-1);
    const loop=(buf,type,freq,q)=>{ const s=ac.createBufferSource(); s.buffer=buf; s.loop=true; const f=ac.createBiquadFilter(); f.type=type; f.frequency.value=freq; f.Q.value=q; const g=ac.createGain(); g.gain.value=0; s.connect(f); f.connect(g); g.connect(out); s.start(); return g; };
    this.wg=loop(this.noise,'bandpass',700,.6);
    this.cg=loop(this.noise,'bandpass',340,2.5);           // the airframe groaning when it is overloaded
    let pop=0;
    this.fg=loop(noise(5,()=>{ if(Math.random()<.0009) pop=.4+Math.random(); pop*=.985; return (Math.random()*2-1)*(pop+.06); }),'lowpass',3200,.5);
    this.rv=ac.createConvolver(); this.rv.buffer=noise(3,(i,n)=>(Math.random()*2-1)*Math.pow(1-i/n,3.2));
    const rg=this.rg=ac.createGain(); rg.gain.value=.35; this.rv.connect(rg); rg.connect(out);
    this.hg=ac.createGain(); this.hg.gain.value=0; this.hg.connect(out);
    const horn=ac.createOscillator(); horn.type='square'; horn.frequency.value=480; horn.connect(this.hg); horn.start();
  },
  update(){
    if(!this.ac) return;
    const t=this.ac.currentTime, V=len(S.vel||[0,0,0]), live=!paused&&!S.crashed;
    // every plane has a voice: how deep it idles, how far it winds up, how bright it is. Two engines never run quite alike, so they beat
    const n=S.def.sound, two=S.def.shape.props.length>1, turns=S.def.shape.props.filter((_,i)=>running(S,i)).length, on=turns?1:0, f=n.idle*(.4+.6*on)+S.thr*n.rise*on+V*.25;
    this.o1.frequency.setTargetAtTime(f,t,.1); this.o2.frequency.setTargetAtTime(two?turns>1?f*1.017+.4:f:f*.503,t,.1); this.lp.frequency.setTargetAtTime(n.tone,t,.1);
    this.eg.gain.setTargetAtTime(live?on?(.14+S.thr*.2)*n.loud*(two&&turns<2?.7:1):.02:0,t,S.crashed?.02:on?.1:.5);
    this.wg.gain.setTargetAtTime(live?Math.min(.5,V*V/14000):0,t,.1);
    this.hg.gain.setTargetAtTime(live&&(S.stall?(S.time*5%1)<.55:wheelsForgotten()&&(S.time*2%1)<.5)?.12:0,t,.01);
    this.cg.gain.setTargetAtTime(live&&S.over&&rules.strain==='damage'?(S.time*9%1<.6?.5+Math.min(1,S.strain)*.9:.1):0,t,.015);
    const near=menuOpen?[]:FX.wrecks.filter(w=>w.fires.some(x=>x.fade>.1)).map(w=>this.dist(w.impact));      // the closest burning wreck
    this.fg.gain.setTargetAtTime(near.length?.5/(1+Math.min(...near)/45):0,t,.3);
  },
  dist(p){ return view.eye?len(sub(p,view.eye)):30; },
  live:new Set(),
  track(s){ this.live.add(s); s.onended=()=>this.live.delete(s); },
  // going to the background: drop the continuous sounds at once and stop the audio clock
  sleep(){
    if(!this.ac) return;
    const t=this.ac.currentTime;
    for(const g of [this.eg,this.wg,this.hg,this.fg]){ g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(0,t); }
    this.ac.suspend();
  },
  wake(){ if(this.ac) this.ac.resume(); },
  // cut off crash and bump sounds that are still ringing or still on their way
  hush(){
    if(!this.ac) return;
    for(const s of this.live){ try{ s.stop(); }catch(_){} }
    this.live.clear();
    // and mute the echo until its tail has died away (building a new reverb each time piles up memory)
    const t=this.ac.currentTime, g=this.rg.gain; g.cancelScheduledValues(t); g.setValueAtTime(0,t); g.setValueAtTime(.35,t+3);
  },
  play(buf,when,dur,vol,type,f0,f1,dest){
    const ac=this.ac, s=ac.createBufferSource(), f=ac.createBiquadFilter(), g=ac.createGain();
    s.buffer=buf; f.type=type; f.frequency.setValueAtTime(f0,when); f.frequency.exponentialRampToValueAtTime(f1,when+dur);
    g.gain.setValueAtTime(0.0001,when); g.gain.exponentialRampToValueAtTime(vol,when+.012); g.gain.exponentialRampToValueAtTime(.001,when+dur);
    s.connect(f); f.connect(g); g.connect(this.out); if(dest) g.connect(dest); s.start(when,Math.random()); s.stop(when+dur+.05); this.track(s);
  },
  sweep(when,f0,f1,dur,vol){
    const ac=this.ac, o=ac.createOscillator(), g=ac.createGain();
    o.frequency.setValueAtTime(f0,when); o.frequency.exponentialRampToValueAtTime(f1,when+dur);
    g.gain.setValueAtTime(vol,when); g.gain.exponentialRampToValueAtTime(.001,when+dur);
    o.connect(g); g.connect(this.out); o.start(when); o.stop(when+dur); this.track(o);
  },
  // the sound arrives late when you are far away
  boom(p,power,water){
    if(!this.ac) return;
    const d=this.dist(p), when=this.ac.currentTime+Math.min(d/343,3), v=power*clamp(60/(30+d),.12,1.6);
    this.play(this.noise,when,.14,v*1.5,'highpass',1500,900);
    this.play(this.noise,when,2.8,v*2.2,'lowpass',1600,55,this.rv);
    this.play(this.noise,when+.06,1.3,v,'bandpass',420,110,this.rv);
    this.sweep(when,95,24,1.5,v*1.7); this.sweep(when+.02,55,19,2.2,v);
    if(water){ this.play(this.noise,when,2.2,v*1.3,'bandpass',2600,500,this.rv); this.play(this.noise,when+.7,1.6,v*.7,'highpass',1800,3000); }
  },
  clank(p,power){
    if(!this.ac) return;
    const d=this.dist(p), when=this.ac.currentTime+Math.min(d/343,2), v=power*clamp(18/(20+d),.03,.55), f=350+Math.random()*1600;
    this.play(this.noise,when,.22,v*2,'bandpass',f,f*.8,this.rv); this.sweep(when,f*.5,f*.46,.3,v*.25);
  },
  tone(freq,dur,vol,type){
    if(!this.ac) return; const t=this.ac.currentTime, o=this.ac.createOscillator(), g=this.ac.createGain();
    o.type=type||'sine'; o.frequency.value=freq; g.gain.setValueAtTime(vol,t); g.gain.exponentialRampToValueAtTime(.001,t+dur);
    o.connect(g); g.connect(this.out); o.start(t); o.stop(t+dur);
  },
  splash(p){ if(this.ac){ const t=this.ac.currentTime, v=.9*clamp(18/(20+this.dist(p)),.05,.55); this.play(this.noise,t,.5,v,'bandpass',2400,500,this.rv); this.play(this.noise,t+.08,.7,v*.5,'highpass',1800,3200); } },
  chirp(){ if(this.ac) this.play(this.noise,this.ac.currentTime,.25,.7,'bandpass',2200,1800); },
  ding(){ this.tone(880,.3,.3); this.tone(1320,.5,.2); },
  // guns fire faster than sounds can follow: no more than about twenty a second, and only the near ones
  shot(p,own){
    if(!this.ac) return; const t=this.ac.currentTime, d=own?4:this.dist(p); if(d>900||t<(this.nextShot||0)) return; this.nextShot=t+(own?.045:.06);
    const v=own?.5:.9*clamp(30/(30+d),.03,.6), when=t+Math.min(d/343,1.5); this.play(this.noise,when,.07,v,'lowpass',own?2100:1700,320); this.play(this.noise,when,.03,v*.7,'highpass',1800,2600);
  },
  tick(){ if(!this.ac) return; const t=this.ac.currentTime; if(t<(this.nextTick||0)) return; this.nextTick=t+.05; this.tone(1500,.05,.1,'square'); },
  pop(p){ if(this.ac){ const d=this.dist(p), t=this.ac.currentTime+Math.min(d/343,2); this.play(this.noise,t,.2,clamp(60/(40+d),.15,.9),'bandpass',1500,500,this.rv); } },
  rocket(p){ if(this.ac){ const t=this.ac.currentTime, v=clamp(30/(20+this.dist(p)),.05,.7); this.play(this.noise,t,1.5,v,'bandpass',900,260,this.rv); this.play(this.noise,t,.5,v,'highpass',2400,1400); } }
};
// iOS can suspend audio after an interruption; the next tap or key wakes it
for(const ev of ['touchend','click','keydown']) addEventListener(ev,()=>{ if(sound.ac && !paused && sound.ac.state!=='running') sound.ac.resume(); });
function toggleMute(){
  sound.muted=!sound.muted;
  if(sound.out) sound.out.gain.value=sound.muted?0:.55;
  saved.set('muted',sound.muted); labels();
}

