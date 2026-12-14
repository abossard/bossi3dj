import { execFileSync, spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const { chromium }=createRequire(import.meta.url)("playwright");
const dir=fileURLToPath(new URL("../",import.meta.url));
const dist=join(dir,"dist");
const [label="frames",mode="sheet",times=""]=process.argv.slice(2);
if(!process.env.BOSSI3DJ_GPU_LOCK_HELD)throw Error("Run under tools/gpu_lock.py");
if(!/^[a-z0-9-_]+$/i.test(label))throw Error("Invalid render name");
const output=resolve("studio/local/dawn",label);
const film=mode==="master"||mode==="draft",large=mode==="master"||mode==="detail";
const width=large?3840:mode==="draft"?960:1440,height=width*9/16;
const fps=mode==="draft"?30:60;
const defaultTimes=[0,2,4.3,5.8,7.67,9.2,10.8,12.7,14.85,15.2,15.63,16.31,17.54,19,21.7,
  25.84,27.9,29.7,31.4,33.1,35.3,37.5,40,43.35,44.85,45.2,45.62,46.5,47.67,48.86,50,51.46,53.28,55.7,58,60];
const cuts=(times?times.split(",").map(Number):defaultTimes).map(t=>Math.round(t*60));
if(cuts.some(t=>!Number.isFinite(t)||t<0||t>3600))throw Error("Invalid sample time");
mkdirSync(output,{recursive:true});
execFileSync("node",["three/kit/build.mjs",dir],{stdio:"inherit"});
const chrome=JSON.parse(execFileSync("python3",["tools/chrome_shared.py","start"]));
const browser=await chromium.connectOverCDP(chrome.ws);
const page=await browser.newPage({viewport:{width,height}});
const warnings=new Set(),errors=[];
page.on("pageerror",e=>{errors.push(e.stack);console.error(e.stack);});
page.on("console",m=>{
  const text=m.text();
  if(m.type()==="error"){errors.push(text);console.error(text.slice(0,1700));}
  if(m.type()==="warning"&&!warnings.has(text)&&warnings.size<8){
    warnings.add(text);console.log(text.slice(0,540));
  }
});
const capture=String.raw`
  let next=0;
  window.take=n=>{
    while(next<=n){
      const t=next/60;
      const messages=Object.entries(cue(t)).map(([a,v])=>({addr:"/vj/"+a,args:[v]}));
      f.t=t-FIXED_DT;
      step(FIXED_DT,messages);
      next++;
    }
    post.render();
    kit.frames++;
    return renderer.domElement.toDataURL("image/png").split(",")[1];
  };
  return;
`;
await page.route("**/*",async route=>{
  const {pathname}=new URL(route.request().url());
  if(pathname==="/score.mjs")return route.fulfill({path:join(dir,"review/score.mjs"),contentType:"text/javascript"});
  const path=join(dist,pathname);
  if(!path.startsWith(dist+"/")||!existsSync(path))return route.fulfill({status:404,body:"Missing asset"});
  if(pathname==="/kit/kit.js"){
    const body='import {cue} from "/score.mjs";\n'+readFileSync(path,"utf8")
      .replace("cfg.width || 1920",String(width)).replace("cfg.height || 1080",String(height))
      .replace("const oscTakeArgs =",capture+"\nconst oscTakeArgs =");
    return route.fulfill({body,contentType:"text/javascript"});
  }
  return route.fulfill({path,contentType:extname(path)===".js"?"text/javascript":undefined});
});
let encoder;
const movie=join(output,"Dawn Carrier.mp4");
try{
  await page.goto("http://127.0.0.1:18089/index.html?fixed=1&seed=9&scale=1");
  await page.waitForFunction(()=>window.take||window.__kit?.error,null,{timeout:60000});
  const info=await page.evaluate(()=>({backend:window.__kit.backend,error:window.__kit.error,scale:window.__kit.post?.scale,
    width:document.querySelector("#stage").width,height:document.querySelector("#stage").height}));
  console.log(info);
  if(info.backend!=="webgpu"||info.error||info.scale!==1||info.width!==width||info.height!==height)throw Error("Invalid render configuration");
  if(film){
    encoder=spawn("ffmpeg",["-loglevel","error","-y","-f","image2pipe","-vcodec","png","-framerate",String(fps),"-i","-",
      "-vf","scale=in_range=full:out_range=tv:out_color_matrix=bt709","-c:v","libx264","-threads","6","-preset",large?"slow":"fast",
      "-crf",large?"14":"17","-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
      "-g",String(fps),"-movflags","+faststart",movie],{stdio:["pipe","ignore","inherit"]});
  }
  const now=performance.now(),stills=[];
  const frames=film?Array.from({length:60*fps},(_,i)=>i*60/fps):cuts;
  for(const n of frames){
    const data=await page.evaluate(n=>window.take(n),n);
    if(errors.length)throw Error(errors[0]);
    if(!data)throw Error("Empty canvas");
    const frame=Buffer.from(data,"base64");
    if(film&&!encoder.stdin.write(frame))await once(encoder.stdin,"drain");
    if(!film||cuts.includes(n)){
      const name=join(output,`frame-${String(n).padStart(4,"0")}.png`);
      writeFileSync(name,frame);stills.push(name);
    }
    if(film&&n%120===0)console.log(n,"/ 3600",((performance.now()-now)/1000).toFixed(2),"seconds");
  }
  if(encoder){
    const exit=once(encoder,"exit");
    encoder.stdin.end();
    if((await exit)[0]!==0)throw Error("ffmpeg failed");
  }
  const raw=execFileSync("magick",[...stills,"-resize","96x54!","-colorspace","Gray","-depth","8","gray:-"]);
  const report=stills.map((file,i)=>{
    const bytes=raw.subarray(i*5184,(i+1)*5184);
    return {file,mean:+(bytes.reduce((a,b)=>a+b,0)/5184).toFixed(1),
      white:bytes.filter(x=>x>=246).length,lit:bytes.filter(x=>x>20).length};
  });
  console.log(report.map(({mean,white,lit})=>[mean,white,lit]));
  if(report.some(x=>x.lit<24))throw Error("Empty or black frames");
  writeFileSync(join(output,"report.json"),JSON.stringify({info,report,seconds:(performance.now()-now)/1000},null,2));
  execFileSync("magick",["montage",...stills,"-tile",stills.length>20?"6x":"4x","-background","#171a1d","-geometry",
    "480x270+2+2","-quality","97",join(output,"sheet.jpg")]);
}finally{
  if(encoder?.exitCode===null)encoder.kill();
  await page.close();
  await browser.close();
}
