import { AgXToneMapping, WebGPURenderer, RenderPipeline, pass, bloom, screenUV, fract, mix, step } from "three/webgpu";

const c = { level: .5, intensity: .5, energy: .3, bass: 0, beat: 0, cam: 0, hue: 0, build: 0,
  breakdown: 0, drop_env: 0, strobe: 0 };
const hits = { drop: 0, hit: 0, shock: 0 }, peak = {...hits}, hitsTotal = {...hits};
const controls = {
  c, hitsTotal,
  apply(actions) {
    for (const key in hits) hits[key] = peak[key] = 0;
    for (const action of actions) {
      const key = action.addr.slice(4);
      if (action.op === "fire" && Object.hasOwn(hits,key)) {
        hits[key]++;
        hitsTotal[key]++;
        peak[key] = Math.max(peak[key], action.strength);
      } else if (action.op === "set") {
        c[key] = action.value;
      }
    }
  }
};
const state = window.__kit = { ready: false, error: null, frames: 0, controls };
const post = { exposure: 1, bloom: { strength: 0, radius: .5, threshold: 1 }};
state.post = post;
const renderer = new WebGPURenderer({ canvas: document.getElementById("stage"), antialias: true });

async function start() {
  const { default: machine } = await import(new URL("scene/scene.js",location.href));
  const width = 1440, height = 810;
  await renderer.init();
  renderer.setSize(width, height, false);
  state.backend = renderer.backend.isWebGPUBackend ? "webgpu" : "webgl2";
  renderer.toneMapping = AgXToneMapping;
  let seed = 9;
  const random = () => {
    let n = seed += 0x6D2B79F5;
    n = Math.imul(n ^ n >>> 15, n | 1);
    n ^= n + Math.imul(n ^ n >>> 7, n | 61);
    return ((n ^ n >>> 14) >>> 0) / 4294967296;
  };
  const all = machine.name==="swarm_variations" && new URLSearchParams(location.search).get("formation")==="all";
  const formations=all?["armillary","magnetar","roche","superbloom"]:[null];
  const views=[],layers=[];
  let camera;
  for(const formation of formations){
    const view=all?{...machine}:machine;
    const result=await view.init({renderer,width:all?width/2:width,height:all?height/2:height,post,seed,random,formation});
    camera=result.camera;
    const layer=pass(result.scene,camera);
    if(all)layer.setResolutionScale(.5);
    const frame=layer.getTextureNode("output");
    layers.push(all?frame.sample(fract(screenUV.mul(2))):frame);
    views.push(view);
  }
  const pipeline = new RenderPipeline(renderer);
  const right=step(.5,screenUV.x);
  const color=all?mix(mix(layers[0],layers[1],right),mix(layers[2],layers[3],right),step(.5,screenUV.y)):layers[0];
  const glow = bloom(color, post.bloom.strength, post.bloom.radius, post.bloom.threshold);
  pipeline.outputNode = color.add(glow);
  const frame = { t: 0, dt: 0, c, hits, peak, osc: [] };
  const carrier = machine.name === "dawn_carrier";
  if (carrier) glow.radius.value = 0;
  function render() {
    renderer.toneMappingExposure = post.exposure;
    glow.strength.value = post.bloom.strength * (carrier ? .075 : 1);
    pipeline.render();
  }
  let last = performance.now();
  function draw(now) {
    frame.dt = Math.min(.1, Math.max(0, (now-last)/1000));
    last = now;
    frame.t += frame.dt;
    controls.apply([], frame.t);
    for(const view of views)view.update(frame);
    render();
    state.frames++;
    state.ready = true;
    requestAnimationFrame(draw);
  }
  requestAnimationFrame(draw);
}
window.addEventListener("error", e=>{state.error=e.message;});
start().catch(e=>{state.error=String(e);});
