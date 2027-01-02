// node shot.mjs <html> <출력 폴더> <목록.json>   목록: [{n,btn:[버튼],az,el,near,t}]
import {spawn} from 'node:child_process';import fs from 'node:fs';import path from 'node:path';import os from 'node:os';import {pathToFileURL} from 'node:url';
const [html,out,listf]=process.argv.slice(2),jobs=JSON.parse(fs.readFileSync(listf,'utf8')),prof=fs.mkdtempSync(path.join(os.tmpdir(),'cv-'));fs.mkdirSync(out,{recursive:true});
const p=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--remote-debugging-port=0','--no-first-run','--user-data-dir='+prof,'--window-size=1440,1000','about:blank'],{stdio:['ignore','ignore','pipe']});
const url=await new Promise(r=>{let b='';p.stderr.on('data',d=>{b+=d;const m=/ws:\/\/\S+/.exec(b);if(m)r(m[0])})});
const list=await (await fetch(`http://127.0.0.1:${new URL(url).port}/json`)).json(),ws=new WebSocket(list.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
let id=0;const wait={};ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id)wait[m.id]?.(m);else if(/exceptionThrown|entryAdded/.test(m.method))console.log('LOG',JSON.stringify(m.params).slice(0,400))};
const cmd=(method,params={})=>new Promise(r=>{wait[++id]=r;ws.send(JSON.stringify({id,method,params}))}),ev=async s=>{const r=await cmd('Runtime.evaluate',{expression:s,awaitPromise:true,returnByValue:true});if(r.result.exceptionDetails)throw Error(JSON.stringify(r.result.exceptionDetails).slice(0,600));return r.result.result.value},sleep=t=>new Promise(r=>setTimeout(r,t));
try{
 for(const m of ['Runtime','Log','Page'])await cmd(m+'.enable');await cmd('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});await cmd('Page.navigate',{url:pathToFileURL(path.resolve(html)).href});
 for(let i=0;i<300&&!(await ev('!!window.ready'));i++)await sleep(150);await sleep(500);
 for(const j of jobs){for(const b of j.btn||[])await ev(`[...document.querySelectorAll('button')].find(b=>b.textContent===${JSON.stringify(b)}).click()`);
  if(j.t!=null)await ev(`(()=>{const i=document.querySelector('input[type=range]');i.value=${j.t}*i.max;i.oninput()})()`);await sleep(j.wait??500);const r=await cmd('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(out,j.n+'.png'),Buffer.from(r.result.data,'base64'))}
}finally{ws.close();p.kill();await sleep(400);try{fs.rmSync(prof,{recursive:true,force:true})}catch{}}
