// Headless Chrome CDP capture runner for the 3 Colossus concept scenes.
// Serves three/ over loopback HTTP on a random free port; zero npm deps.
//
// Usage:
//   node three/scenes/gravity_lattice/concepts/render.mjs [concept ...]
//
// Outputs:
//   three/scenes/gravity_lattice/concepts/out/<concept>_<state>.png          (1920x1080 beauty)
//   three/scenes/gravity_lattice/concepts/out/value/<concept>_<state>.png    (480x270 pre-bloom value)
//   three/scenes/gravity_lattice/concepts/out/telemetry.json
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { extname, join, normalize, resolve } from "node:path";

const ALL_CONCEPTS = ["monolith_weather", "tectonic_wake", "gravity_lattice"];
const STATES = ["idle", "build", "drop", "hero"];
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

const conceptsDir = resolve(new URL(".", import.meta.url).pathname);
const threeRoot = resolve(conceptsDir, "../../..");
const outDir = join(conceptsDir, "out");
const valueDir = join(outDir, "value");
const selectedConcepts = process.argv.slice(2).length ? process.argv.slice(2) : ALL_CONCEPTS;

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".wasm": "application/wasm",
  ".bin": "application/octet-stream",
};

const server = createServer((req, res) => {
  const reqPath = normalize(decodeURIComponent(new URL(req.url, "http://127.0.0.1").pathname));
  if (reqPath === "/favicon.ico") {
    res.writeHead(204);
    res.end();
    return;
  }
  const fullPath = join(threeRoot, reqPath);
  if (!fullPath.startsWith(threeRoot) || !existsSync(fullPath)) {
    res.writeHead(404);
    res.end("Not found");
    return;
  }
  res.writeHead(200, { "content-type": MIME[extname(fullPath)] || "application/octet-stream" });
  res.end(readFileSync(fullPath));
});

await new Promise((r) => server.listen(0, "127.0.0.1", r));
const httpPort = server.address().port;

const profile = mkdtempSync(join(tmpdir(), "colossus-concepts-"));
const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    "--enable-unsafe-webgpu",
    "--enable-gpu",
    "--use-angle=metal",
    "--ignore-gpu-blocklist",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
    "--window-size=1920,1080",
    "--remote-debugging-port=0",
    `--user-data-dir=${profile}`,
    "--no-first-run",
    "--no-default-browser-check",
    "about:blank",
  ],
  { stdio: "ignore" }
);

