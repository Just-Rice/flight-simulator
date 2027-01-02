/* ================= difficulty =================
   One choice sets every line below; Custom changes them one at a time. `by` holds the value for Relaxed, Normal, Hard and Expert.
   Everything that obeys a rule reads it from `rules` when it needs it, so a change takes effect at once, even in the middle of a flight. */
const LEVELS=['relaxed','normal','hard','expert'], NORMAL=1;
const LEVEL_NAMES={relaxed:'Relaxed',normal:'Normal',hard:'Hard',expert:'Expert',custom:'Custom'};
const SCORE=[.5,1,1.5,2];
const LINES={
  handling:{name:'Handling', by:['level','easy','standard','real'], say:{level:'Easy, levels itself',easy:'Easy',standard:'Standard',real:'Realistic'}},
  landing:{name:'Hardest landing', by:[1400,1080,800,700], say:{1400:'1,400 ft/min',1080:'1,080 ft/min',800:'800 ft/min',700:'700 ft/min'}},
  knocks:{name:'Hits the plane survives', by:['any','many','some','few'], say:{any:'Nearly all',many:'Most',some:'Some',few:'A few'}},
  help:{name:'On-screen help', by:['tips','full','warnings','none'], say:{tips:'Full, with tips',full:'Full',warnings:'Warnings only',none:'Wing danger only'}},
  strain:{name:'Too fast or too hard', by:['off','warn','damage','damage'], say:{off:'Ignored',warn:'Warning only',damage:'Breaks the plane'}},
  fuel:{name:'Fuel', by:['free','free','burns','burns'], say:{free:'Unlimited',burns:'Burns'}},
  wind:{name:'Wind and gusts', by:['none','none','moderate','weather'], say:{none:'None',moderate:'Moderate',weather:'Anything'}},
  failures:{name:'Engine failures', by:['never','never','rare','possible'], say:{never:'Never',rare:'Rare',possible:'Possible'}},
  // these only count in the combat flights
  enemies:{fight:true, name:'Enemy pilots', by:['rookie','trained','skilled','expert'], say:{rookie:'Beginners',trained:'Trained',skilled:'Skilled',expert:'Experts'}},
  aim:{fight:true, name:'Help with aiming', by:['strong','light','lead','none'], say:{strong:'Strong',light:'Light',lead:'Lead marker only',none:'Plain gunsight'}},
  hits:{fight:true, name:'Damage you take', by:[.4,.7,1,1], say:{.4:'40%',.7:'70%',1:'100%'}},
  ammo:{fight:true, name:'Ammunition', by:['free','plenty','real','real'], say:{free:'Unlimited',plenty:'Plenty',real:'Realistic'}},
  marks:{fight:true, name:'Enemy markers', by:['always','always','near','none'], say:{always:'Always',near:'Nearby only',none:'None'}}
};
const rules={};
let level='normal';
const rulesFor=i=>Object.fromEntries(Object.entries(LINES).map(([k,l])=>[k,l.by[i]]));
// The level a set of rules counts as: the easiest line decides, so a best time always means the same thing
const rankOf=(r,fight=false)=>Math.min(...Object.entries(LINES).filter(([,l])=>fight||!l.fight).map(([k,l])=>l.by.lastIndexOf(r[k])));
function setLevel(name,own){
  level=LEVELS.includes(name)||name==='custom'?name:'normal';
  const base=rulesFor(level==='custom'?NORMAL:LEVELS.indexOf(level));
  if(own&&own.landing===600) own={...own,landing:700};          // what Expert allowed before
  if(level==='custom'&&own){
    const old=Object.assign({},base,{knocks:own.trees==='bounce'?'any':'few'}); for(const k in LINES) if(LINES[k].by.includes(own[k])) base[k]=old[k]=own[k];
    const i=rankOf(old); for(const k in LINES) if((LINES[k].fight||k==='knocks')&&!(k in own)) base[k]=LINES[k].by[i];          // saved before there were such lines
  }
  Object.assign(rules,base);
}
function setRule(k,v){
  const own=Object.assign({},rules,{[k]:v}), i=LEVELS.findIndex((_,i)=>Object.entries(rulesFor(i)).every(([q,w])=>own[q]===w));
  setLevel(i<0?'custom':LEVELS[i],own);           // back to a named level when the lines match one
}
setLevel('normal');

/* ---------- wind ---------- */
// Steady wind that grows with height, and gusts: a few slow waves added together, different for every flight.
const weather={on:false, from:0, speed:0, gust:0, t:0, waves:[]};
// into: the way the flight starts, so the wind is ahead of it or across it and never pushes from behind
function newWeather(into,spread=1){
  const r=Math.random, k=rules.wind; weather.on=k!=='none'; weather.t=0; if(!weather.on) return;
  weather.from=(into+(r()-.5)*(k==='moderate'?100:160)*spread*DEG+4*Math.PI)%(2*Math.PI); weather.speed=(k==='moderate'?6+r()*6:4+r()*14)/KT; weather.gust=(k==='moderate'?.18:.15+r()*.17);
  weather.waves=[0,1,2,3].map(()=>[.19,.43,.97].map(f=>[f*(.8+r()*.4)*2*Math.PI*.35, r()*6.283, .5/(1+f)]));       // three waves each for along, across, up and roll
}
const wave=(i,t)=>weather.waves[i].reduce((v,[f,p,a])=>v+Math.sin(f*t+p)*a,0);
// the wind at a point, and how hard it rolls a plane there. high: above the ground
function windAt(a,high){
  if(!weather.on){ a.wind=null; a.swirl=0; return; }
  const w=weather, t=w.t+(a.pos[0]+a.pos[2])*.004, grow=Math.pow(clamp(high,2,600)/10,.14), near=smooth(0,25,high);          // gusts do not blow up or down through the ground
  const v=w.speed*grow*(1+w.gust*1.6*wave(0,t)), across=w.speed*w.gust*1.3*wave(1,t), up=w.speed*w.gust*1.1*wave(2,t)*near, s=Math.sin(w.from), c=Math.cos(w.from);
  a.wind=[-s*v+c*across, up, c*v+s*across]; a.swirl=w.speed*w.gust*.035*wave(3,t)*(.3+.7*near);
}
