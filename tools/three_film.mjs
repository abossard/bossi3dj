import {execFileSync, spawn} from "node:child_process";
import {randomUUID} from "node:crypto";
import {once} from "node:events";
import {existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync} from "node:fs";
import {createServer} from "node:http";
import {createRequire} from "node:module";
import {join, resolve} from "node:path";
import {gunzipSync} from "node:zlib";

const {chromium}=createRequire(import.meta.url)("playwright");
const [take="dawn_carrier",label="review",mode=label==="master"?"master":"sheet",times=""]=process.argv.slice(2);
const entry=take==="kepler"?{title:"Swarm",seconds:18}:JSON.parse(readFileSync("studio/films/entries.json","utf8")).find(v=>v.id===take);
if(!entry||!/^[a-z0-9_-]+$/i.test(label))throw Error("Invalid render name");
if(!["sheet","detail","draft","proof","master"].includes(mode))throw Error("Unknown render mode");
if(existsSync("tools/gpu_lock.py")&&!process.env.BOSSI3DJ_GPU_LOCK_HELD)throw Error("Run under tools/gpu_lock.py");
const dawn=take==="dawn_carrier",duration=entry.seconds;
const flight=take==="crossing"||take==="kepler";
const dir=resolve("three/scenes",dawn||flight?"dawn_carrier":"swarm_variations");
const kit=existsSync("three/kit/build.mjs")&&!process.env.THREE_PORTABLE;
const output=resolve("studio/local/films",take,label);
const film=["master","draft","proof"].includes(mode);
const large=mode==="master"||mode==="detail"||mode==="proof";
const width=large?3840:mode==="draft"?960:1440,height=width*9/16;
const fps=mode==="draft"?30:60,samples=film&&large?4:1;
const defaultTimes=take==="kepler"?[0,1,2,2.9,3,4,5,5.9,6,7,8,8.9,9,10,11,11.9,12,13,14,14.9,15,16,17,17.9]:
  take==="crossing"?[0,2.3,3.7,4.2,5.4,7.5,9.3,11.8,13.6,15.5,17.1,18.5,19.1,19.64,20.7,22.6,24.4,26.7,
    27.8,29.3,31,33.75,35,37.5,39.8,41.3,42.47,43,44.5,46.5,49,51.7,54.6,56.2,57.88,60]:
  dawn?[0,2,4.3,5.8,6.53,7.7,9.2,10.8,12.7,14.85,15.2,15.63,16.31,17.54,19,21.7,
  24.3,25.8,27.9,29.7,31.4,33.1,35.3,37.5,40,43.35,44.85,45.2,45.62,46.5,47.67,48.86,50,51.46,55.7,60]:
  [0,1.25,2.5,3.75,4.88,5.73,6.75,7.45,7.79,8.38,9.16,10.24,11.37,12.64,13.9,15];
const cuts=(times?times.split(",").map(Number):defaultTimes).map(t=>Math.round(t*60));
if(cuts.some((t,i)=>!Number.isFinite(t)||t<0||t>60*duration||t<=cuts[i-1]))throw Error("Invalid sample times");
mkdirSync(output,{recursive:true});
if(kit)execFileSync("node",["three/kit/build.mjs",dir],{stdio:"inherit"});
const upload="/"+randomUUID();
const capture=String.raw`
  const target=document.createElement("canvas");
  target.width=width;target.height=height;
  const ctx2d=target.getContext("2d",{alpha:false,willReadFrequently:true});
  const samples=${samples};
  const offsets=[[.125,-.375],[.375,.125],[-.375,-.125],[-.125,.375]];
  let next=0,previous=-1/60;
  function advance(t){
      const messages=Object.entries(cue(t,"${take}")).map(([a,v])=>({addr:"/vj/"+a,args:[v]}));
    step(t-previous,messages);
    previous=t;
  }
  window.take=async n=>{
    while(next<n)advance(next++/60);
    next=n+1;
    for(let j=0;j<samples;j++){
      advance((n+j/6)/60);
      if(samples>1)camera.setViewOffset(width,height,...offsets[j],width,height);
      post.render();
      kit.frames++;
      ctx2d.globalAlpha=1/(j+1);
      ctx2d.drawImage(renderer.domElement,0,0);
    }
    if(${film}){
      const pixels=ctx2d.getImageData(0,0,width,height).data;
      const response=await fetch("${upload}",{method:"POST",body:new Blob([pixels])});
      if(!response.ok)throw Error("Capture failed: "+response.status);
    }else return target.toDataURL("image/png").split(",")[1];
  };
  return;
`;