let ws;
try {
  const portFile = join(profile, "DevToolsActivePort");
  for (let i = 0; i < 300 && !existsSync(portFile); i++) {
    await new Promise((r) => setTimeout(r, 100));
  }
  if (!existsSync(portFile)) throw new Error("Chrome DevToolsActivePort timed out");
  const devPort = readFileSync(portFile, "utf8").split("\n")[0].trim();
  const targets = await (await fetch(`http://127.0.0.1:${devPort}/json/list`)).json();
  const pageTarget = targets.find((t) => t.type === "page");
  if (!pageTarget) throw new Error("No page target found in headless Chrome");

  ws = new WebSocket(pageTarget.webSocketDebuggerUrl);
  await new Promise((r, rej) => {
    ws.onopen = r;
    ws.onerror = rej;
  });

  let nextId = 1;
  const pending = new Map();
  const pageErrors = [];
  const pageWarnings = [];

  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      pending.get(m.id)(m);
      pending.delete(m.id);
    }
    if (m.method === "Runtime.consoleAPICalled") {
      const text = (m.params.args || []).map((a) => a.value ?? a.description ?? "").join(" ");
      if (m.params.type === "error") {
        pageErrors.push(`[console.error] ${text}`);
      } else if (m.params.type === "warning") {
        if (/webgpu|wgsl|validation|three|shader|error|device lost/i.test(text)) {
          pageErrors.push(`[console.warn] ${text}`);
        } else {
          pageWarnings.push(text);
        }
      }
    }
    if (m.method === "Runtime.exceptionThrown") {
      const ex = m.params.exceptionDetails;
      pageErrors.push(`[exception] ${ex?.exception?.description || ex?.text || "unknown"}`);
    }
    if (m.method === "Log.entryAdded" && m.params.entry?.level === "error") {
      pageErrors.push(`[log.error] ${m.params.entry.text}`);
    }
  };

  const send = (method, params = {}) =>
    new Promise((resolveMsg, rejectMsg) => {
      const id = nextId++;
      pending.set(id, (msg) => {
        if (msg.error) rejectMsg(new Error(`${method}: ${msg.error.message}`));
        else resolveMsg(msg);
      });
      ws.send(JSON.stringify({ id, method, params }));
    });

  const evaluate = async (expression) => {
    const res = await send("Runtime.evaluate", {
      expression,
      returnByValue: true,
      awaitPromise: true,
    });
    return res.result?.result?.value;
  };

  await send("Runtime.enable");
  await send("Page.enable");
  await send("Log.enable");

  mkdirSync(outDir, { recursive: true });
  mkdirSync(valueDir, { recursive: true });

  const telemetryPath = join(outDir, "telemetry.json");
  let existingTelemetry = { generatedAt: new Date().toISOString(), concepts: {} };
  if (selectedConcepts.length < ALL_CONCEPTS.length && existsSync(telemetryPath)) {
    try {
      existingTelemetry = JSON.parse(readFileSync(telemetryPath, "utf8"));
    } catch {
      existingTelemetry = { generatedAt: new Date().toISOString(), concepts: {} };
    }
  }
  const telemetry = {
    generatedAt: new Date().toISOString(),
    concepts: { ...(existingTelemetry.concepts || {}) },
  };

  let failures = 0;

  async function captureOne(concept, state, passMode, W, H, destPath) {
    pageErrors.length = 0;
    pageWarnings.length = 0;
    await send("Emulation.setDeviceMetricsOverride", {
      width: W,
      height: H,
      deviceScaleFactor: 1,
      mobile: false,
    });
    const url = `http://127.0.0.1:${httpPort}/scenes/gravity_lattice/concepts/${concept}/index.html?state=${state}&t=0&pass=${passMode}&w=${W}&h=${H}`;
    await send("Page.navigate", { url });

    let ready = false;
    for (let i = 0; i < 600 && !ready; i++) {
      await new Promise((r) => setTimeout(r, 100));
      if (pageErrors.length > 0) break;
      ready = (await evaluate("window.__vjReady === true")) === true;
    }

    const rawTel = await evaluate("JSON.stringify(window.__CONCEPT_TELEMETRY__ || window.__vjInfo || null)");
    const info = rawTel ? JSON.parse(rawTel) : null;

    if (!ready && pageErrors.length === 0) {
      pageErrors.push(`Timed out waiting for window.__vjReady on ${concept}/${state}/${passMode}`);
    }

    const shot = await send("Page.captureScreenshot", {
      format: "png",
      clip: { x: 0, y: 0, width: W, height: H, scale: 1 },
    });
    writeFileSync(destPath, Buffer.from(shot.result.data, "base64"));

    const ok = ready && pageErrors.length === 0;
    if (!ok) failures++;

    console.log(
      JSON.stringify({
        concept,
        state,
        pass: passMode,
        size: `${W}x${H}`,
        ready,
        backend: info?.backend ?? null,
        medianMs: info?.warmMedianMs ?? null,
        calls: info?.rendererInfo?.calls ?? null,
        tris: info?.rendererInfo?.triangles ?? null,
        instances: info?.activeInstanceCount ?? null,
        errors: pageErrors,
      })
    );
    return { ok, info, errors: [...pageErrors], warnings: [...pageWarnings] };
  }

  for (const concept of selectedConcepts) {
    telemetry.concepts[concept] = { beauty: {}, value: {} };
    for (const state of STATES) {
      const b = await captureOne(
        concept,
        state,
        "beauty",
        1920,
        1080,
        join(outDir, `${concept}_${state}.png`)
      );
      telemetry.concepts[concept].beauty[state] = {
        ...b.info,
        errors: b.errors,
        warnings: b.warnings,
      };
      const v = await captureOne(
        concept,
        state,
        "value",
        480,
        270,
        join(valueDir, `${concept}_${state}.png`)
      );
      telemetry.concepts[concept].value[state] = {
        ...v.info,
        errors: v.errors,
        warnings: v.warnings,
      };
    }
  }

  writeFileSync(telemetryPath, JSON.stringify(telemetry, null, 2) + "\n", "utf8");

  if (failures > 0) {
    console.error(`FAIL: ${failures} capture(s) failed or produced errors.`);
    process.exitCode = 1;
  }
} finally {
  if (ws && ws.readyState === WebSocket.OPEN) ws.close();
  const exited = new Promise((r) => chrome.once("exit", r));
  chrome.kill();
  await exited;
  server.close();
  rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
}
