// One-shot page check in the shared headless Chrome (tools/chrome_shared.py): opens URL in a new tab, waits until
// window.__kit is ready (or errors), evaluates EXPR there, prints the result as JSON, optionally saves a PNG, closes the tab.
//
//   node tools/chrome_page.mjs URL [--eval EXPR] [--png OUT.png] [--timeout 30]
//
// EXPR defaults to the kit's state: backend, frames, error and the control values.
import { execFileSync } from "node:child_process";
import { writeFileSync } from "node:fs";

const args = process.argv.slice(2);
const opt = (name, dflt) => {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : dflt;
};
const url = args[0];
if (!url || url.startsWith("--")) {
  console.error("usage: node tools/chrome_page.mjs URL [--eval EXPR] [--png OUT.png] [--timeout 30]");
  process.exit(2);
}
const expr = opt("--eval", "({backend: window.__kit?.backend, frames: window.__kit?.frames, error: window.__kit?.error, c: window.__kit?.controls?.c})");
const png = opt("--png", null);
const timeoutS = Number(opt("--timeout", 30));

const here = new URL(".", import.meta.url).pathname;
const chrome = JSON.parse(execFileSync("python3", [here + "chrome_shared.py", "start"], { encoding: "utf8" }));
const base = `http://127.0.0.1:${chrome.port}`;
const target = await (await fetch(`${base}/json/new?about:blank`, { method: "PUT" })).json();
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((ok, fail) => { ws.onopen = ok; ws.onerror = fail; });
let id = 0;
const pending = new Map();
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
};
const send = (method, params = {}) => new Promise((ok) => { const n = ++id; pending.set(n, ok); ws.send(JSON.stringify({ id: n, method, params })); });
const evaluate = async (expression) => {
  const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.text);
  return r.result?.result?.value;
};

let code = 0;
try {
  await send("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url });
  const t0 = Date.now();
  let state = null;
  while (Date.now() - t0 < timeoutS * 1000) {
    await new Promise((r) => setTimeout(r, 200));
    state = await evaluate("({ready: !!window.__kit?.ready, frames: window.__kit?.frames || 0, error: window.__kit?.error || null})").catch(() => null);
    if (state && (state.error || (state.ready && state.frames > 2))) break;
  }
  const value = await evaluate(expr);
  if (png) {
    const shot = await send("Page.captureScreenshot", { format: "png" });
    writeFileSync(png, Buffer.from(shot.result.data, "base64"));
  }
  console.log(JSON.stringify({ url, ready: !!state?.ready, value, png }));
  if (!state?.ready || state?.error) code = 1;
} finally {
  await fetch(`${base}/json/close/${target.id}`).catch(() => {});
  ws.close();
}
process.exit(code);