function asset(path){
  const file=readFileSync;
  const header='import {cue} from "/score.mjs";\n';
  if(path==="/score.mjs")return file(join(dir,flight?"review/flight.mjs":"review/score.mjs"));
  if(kit){
    if(!/^\/(?:index\.html|(?:kit|vendor|scene)\/[\w./-]+\.js)$/.test(path))return;
    const base=resolve(dir,"dist"),source=resolve(base,path.slice(1));
    if(!source.startsWith(base+"/")||!existsSync(source))return;
    if(path!=="/kit/kit.js")return file(source);
    return header+file(source,"utf8").replace("cfg.width || 1920",String(width))
      .replace("cfg.height || 1080",String(height)).replace("const oscTakeArgs =",capture+"\nconst oscTakeArgs =");
  }
  if(path==="/index.html")return file("studio/machines/player.html");
  if(path==="/machines/three.js")return gunzipSync(file("studio/machines/three.js.gz"));
  if(/^\/scene\/[\w-]+\.js$/.test(path))return file(join(dir,path.slice(7)));
  if(path==="/machines/player.js"){
    const player=file("studio/machines/player.js","utf8");
    return header+player.slice(0,player.indexOf("  let last =")).replace("1440, height = 810",width+", height = "+height)+`
      const kit=state;
      post.scale=1;
      post.render=render;
      function step(dt,messages){
        frame.t+=dt;
        frame.dt=dt;
        for(const {addr,args} of messages)c[addr.slice(4)]=args[0];
        hits.drop=c.drop;
        machine.update(frame);
      }
      ${capture}
    }
    start().catch(e=>{state.error=String(e);});`;
  }
}

const movie=join(output,entry.title+(large?" 4K":"")+".mp4");
const pending=join(output,"rendering.mp4");
let encoder,received=0;
const server=createServer((req,res)=>{
  const {pathname}=new URL(req.url,"http://127.0.0.1");
  if(req.headers.host!==address)return res.writeHead(403).end();
  if(req.method==="POST"&&pathname===upload&&encoder&&req.headers.origin===origin&&
     Number(req.headers["content-length"])===width*height*4){
    req.pipe(encoder.stdin,{end:false});
    req.on("end",()=>{received++;res.writeHead(204).end();});
    return;
  }
  const body=req.method==="GET"&&asset(pathname);
  if(!body)return res.writeHead(404).end();
  res.writeHead(200,{"Content-Type":pathname.endsWith(".html")?"text/html":"text/javascript",
    "Cache-Control":"no-store","Cross-Origin-Resource-Policy":"same-origin"}).end(body);
});
server.listen(0,"127.0.0.1");
await once(server,"listening");
const address="127.0.0.1:"+server.address().port,origin="http://"+address;
const shared=existsSync("tools/chrome_shared.py");
const browser=shared?await chromium.connectOverCDP(JSON.parse(execFileSync("python3",["tools/chrome_shared.py","start"])).ws):
  await chromium.launch({channel:"chrome",args:["--enable-unsafe-webgpu","--enable-gpu"]});
