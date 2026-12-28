// Captures a real page as an image with HyperFrames' own test browser over the DevTools protocol.
// node shot.mjs URL OUT.png [width 1000] [height 3400] [seconds to wait 14]
import {spawn} from "node:child_process"; import fs from "node:fs"; import os from "node:os"; import path from "node:path";
const [,, url, out, w="1000", h="3400"] = process.argv;
const base = os.homedir()+"/.cache/hyperframes/chrome/chrome-headless-shell"; const root = path.join(base, fs.readdirSync(base).filter(x=>x.startsWith("mac")).sort((a,b)=>a.localeCompare(b,undefined,{numeric:true})).pop()); const d = fs.readdirSync(root)[0];
const prof = fs.mkdtempSync(path.join(os.tmpdir(),"shot-"));
const p = spawn(path.join(root,d,"chrome-headless-shell"),["--remote-debugging-port=0","--hide-scrollbars","--user-data-dir="+prof,"about:blank"],{stdio:"ignore"});
const wait = ms => new Promise(r=>setTimeout(r,ms)); let ws, timer;
async function shoot(){
  let t; // the browser writes the port it was given into its own profile, so two captures never share one
  for(let i=0;i<40&&!t;i++){await wait(300); try{const port=fs.readFileSync(path.join(prof,"DevToolsActivePort"),"utf8").split("\n")[0]; t=(await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(x=>x.type=="page")}catch{}}
  if(!t) throw new Error("the browser didn't start");
  ws=new WebSocket(t.webSocketDebuggerUrl); await new Promise((r,x)=>{ws.onopen=r;ws.onerror=()=>x(new Error("can't connect to the browser"))}); let id=0; const m=new Map();
  ws.onmessage=e=>{const x=JSON.parse(e.data); if(m.has(x.id)){const [ok,no]=m.get(x.id); m.delete(x.id); x.error?no(new Error(x.error.message)):ok(x.result)}};
  const s=(method,params={})=>new Promise((ok,no)=>{m.set(++id,[ok,no]);ws.send(JSON.stringify({id,method,params}))});
  await s("Emulation.setDeviceMetricsOverride",{width:+w,height:+h,deviceScaleFactor:1.5,mobile:false});
  await s("Emulation.setEmulatedMedia",{features:[{name:"prefers-color-scheme",value:"dark"}]});
  const n=await s("Page.navigate",{url}); if(n.errorText) throw new Error(`${url}: ${n.errorText}`); await wait(+(process.argv[6]||14)*1000);
  const r=await s("Page.captureScreenshot",{format:"png"}); fs.writeFileSync(out,Buffer.from(r.data,"base64"));
}
try { await Promise.race([shoot(), new Promise((_,no)=>{timer=setTimeout(()=>no(new Error("timeout")),55000)})]); console.log("ok") }
catch(e) { console.error(e.message); process.exitCode=1 }
finally { clearTimeout(timer); ws?.close(); if(p.exitCode===null){const gone=new Promise(r=>p.once("exit",r)); p.kill(); await Promise.race([gone,wait(3000)])} fs.rmSync(prof,{recursive:true,force:true,maxRetries:5}) }
process.exit();
