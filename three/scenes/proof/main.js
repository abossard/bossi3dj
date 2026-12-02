import * as THREE from "./three.module.js";

const tauriInvoke = window.__TAURI__?.core?.invoke;

let level = 0.0;
let lastOscRxMs = null;
window.__vjFrameOsc = [];

function oscArgToNumber(arg) {
  if (typeof arg === "number") return arg;
  if (typeof arg === "boolean") return arg ? 1.0 : 0.0;
  return null;
}

async function takeOscMessages() {
  if (!tauriInvoke) return [];
  const messages = await tauriInvoke("osc_take");
  return Array.isArray(messages) ? messages : [];
}

function applyOscMessages(messages) {
  // Expose the ordered arrival list for this frame so scene code can observe
  // multi-edge pulses (e.g. 1 then 0 on a trigger) while proof scene keeps the last /vj/level.
  window.__vjFrameOsc = messages;
  for (const msg of messages) {
    if (!msg || typeof msg.addr !== "string") continue;
    lastOscRxMs = msg.rx_ms ?? lastOscRxMs;
    if (msg.addr === "/vj/level" && Array.isArray(msg.args) && msg.args.length > 0) {
      const v = oscArgToNumber(msg.args[0]);
      if (v !== null && Number.isFinite(v)) {
        level = Math.min(1.0, Math.max(0.0, v));
      }
    }
  }
}

async function main() {
  const cfg = tauriInvoke
    ? await tauriInvoke("get_config")
    : { width: 1920, height: 1080, capture_mode: "sck" };

  const width = cfg.width || 1920;
  const height = cfg.height || 1080;
  const captureMode = cfg.capture_mode || "sck";

  const canvas = document.getElementById("stage");
  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: false,
    powerPreference: "high-performance",
    preserveDrawingBuffer: false,
  });
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);

  const scene = new THREE.Scene();
  const bgColor = new THREE.Color(0, 0, 0);
  scene.background = bgColor;

  const camera = new THREE.PerspectiveCamera(50, width / height, 0.1, 100);
  camera.position.set(0, 0, 6);

  const ambient = new THREE.AmbientLight(0xffffff, 0.75);
  scene.add(ambient);

  const keyLight = new THREE.DirectionalLight(0xffffff, 1.35);
  keyLight.position.set(4, 6, 5);
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0x99ccff, 0.5);
  fillLight.position.set(-4, -3, 3);
  scene.add(fillLight);

  // Mid-tone saturated per-face colors keep strong contrast against both pure black and pure white.
  const faceColors = [0xe63946, 0x2a9d8f, 0xe9c46a, 0x2b6cb0, 0xf4845f, 0x7b2cbf];
  const materials = faceColors.map(
    (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.35, metalness: 0.1 }),
  );
  // Offset to upper-right so center pixels stay pure background for luma steps and vertical flip is obvious.
  const cube = new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.5, 1.5), materials);
  cube.position.set(1.9, 0.65, 0.0);
  scene.add(cube);

  const gl = renderer.getContext();
  const pixelBuf = captureMode === "ipc" ? new Uint8Array(width * height * 4) : null;
  let inFlight = false;
  let prevTotalExtractMs = -1.0;
  let renderedFrames = 0;
  let droppedUploads = 0;
  let lastRafReport = performance.now();
  let prevTime = performance.now();

  function updateScene(oscMessages, dt) {
    applyOscMessages(oscMessages);
    bgColor.setRGB(level, level, level, THREE.SRGBColorSpace);
    cube.rotation.x += dt * 1.1;
    cube.rotation.y += dt * 1.6;
  }

  async function frame(now) {
    try {
      const oscMessages = await takeOscMessages();
      const dt = Math.min(0.1, Math.max(0.0, (now - prevTime) / 1000.0));
      prevTime = now;

      updateScene(oscMessages, dt);
      renderer.render(scene, camera);
      renderedFrames += 1;

      if (captureMode === "ipc" && tauriInvoke && pixelBuf) {
        if (!inFlight) {
          inFlight = true;
          const t0 = performance.now();
          gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, pixelBuf);
          const readMs = performance.now() - t0;
          const headers = {
            "x-read-ms": readMs.toFixed(4),
            "x-prev-total-ms": prevTotalExtractMs.toFixed(4),
            "x-rendered": String(renderedFrames),
            "x-dropped": String(droppedUploads),
          };
          tauriInvoke("publish_frame", pixelBuf, { headers })
            .then(() => {
              prevTotalExtractMs = performance.now() - t0;
            })
            .catch((err) => {
              console.error("publish_frame failed:", err);
            })
            .finally(() => {
              inFlight = false;
            });
        } else {
          droppedUploads += 1;
        }
      } else if (captureMode === "sck" && tauriInvoke && now - lastRafReport >= 200) {
        lastRafReport = now;
        tauriInvoke("report_raf", { rendered: renderedFrames }).catch(() => {});
      }
    } catch (err) {
      console.error("frame failed:", err);
    } finally {
      requestAnimationFrame(frame);
    }
  }

  requestAnimationFrame(frame);
}

main().catch((err) => console.error("proof scene init failed:", err));
