import { createHash } from "node:crypto";
import { execFileSync, spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { extname, join, resolve } from "node:path";

const { chromium } = createRequire(import.meta.url)("playwright");
const [scene, round="1", mode="sheet"] = process.argv.slice(2);
if(!process.env.BOSSI3DJ_GPU_LOCK_HELD) throw Error("Run under tools/gpu_lock.py");
if(!/^[a-z0-9_]+$/.test(scene) || !/^[a-z0-9_-]+$/.test(round)) throw Error("Specify a scene and round");
const root = resolve(scene==="smoke" ? "three/kit/smoke" : "three/scenes/" + scene);
const dist=join(root,"dist");
const output=resolve("studio/local/machines",round,scene);
const film=mode==="film", size=film?[1600,900]:[960,540];
const cuts=[0,1,3,5.8,6.12,6.55,7.4,8.5,10,11.8];
mkdirSync(output,{recursive:true});
execFileSync("node",["three/kit/build.mjs",root],{stdio:"inherit"});
const sha = file=>createHash("sha256").update(readFileSync(file)).digest("hex");
const version=sha(join(dist,"scene/scene.js"));

function recording(cam){
  const rows=[];
  for(let i=0;i<=720;i++){
    const t=i/60, build=Math.min(1,Math.max(0,(t-2)/4))*Math.exp(-Math.max(t-6,0)*4);
    const env=t>=6?Math.exp(-(t-6)*.57):0;
    const beat=Math.exp(-16*(t%0.5)), power=.14+.55*build+.76*env;
    const values={cam,build,level:.15+power*.84,bass:power*(.38+.62*beat),beat:beat*(.45+power*.55),
      intensity:.52+power*.26,energy:power,drop:i===360?1:0,drop_env:env,breakdown:Math.max(0,(t-10)/2)};
    for(const [name,value] of Object.entries(values)){
      rows.push(JSON.stringify({t:t-1e-8,a:"/vj/"+name,v:[Math.round(value*1e5)/1e5]}));
    }
  }
  return rows.join("\n");
}

async function shot(cam){
  const page=await browser.newPage({viewport:{width:size[0],height:size[1]}});
  const trace=recording(cam), errors=[], name=cam?"close":"wide";
  page.on("pageerror",e=>errors.push(String(e)));
  page.on("console",msg=>{
    if(msg.type()==="error") errors.push(msg.text());
    if(msg.type()==="warning" && !msg.text().includes("deprecated")) console.log(msg.text().slice(0,240));
  });
  await page.route("**/*", async route=>{
    const {pathname}=new URL(route.request().url());
    if(pathname==="/loop.jsonl")return route.fulfill({body:trace,contentType:"application/x-ndjson"});
    const path=join(dist,pathname);
    if(!path.startsWith(dist+"/")||!existsSync(path))return route.fulfill({status:404,body:"Missing asset"});
    if(pathname==="/kit/kit.js"){
      const body=readFileSync(path,"utf8").replace("cfg.width || 1920",String(size[0])).replace("cfg.height || 1080",String(size[1]));
      return route.fulfill({body,contentType:"text/javascript"});
    }
    return route.fulfill({path,contentType:extname(path)===".js"?"text/javascript":undefined});
  });
  await page.addInitScript(()=>{
    const raf=window.requestAnimationFrame;
    window.requestAnimationFrame=fn=>{
      if(fn.name==="frame"){window.nextStudyFrame=fn;return 1;}
      return raf.call(window,fn);
    };
    window.renderStudy=async (n,take)=>{
      for(let i=0;i<n;i++){
        await window.nextStudyFrame(performance.now());
        if(window.__kit.error)throw Error(window.__kit.error);
      }
      if(take)return document.querySelector("#stage").toDataURL("image/jpeg",0.98).split(",")[1];
    };
  });
  let encoder;
  const movie=join(output,name+".mp4");
  try{
    await page.goto("http://127.0.0.1:18089/index.html?fixed=1&seed=9&replay=/loop.jsonl");
    await page.waitForFunction(()=>window.nextStudyFrame||window.__kit?.error,null,{timeout:45000});
    const info=await page.evaluate(()=>({backend:window.__kit.backend,error:window.__kit.error||null}));
    if(info.backend!=="webgpu" || info.error)throw Error(JSON.stringify(info));
    console.log(scene,round,name,info.backend,version.slice(0,12));
    if(film){
      encoder=spawn("ffmpeg",["-loglevel","error","-y","-f","image2pipe","-vcodec","mjpeg","-framerate","30","-i","-",
        "-vf","scale=in_range=full:out_range=tv:out_color_matrix=bt709","-c:v","libx264","-threads","4","-preset","fast",
        "-crf","17","-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
        "-g","30","-movflags","+faststart",movie],{stdio:["pipe","ignore","inherit"]});
    }
    const stills=[];
    let last=-1;
    const frames=film ? Array.from({length:360},(_,i)=>i) : cuts.map(v=>Math.round(30*v));
    for(const i of frames){
      const data=await page.evaluate(n=>window.renderStudy(n,true),2*(i-last));
      const frame=Buffer.from(data,"base64");
      if(!data||!frame.length)throw Error("Empty canvas");
      if(film && !encoder.stdin.write(frame))await once(encoder.stdin,"drain");
      if(!film || cuts.some(c=>Math.round(c*30)===i)){
        const path=join(output,`${name}-${String(i).padStart(3,"0")}.jpg`);
        writeFileSync(path,frame);
        stills.push(path);
      }
      last=i;
      if(errors.length)throw Error(errors[0]);
    }
    if(encoder){
      const finish=once(encoder,"exit");
      encoder.stdin.end();
      if((await finish)[0]!==0)throw Error("ffmpeg failed");
      const stat=execFileSync("python3",["-c","from pathlib import Path; import sys; from studio.preview import check_motion; check_motion(Path(sys.argv[1]))",movie],{encoding:"utf8"});
      console.log(name,stat.trim());
    }
    const counters=await page.evaluate(()=>({n:window.__kit.frames,controls:window.__kit.controls.c}));
    if(counters.n!==2*(last+1)||counters.controls.cam!==cam)throw Error(JSON.stringify(counters));
    const raw=execFileSync("magick",[...stills,"-resize","64x36!","-colorspace","Gray","-depth","8","gray:-"]);
    const cells=stills.map((_,i)=>raw.subarray(2304*i,2304*(i+1)));
    const report=cells.map((c,i)=>({time:cuts[i],mean:+(c.reduce((a,v)=>a+v,0)/c.length).toFixed(2),
      lit:c.filter(v=>v>18).length,white:c.filter(v=>v>247).length,
      delta:i?+(c.reduce((a,v,j)=>a+Math.abs(v-cells[i-1][j]),0)/c.length).toFixed(2):0}));
    console.log(name,report);
    if(cells.some(c=>c.length!==2304)||report.some(r=>r.lit<8))throw Error("Black or absent picture");
    writeFileSync(join(output,name+".json"),JSON.stringify({version,cam,mode,report,counters},null,2));
    return stills;
  }catch(err){console.error(errors.slice(0,4)); throw err;}
  finally{if(encoder?.exitCode===null)encoder.kill();await page.close();}
}

const chrome=JSON.parse(execFileSync("python3",["tools/chrome_shared.py","start"]));
const browser=await chromium.connectOverCDP(chrome.ws);
try{
  const sheets=[...await shot(0),...await shot(1)];
  execFileSync("magick",["montage",...sheets,"-tile","5x4","-background","#18191b","-geometry","480x270+2+2","-quality","94",join(output,"sheet.jpg")]);
}finally{await browser.close();}
