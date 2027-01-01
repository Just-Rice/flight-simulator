// node tests/pictures.js old.html new.html [--out folder]
// Draws the same scenes in two versions of the game and compares them pixel by pixel.
// Use it when a change is not supposed to alter how the game looks.
'use strict';
const fs=require('fs'), path=require('path'), {open}=require('./browser.js');
const [A,B]=process.argv.slice(2), oi=process.argv.indexOf('--out'), OUT=oi>0?process.argv[oi+1]:null;
// the page is stopped from running its own clock, and "random" numbers repeat, so every picture is exact
const FREEZE=()=>{ window.requestAnimationFrame=()=>0; let s=777; Math.random=()=>{ s=(Math.imul(s,1103515245)+12345)&0x7fffffff; return s/0x7fffffff; }; window.reseed=()=>{ s=777; }; let now=1000; performance.now=()=>now; window.later=ms=>{ now+=ms; }; };
const SCENES=[
  ['menu',()=>{}],
  ['on the runway',()=>go('takeoff')],
  ['on the runway, cockpit',()=>{ go('takeoff',1); S.thr=.1; }],
  ['on the runway, tower',()=>go('takeoff',2)],
  ['sunset takeoff',()=>{ sim.setTime(true); go('takeoff'); keep(22,{thr:1,pitch:.3}); }],
  ['sunset cockpit',()=>{ go('landing',1); keep(3,{thr:.4,roll:.5,yaw:.5}); }],
  ['landing',()=>{ sim.setTime(false); go('landing'); keep(4,{thr:.35,pitch:.2}); }],
  ['landing, cockpit',()=>{ go('landing',1); keep(30,{thr:.3}); }],
  ['ring course',()=>{ go('rings'); S.pos=[0,60,-700]; S.vel=[0,0,-45]; S.onGround=false; S.airTime=9; keep(2,{thr:1,roll:-1,flaps:1}); }],
  ['ring course, later rings',()=>{ go('rings'); S.pos=[1500,280,-3300]; S.vel=[40,0,-5]; S.q=qEuler(1.4,0,0); S.onGround=false; S.airTime=9; (sim.game||S).ring=4; keep(1,{thr:.7}); }],
  ['free flight, turning',()=>{ go('free'); keep(6,{thr:.9,roll:.8,pitch:.4}); }],
  ['free flight, tower',()=>{ go('free',2); keep(1,{thr:.6}); }],
  ['parked planes',()=>{ go('takeoff'); S.pos=[95,13.6,60]; S.q=qEuler(1.4,0,0); cam.dir=attitude(S.q).f; }],
  ['hangars',()=>{ go('takeoff'); S.pos=[170,13.6,150]; S.q=qEuler(1.57,0,0); cam.dir=attitude(S.q).f; cam.lift=null; }],
  ['east strip',()=>{ go('free'); S.pos=[4500,110,-3800]; S.vel=[40,-2,0]; S.q=qEuler(1.57,-.05,0); cam.dir=attitude(S.q).f; keep(1,{thr:.3,flaps:2}); }],
  ['east strip, tower',()=>{ cam.mode=2; }],
  ['stall warning',()=>{ go('free'); assist=false; keep(14,{thr:0,pitch:1}); assist=true; }],
  ...[.05,.5,2,8,40].map(t=>['crash on the ground, '+t+' s',t===.05?()=>{ go('crash'); hit(); sim.advance(.05); }:t=>{ sim.advance(t-window.was); },t]),
  ['crash, from the tower',()=>{ cam.mode=2; }],
  ...[.3,3].map(t=>['crash in the sea, '+t+' s',t===.3?()=>{ go('free'); S.pos=[0,9,-1700]; S.vel=[0,-12,-45]; S.q=qEuler(0,-.2,0); hit(); sim.advance(.3); }:t=>{ sim.advance(t-window.was); },t]),
  ...[.3,4].map(t=>['crash into a hangar, '+t+' s',t===.3?()=>{ go('free'); S.pos=[150,17,110]; S.vel=[45,0,0]; S.q=qEuler(1.57,0,0); hit(); sim.advance(.3); }:t=>{ sim.advance(t-window.was); },t]),
  ['flying again after a crash',()=>{ go('takeoff'); keep(5,{thr:1}); }],
];
const HELP=()=>{
  window.setTimeout=()=>0;      // the results card must not pop up half way through
  window.go=(mode,view=0)=>{ reseed(); start(mode); paused=true; toastUntil=0; cam.mode=view; };
  window.keep=(sec,c)=>{ Object.assign(S,{thr:c.thr??S.thr,flaps:c.flaps??S.flaps}); ctl.pitch=c.pitch||0; ctl.roll=c.roll||0; ctl.yaw=c.yaw||0; for(let i=0;i<sec*120;i++) step(1/120); S.flapAng=[0,15,30][S.flaps]*DEG; };
  window.hit=()=>{ for(let i=0;i<120*30&&!S.crashed;i++) step(1/120); if(!S.crashed) throw new Error('no crash'); };
};
async function shoot(file){
  const b=await open(path.resolve(file),{width:640,height:400,init:FREEZE}), out=[]; await b.page.evaluate('('+HELP+')()'); await b.page.evaluate(()=>{ resize(); });
  let was=0;
  for(const [name,fn,t] of SCENES){
    const world=await b.page.evaluate(`window.was=${was}; (${fn})(${t||0}); for(let i=0;i<4;i++) frameOnce(); glc.toDataURL('image/png')`).catch(e=>{ throw new Error(path.basename(path.dirname(path.resolve(file)))+', scene "'+name+'": '+e.message.split('\n')[0]); });
    was=t||0; const hud=(await b.page.screenshot()).toString('base64');
    out.push({name,world:world.split(',')[1],hud});
  }
  const e=b.errors.slice(); await b.close(); return {out,e};
}
(async()=>{
  if(OUT) fs.mkdirSync(OUT,{recursive:true});
  const [a,b]=await Promise.all([shoot(A),shoot(B)]), page=await open(path.resolve(B),{init:FREEZE}); let bad=0;
  for(const [i,x] of a.out.entries()) for(const k of ['world','hud']){
    const y=b.out[i]; if(x[k]===y[k]) continue;
    const d=await page.page.evaluate(async([p,q])=>{ const px=async s=>{ const im=new Image(); im.src='data:image/png;base64,'+s; await im.decode(); const c=document.createElement('canvas'); c.width=im.width; c.height=im.height; const g=c.getContext('2d'); g.drawImage(im,0,0); return g.getImageData(0,0,c.width,c.height).data; };
      const u=await px(p), v=await px(q); let n=0,m=0; for(let i=0;i<u.length;i+=4){ const e=Math.max(Math.abs(u[i]-v[i]),Math.abs(u[i+1]-v[i+1]),Math.abs(u[i+2]-v[i+2])); if(e){ n++; m=Math.max(m,e); } } return {n,m,of:u.length/4}; },[x[k],y[k]]);
    if(!d.n) continue;
    bad++; console.log(`  DIFF ${x.name} (${k==='world'?'3D view':'whole page'}): ${d.n} of ${d.of} pixels, biggest step ${d.m} of 255`);
    if(OUT){ const f=x.name.replace(/\W+/g,'_')+'_'+k; fs.writeFileSync(path.join(OUT,f+'_old.png'),Buffer.from(x[k],'base64')); fs.writeFileSync(path.join(OUT,f+'_new.png'),Buffer.from(y[k],'base64')); }
  }
  if(OUT&&process.argv.includes('--all')) for(const x of b.out) fs.writeFileSync(path.join(OUT,x.name.replace(/\W+/g,'_')+'.png'),Buffer.from(x.hud,'base64'));
  await page.close(); const errs=[...a.e,...b.e]; if(errs.length) console.log('  errors: '+errs.join(' | ').slice(0,500));
  console.log(bad?`${bad} pictures differ`:`all ${a.out.length} scenes are pixel for pixel the same`); process.exit(bad||errs.length?1:0);
})().catch(e=>{ console.error(e); process.exit(1); });
