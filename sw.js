// Keeps a copy of the game on the device so it starts without a connection. Written by build.py: each build is its own
// version, saved whole before it is used, so a page is never mixed with files from another build.
const PAGE='flight-sim-page-4556c7e3c0f9', KEEP='flight-sim-files';
const SHELL=['./','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png'];
const START=["assets/ground.webp?v=kmYLJY4sl0cj", "assets/normal.webp?v=2lJMI5fV54GK", "assets/light.webp?v=3vHlbgN0n6xS", "assets/trees.webp?v=YMQ9ggNk36JD", "assets/treesn.webp?v=oSt60nWqPyjZ", "assets/boomA.webp?v=pv8RIVLb1fn0", "assets/boomB.webp?v=8yNSlMVyHTCi", "assets/boomC.webp?v=SiVA9IwQSL2e", "assets/fire.webp?v=0937Y8jJbU1K", "assets/puff.webp?v=0JBlaeIeTa8H", "assets/puffa.webp?v=TDx5CrQwLDMe", "data/height.gz?v=54uoG9Cob8if", "data/forest.gz?v=DWsGWPjoQJzv", "data/extra.gz?v=8hRaACIUzPR7", "data/houses.gz?v=ddjT9Z0aKtht", "assets/aircraft/classic.json?v=ogQj7J0CHsro", "assets/aircraft/classic.bin.gz?v=IegUYy0cz0Br", "assets/aircraft/classic.webp?v=q8efFZJgTtlY"];
const ALL=["assets/ground.webp?v=kmYLJY4sl0cj", "assets/normal.webp?v=2lJMI5fV54GK", "assets/light.webp?v=3vHlbgN0n6xS", "assets/trees.webp?v=YMQ9ggNk36JD", "assets/treesn.webp?v=oSt60nWqPyjZ", "assets/boomA.webp?v=pv8RIVLb1fn0", "assets/boomB.webp?v=8yNSlMVyHTCi", "assets/boomC.webp?v=SiVA9IwQSL2e", "assets/fire.webp?v=0937Y8jJbU1K", "assets/puff.webp?v=0JBlaeIeTa8H", "assets/puffa.webp?v=TDx5CrQwLDMe", "data/height.gz?v=54uoG9Cob8if", "data/forest.gz?v=DWsGWPjoQJzv", "data/extra.gz?v=8hRaACIUzPR7", "data/houses.gz?v=ddjT9Z0aKtht", "assets/aircraft/classic.json?v=ogQj7J0CHsro", "assets/aircraft/classic.bin.gz?v=IegUYy0cz0Br", "assets/aircraft/classic.webp?v=q8efFZJgTtlY", "assets/aircraft/fighter.json?v=S6SHvZXWPvPF", "assets/aircraft/fighter.bin.gz?v=iP3ogMGdRdwQ", "assets/aircraft/fighter_ace.webp?v=izNaLHRk4hV2", "assets/cockpits/fighter.json?v=CwNU014SxUGR", "assets/cockpits/fighter.bin.gz?v=lKzOjX5W2IEk", "assets/cockpits/fighter.webp?v=MSFJ4uWWyX9t", "assets/aircraft/aero.json?v=KVX9ajrvWAjd", "assets/aircraft/aero.bin.gz?v=XHxYhq7SYZoF", "assets/aircraft/aero.webp?v=xpIWrW2WDn0L", "assets/cockpits/sport.json?v=muQZm9Td9Kqv", "assets/cockpits/sport.bin.gz?v=WosSQw1z2xeh", "assets/cockpits/sport.webp?v=wFxHpMWBBJsD", "assets/aircraft/bomber.json?v=5M3THhZOcG40", "assets/aircraft/bomber.bin.gz?v=OFS02hQQ7JBa", "assets/aircraft/bomber.webp?v=9SzmSzl8ZoYi", "assets/cockpits/twin.json?v=xG14MnDoQ6pJ", "assets/cockpits/twin.bin.gz?v=Rz8ZEC5wDuf7", "assets/cockpits/twin.webp?v=QE9HUBVuBVc9", "assets/aircraft/bush.json?v=9rwmryb30Hro", "assets/aircraft/bush.bin.gz?v=WfQ1x3WHK8bZ", "assets/aircraft/bush.webp?v=dfj8PGJJGjH2", "assets/cockpits/bush.json?v=EklYPlO0eVy0", "assets/cockpits/bush.bin.gz?v=24isHNNGQ8CE", "assets/cockpits/bush.webp?v=lcrblE1dQxFF", "assets/aircraft/trainer.json?v=4swYd8mxzllS", "assets/aircraft/trainer.bin.gz?v=LyebTvj2Aja6", "assets/aircraft/trainer_drone.webp?v=XQJtk7PMO7WI", "assets/aircraft/fighter_enemy.webp?v=2RwZqz0UDbX0", "assets/aircraft/fighter.webp?v=LOW8VV0mMIoa", "assets/aircraft/twin.json?v=n3rbIjSzrNLq", "assets/aircraft/twin.bin.gz?v=QLHHQGxcCX1g", "assets/aircraft/twin_gunship.webp?v=6s5ehZMAYqiy", "assets/aircraft/interceptor.json?v=qfhU1Dd2DP4F", "assets/aircraft/interceptor.bin.gz?v=ow3H5dBrK9l2", "assets/aircraft/interceptor.webp?v=YQ0KY8TsaTYb", "assets/aircraft/aero_scout.webp?v=6x9huuqadED7", "assets/aircraft/twin.webp?v=gK1XmzLz4gvL", "assets/props/carrier.json?v=xVldlxJF5rdh", "assets/props/carrier.bin.gz?v=6yfaQR3FYHoK", "assets/props/carrier.webp?v=bKxW9bHoCvmW", "assets/props/combat.json?v=qMmMtOFm0yYc", "assets/props/combat.bin.gz?v=MQwJ6nVDhY7x", "assets/props/combat.webp?v=PxLbdxTGZFFD", "assets/props/ordnance.json?v=gdnMnkwFmUVq", "assets/props/ordnance.bin.gz?v=rXnsdCIEeakg", "assets/props/ordnance.webp?v=SFv9dBlk5AVW"];      // every file this build can ask for; planes beyond the first are saved when they are first flown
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
