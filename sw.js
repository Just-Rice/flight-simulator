// Keeps a copy of the game on the device so it starts without a connection. Written by build.py: each build is its own
// version, saved whole before it is used, so a page is never mixed with files from another build.
const PAGE='flight-sim-page-1e3c05e4688a', KEEP='flight-sim-files';
const SHELL=['./','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png'];
const START=["assets/ground.webp?v=kmYLJY4sl0cj", "assets/normal.webp?v=2lJMI5fV54GK", "assets/light.webp?v=3vHlbgN0n6xS", "assets/trees.webp?v=YMQ9ggNk36JD", "assets/treesn.webp?v=oSt60nWqPyjZ", "assets/boomA.webp?v=pv8RIVLb1fn0", "assets/boomB.webp?v=8yNSlMVyHTCi", "assets/boomC.webp?v=SiVA9IwQSL2e", "assets/fire.webp?v=0937Y8jJbU1K", "assets/puff.webp?v=0JBlaeIeTa8H", "assets/puffa.webp?v=TDx5CrQwLDMe", "data/height.gz?v=54uoG9Cob8if", "data/forest.gz?v=DWsGWPjoQJzv", "data/extra.gz?v=8hRaACIUzPR7", "data/houses.gz?v=ddjT9Z0aKtht", "assets/aircraft/classic.json?v=1E98O5mWWqUr", "assets/aircraft/classic.bin.gz?v=MXXWUayHTlJb", "assets/aircraft/classic.webp?v=1tEVCB4pou5t"];
const ALL=["assets/ground.webp?v=kmYLJY4sl0cj", "assets/normal.webp?v=2lJMI5fV54GK", "assets/light.webp?v=3vHlbgN0n6xS", "assets/trees.webp?v=YMQ9ggNk36JD", "assets/treesn.webp?v=oSt60nWqPyjZ", "assets/boomA.webp?v=pv8RIVLb1fn0", "assets/boomB.webp?v=8yNSlMVyHTCi", "assets/boomC.webp?v=SiVA9IwQSL2e", "assets/fire.webp?v=0937Y8jJbU1K", "assets/puff.webp?v=0JBlaeIeTa8H", "assets/puffa.webp?v=TDx5CrQwLDMe", "data/height.gz?v=54uoG9Cob8if", "data/forest.gz?v=DWsGWPjoQJzv", "data/extra.gz?v=8hRaACIUzPR7", "data/houses.gz?v=ddjT9Z0aKtht", "assets/aircraft/classic.json?v=1E98O5mWWqUr", "assets/aircraft/classic.bin.gz?v=MXXWUayHTlJb", "assets/aircraft/classic.webp?v=1tEVCB4pou5t", "assets/aircraft/fighter.json?v=qFblPeIPeF4k", "assets/aircraft/fighter.bin.gz?v=A2OdTpDB7QDx", "assets/aircraft/fighter_ace.webp?v=pSF8GlmGCe4L", "assets/cockpits/fighter.json?v=9LoMThpK22h3", "assets/cockpits/fighter.bin.gz?v=FzY1iapJcEFA", "assets/cockpits/fighter.webp?v=3qea7mYSt9c7", "assets/aircraft/aero.json?v=pqUonETEs6qM", "assets/aircraft/aero.bin.gz?v=ARMvFL4hdyoG", "assets/aircraft/aero.webp?v=fKoGQsqEvknC", "assets/cockpits/sport.json?v=0SNvV8pENKoU", "assets/cockpits/sport.bin.gz?v=wHVWde40VDoF", "assets/cockpits/sport.webp?v=YPRUTvn5nYld", "assets/aircraft/bomber.json?v=oAGNAeAO04fP", "assets/aircraft/bomber.bin.gz?v=V87boiv33HFi", "assets/aircraft/bomber.webp?v=vxqnTBV4n8xI", "assets/cockpits/twin.json?v=xG14MnDoQ6pJ", "assets/cockpits/twin.bin.gz?v=Rz8ZEC5wDuf7", "assets/cockpits/twin.webp?v=QE9HUBVuBVc9", "assets/aircraft/bush.json?v=X75h9eh4qAcw", "assets/aircraft/bush.bin.gz?v=HBFxHkume5Dj", "assets/aircraft/bush.webp?v=IMUmxBcAgTOD", "assets/cockpits/bush.json?v=ju6l5NKzRY3x", "assets/cockpits/bush.bin.gz?v=K6EqfV2YJxOm", "assets/cockpits/bush.webp?v=s9IZzBsKUC5q", "assets/aircraft/trainer.json?v=63aZtLcCG1AC", "assets/aircraft/trainer.bin.gz?v=rAlwgDXIe44N", "assets/aircraft/trainer_drone.webp?v=VTfnTRNrsSR8", "assets/aircraft/fighter_enemy.webp?v=ua9VLSroWAhA", "assets/aircraft/fighter.webp?v=zcEc62sg5Ktw", "assets/aircraft/twin.json?v=MWpRsBA8KCNB", "assets/aircraft/twin.bin.gz?v=GXOWwIYhvzNV", "assets/aircraft/twin_gunship.webp?v=TMAacws4dQWR", "assets/aircraft/interceptor.json?v=lQwKrjyoav20", "assets/aircraft/interceptor.bin.gz?v=OtSyb0mitlCA", "assets/aircraft/interceptor.webp?v=DLXg9M0QOPrD", "assets/aircraft/aero_scout.webp?v=TK8bVL0BgtzQ", "assets/aircraft/twin.webp?v=O8YnctqEkN6K", "assets/props/carrier.json?v=xVldlxJF5rdh", "assets/props/carrier.bin.gz?v=6yfaQR3FYHoK", "assets/props/carrier.webp?v=bKxW9bHoCvmW", "assets/props/combat.json?v=qMmMtOFm0yYc", "assets/props/combat.bin.gz?v=MQwJ6nVDhY7x", "assets/props/combat.webp?v=FRDu3WF5Uo1h", "assets/props/ordnance.json?v=eK1ScSHYiDL3", "assets/props/ordnance.bin.gz?v=v6dlsNFTFeUt", "assets/props/ordnance.webp?v=0vF0eF4aiCL2"];      // every file this build can ask for; planes beyond the first are saved when they are first flown
const BASE=new URL('./',self.location), full=f=>new URL(f,BASE).href;
async function save(cache,f){ const r=await fetch(full(f)); if(!r.ok) throw new Error(f+' '+r.status); await cache.put(full(f),r); }
self.addEventListener('install',e=>e.waitUntil((async()=>{
  const page=await caches.open(PAGE), files=await caches.open(KEEP);
  await page.addAll(SHELL.map(f=>new Request(f,{cache:'reload'})));
  await Promise.all(START.map(async f=>{ if(!await files.match(full(f))) await save(files,f); }));
  await self.skipWaiting();       // complete, so the next visit or reload gets this build; a page already open carries on as it is
})()));
self.addEventListener('activate',e=>e.waitUntil((async()=>{
  const names=await caches.keys(), files=await caches.open(KEEP), now=new Set(ALL.map(full));
  // other projects share this site, so only ever remove this game's old copies
  await Promise.all(names.filter(k=>k.startsWith('flight-sim-')&&k!==PAGE&&k!==KEEP).map(k=>caches.delete(k)));
  await Promise.all((await files.keys()).filter(r=>!now.has(r.url)).map(r=>files.delete(r)));
  await self.clients.claim();
})()));
self.addEventListener('fetch',e=>{
  const url=new URL(e.request.url);
  if(e.request.method!=='GET' || url.origin!==BASE.origin || !url.pathname.startsWith(BASE.pathname)) return;
  if(url.searchParams.has('v')) return e.respondWith((async()=>{
    const files=await caches.open(KEEP), hit=e.request.cache!=='reload'&&await files.match(url.href); if(hit) return hit;
    const r=await fetch(e.request); if(r.ok) e.waitUntil(files.put(url.href,r.clone())); return r;
  })());
  const rel=url.pathname.slice(BASE.pathname.length), key=rel===''||rel==='index.html'?'./':SHELL.includes(rel)?rel:null;
  if(key) e.respondWith(caches.open(PAGE).then(async c=>await c.match(key)||fetch(e.request)));
});
