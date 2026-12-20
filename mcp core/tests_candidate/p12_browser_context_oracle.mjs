import { spawn, spawnSync } from "node:child_process";
import { createServer } from "node:http";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { existsSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { once } from "node:events";

const formHtml = `<!doctype html><meta charset="utf-8">
<input name="field" form="f" value="outside-first">
<form id="f">
  <fieldset disabled><legend><input name="field" value="legend"></legend>
    <input name="field" value="disabled">
  </fieldset>
  <input name="field" type="checkbox" checked>
  <input name="field" type="radio" value="not-checked">
  <input name="field" type="reset" value="reset">
  <button name="field" type="button" value="ignored"></button>
  <select name="field"><option selected value="old"></option><option selected value="last"></option></select>
  <button id="s1" name="submit" value="wrong">Other</button>
  <button id="s2" name="submit" value="send">Send</button>
</form>
<form id="other"><input name="field" value="foreign"></form>
<input name="field" form="f" value="outside-last">
<pre id="ordinary"></pre><pre id="with_submitter"></pre>
<script>
const f=document.querySelector("#f");
document.querySelector("#ordinary").textContent=JSON.stringify([...new FormData(f).entries()]);
document.querySelector("#with_submitter").textContent=JSON.stringify([...new FormData(f,document.querySelector("#s2")).entries()]);
</script>`;

function browserExecutable() {
  const candidates = [];
  if (process.env.P12_CHROME_BIN) candidates.push(process.env.P12_CHROME_BIN);
  if (process.platform === "win32") {
    const roots = [process.env.PROGRAMFILES, process.env["PROGRAMFILES(X86)"], process.env.LOCALAPPDATA].filter(Boolean);
    for (const root of roots) {
      candidates.push(path.join(root,"Google","Chrome","Application","chrome.exe"));
      candidates.push(path.join(root,"Chromium","Application","chrome.exe"));
    }
    candidates.push("chrome.exe");
  } else {
    candidates.push("google-chrome","google-chrome-stable","chromium","chromium-browser");
  }
  for (const candidate of candidates) {
    if (path.isAbsolute(candidate) && existsSync(candidate)) return candidate;
    const probe = spawnSync(process.platform === "win32" ? "where.exe" : "which",
                            [candidate], {encoding:"utf8"});
    if (probe.status === 0) {
      const found = probe.stdout.split(/\r?\n/).map(x=>x.trim()).find(Boolean);
      if (found) return found;
    }
  }
  throw new Error("P12_CHROME_UNAVAILABLE: no installed Chrome binary found");
}

function cdpClient(ws) {
  let seq=0;
  const pending=new Map();
  ws.addEventListener("message", event => {
    const message=JSON.parse(event.data);
    if (message.id && pending.has(message.id)) {
      const row=pending.get(message.id); pending.delete(message.id);
      if (message.error) row.reject(new Error(JSON.stringify(message.error)));
      else row.resolve(message.result ?? {});
    }
  });
  return (method,params={},sessionId) => new Promise((resolve,reject) => {
    const id=++seq;
    pending.set(id,{resolve,reject});
    ws.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));
    setTimeout(() => {
      if (pending.has(id)) { pending.delete(id); reject(new Error("CDP timeout: "+method)); }
    },10000).unref?.();
  });
}