const page=await browser.newPage({viewport:{width,height}});
const errors=[],warnings=new Set();
page.on("pageerror",e=>{errors.push(e.stack);console.error(e.stack);});
page.on("console",m=>{
  const text=m.text();
  if(m.type()==="error"&&!text.startsWith("Failed to load resource: the server responded with a status of 404")){
    errors.push(text);console.error(text.slice(0,1500));
  }
  if(m.type()==="warning"&&!warnings.has(text)&&warnings.size<8){
    warnings.add(text);console.log(text.slice(0,520));
  }
});
try{
  await page.goto(origin+"/index.html?fixed=1&seed=9&scale=1&formation="+take);
  await page.waitForFunction(()=>window.take||window.__kit?.error,null,{timeout:60000});
  const info=await page.evaluate(()=>({backend:window.__kit.backend,error:window.__kit.error,scale:window.__kit.post?.scale,
    width:document.querySelector("#stage").width,height:document.querySelector("#stage").height}));
  console.log({take,mode,kit,samples,...info});
  if(info.backend!=="webgpu"||info.error||(kit&&info.scale!==1)||info.width!==width||info.height!==height)throw Error("Invalid render configuration");
  if(film){
    encoder=spawn("ffmpeg",["-loglevel","error","-y","-f","rawvideo","-pixel_format","rgba","-video_size",width+"x"+height,
      "-framerate",String(fps),"-probesize","64M","-i","pipe:0","-vf","scale=in_range=full:out_range=tv:out_color_matrix=bt709","-c:v","libx264",
      "-threads","6","-preset",large?"slow":"fast","-crf",large?"14":"17","-pix_fmt","yuv420p","-colorspace","bt709",
      "-color_primaries","bt709","-color_trc","bt709","-g",String(fps),"-movflags","+faststart",pending],
      {stdio:["pipe","ignore","inherit"]});
    encoder.stdin.on("error",err=>{errors.push(err.message);});
  }
  const now=performance.now(),stills=[];
  const frames=film?Array.from({length:(mode==="proof"?1:duration)*fps},(_,i)=>i*60/fps):cuts;
  for(const n of frames){
    const data=await page.evaluate(n=>window.take(n),n);
    if(errors.length)throw Error(errors[0]);
    if(!film){
      if(!data)throw Error("Empty canvas");
      const name=join(output,`frame-${String(n).padStart(4,"0")}.png`);
      writeFileSync(name,Buffer.from(data,"base64"));stills.push(name);
    }
    if(film&&n%60===0)console.log(n,"/",frames.length*60/fps,((performance.now()-now)/1000).toFixed(2),"seconds");
  }
  if(film){
    const exit=once(encoder,"exit");
    encoder.stdin.end();
    if((await exit)[0]!==0||received!==frames.length)throw Error("Incomplete render");
    const count=execFileSync("ffprobe",["-v","error","-select_streams","v:0","-show_entries","stream=nb_frames",
      "-of","csv=p=0",pending],{encoding:"utf8"});
    if(+count!==received)throw Error("Incomplete encode");
    const indices=(mode==="proof"?[0,15,30,45]:cuts).map(n=>Math.min(frames.length-1,Math.floor(n*fps/60)));
    execFileSync("ffmpeg",["-loglevel","error","-y","-i",pending,"-vf","select="+indices.map(i=>`eq(n\\,${i})`).join("+")+
      ",scale=480:270:flags=lanczos","-fps_mode","passthrough","-start_number","0",join(output,"sample-%03d.png")]);
    indices.forEach((_,i)=>stills.push(join(output,`sample-${String(i).padStart(3,"0")}.png`)));
  }
  const raw=execFileSync("magick",[...stills,"-resize","96x54!","-colorspace","Gray","-depth","8","gray:-"]);
  const report=stills.map((file,i)=>{
    const bytes=raw.subarray(i*5184,(i+1)*5184);
    return {file,mean:+(bytes.reduce((a,b)=>a+b,0)/5184).toFixed(1),
      white:bytes.filter(x=>x>=246).length,lit:bytes.filter(x=>x>20).length};
  });
  const seconds=(performance.now()-now)/1000;
  console.log(report.map(({mean,white,lit})=>[mean,white,lit]),seconds.toFixed(2),"seconds total");
  if(report.some(x=>x.lit<24))throw Error("Empty or black frames");
  writeFileSync(join(output,"report.json"),JSON.stringify({info,samples,received,report,seconds},null,2));
  execFileSync("magick",["montage",...stills,"-tile",stills.length>20?"6x":"4x","-background","#171a1d",
    "-geometry","480x270+2+2","-quality","98",join(output,"sheet.jpg")]);
  if(film){
    rmSync(movie.replace(/\.mp4$/,".check.json"),{force:true});
    renameSync(pending,movie);
  }
}finally{
  if(encoder?.exitCode===null)encoder.kill();
  await page.close();
  await browser.close();
  server.close();
}
