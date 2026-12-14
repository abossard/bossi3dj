import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { mkdirSync, readFileSync, renameSync, readdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const url = process.env.STUDIO_URL || "http://127.0.0.1:8770/";
const out = resolve("studio/local/check", process.argv.slice(2).find(a=>!a.startsWith("--")) || "review");
mkdirSync(out,{recursive:true});
const liveMachines=process.argv.includes("--live-machines");
const films=process.argv.includes("--films");
const sound=process.argv.includes("--sound"), magic=process.argv.includes("--magic-input");
const wav=resolve(out,"soundcheck.wav");
if(liveMachines||sound||magic) assert.ok(process.env.BOSSI3DJ_GPU_LOCK_HELD,"Use tools/gpu_lock.py");
if(sound){
  execFileSync("ffmpeg",["-v","error","-y","-f","lavfi","-i",
    "aevalsrc=if(lt(t\\,4)+between(t\\,12\\,16)\\,.56*sin(2*PI*62*t)*exp(-mod(t\\,.5)*17)\\,"+
    "if(between(t\\,4\\,12)\\,.06*pow(t-4\\,1.3)*sin(2*PI*2300*t)\\,0)):s=48000:d=20",
    "-ac","1","-c:a","pcm_s16le",wav]);
}
const browser = sound ?
  await chromium.launch({channel:"chrome",headless:true,args:["--enable-unsafe-webgpu","--enable-gpu","--use-angle=metal",
    "--mute-audio","--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream","--use-file-for-fake-audio-capture="+wav]}) :
  liveMachines||magic ?
  await chromium.connectOverCDP(JSON.parse(execFileSync("python3",["tools/chrome_shared.py","start"])).ws) :
  await chromium.launch({ channel: "chrome", headless:true, args:["--disable-gpu"] });
const page = await browser.newPage({viewport:{width:1440,height:960},reducedMotion:"reduce"});
const errors=[];
page.on("pageerror",e=>{errors.push(e.message);console.error(e.stack);});
page.on("response",r=>{if (r.status()>=400) errors.push(`${r.status()} ${r.url()}`);});
page.setDefaultTimeout(25000);
const action = key=>page.locator(`[data-do="${key}"]:visible`).first().click();
const ready = async id=>{
  await page.waitForFunction(id=>location.hash==="#"+id && !document.getElementById("content").hidden, id);
  await page.waitForFunction(()=>Array.from(document.querySelectorAll("img:not([loading=lazy])")).every(i=>i.complete));
};
const open = async (id)=>{
  await page.goto("about:blank");
  await page.goto(url+"#"+id);
  await ready(id);
};
const shot = async (name,width=1440,height=960)=>{
  await page.setViewportSize({width,height});
  await page.evaluate(()=>window.scrollTo(0,0));
  await page.waitForFunction(()=>Array.from(document.querySelectorAll("img:not([loading=lazy])")).every(i=>i.complete));
  const metrics=await page.evaluate(()=>{
    const ids=["title","prepare","player","readiness","mix","components","theatre","entries","notes"];
    const boxes={};
    for(const id of ids){
      const elem=document.getElementById(id);
      if(elem)boxes[id]=["x","y","width","height"].map(k=>Math.round(elem.getBoundingClientRect()[k]));
    }
    const broken=Array.from(document.images).filter(im=>im.complete && !im.naturalWidth && im.loading!=="lazy").map(im=>im.src);
    const overflow=Array.from(document.querySelectorAll("main button,aside button, .fileRow, #selector, #readiness, #player #live, #library a")).filter(
      el=>el.offsetWidth>0 && el.scrollWidth>el.clientWidth+2).map(el=>el.textContent.trim().slice(0,54));
    return {boxes,broken,overflow,scroll:document.documentElement.scrollWidth};
  });
  console.log(name,JSON.stringify(metrics));
  assert.equal(metrics.scroll,width);
  assert.deepEqual(metrics.broken,[]);
  assert.deepEqual(metrics.overflow,[]);
  await page.screenshot({path:`${out}/${name}.png`,animations:"disabled"});
};
const waitDone = async (timeout=120000)=>{
  await page.waitForFunction(()=>document.getElementById("banner").hidden ||
    document.querySelector("#banner .warn"), null, {timeout});
  const job=await (await fetch(url+"api/job")).json();
  assert.equal(job.state,"done",job.log);
};
const submit = async button=>{
  const result = page.waitForResponse(r=>r.url().endsWith("/api/action"));
  await action(button);
  assert.equal((await result).status(),200);
  await page.locator("#banner").waitFor({state:"visible"});
};

async function checkBorg() {
  const state=async()=>await (await fetch(url+"api/show?id=borg")).json();
  const archives=async()=>await (await fetch(url+"api/shows")).json();
  await open("borg");
  await page.locator("#title").filter({hasText:"SYNTH-BORG"}).waitFor();
  assert.equal(await page.locator("#variant").inputValue(),"borg");
  assert.match(await page.locator("#meta").innerText(),/Live Blender 5\.3/);
  if(process.argv.includes("--build")) {
    await submit("build");
    await waitDone(300000);
  }
  const original=await state();
  assert.equal(original.current,true,"Build a current SYNTH-BORG edition before this check.");
  await page.locator("#prepare:enabled").waitFor();
  const refresh = page.getByRole("button",{name:"Refresh source files"});
  await refresh.click();
  await page.locator("#toast").filter({hasText:"Project files checked"}).waitFor();
  assert.equal((await state()).build.version,original.build.version);
  assert.equal(await page.locator("#preview").isEnabled(),true);
  if (original.review) {
    assert.ok(original.shots.length>1);
    await page.locator('.borg-gallery [data-do="borgShot"]').nth(1).click();
    await page.locator("#screen img").waitFor();
    await page.locator('.borg-gallery [data-do="borgShot"]').first().click();
    await action("play");
    await page.waitForFunction(()=>document.querySelector("#screen video")?.currentTime>0.25);
    await action("play");
    assert.equal(await page.locator("#source .warn").count(),original.review.matched?0:1);
  }
  await shot("01-borg-desktop");
  await shot("02-borg-phone",390,844);
  await page.setViewportSize({width:1440,height:960});
  const before=new Set((await archives()).map(entry=>entry.name));
  await action("prepare");
  await page.locator("#body").getByText("synth_borg.magic",{exact:true}).waitFor();
  await submit("pack");
  await waitDone(300000);
  const after=await archives();
  assert.ok([...before].every(name=>after.some(entry=>entry.name===name)),"Existing show folders changed");
  const archive=after.find(entry=>entry.id==="borg"&&!before.has(entry.name));
  assert.ok(archive?.download,"The prepared ZIP is missing.");
  assert.equal(archive.version,original.build.version);
  const download=page.locator('dialog[open] a[download][href="'+archive.download+'"]');
  await download.waitFor();
  const result=page.waitForEvent("download",{timeout:120000});
  await download.click();
  const zip=await result;
  assert.equal(zip.suggestedFilename(),archive.name+".zip");
  const zipPath=resolve(out,archive.name+".zip");
  await zip.saveAs(zipPath);
  execFileSync("/usr/bin/unzip",["-tq",zipPath]);
  const relocated=resolve(out,"Relocated SYNTH-BORG");
  mkdirSync(relocated,{recursive:true});
  execFileSync("/usr/bin/ditto",["-x","-k",zipPath,relocated]);
  const folder=resolve(relocated,archive.name);
  const packageInfo=JSON.parse(readFileSync(resolve(folder,"show.json"),"utf8"));
  assert.equal(packageInfo.blend,"blender/scenes/synth_borg.blend");
  assert.equal(packageInfo.project,"synth_borg.magic");
  assert.equal(packageInfo.portable,true);
  assert.deepEqual(packageInfo.slots,[]);
  const entries=execFileSync("/usr/bin/unzip",["-Z1",zipPath],{encoding:"utf8"}).trim().split("\n");
  const assets=entries.filter(path=>!path.endsWith("/") && !path.startsWith(archive.name+"/Start Show.app/"));
  assert.deepEqual(assets.sort(),[...Object.keys(packageInfo.files),"show.json"].map(p=>archive.name+"/"+p).sort());
  execFileSync("codesign",["--verify","--strict",resolve(folder,"Start Show.app")]);
  assert.ok(packageInfo.files["Runtime/MacOS/borg-meter"]);
  execFileSync("codesign",["--verify","--strict",resolve(folder,"Runtime/MacOS/borg-meter")]);
  assert.ok(packageInfo.files["blender/scenes/synth_borg/control.html"]);
  assert.ok(!Object.keys(packageInfo.files).some(p=>p.includes("synthwave_pyramids.blend")));
  execFileSync("python3",["-m","studio.build","verify",folder]);
  const verified=page.waitForResponse(r=>r.url().endsWith("/api/action"));
  await download.locator("..").locator('[data-do="verify"]').click();
  assert.equal((await verified).status(),200);
  await waitDone();
  assert.equal((await archives()).find(entry=>entry.name===archive.name).report.passed,true);
  await shot("03-borg-prepared");
  assert.deepEqual(errors,[]);
}
async function checkThree() {
  if (process.argv.includes("--capture")) {
    await open("synthetic");
    await action("program");
    await submit("capture");
    await waitDone();
    await page.locator("#programFilm").waitFor();
  }
  await open("three");
  await shot("01-ready");
  if(await page.locator('[data-do="program"]').count()) {
    await action("program");
    await page.locator("#programFilm").evaluate(video=>video.play());
    await page.waitForFunction(()=>document.getElementById("programFilm").currentTime>0.5);
    await page.locator("#programFilm").evaluate(video=>video.pause());
    await shot("20-magic");
    await action("close");
  }
  await shot("02-laptop",1280,800);
  await shot("03-phone",390,844);
  await shot("04-small",320,740);
  await shot("05-tablet",900,900);
  await page.setViewportSize({width:1440,height:960});
  await action("play");
  await page.waitForFunction(()=>document.querySelectorAll("#screen video").length===2 &&
    Array.from(document.querySelectorAll("#screen video")).every(v=>v.currentTime>.45 && v.videoWidth===1280));
  await action("play");
  await page.locator('[data-do="tile"][data-i="1"]').click();
  assert.equal(await page.locator("#layer1").evaluate(el=>el.style.opacity),"1");
  assert.equal(await page.locator("#prepare").isDisabled(),true);
  await shot("06-mix");
  await page.locator("#mix").press("Home");
  for(let i=0;i<4;i++)await page.locator("#mix").press("PageUp");
  assert.equal(await page.locator("#mix").inputValue(),"40");
  await page.locator('[data-tab="changes"]').click();
  assert.match(await page.locator("#components").innerText(),/Opening mix/);
  await page.locator('[data-tab="components"]').click();
  if(process.argv.includes("--build")){
    assert.equal(new URL(url).port,"18770","Use the isolated check server for write actions");
    await submit("build");
    await waitDone();
    await page.locator("#prepare:enabled").waitFor();
    const built=await (await fetch(url+"api/show?id=three")).json();
    assert.equal(built.build.mix,40);
    await action("prepare");
    await submit("pack");
    await page.locator('dialog[open] [data-do="verify"]').first().waitFor();
    await waitDone();
    await submit("verify");
    await waitDone();
    await page.locator("dialog[open]").waitFor();
    await action("close");
    const archive=await (await fetch(url+"api/shows")).json();
    assert.equal(archive[0].report.passed,true);
    const working="studio/local/check/work/";
    const folder=working+"shows/"+archive[0].name;
    const project=JSON.parse(readFileSync(folder+"/show.json","utf8")).project;
    const globals=execFileSync("python3",["magic/magicproj.py","globals",folder+"/"+project,"--name","^SceneMix$"],{encoding:"utf8"});
    console.log(globals.trim());
    assert.match(globals,/SceneMix\s+0\.4\s+manual/);
    const broken=working+"build/three/Scenes/swarm/scene/scene.js";
    renameSync(broken,broken+".missing");
    try {
      await action("prepare");
      await action("pack");
      await page.locator("dialog[open] #dialogTitle").filter({hasText:"Check failed"}).waitFor();
      assert.match(await page.locator("#body").innerText(),/swarm\/scene\/scene.js/);
      await action("close");
      await page.locator("#prepare:disabled").waitFor();
      assert.equal((await (await fetch(url+"api/shows")).json()).length,archive.length);
      await shot("18-blocked");
      await shot("19-blocked-phone",390,844);
      console.log(execFileSync(folder+"/Start Show.app/Contents/MacOS/Start Show",["--verify"],{encoding:"utf8"}));
    } finally {
      renameSync(broken+".missing",broken);
    }
    await page.setViewportSize({width:1440,height:960});
  }
  await open("three");
  await action("prepare");
  await shot("07-prepare");
  await action("close");
  await action("archive");
  await shot("08-folders");
  await action("close");
  await action("map");
  await shot("09-map");
  await action("close");
  for(const [n,id] of ["robot","orchard7","swift","synth","godot","reel","cinema","edm"].entries()){
    const key=id==="orchard7"?"orchard":id;
    await page.locator(`[data-group="${key}"]`).click();
    await ready(id);
    assert.equal(await page.locator("#banner").isVisible(),false);
    await shot(`${10+n}-${key}`);
    if(id==="robot" || id==="orchard7" || id==="swift"){
      if (id==="robot" && await page.locator('[data-do="compare"]').count()) {
        await action("compare");
        await action("play");
        await page.waitForFunction(()=>Array.from(document.querySelectorAll("#screen video")).every(v=>v.currentTime>1));
        await action("play");
        await shot("21-compare");
        await action("compare");
      }
      await action("browse");
      await page.locator("#filter").fill(id==="robot"?"uppercut":id==="orchard7"?"dune":"groovy");
      await page.locator('.shotGrid button:visible').first().click();
      assert.equal(await page.locator("dialog").isVisible(),false);
    }
  }
  assert.deepEqual(errors,[]);
  if(process.argv.includes("--build")) {
    writeFileSync(resolve(out,"index.html"),`<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Soundcheck · bossi3dj</title>
<style>
body{font:16px/1.55 system-ui,sans-serif;background:#101113;color:#f3f5f7;margin:4vw auto;padding:0 4vw;max-width:1780px}
h1,h2{letter-spacing:-.035em;margin:0 0 12px}p,li{color:#b8bdc5}strong{color:#fff}
main{display:grid;grid-template-columns:1fr 1fr;gap:3vw}img{width:100%;display:block;border-radius:9px}
ol{padding-left:22px}li{padding-left:6px;margin:9px 0}li::marker,h2{color:#c0fa71}section+section li::marker,section+section h2{color:#ffa18d}
code{overflow-wrap:anywhere}section{min-width:0}a{color:inherit}@media(max-width:960px){main{grid-template-columns:1fr}}
</style>
<h1>Three Show at soundcheck</h1>
<p>[2] These are browser captures. Select a picture for full size. File checks and the live rehearsal have separate results.</p>
<main>
<section><h2>Ready to prepare</h2>
<a href="01-ready.png"><img src="01-ready.png" alt="Three Show with both renders and file checks complete"></a>
<ol>
<li><strong>Preview</strong> shows the recorded scene. The source label identifies the OSC replay.</li>
<li><strong>Opening mix</strong> controls the start value of SceneMix. Rebuild to save a change.</li>
<li><strong>Soundcheck</strong> identifies the build and the remaining check on the show Mac.</li>
<li><strong>PREPARE SHOW</strong> creates a new folder and verifies the copy.</li>
</ol></section>
<section><h2>Blocked after a missing file</h2>
<a href="18-blocked.png"><img src="18-blocked.png" alt="Failed preparation after the Swarm source was removed from the test build"></a>
<ol>
<li><strong>Failure message</strong> identifies <code>Scenes/swarm/scene/scene.js</code>.</li>
<li><strong>Reference only</strong> prevents a cached picture from passing for the broken build.</li>
<li><strong>Rebuild project</strong> replaces the damaged work copy. Preparation stays disabled until the checks pass.</li>
<li><strong>Show folders</strong> keeps the previous copy. Its launcher still verified all files during this failure.</li>
</ol></section>
</main></html>`);
    await page.goto(pathToFileURL(resolve(out,"index.html")).href);
    await shot("22-guide",1440,1024);
  }
}
async function checkFilms() {
  await page.goto(url);
  await action("films");
  await page.locator("#feature a").first().waitFor();
  const films=await (await fetch(url+"films/entries.json")).json();
  const entries=films.filter(item=>item.id!=="crossing");
  assert.equal(entries[0].id,"dawn_carrier");
  const movie=page.locator("#movie");
  const waitFilm=async item=>{
    await page.waitForFunction(({id,seconds})=>{
      const m=document.querySelector("#movie");
      return m.currentSrc.endsWith("/"+id+".mp4")&&m.duration===seconds&&m.readyState>=2&&
        m.videoWidth===1920&&m.videoHeight===1080&&!m.seeking;
    },item);
    const link=await page.locator("#download").evaluate(el=>el.href);
    assert.equal(link.endsWith((item.master?"master/":"media/")+item.id+".mp4"),true);
    const bytes=await fetch(link,{headers:{Range:"bytes=1024-2047"}});
    assert.equal(bytes.status,206);
    assert.equal((await bytes.arrayBuffer()).byteLength,1024);
  };
  if(films[0].id==="crossing"){
    await waitFilm(films[0]);
    await page.locator("#cues button").nth(2).click();
    await waitFilm(films[0]);
    await shot("00-crossing");
    await page.locator('[data-id="dawn_carrier"]').click();
  }
  await waitFilm(entries[0]);
  await page.waitForFunction(()=>document.querySelector("#movie").currentTime>.12);
  await page.locator("#play").click();
  await page.locator("#cues button").last().click();
  await waitFilm(entries[0]);
  assert.ok(Math.abs(await movie.evaluate(m=>m.currentTime)-47.67)<.017);
  await shot("01-dawn");
  await page.keyboard.press("ArrowRight");
  assert.ok(Math.abs(await movie.evaluate(m=>m.currentTime)-47.67-1/60)<.01);
  await shot("02-phone",390,844);
  await page.setViewportSize({width:1440,height:960});
  await page.locator("#full").click();
  await page.waitForFunction(()=>document.fullscreenElement?.id==="screens");
  await page.evaluate(()=>document.exitFullscreen());
  for(const [i,item] of entries.slice(1).entries()){
    await page.locator('[data-id="'+item.id+'"]').click();
    await waitFilm(item);
    if(!i)await page.locator("#cues button").nth(3).click();
    await waitFilm(item);
    assert.ok(Math.abs(await movie.evaluate(m=>m.currentTime)-8.85)<.018);
    await shot("1"+i+"-"+item.id);
  }
  if(entries.length>=3){
    await page.locator('[data-view="compare"]').click();
    await page.locator("#play").click();
    await page.waitForFunction(()=>document.querySelector("#movie").currentTime>9.24);
    await page.locator("#play").click();
    await page.locator("#cues button").nth(1).click();
    await page.waitForFunction(()=>Array.from(document.querySelectorAll(".frame:not([hidden]) video"))
      .every(v=>v.readyState>=2&&v.paused&&!v.seeking&&Math.abs(v.currentTime-5.7)<.018));
    const diffs=await page.evaluate(()=>{
      const m=document.querySelector("#movie");
      const ids=[...document.querySelectorAll("#swarm a")].map(a=>a.dataset.id);
      const active=document.querySelector("#swarm a[aria-current=true]").dataset.id;
      const partner=document.querySelector("#second").value;
      const sample=document.createElement("canvas");
      sample.width=960;sample.height=540;
      const ctx=sample.getContext("2d",{alpha:false});
      return [active,partner].map((id,i)=>{
        const n=ids.indexOf(id);
        ctx.drawImage(m,n%2*960,Math.floor(n/2)*540,960,540,0,0,960,540);
        const a=ctx.getImageData(0,0,960,540).data;
        const b=document.querySelector(i?"#reference":"#first").getContext("2d").getImageData(0,0,960,540).data;
        return a.reduce((sum,v,j)=>sum+Math.abs(v-b[j]),0)/a.length;
      });
    });
    console.log("Pair pixel differences",diffs);
    assert.ok(diffs.every(delta=>delta<.1));
    await shot("20-compare");
    await shot("21-small",320,740);
    await page.setViewportSize({width:1440,height:960});
    if(entries.length===5){
      await page.locator("#all").click();
      await page.locator("#cues button").nth(3).click();
      await page.waitForFunction(()=>Array.from(document.querySelectorAll("video"))
        .every(v=>v.readyState>=2&&v.paused&&!v.seeking&&Math.abs(v.currentTime-8.85)<.018));
      await shot("22-four");
      await shot("23-four-phone",390,844);
      await page.setViewportSize({width:1440,height:960});
      await page.locator("#play").click();
      await page.waitForFunction(()=>document.querySelector("#movie").currentTime>9.6);
      assert.equal(await page.locator("video").count(),1);
      assert.equal(await page.locator("#labels span:visible").count(),4);
      assert.match(await movie.evaluate(m=>m.currentSrc),/swarm-grid\.mp4$/);
      assert.match(await page.locator("#download").getAttribute("href"),/swarm-grid\.mp4$/);
      await page.locator("#play").click();
      await page.locator("#second").selectOption(entries[2].id);
      await page.locator("#screens:not(.grid)").waitFor();
      assert.equal(await page.locator(".frame:visible").count(),2);
      await page.goto(url+"films/?scene=armillary&compare=all");
      await page.waitForFunction(()=>{
        const v=document.querySelector("#movie");
        return v.currentSrc.endsWith("/swarm-grid.mp4")&&!v.paused&&v.currentTime>.1&&v.readyState>=2;
      });
      await page.locator("#seek").fill("14.4");
      await page.waitForFunction(()=>document.querySelector("#movie").currentTime>14.3);
      await page.waitForFunction(()=>{
        const v=document.querySelector("#movie");
        return !v.paused&&!v.seeking&&v.currentTime>.35&&v.currentTime<2;
      });
      console.log("Four-film comparison looped on one video clock.");
    }
    await page.locator('[data-view="film"]').click();
  }
  assert.deepEqual(errors,[]);
  console.log("Film playback, seeking, step, full screen and downloads passed",films.map(e=>e.id));
}

async function checkFlight(){
  page.on("console",m=>{if(m.type()==="error"||m.type()==="warning")console.log("Browser",m.text().slice(0,344));});
  await page.goto(url+"films/?scene=all&live=1");
  const original=await page.locator('[data-id="swarm"]').count();
  for(const [i,id] of ["all","kepler",...(original?["swarm"]:[]),"crossing"].entries()){
    if(i)await page.locator('[data-id="'+id+'"]').click();
    if(id==="crossing")await page.locator("#shuttle").click();
    await page.locator("#drop:enabled").waitFor({timeout:48000});
    const stage=page.frames().find(f=>f.url().includes("/machines/live/"));
    await stage.waitForFunction(()=>window.__kit?.frames>7);
    const metrics=()=>stage.evaluate(()=>{
      const {controls,backend,frames,error,post}=window.__kit;
      return {frames,error,backend,drops:controls.hitsTotal.drop,build:controls.c.build,
        phase:post?.flight?.phase,progress:post?.flight?.progress};
    });
    const before=await metrics();
    console.log(id,before);
    assert.equal(before.backend,"webgpu");
    assert.equal(before.error,null);
    await shot(i+"0-"+id);
    if(id==="swarm"){
      await page.locator("#orbit").fill("75");
      await page.locator("#sunAngle").fill("64");
      await stage.waitForFunction(()=>window.__kit.controls.c.orbit===.75&&window.__kit.controls.c.sun_angle===.64);
    }
    if(id==="kepler"&&process.argv.includes("--gravity")){
      const box=await page.locator("#primary").boundingBox();
      await page.mouse.move(box.x+.23*box.width,box.y+.54*box.height);
      await page.mouse.down();
      await page.mouse.move(box.x+.253*box.width,box.y+.591*box.height,{steps:15});
      await stage.waitForFunction(()=>{
        const well=window.__kit.post.gravity;
        return well?.held&&well.strength>.93&&well.affected>10;
      });
      console.log("Fragments in reach",await stage.evaluate(()=>window.__kit.post.gravity.affected));
      await shot("70-pull");
      await page.mouse.up();
      await stage.waitForFunction(()=>window.__kit.post.gravity.releases===1&&window.__kit.post.gravity.strength<.1);
      await shot("71-expansion");
    }
    if(id==="crossing"){
      await shot("80-phone",390,844);
      await shot("79-small",320,740);
    }
    await page.setViewportSize({width:1440,height:960});
    await page.locator("#build").fill("100");
    await stage.waitForFunction(n=>window.__kit.controls.c.build===1&&window.__kit.frames>=n+42,before.frames);
    await shot(i+"1-"+id);
    if(id==="crossing")assert.equal((await metrics()).phase,"Ready");
    await page.locator("#drop").click();
    await stage.waitForFunction(()=>window.__kit.controls.hitsTotal.drop===1);
    if(id==="crossing"){
      await stage.waitForFunction(()=>window.__kit.post.flight.phase==="Climb");
      await shot("81-takeoff");
      await page.locator("#full").click();
      await page.waitForFunction(()=>document.fullscreenElement?.id==="screens");
      await page.keyboard.press("3");
      await stage.waitForFunction(()=>window.__kit.controls.c.cam===2);
      await stage.waitForFunction(()=>window.__kit.post.flight.phase==="Coast");
      await shot("82-chase");
      const time=(await metrics()).progress;
      await page.keyboard.press("Space");
      await stage.waitForFunction(()=>window.__kit.controls.hitsTotal.drop===2);
      assert.ok((await metrics()).progress>=time);
      await page.evaluate(()=>document.exitFullscreen());
      await page.locator("#camera").selectOption("9");
      await stage.waitForFunction(()=>window.__kit.controls.c.cam===9);
      await shot("85-orbital");
      await page.locator("#camera").selectOption("0");
      await stage.waitForFunction(()=>window.__kit.post.flight.phase==="In the rings",null,{timeout:60000});
      await shot("83-impact");
      await stage.waitForFunction(()=>window.__kit.post.flight.phase==="Landed",null,{timeout:60000});
      await shot("84-landing");
      await stage.waitForFunction(()=>window.__kit.post.flight.destination==="Dawn");
      await page.locator("#drop").click();
      await stage.waitForFunction(()=>window.__kit.post.flight.phase==="Climb");
      assert.equal((await metrics()).drops,3);
      await shot("86-return");
    }else{
      const start=(await metrics()).frames;
      await stage.waitForFunction(n=>window.__kit.frames>=n+36,start);
      await shot(i+"2-"+id);
      await page.locator("#camera").selectOption(id==="all"?"2":"4");
      await stage.waitForFunction(n=>window.__kit.controls.c.cam===n,id==="all"?2:4);
      await shot(i+"3-"+id);
      await page.locator("#camera").selectOption("0");
    }
    console.log(id,await metrics());
    assert.equal(await page.locator("iframe").count(),1);
  }
  assert.deepEqual(errors,[]);
}

async function checkSet() {
  await page.goto(url+"films/");
  await page.locator("#liveSet").click();
  await ready("carrier-swarm");
  await page.waitForFunction(()=>document.querySelectorAll("#screen video").length===2&&
    [...document.querySelectorAll("#screen video")].every(v=>v.duration===12));
  assert.equal(await page.locator("#prepare").isEnabled(),true);
  const original=await page.locator("#mix").inputValue();
  await shot("01-studio");
  for(const mix of [0,20]){
    await page.locator("#mix").fill(String(mix));
    for(const [i,value] of [62,275,503,710,886].entries()){
      await page.locator("#seek").fill(String(value));
      await page.waitForFunction(t=>[...document.querySelectorAll("#screen video")].every(
        v=>v.readyState>=2&&!v.seeking&&Math.abs(v.currentTime-t)<.024),value*12/1000);
      await page.locator("#screen").screenshot({path:out+"/mix-"+mix+"-"+i+".png"});
    }
  }
  await page.locator("#mix").fill(original);
  execFileSync("magick",["montage",...[0,20].flatMap(mix=>[0,1,2,3,4].map(i=>out+"/mix-"+mix+"-"+i+".png")),
    "-tile","5x2","-geometry","480x270+2+2","-background","#171a20","-quality","97",out+"/mix.jpg"]);
  if(await page.locator('[data-do="program"]').count()&&
      (await page.locator('[data-do="program"]').innerText()).includes("Watch")){
    await action("program");
    await page.locator("#programFilm").evaluate(video=>video.play());
    await page.waitForFunction(()=>document.querySelector("#programFilm")?.currentTime>.2);
    await shot("02-recording");
    await action("close");
  }
  await action("prepare");
  await page.locator('[data-do="pack"]').waitFor();
  await shot("03-package");
  if(process.argv.includes("--pack-set")){
    await submit("pack");
    await waitDone();
    await page.locator('dialog[open] [data-do="verify"]').first().waitFor();
    await submit("verify");
    await waitDone();
    await shot("04-verified");
  }
  await action("close");
  await action("visuals");
  await page.locator("#sound:not([hidden])").waitFor();
  assert.deepEqual(errors,[]);
}

async function checkInput() {
  page.on("console",m=>{if(m.type()==="error")console.log("Browser",m.text().slice(0,300));});
  const uploaded=[];
  page.on("request",r=>{if(r.method()==="POST")uploaded.push(r.url());});
  const frame=()=>page.frames().find(f=>f.url().includes("/machines/live/"));
  const ready=async()=>{
    await page.locator("#drop:enabled").waitFor();
    await frame().waitForFunction(()=>window.__kit.frames>=5);
    assert.equal(await frame().evaluate(()=>window.__kit.backend),"webgpu");
  };
  if(sound)await page.addInitScript(()=>{
    const devices=navigator.mediaDevices;
    const open=devices.getUserMedia.bind(devices);
    devices.getUserMedia=async constraints=>{
      window.inputStream=await open(constraints);
      return window.inputStream;
    };
  });
  const flight=process.argv.includes("--flight");
  await page.goto(url+"films/?scene="+(flight?"all":"armillary")+"&live=1"+(magic?"&input=magic":""));
  await ready();
  if(magic){
    await page.locator("#signal[data-state=active]").waitFor();
    const response=await page.request.get(url+"films/Studio-input.magic");
    const project=resolve(out,"Studio input.magic");
    writeFileSync(project,await response.body());
    execFileSync("python3",["magic/magicproj.py","check",project],{stdio:"inherit"});
    const selections=await page.locator("#library a[data-id]").evaluateAll(els=>els.map(el=>el.dataset.id));
    for(const [i,key] of selections.entries()){
      await page.locator('[data-id="'+key+'"]').click();
      await ready();
      const traffic=await frame().evaluate(async()=>{
        const seen=new Set(),kit=window.__kit;
        const end=performance.now()+1700;
        while(performance.now()<end){
          seen.add(kit.controls.c.level);
          await new Promise(requestAnimationFrame);
        }
        return {levels:seen.size,beat:kit.controls.c.beat,error:kit.error};
      });
      console.log("Magic",key,traffic);
      assert.ok(traffic.levels>3&&!traffic.error);
      await shot("0"+i+"-magic-"+key);
    }
    await page.locator("#stopSound").click();
  }else{
    await page.locator("#listen").click();
    await page.locator("#signal[data-state=active]").waitFor();
    await frame().waitForFunction(()=>window.__kit.controls.c.bass>.32&&window.__kit.controls.c.beat>.18);
    await shot("01-input");
    await shot("02-input-phone",390,844);
    await page.setViewportSize({width:1440,height:960});
    await page.locator('[data-id="magnetar"]').click();
    await ready();
    assert.equal(await page.evaluate(()=>window.inputStream.active),true);
    await frame().waitForFunction(()=>window.__kit.controls.c.bass>.05);
    await page.locator("#build").press("End");
    await frame().waitForFunction(()=>window.__kit.controls.c.build===1);
    await page.locator("#follow").click();
    await frame().waitForFunction(()=>window.__kit.controls.c.build<.9);
    await page.locator("#stopSound").click();
    assert.equal(await page.evaluate(()=>window.inputStream.active),false);
    await frame().waitForFunction(()=>window.__kit.controls.c.bass===0&&window.__kit.controls.c.beat===0);
    await page.locator(flight?'[data-id="crossing"]':'[data-id="dawn_carrier"]').click();
    if(flight)await page.locator("#shuttle").click();
    await ready();
    await page.locator("#camera").selectOption("1");
    await page.locator("#file").setInputFiles(wav);
    await page.waitForFunction(()=>document.querySelector("audio")?.currentTime>1);
    await frame().waitForFunction(()=>window.__kit.controls.c.beat>.4);
    await shot("03-track");
    if(flight){
      await shot("03-track-laptop",1280,800);
      const bottom=await page.locator("#track audio").evaluate(el=>el.getBoundingClientRect().bottom);
      console.log("Audio transport bottom",bottom);
      assert.ok(bottom<=800);
      await page.setViewportSize({width:1440,height:960});
    }
    await frame().waitForFunction(()=>window.__kit.controls.c.build>.55);
    if(flight)assert.equal(await frame().evaluate(()=>window.__kit.post.flight.phase),"Ready");
    await shot("04-rise");
    await frame().waitForFunction(()=>window.__kit.controls.hitsTotal.drop>=1);
    await page.waitForFunction(()=>document.querySelector("audio").currentTime>15.2);
    if(flight)await frame().waitForFunction(()=>window.__kit.post.flight.phase==="Climb");
    await shot("05-release");
    const response=await frame().evaluate(()=>({
      ...window.__kit.controls.hitsTotal,build:window.__kit.controls.c.build,error:window.__kit.error
    }));
    console.log("Track response",response);
    assert.equal(response.drop,1);
    assert.ok(response.shock>1&&response.build<.15&&!response.error);
    await page.locator('[data-id="roche"]').click();
    await ready();
    await page.waitForFunction(()=>document.querySelector("audio").currentTime>17);
    await frame().waitForFunction(()=>window.__kit.controls.c.bass<.02);
    await shot("06-silence");
    await page.locator('[data-view="film"]').click();
    assert.equal(await page.locator("audio").count(),0);
    assert.equal(await page.locator("iframe").count(),0);
    assert.deepEqual(uploaded,[]);
  }
  assert.deepEqual(errors,[]);
}

async function checkLiveMachines() {
  page.on("console",msg=>{if(msg.type()==="error")console.log("Browser",msg.text().slice(0,500));});
  const keys=films?(await (await fetch(url+"films/entries.json")).json()).map(m=>m.id):["dawn","inertia","tide"];
  await page.goto(url+(films?"films/":"machines/"));
  await page.locator(films?'[data-view="live"]':"#live:visible").click();
  for(const [i,key] of keys.entries()){
    if(i)await page.locator((films?'[data-id="':'[data-key="')+key+'"]').click();
    await page.locator("#drop:enabled").waitFor();
    const stage=page.frames().find(f=>f.url().includes("/machines/live/"));
    assert.ok(stage);
    await stage.waitForFunction(()=>window.__kit.ready && window.__kit.frames>=6);
    const state=()=>stage.evaluate(()=>{
      const {backend,frames,controls,error}=window.__kit;
      return {backend,frames,cam:controls.c.cam,charge:controls.c.build,drops:controls.hitsTotal.drop,error};
    });
    const start=await state();
    assert.equal(start.backend,"webgpu");
    assert.equal(start.drops,0);
    await page.locator("#build").press("End");
    await stage.waitForFunction(n=>window.__kit.controls.c.build===1 && window.__kit.frames>=n+55,start.frames);
    await shot(i+"1-loaded");
    if(films&&!i){
      await shot("00-live-phone",320,740);
      const phone=await page.evaluate(()=>["build","camera"].map(id=>document.getElementById(id).clientWidth));
      assert.ok(phone[0]>=120&&phone[1]>=100,JSON.stringify(phone));
      console.log("Phone slider and camera widths",phone);
      await page.setViewportSize({width:1440,height:960});
    }
    const loaded=await state();
    await page.locator("#drop").click();
    await stage.waitForFunction(n=>window.__kit.controls.hitsTotal.drop===1 && window.__kit.frames>=n+22,loaded.frames);
    await shot(i+"2-drop");
    if(films)await page.locator("#camera").selectOption("2");
    else await page.locator('[data-view="close"]').click();
    await stage.waitForFunction(cam=>window.__kit.controls.c.cam===cam,films?2:1);
    await shot(i+"3-close");
    const end=await state();
    assert.equal(end.error,null);
    assert.equal(end.charge,0);
    assert.equal(end.drops,1);
    console.log(key,{start,loaded,end});
    if(films)await page.locator("#camera").selectOption("1");
    else await page.locator('[data-view="wide"]').click();
  }
  await page.locator(films?'[data-view="film"]':"#live").click();
  assert.equal(await page.locator("iframe").count(),0);
  assert.deepEqual(errors,[]);
}

async function checkMachines() {
  await page.goto(url);
  await page.locator('[data-do="machines"]').click();
  await page.locator(".entry").first().waitFor();
  const deck=page.locator("#left");
  const button=selector=>page.locator(selector).click();
  const paused=()=>page.waitForFunction(()=>Array.from(document.querySelectorAll(".screen:not([hidden]) video"))
    .every(v=>v.readyState>=2 && !v.seeking && v.paused && v.videoWidth===1280));
  await paused();
  await shot("01-overview",1440,960);
  await button("#feature");
  await page.waitForFunction(()=>document.querySelector("#mix").currentTime>.5);
  await page.locator("#mix").evaluate(v=>v.pause());
  assert.match(await page.locator("#mixInfo").innerText(),/60% The Sea Lock · 40% Inertia Keeper/);
  await shot("11-featured");
  await button("#closeProgram");
  for (const [name,w,h] of [["02-laptop",1280,800],["03-phone",390,844],["04-small",320,760]]) await shot(name,w,h);
  await page.setViewportSize({width:1440,height:960});
  for(const key of ["dawn","inertia","tide"]){
    await button('[data-key="'+key+'"]');
    for(const round of [1,2]){
      await button('[data-round="'+round+'"]');
      for(const view of ["wide","close"]){
        await button('[data-view="'+view+'"]');
        await paused();
        const file=await deck.getAttribute("src");
        assert.ok(file.endsWith("-"+round+"-"+view+".mp4"),file);
        await button('[data-time="6"]');
        await paused();
        await button("#play");
        await page.waitForFunction(()=>document.querySelector("#left").currentTime>6.25);
        await button("#play");
        assert.equal(await deck.evaluate(v=>v.duration),12);
      }
    }
    await button("#instant");
    await paused();
    await shot("05-"+key);
  }
  await button("#ratings");
  await shot("06-scores");
  await button("#dismiss");
  await button("#pick");
  await page.selectOption("#sort","pick");
  assert.equal(await page.locator(".entry").first().getAttribute("data-key"),"tide");
  await button("#before");
  await paused();
  await shot("07-rounds");
  await button('[data-time="2"]');
  await button("#play");
  await page.waitForFunction(()=>document.querySelector("#left").currentTime>2.65);
  await button("#play");
  await paused();
  const diff=await page.evaluate(()=>Math.abs(document.querySelector("#left").currentTime-document.querySelector("#right").currentTime));
  assert.ok(diff<1/30);
  await page.selectOption("#rightSelect","dawn/2");
  await button('[data-time="6"]');
  await paused();
  await shot("08-pair");
  await shot("09-pair-phone",390,844);
  await page.reload();
  await page.locator("#second:not([hidden])").waitFor();
  await paused();
  assert.equal(await page.locator("#rightSelect").inputValue(),"dawn/2");
  assert.equal(await page.locator(".entry .saved").count(),1);
  await page.setViewportSize({width:1440,height:960});
  if(await page.locator("#load").isVisible()){
    await button("#load");
    await ready("tide-dawn");
    await shot("10-duo");
    assert.match(await page.locator("#checks").innerText(), /The Sea Lock \+ Dawn Carrier/);
    assert.equal(await page.locator("#caption").innerText(),"The Sea Lock");
    if(await page.locator('[data-do="program"]').count()){
      await action("program");
      assert.match(await page.locator("#body").innerText(),/60% The Sea Lock · 40% Dawn Carrier/);
      await action("close");
    }
    await page.selectOption("#variant","inertia-tide");
    await ready("inertia-tide");
    assert.match(await page.locator("#checks").innerText(), /Inertia Keeper \+ The Sea Lock/);
  }
  await page.goto(url+"machines/?entry=tide&with=inertia%2F2&mix=1");
  await page.locator("#program[open]").waitFor();
  await button("#closeProgram");
  await button("#recorded");
  await page.locator("#program[open]").waitFor();
  assert.deepEqual(errors,[]);
  console.log("All 12 films played. Paused difference in seconds",diff);
}

try {
  if(process.argv.includes("--drive")){
    const base=process.env.BOSSI3DJ_STUDIO_TEST==="1"?"studio/local/check/work":"studio/local";
    const archive=base+"/native/Three Live.zip";
    const file="Three Live/Inside Dawn Carrier.html";
    writeFileSync(out+"/drive.html",execFileSync("unzip",["-p",archive,file]));
    await page.goto(pathToFileURL(out+"/drive.html").href);
    await page.locator("#collector").waitFor();
    await page.click("#pause");
    await page.click("#reset");
    await page.click("[data-phase='1']");
    await page.locator("#collector").fill("0");
    await page.waitForFunction(()=>document.querySelector("#collectorValue").textContent==="0%");
    await page.click("#pause");
    const field=id=>page.locator("#"+id+"Value").innerText().then(x=>parseInt(x,10));
    const charged=await field("pressure");
    await page.click("#fire");
    await page.click("#fire");
    assert.ok(charged-(await field("pressure"))>=48);
    await page.click("details summary");
    assert.match(await page.locator("#audit").innerText(),/error 0\.00000000/);
    await shot("01-discharge",1120,795);
    await page.click("#reset");
    await page.waitForFunction(()=>document.querySelector("#wheelValue").textContent!=="0%");
    await shot("02-model",1120,850);
    await shot("03-mobile",390,844);
    console.log("Two pulses, closed collector, model reset and balance verified.");
    assert.deepEqual(errors,[]);
  }else if(process.argv.includes("--native")){
    await open("three");
    await action("native");
    await shot("01-native",1280,800);
    if(process.argv.includes("--build")){
      await submit("prepareNative");
      await waitDone();
    }
    await page.locator('dialog[open] [data-do="openNative"]').waitFor();
    await shot("02-ready",1280,800);
    const event=page.waitForEvent("download");
    await page.locator(".nativeZip[download]").click();
    const zip=await event;
    assert.equal(zip.suggestedFilename(),"Three Live.zip");
    await zip.saveAs(out+"/Three Live.zip");
    execFileSync("unzip",["-tq",out+"/Three Live.zip"]);
    await shot("03-phone",390,844);
    await page.setViewportSize({width:1440,height:960});
    await page.goto(url+"films/");
    await page.locator("#native").waitFor();
    await page.waitForFunction(()=>{
      const movie=document.getElementById("movie");
      if(movie.readyState<2||movie.seeking||movie.currentTime===0)return false;
      const canvas=document.createElement("canvas");
      canvas.width=64;canvas.height=36;
      const context=canvas.getContext("2d");
      context.drawImage(movie,0,0,64,36);
      return context.getImageData(0,0,64,36).data.some((n,i)=>i%4!==3&&n>30);
    });
    await shot("04-films");
    await page.locator("#native").click();
    await page.locator('dialog[open] [data-do="openNative"]').waitFor();
    if(await page.locator("#programFilm").isVisible()){
      await page.locator("#programFilm").evaluate(v=>v.play());
      await page.waitForFunction(()=>document.getElementById("programFilm").currentTime>.35);
      await shot("05-rehearsal");
    }
    const map=await (await fetch(url+"native/OSC.txt")).text();
    assert.equal(map.split("\n").filter(s=>s.startsWith("/vj/")).length,83);
    await page.goto(url+"native/drive");
    await page.locator("#collector").waitFor();
    await page.click("#pause");
    await page.click("#fire");
    await shot("06-drive",1120,795);
    assert.deepEqual(errors,[]);
  }else if(process.argv.includes("--flight")&&liveMachines){
    await checkFlight();
  }else if(process.argv.includes("--set")){
    await checkSet();
  }else if(sound||magic){
    await checkInput();
  }else if(liveMachines){
    await checkLiveMachines();
  } else if(films){
    await checkFilms();
  } else if(process.argv.includes("--machines")){
    await checkMachines();
  } else if(process.argv.includes("--clips")){
    await open("robot");
    await action("browse");
    if(await page.locator('[data-do="missing"]').count()) {
      await submit("missing");
      await waitDone();
      await page.locator("#dialog:not([open])").waitFor({state:"attached"});
      await open("robot");
      await action("browse");
    }
    const data=await (await fetch(url+"api/show?id=robot")).json();
    assert.equal(data.shots.filter(s=>s.matched).length,data.shots.length);
    assert.equal(await page.locator(".shotGrid img").count(),data.shots.length);
    await page.waitForFunction(()=>Array.from(document.querySelectorAll(".shotGrid img")).slice(0,12).every(i=>i.naturalWidth));
    await shot("23-clips");
    await page.locator("#filter").fill("idle guard");
    await page.locator('.shotGrid button:visible').first().click();
    await action("play");
    await page.waitForFunction(()=>document.querySelector("#screen video").currentTime>0.5);
    await action("play");
    await shot("24-idle");
    assert.deepEqual(errors,[]);
  } else if(process.argv.includes("--guide")){
    await page.goto(pathToFileURL(resolve(out,"index.html")).href);
    await shot("22-guide",1440,1024);
  } else if(process.argv.includes("--borg-live")){
    const local="http://127.0.0.1:19473/";
    const snapshot=async()=>await (await fetch(local+"api/state")).json();
    const before=await snapshot();
    assert.equal(before.scene,"SYNTH-BORG");
    assert.equal(before.osc.port,19472);
    await page.goto(local);
    await page.waitForFunction(()=>document.querySelector("#preview").naturalWidth>0);
    assert.equal(await page.locator("#camera-bank button").count(),10);
    await page.locator("#camera-bank button").nth(1).click();
    await page.waitForFunction(()=>document.querySelector("#camera-name").textContent==="Orbit");
    const orbit=await page.locator("#preview").getAttribute("src");
    await page.locator("#camera-bank button").nth(3).click();
    await page.waitForFunction(()=>document.querySelector("#camera-name").textContent==="Night Exchange");
    assert.notEqual(await page.locator("#preview").getAttribute("src"),orbit);
    await shot("01-exchange");
    await page.locator("#rider-input").fill("5");
    await page.locator("#follow").click();
    await page.waitForFunction(()=>document.querySelector("#camera-name").textContent==="Ride");
    await page.locator("#main-pads button").first().click();
    await page.locator("#main-pads button").last().click();
    await page.waitForFunction(()=>+document.querySelector("#disruption-meter").value>0);
    const now=await snapshot();
    assert.equal(now.values.vj_rider,5);
    assert.ok(now.city.closures>0);
    assert.ok(now.syphon.frames>before.syphon.frames);
    assert.ok(now.city.totals.signal>=(before.city.totals.signal??0)+2);
    const causes=now.events.filter(e=>e.kind==="signal").map(e=>e.payload.cause);
    assert.ok(causes.includes("signal") && causes.includes("diversion"));
    await shot("02-ride");
    await shot("03-phone",390,844);
    await page.evaluate(async()=>fetch("/api/defaults",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"}));
    console.log("Live map, Rider, Signal, Disrupt, Syphon and mobile passed");
    assert.deepEqual(errors,[]);
  } else if(process.argv.includes("--borg")){
    await checkBorg();
  } else if(process.argv.includes("--island")){
    assert.equal(new URL(url).port,"18771","Use a separate release checkout for this check");
    await page.goto(url);
    await ready("island");
    await submit("build");
    await waitDone();
    await page.locator("#prepare:enabled").waitFor();
    await shot("01-island");
    await action("prepare");
    await submit("pack");
    await waitDone();
    await page.locator('dialog[open] [data-do="verify"]').first().waitFor();
    await shot("02-folder");
    await submit("verify");
    await waitDone();
    await page.locator("dialog[open]").waitFor();
    await action("close");
    await page.locator("#variant").selectOption("synth");
    await ready("synth");
    await shot("03-missing-maps");
    assert.equal(await page.locator("#toast").isVisible(),false);
    assert.match(await page.locator("#readiness").innerText(), /starmap_2020_8k/);
    assert.equal(await page.locator("#prepare").isDisabled(),true);
    assert.deepEqual(errors,[]);
  } else {
    await checkThree();
  }
  console.log("Browser workflow passed.");
} finally {
  if(errors.length) console.log("Page errors",errors);
  await browser.close();
  const inputs=readdirSync(out).filter(n=>/^\d+.*\.png$/.test(n)).sort().map(n=>resolve(out,n));
  if(inputs.length) execFileSync("magick",["montage",...inputs,"-geometry","480x480+3+3","-tile","3x","-background","#333333",out+"/sheet.jpg"]);
}
