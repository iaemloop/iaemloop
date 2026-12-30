const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
function boot(file, store = new Map(), clock = {now: 100000000}, cfg = {}) {
  const events = {}, timers = new Map(); let seq = 0, signs = 0;
  const document = {documentElement: {dataset:{}}, hidden:false, querySelector:()=>null, getElementById:()=>null, querySelectorAll:()=>[], addEventListener:(n,fn)=>{events['doc:'+n]=fn;}, dispatchEvent:()=>{}};
  const window = {IAEMLOOP_AUTH_CONFIG:{...cfg}, location:{origin:'https://example.test',pathname:'/privado/test.html',search:'?month=10',hash:'#table',replace:()=>{},assign:()=>{}}, addEventListener:(n,fn)=>{events[n]=fn;}, setTimeout:(fn,ms)=>{timers.set(++seq,{fn,ms});return seq;},clearTimeout:(id)=>timers.delete(id),__iaemloopSupabase:{auth:{signOut:async()=>{signs++;}}}};
  const localStorage = {getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)};
  const ctx={window,document,localStorage,Date:{now:()=>clock.now},CustomEvent:class{},URL,URLSearchParams,console};
  vm.runInNewContext(fs.readFileSync(path.join(root,file),'utf8'),ctx);
  return {window,events,timers,store,clock,signs:()=>signs};
}
(async()=>{
 for (const file of ['js/iaemloop-auth.js','js/v2/auth.js']) {
  let s = boot(file); assert.equal(s.window.IAEMLOOPAuth.idleLimitMs(),600000,`${file}: default must be 10 minutes`);
  s = boot(file,new Map([['iaemloop:last_activity_at','99999000']]),{now:100000000});
  s.events.click(); const first=[...s.timers.values()][0]; assert.ok(first);
  s.store.set('iaemloop:last_activity_at','100000500'); s.clock.now=100000501;
  first.fn(); await Promise.resolve(); assert.equal(s.signs(),0,`${file}: stale timer must reread other-tab activity`);
  s.clock.now=100600501; [...s.timers.values()].at(-1).fn(); await Promise.resolve(); assert.equal(s.signs(),1,`${file}: actual idle expiry must sign out`);
  s=boot(file,new Map([['iaemloop:last_activity_at','99999000']]),{now:100000000});s.events.click();s.clock.now+=1000;s.events.pagehide();assert.equal(s.store.get('iaemloop:last_activity_at'),'100001000');
  // Two tabs share activity; an expiry is never resurrected by local events.
  const shared = new Map([['iaemloop:last_activity_at','100000000']]);
  const clock = {now:100000000};
  const a=boot(file,shared,clock), b=boot(file,shared,clock);
  a.events.click(); clock.now+=599999; b.events.click();
  [...a.timers.values()].at(-1).fn(); await Promise.resolve(); assert.equal(a.signs(),0);
  clock.now+=600000; a.events.click(); a.events.pagehide();
  assert.equal(shared.get('iaemloop:last_activity_at'),'100599999','expired activity cannot renew');
  [...a.timers.values()].at(-1).fn(); await Promise.resolve(); assert.equal(a.signs(),1);
  b.events.storage({key:'iaemloop:last_activity_at',newValue:null}); await Promise.resolve();
  assert.equal(b.signs(),1,'cross-tab logout must clear session');
  assert.equal(shared.has('iaemloop:last_activity_at'),false);
 }
 // Exercise the public bridge with metadata-only fixtures; no real auth tokens.
 const shell = fs.readFileSync(path.join(root,'js/v2/shell.js'),'utf8');
 function publicVisit(last, token = true) {
   const state = new Map(); if (last !== null) state.set('iaemloop:last_activity_at',String(last));
   if (token) state.set('iaemloop-auth-token','test-marker-not-a-real-token');
   const handlers = {};
   const document = {body:{classList:{contains:()=>false}},querySelectorAll:()=>[]};
   const window = {location:{pathname:'/v2/index.html'},addEventListener:(name,fn)=>{handlers[name]=fn;},matchMedia:()=>({matches:true})};
   vm.runInNewContext(shell,{document,window,Date:{now:()=>100000000},localStorage:{getItem:k=>state.get(k)??null,setItem:(k,v)=>state.set(k,v)}});
   return state;
 }
 assert.equal(publicVisit(99999000).get('iaemloop:last_activity_at'),'100000000');
 assert.equal(publicVisit(99000000).get('iaemloop:last_activity_at'),'99000000','public bridge must respect ten minutes');
 assert.equal(publicVisit(1).get('iaemloop:last_activity_at'),'1','public navigation cannot revive expired session');
 assert.equal(publicVisit(null).has('iaemloop:last_activity_at'),false,'public navigation cannot invent signed-in activity');
 assert.equal(publicVisit(99999000,false).get('iaemloop:last_activity_at'),'99999000');
 const source=fs.readFileSync(path.join(root,'js/iaemloop-auth-config.js'),'utf8');assert.match(source,/sessionIdleMinutes:\s*10/);
 function checkAuthCache(dir) {
   for (const entry of fs.readdirSync(dir,{withFileTypes:true})) {
     if (entry.name === '.git') continue;
     const full = path.join(dir,entry.name);
     if (entry.isDirectory()) checkAuthCache(full);
     else if (entry.name.endsWith('.html')) {
       const text = fs.readFileSync(full,'utf8');
       for (const match of text.matchAll(/<script[^>]+src=["']([^"']+)/g)) {
         if (/\/v2\/shell\.js(?:\?|$)/.test(match[1])) {
          assert.ok(/\?v=(?:11|20261230-session10)$/.test(match[1]), `stale shell cache: ${full} ${match[1]}`);
        }
        if (/\/(?:iaemloop-auth(?:-config)?|v2\/auth)\.js(?:\?|$)/.test(match[1])) {
           assert.ok(match[1].includes('?v=20261230-session10'),`stale auth cache: ${full} ${match[1]}`);
         }
       }
     }
   }
 }
 checkAuthCache(root);
 console.log('SESSION_CONTINUITY_OK defaults=10min stale_timer=protected pagehide=flushed legacy_and_v2=2 auth_cache_inventory=all');
})().catch(e=>{console.error(e);process.exitCode=1;});
