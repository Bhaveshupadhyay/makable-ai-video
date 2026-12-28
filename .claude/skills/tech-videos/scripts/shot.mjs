// Captures a real page as an image with HyperFrames' own test browser over the DevTools protocol.
// node shot.mjs URL OUT.png [width 1000] [height 3400] [seconds to wait 14]
import {spawn} from "node:child_process"; import fs from "node:fs"; import os from "node:os"; import path from "node:path";
const [,, url, out, w="1000", h="3400"] = process.argv;
const base = os.homedir()+"/.cache/hyperframes/chrome/chrome-headless-shell"; const root = path.join(base, fs.readdirSync(base).filter(x=>x.startsWith("mac")).sort((a,b)=>a.localeCompare(b,undefined,{numeric:true})).pop()); const d = fs.readdirSync(root)[0];
const prof = fs.mkdtempSync(path.join(os.tmpdir(),"shot-"));
const p = spawn(path.join(root,d,"chrome-headless-shell"),["--remote-debugging-port=9378","--hide-scrollbars","--user-data-dir="+prof,"about:blank"],{stdio:"ignore"});
const kill=setTimeout(()=>{p.kill();console.log("timeout");process.exit(1)},55000);
let t; for(let i=0;i<40&&!t;i++){await new Promise(r=>setTimeout(r,300)); try{t=(await (await fetch("http://127.0.0.1:9378/json")).json()).find(x=>x.type=="page")}catch{}}
const ws=new WebSocket(t.webSocketDebuggerUrl); await new Promise(r=>ws.onopen=r); let id=0; const m=new Map();
ws.onmessage=e=>{const x=JSON.parse(e.data); if(m.has(x.id)){m.get(x.id)(x.result);m.delete(x.id)}};
const s=(method,params={})=>new Promise(r=>{m.set(++id,r);ws.send(JSON.stringify({id,method,params}))});
await s("Emulation.setDeviceMetricsOverride",{width:+w,height:+h,deviceScaleFactor:1.5,mobile:false});
await s("Emulation.setEmulatedMedia",{features:[{name:"prefers-color-scheme",value:"dark"}]});
await s("Page.navigate",{url}); await new Promise(r=>setTimeout(r,+(process.argv[6]||14)*1000));
const r=await s("Page.captureScreenshot",{format:"png"}); fs.writeFileSync(out,Buffer.from(r.data,"base64")); clearTimeout(kill); p.kill(); console.log("ok"); process.exit(0);
