// Smoke run of the mood board page, offline (no data store: the page falls back to the browser).
//   node three/scenes/synth_borg/tools/moodboard_smoke.mjs [STORE.json]
// Needs the board folder from moodboard_build.py and Google Chrome. Drives Chrome through its debug protocol.
// Writes shots to project/moodboard/artifacts/smoke/ and prints the checks as JSON.
import { spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const art = fileURLToPath(new URL("../project/moodboard/artifacts/", import.meta.url));
// Optional: a JSON file {marks, axes, gnote} as read from the artifact's store, to show the page reads it.
const store = process.argv[2] ? JSON.parse(readFileSync(process.argv[2], "utf8")) : null;
mkdirSync(art + "smoke", { recursive: true });
const [web, debug] = [18766, 18767];
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const server = spawn("python3", ["-m", "http.server", String(web), "--bind", "127.0.0.1"], { cwd: art + "board", stdio: "ignore" });
const chrome = spawn("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", [
  "--headless=new", `--remote-debugging-port=${debug}`, `--user-data-dir=${mkdtempSync(art + "smoke/profile-")}`, "about:blank"], { stdio: "ignore" });
let id = 0;
const pending = new Map();
const errors = [];
try {
  await wait(2000);
  const target = (await (await fetch(`http://127.0.0.1:${debug}/json/list`)).json()).find((t) => t.type === "page");
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  ws.onmessage = (m) => {
    const msg = JSON.parse(m.data);
    if (msg.method === "Runtime.exceptionThrown") errors.push(msg.params.exceptionDetails.exception?.description);
    if (pending.has(msg.id)) pending.get(msg.id)(msg), pending.delete(msg.id);
  };
  const send = (method, params = {}) => new Promise((r) => { pending.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  const js = async (expr) => (await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true })).result.result.value;
  const shot = async (name) => writeFileSync(`${art}smoke/${name}.png`, Buffer.from((await send("Page.captureScreenshot")).result.data, "base64"));
  await send("Runtime.enable");
  await send("Page.enable");
  const result = {};
  for (const width of [1280, 400]) {
    await send("Emulation.setDeviceMetricsOverride", { width, height: 900, deviceScaleFactor: 1, mobile: width < 600 });
    await send("Page.navigate", { url: `http://127.0.0.1:${web}/index.html` });
    await js(`new Promise(r=>{const t=setInterval(()=>{const i=[...document.querySelectorAll(".card img")].slice(0,4);if(i.length&&i.every(x=>x.complete&&x.naturalWidth>0)){clearInterval(t);r()}},100)})`);
    result[width] = await js(`({cards:document.querySelectorAll(".card").length,groups:document.querySelectorAll("section.group").length,overflow:document.documentElement.scrollWidth>innerWidth,status:document.getElementById("status").textContent})`);
    await shot(`board-${width}`);
    if (width === 1280) {
      await js(`localStorage.clear()`);
      await js(`document.querySelector("#c-mood-02 [data-mark=target]").click();document.querySelector("#c-mood-02 .pic").click()`);
      await js(`const c=document.getElementById("asp-wet");c.click();const n=document.getElementById("vNote");n.value="Wet street, test note";n.dispatchEvent(new Event("input"))`);
      await wait(400);
      result.figures = await js(`document.querySelectorAll("#stage figure").length`);
      await shot("viewer-1280");
      await js(`document.getElementById("close").click();const r=document.getElementById("r-real");r.value="85";r.dispatchEvent(new Event("input",{bubbles:true}))`);
      await wait(1000);
      result.target = await js(`document.getElementById("nT").textContent`);
      result.text = await js(`document.getElementById("dtext").textContent`);
      await send("Page.reload");
      await wait(1500);
      result.afterReload = await js(`document.getElementById("nT").textContent+" target; "+JSON.parse(localStorage.getItem("borg-moodboard-v1")||"{}").axes?.real`);
      await js(`localStorage.clear()`);
      if (store) {
        // The marks read from the artifact's store go in as saved data; the page must show each one again.
        await js(`localStorage.setItem("borg-moodboard-v1", ${JSON.stringify(JSON.stringify(store))})`);
        await send("Page.reload");
        await wait(1500);
        const want = Object.entries(store.marks).map(([k, m]) => [k, m.mark]);
        result.store = await js(`(()=>{const want=${JSON.stringify(want)};
          const missing=want.filter(([k])=>!document.getElementById("c-"+k)).map(([k])=>k);
          const wrong=want.filter(([k,m])=>document.getElementById("c-"+k)&&!document.getElementById("c-"+k).classList.contains(m)).map(([k])=>k);
          return {stored:want.length,shown:document.querySelectorAll(".card.target,.card.avoid").length,missing,wrong,
            target:document.getElementById("nT").textContent,avoid:document.getElementById("nA").textContent,pictures:document.getElementById("nP").textContent}})()`);
        await js(`localStorage.clear()`);
      }
    }
  }
  result.errors = errors;
  console.log(JSON.stringify(result, null, 1));
  ws.close();
} finally {
  chrome.kill();
  server.kill();
}