async function waitReady(command, sessionId) {
  for (let i=0;i<100;i++) {
    try {
      const value=await command("Runtime.evaluate",
        {expression:"document.readyState === 'complete'",returnByValue:true},sessionId);
      if (value.result?.value === true) return;
    } catch {}
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  throw new Error("browser document did not become ready");
}

async function main() {
  const chrome=browserExecutable();
  const server=createServer((req,res) => {
    const url=new URL(req.url,"http://127.0.0.1");
    res.setHeader("Content-Type","text/html; charset=utf-8");
    res.setHeader("Cache-Control","no-store");
    if (url.pathname==="/seed") {
      res.setHeader("Set-Cookie","ctx=alpha; HttpOnly; SameSite=Lax; Path=/");
      res.end("<!doctype html><meta charset=utf-8><title>seed</title><p>seeded</p>");
    } else if (url.pathname==="/check") {
      const cookie=(req.headers.cookie||"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
      res.end(`<!doctype html><meta charset=utf-8><output id="cookie">${cookie}</output>`);
    } else if (url.pathname==="/form") {
      res.end(formHtml);
    } else {
      res.statusCode=404; res.end("missing");
    }
  });
  server.listen(0,"127.0.0.1");
  await once(server,"listening");
  const base="http://127.0.0.1:"+server.address().port;
  const profile=await mkdtemp(path.join(os.tmpdir(),"p12-cdp-"));
  const child=spawn(chrome,[
    "--headless=new","--no-sandbox","--disable-gpu","--disable-dev-shm-usage",
    "--disable-background-networking","--disable-component-update","--disable-sync",
    "--disable-extensions","--no-first-run","--no-default-browser-check",
    "--remote-debugging-port=0","--remote-allow-origins=*","--user-data-dir="+profile,
    "about:blank"
  ],{stdio:"ignore",detached:process.platform!=="win32"});
  let ws;
  try {
    const portFile=path.join(profile,"DevToolsActivePort");
    let active;
    for (let i=0;i<200;i++) {
      if (existsSync(portFile)) { active=(await readFile(portFile,"utf8")).split(/\r?\n/); break; }
      if (child.exitCode!==null) throw new Error("Chrome exited before CDP became ready");
      await new Promise(resolve=>setTimeout(resolve,100));
    }
    if (!active?.[0]) throw new Error("Chrome CDP did not become ready");
    const version=await (await fetch("http://127.0.0.1:"+active[0]+"/json/version")).json();
    ws=new WebSocket(version.webSocketDebuggerUrl);
    await once(ws,"open");
    const command=cdpClient(ws);
    const first=await command("Target.createBrowserContext",{disposeOnDetach:true});
    const second=await command("Target.createBrowserContext",{disposeOnDetach:true});
    async function target(contextId,url) {
      const created=await command("Target.createTarget",{url:"about:blank",browserContextId:contextId});
      const attached=await command("Target.attachToTarget",{targetId:created.targetId,flatten:true});
      const sessionId=attached.sessionId;
      await command("Page.enable",{},sessionId);
      async function navigate(next) {
        await command("Page.navigate",{url:next},sessionId);
        await waitReady(command,sessionId);
      }
      async function value(expression) {
        const result=await command("Runtime.evaluate",{expression,returnByValue:true},sessionId);
        if (result.exceptionDetails) throw new Error("browser evaluation failed");
        return result.result.value;
      }
      await navigate(url);
      return {sessionId,navigate,value};
    }
    const a=await target(first.browserContextId,base+"/seed");
    await a.navigate(base+"/check?context=first");
    const firstCookie=await a.value("document.querySelector('#cookie').textContent");
    const b=await target(second.browserContextId,base+"/check?context=second");
    const secondCookie=await b.value("document.querySelector('#cookie').textContent");
    await b.navigate(base+"/form");
    const ordinary=JSON.parse(await b.value("document.querySelector('#ordinary').textContent"));
    const submitted=JSON.parse(await b.value("document.querySelector('#with_submitter').textContent"));
    process.stdout.write(JSON.stringify({
      browser:version.Browser,
      browser_context_ids:{first:first.browserContextId,second:second.browserContextId},
      contexts:{first_cookie:firstCookie,second_cookie:secondCookie},
      form_html:formHtml,
      form_entries:ordinary,
      submitter_entries:submitted
    }));
  } finally {
    try { ws?.close(); } catch {}
    try {
      if (process.platform==="win32") {
        spawnSync("taskkill",["/PID",String(child.pid),"/T","/F"],{stdio:"ignore"});
      } else {
        process.kill(-child.pid,"SIGKILL");
      }
    } catch {}
    await new Promise(resolve=>server.close(resolve));
    if (process.platform !== "win32") await rm(profile,{recursive:true,force:true});
  }
}

main().catch(error=>{console.error(error.message);process.exit(1);});
