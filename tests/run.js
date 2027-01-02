// node tests/run.js [--page file.html] [--record]
// Starts the game in a real browser, checks that it starts cleanly and answers the keyboard,
// flies every scripted flight and compares it with tests/reference.json.
'use strict';
const fs=require('fs'), path=require('path'), {FLIGHTS}=require('./flights.js'), {open,ROOT}=require('./browser.js');
const arg=k=>{ const i=process.argv.indexOf(k); return i<0?null:process.argv[i+1]; };
const REF=path.join(__dirname,'reference.json'), record=process.argv.includes('--record'), page=path.resolve(arg('--page')||path.join(ROOT,'index.html'));
const TOL=1e-3;          // metres, metres a second; well under anything a player could notice
let bad=0; const check=(ok,what,more='')=>{ console.log((ok?'  ok   ':'  FAIL ')+what+(ok?'':'  '+more)); if(!ok) bad++; };
(async()=>{
  const t0=Date.now(), ref=record?null:JSON.parse(fs.readFileSync(REF));
  // four browsers share the flights
  const src=fs.readFileSync(path.join(__dirname,'flights.js'),'utf8'), out=[];
  let next=0;
  const work=async()=>{ const b=await open(page); await b.page.evaluate(src+';window.FLIGHTS=FLIGHTS;window.flyOne=flyOne;');
    while(next<FLIGHTS.length){ const i=next++; out[i]=await b.page.evaluate(i=>flyOne(FLIGHTS[i]),i); }
    const e=b.errors.slice(); await b.close(); return e; };
  const errs=(await Promise.all([1,2,3].map(work).concat(smoke()))).flat();
  if(record){ fs.writeFileSync(REF,'[\n'+out.map(f=>JSON.stringify(f)).join(',\n')+'\n]\n'); for(const f of out) console.log(f.name.padEnd(40),String(f.log.at(-1)[0]).padStart(8)+' s ',f.outcome); console.log('recorded',out.length,'flights,',(fs.statSync(REF).size/1024).toFixed(0),'KB'); process.exit(0); }
  console.log('Flights');
  ref.forEach((r,i)=>{
    const f=out[i]; let worst=0, at=0;
    if(!f||f.name!==r.name) return check(false,r.name,'missing');
    for(let k=0;k<Math.min(r.log.length,f.log.length);k++) for(let j=0;j<r.log[k].length;j++){ const d=Math.abs(r.log[k][j]-f.log[k][j]); if(d>worst){ worst=d; at=r.log[k][0]; } }
    check(worst<=TOL&&f.log.length===r.log.length&&f.outcome===r.outcome&&f.said.join()===r.said.join(), r.name,
      `differs by ${worst.toPrecision(3)}, first worst at ${at} s; was "${r.outcome}" now "${f.outcome}"`);
  });
  console.log('Browser'); check(!errs.length,'no errors in the page',errs.join(' | ').slice(0,400));
  console.log(bad?`${bad} failed`:'all passed',`in ${((Date.now()-t0)/1000).toFixed(0)} s`); process.exit(bad?1:0);
})().catch(e=>{ console.error(e); process.exit(1); });

// the way a player meets it: the real menu, the real keyboard, the real clock
async function smoke(){
  const b=await open(page), p=b.page, res=[];
  const ok=(c,w)=>{ if(!c) res.push('smoke test: '+w); };
  ok(await p.isVisible('#menu'),'menu is not showing');
  await p.click('[data-mode="takeoff"]'); ok(await p.evaluate(()=>!paused&&started),'the flight did not start');
  await p.keyboard.down('KeyW'); await p.waitForFunction(()=>sim.S.thr>.2,null,{timeout:20000}).catch(()=>ok(false,'W does not add power')); await p.keyboard.up('KeyW');
  await p.keyboard.press('KeyF'); ok(await p.evaluate(()=>sim.S.flaps===1),'F does not lower the flaps');
  await p.keyboard.press('KeyC'); ok(await p.evaluate(()=>sim.cam.mode===1),'C does not change the view');
  await p.waitForTimeout(300); await p.keyboard.press('Escape'); ok(await p.isVisible('#bResume'),'Esc does not open the menu');
  for(const m of ['landing','rings','free','crash',...await p.$('[data-mode="trap"]')?['deck','trap']:[]]){ await p.evaluate(()=>openMenu()); await p.click(`[data-mode="${m}"]`); if(m==='deck'||m==='trap') await p.waitForFunction(()=>ship.on&&started&&!paused,null,{timeout:20000}); ok(await p.evaluate(m=>(sim.game||sim.S).mode===m,m),m+' did not start'); await p.waitForTimeout(150); }
  const gl=await p.evaluate(()=>sim.gl.getError()); ok(!gl,'graphics error '+gl);
  const e=b.errors.concat(res); await b.close(); return e;
}
