"use strict";
const $ = (id) => document.getElementById(id);
const paths = {
  grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  box: "M12 2 2.5 7v10L12 22l9.5-5V7L12 2Zm0 20V12M2.5 7l9.5 5 9.5-5M7 4.6l9.5 5.1v4.2",
  pulse: "M2 12h5l3-9 4 18 3-9h5",
  menu: "M3 6h18M3 12h18M3 18h18",
  down: "m5 9 7 7 7-7", right: "m10 5 7 7-7 7", arrow:"M4 12h16m-6-6 6 6-6 6",
  refresh: "M20.5 10A8.6 8.6 0 0 0 6 6L3.5 9M3.5 4v5H9M3.5 14A8.6 8.6 0 0 0 18 18l2.5-3m0 5v-5H15",
  rebuild: "M21 11a9 9 0 1 1-3.1-5.8L21 8m0-5v5h-5M8 15l4-4 4 4M12 11v7",
  play: "M6 3.8v16.4L20 12z", pause: "M6 4h4v16H6zM14 4h4v16h-4z",
  full: "M8 3H3v5M16 3h5v5M8 21H3v-5M16 21h5v-5",
  close: "m6 6 12 12M18 6 6 18",
  check: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Zm-13 0 2.5 2.5L16 9",
  wait: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 7v5l3 2",
  alert: "M10 4a2.3 2.3 0 0 1 4 0l8 14a2 2 0 0 1-2 3H4a2 2 0 0 1-2-3L10 4ZM12 9v4m0 4h.01",
  video: "M4 4h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Zm6 4v8l6-4z",
  screen: "M3 4h18v13H3zM7 21h10m-5-4v4",
  file: "M5 2h9l5 5v15H5zM14 2v6h5m-10 4h6m-6 4h4",
  layers: "M12 2 2 7l10 5 10-5-10-5ZM2 12l10 5 10-5M2 17l10 5 10-5",
  chip: "M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3",
  folder: "M2 6a2 2 0 0 1 2-2h5l2.5 3H20a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6Z",
  info: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 11v5m0-9v.2",
  compare: "M3 4h18v16H3zM12 2v20m-4-12-2 2 2 2m8-4 2 2-2 2",
  sliders: "M4 6h4m4 0h8M4 12h10m4 0h2M4 18h2m4 0h10M8 4h4v4H8zM14 10h4v4h-4zM6 16h4v4H6z",
};
const icon = (name, cls="") => `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name]}" ${["play","pause"].includes(name)?'style="fill:currentColor"':""}/></svg>`;
document.querySelectorAll("[data-icon]").forEach(el => el.outerHTML = icon(el.dataset.icon));
const esc = (str) => String(str ?? "").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const option = (id, text, selected) => `<option value="${esc(id)}" ${selected?"selected":""}>${esc(text)}</option>`;
const btn = (act, label, sym="", cls="", attr="") => `<button data-do="${act}" class="${cls}" ${attr}>${sym ? icon(sym) : ""}${esc(label)}</button>`;
const time = n => [Math.floor(n/60),Math.floor(n%60)].map(v=>String(v).padStart(2,"0")).join(":");
const date = t => new Date(t).toLocaleString(undefined,{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"});
let library, show, folders = [], active = 0, mix = 0, plate = 0, comparing = false, tab = "components";
let job = {}, lastJob = 0, toastTimer, playing = false, openDialog = "", requestID = 0, cityTimer;
const slot = () => show.shots[active];
const editable = () => show.group === "three";
const modified = () => editable() && mix !== (show.build.mix || 0);
const busy = () => job.state === "running";

async function api(path, data) {
  const res = await fetch("/api/" + path, data ? {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)} : {});
  const body = await res.json();
  if (!res.ok) throw new Error(body.error || res.statusText);
  return body;
}
function toast(msg) {
  clearTimeout(toastTimer);
  $("toast").textContent = msg;
  $("toast").hidden = false;
  toastTimer = setTimeout(()=> $("toast").hidden = true, 5000);
}
function modal(id, title, content, buttons="", wide=false) {
  openDialog = id;
  $("dialogTitle").textContent = title;
  $("body").innerHTML = content;
  $("foot").innerHTML = buttons;
  $("dialog").classList.toggle("wide",wide);
  if (!$("dialog").open) $("dialog").showModal();
  $("dialog").scrollTop = 0;
}
function error(err) {
  modal("error","Check failed",`<div class="notice">${icon("alert","warn")}${esc(err.message)}</div>`,btn("close","Close"));
}
function nav() {
  $("native").hidden=!library.native;
  $("projects").innerHTML = library.groups.map((g,i) => {
    const art=show?.id==="borg" && g.id==="synth" && show.art ? show.art : g.art;
    return (i===0 ? '<div class="eyebrow">Projects</div>' : i===6 ? '<div class="eyebrow">Studies</div>' : "") +
      `<button class="${show?.group===g.id?"selected":""}" data-do="switch" data-group="${g.id}" ${show?.group===g.id?'aria-current="page"':""}>
        <span class="thumb">${art?`<img src="${esc(art)}" alt="">`:icon(g.id==="edm"?"pulse":"layers")}</span>${esc(g.title)}</button>`;
  }).join("");
  $("folderCount").textContent = folders.length || "";
}
async function select(key, keep=false) {
  const here = ++requestID;
  clearTimeout(cityTimer);
  const prev = keep && show?.id===key;
  if (!prev) {
    clearTimeout(toastTimer);
    $("toast").hidden=true;
    $("banner").hidden=true;
    playing = false;
    $("screen").innerHTML = "";
    $("content").hidden = true;
    $("loading").hidden = false;
    $("loading").textContent = "Checking the project…";
    const group = library.groups.find(g=>g.variants.some(v=>v.id===key));
    if (group) $("title").textContent = group.title;
    $("variantWrap").hidden = true;
    $("meta").innerHTML = "";
    $("prepare").disabled = true;
  }
  const result = await api("show?id="+encodeURIComponent(key));
  if (here !== requestID) return;
  show = result;
  if (!prev) { active=0; plate=0; tab="components"; }
  if (active >= show.shots.length) active=0;
  mix = show.build.mix || 0;
  if (show.group==="three") active=mix>50?1:0;
  comparing = false;
  $("loading").hidden = true;
  $("content").hidden = false;
  const group = library.groups.find(g=>g.id===show.group);
  $("variant").innerHTML = group.variants.map(v=>option(v.id,v.name,v.id===key)).join("");
  $("variantWrap").hidden = group.variants.length < 2;
  $("title").textContent=show.title;
  document.title = show.title + " · bossi3dj";
  const [size,fps] = (show.summary.render || "").split("@");
  $("meta").innerHTML = [show.id==="borg" ? "Live Blender 5.3" : "", show.file.split("/").pop(), size?.replace("x"," × "), fps && fps+" fps"].filter(Boolean).map(esc).join('<span class="dot"></span>');
  const refresh=document.querySelector('[data-do="refresh"]');
  refresh.title=show.id==="borg"?"Refresh source files":"Check files again";
  refresh.setAttribute("aria-label",refresh.title);
  sessionStorage.setItem("project-"+show.group, key);
  window.history.replaceState(null,"","#"+key);
  nav();
  paintPreview();
  paintChecks();
  paintRows();
  paintJob();
  if (key==="borg") cityTimer=setTimeout(pollCityPage,3000);
}

function paintCityPage() {
  const field=$("city-page");
  if (!field) return;
  field.innerHTML=show.cityPage ? `<a class="programButton city-controller" href="${esc(show.cityPage)}" target="_blank" rel="noopener">${icon("pulse")}Open live controller${icon("arrow")}</a>` :
    '<span class="dim city-standby">Controller waits for Blender</span>';
}

async function pollCityPage() {
  const here=requestID;
  try {
    if (!document.hidden) {
      const {cityPage}=await api("borg/status");
      if (here!==requestID || show.id!=="borg") return;
      if (show.cityPage!==cityPage) {show.cityPage=cityPage;paintCityPage();}
    }
  } catch { /* Retry on the next poll. */ }
  if (here===requestID && show.id==="borg") cityTimer=setTimeout(pollCityPage,3000);
}

function playerText() {
  const s = slot();
  const blend = editable() && mix>0 && mix<100 && !comparing;
  const videos = document.querySelectorAll("#screen video");
  const valid = blend ? show.shots.every(shot=>shot.matched) : s?.matched;
  const blendSource=show.shots.some(x=>x.source==="Film")?"Mix preview · Films":"Mix preview · OSC replay";
  const source = comparing ? "Before / After" : blend ? blendSource : s?.source || (show.group==="edm"?"Audio analysis":"Unavailable");
  $("source").innerHTML = `<span class="tag">${icon("video")}${esc(source)}</span>` +
    (s?.versions.length && !valid && !comparing ? '<span class="tag warn">Reference only</span>' : "");
  $("caption").textContent = comparing ? "Previous / Current" : blend ? show.shots.map(x=>x.name).join(" + ") : s?.name || show.title;
  $("detail").textContent = blend ? "SceneMix " + (mix/100).toFixed(2) :
    [s?.detail, show.group==="robot" && s?.versions[0]?.name].filter(Boolean).join(" · ");
  if (editable() && !comparing) {
    const b = $("layer1");
    if (b) b.style.opacity=mix/100;
    document.querySelectorAll(".tile").forEach((el,i)=>el.dataset.selected=String(i===active));
  }
  $("play").disabled = $("seek").disabled = !videos.length;
  $("play").innerHTML=icon(playing?"pause":"play");
  $("play").setAttribute("aria-label",playing?"Pause preview":"Play preview");
}
function paintPreview() {
  playing=false;
  const s=slot();
  const layers = comparing ? [s.versions[1],s.versions[0]] : (editable()?show.shots:[s]).filter(Boolean).map(shot =>
      shot.versions[0] || {poster:shot.art});
  $("screen").innerHTML = layers.map((layer,i) => {
    const id = `id="layer${i}"`;
    const style = comparing && i===1 ? 'style="clip-path:inset(0 0 0 50%)"' : "";
    if (layer.video) return `<video ${id} ${style} src="${layer.video}" poster="${layer.poster||""}" muted playsinline loop preload="metadata"></video>`;
    if (layer.poster) return `<img ${id} ${style} src="${layer.poster}" alt="${esc(s?.name)}">`;
    const empty=show.id==="borg" ? `${icon("video")}<strong>No live recording</strong><p>${show.current?"Record the current build to review the Syphon output.":"Build SYNTH-BORG to record the Syphon output."}</p>` :
      s?.source==="Render a Clip preview" ? "Select Render preview to see this Clip." : "No preview. Rebuild the project and render a preview.";
    return `<div ${id} class="still">${empty}</div>`;
  }).join("") || (show.group==="edm" ?
    `<div class="still">${icon("pulse")}${show.summary.globals||0} Magic Globals · Audio analysis only</div>` :
    '<div class="still">This checkout has no preview for the selected project.</div>');
  const videos=Array.from($("screen").querySelectorAll("video"));
  $("player").classList.toggle("noVideo", !videos.length);
  $("player").classList.toggle("borg-preview",show.id==="borg");
  $("length").textContent=$("time").textContent="00:00";
  $("seek").value=0;
  $("seek").style.setProperty("--pos","0%");
  if (videos.length) {
    const master=videos[0];
    master.onloadedmetadata=()=> {$("length").textContent=time(master.duration);};
    master.ontimeupdate=()=>{
      if (!master.duration || !master.isConnected) return;
      const t=master.currentTime;
      $("time").textContent=time(t);
      $("seek").value=1000*t/master.duration;
      $("seek").style.setProperty("--pos",t*100/master.duration+"%");
      for (const v of videos.slice(1)) {
        if (playing && v.duration && Math.abs(v.currentTime - t%v.duration)>0.12) v.currentTime = t % v.duration;
      }
    };
    master.onerror=()=>{if(master.isConnected)toast("Cannot play the file. Render this preview again.");};
  }
  selector();
  playerText();
}
function selector() {
  const s=slot();
  const el=$("selector");
  el.innerHTML="";
  if (!s) return;
  if (comparing) {
    el.innerHTML=`<div class="options">${btn("compare","Close comparison","close")}<label for="wipe">Split</label><input type="range" id="wipe" style="flex:1" value="50" aria-label="Compare versions"></div>`;
    $("wipe").oninput=e=>{
      $("layer1").style.clipPath=`inset(0 0 0 ${e.target.value}%)`;
      e.target.style.setProperty("--pos",e.target.value+"%");
    };
  } else if (editable() && show.shots.length===2) {
    const tile = (shot,i) => `<button class="tile" data-do="tile" data-i="${i}" data-selected="${active===i}">
      ${(shot.versions[0]?.poster || shot.art)?`<img alt="" src="${shot.versions[0]?.poster || shot.art}">`:icon("layers")}
      <span><small>Scene ${i?"B":"A"}</small>${esc(shot.name)}</span></button>`;
    el.innerHTML=`<div class="deckBar">${tile(show.shots[0],0)}<div class="mix"><label for="mix">Opening mix</label>
    <input id="mix" type="range" min="0" max="100" value="${mix}"><output id="mixValue" for="mix"></output></div>${tile(show.shots[1],1)}</div>`;
    $("mix").oninput=e=>updateMix(+e.target.value);
    mixLabel();
  } else if (show.id==="borg" && show.shots.length>1) {
    el.innerHTML=`<div class="borg-gallery" role="group" aria-label="SYNTH-BORG preview views">${show.shots.map((shot,i)=>
      `<button class="tile" data-do="borgShot" data-i="${i}" data-selected="${i===active}" aria-pressed="${i===active}">
        <img src="${esc(shot.art)}" alt=""><span>${esc(shot.name)}</span></button>`).join("")}</div>`;
  } else if (show.shots.length>1) {
    const clip=show.group==="robot";
    el.innerHTML=`<div class="options"><div class="picker"><select id="shot" aria-label="Preview selection">${show.shots.map((r,i)=>option(i,r.name+" · "+r.detail,i===active)).join("")}</select>${icon("down")}</div>` +
      (clip?`<div class="picker"><select id="plate" aria-label="Backdrop">${[0,1,2].map(i=>option(i,"Backdrop "+(i+1),plate===i)).join("")}</select>${icon("down")}</div>`:"") +
      btn("browse",clip?"Clips":"Browse","grid")+"</div>";
    $("shot").onchange=e=>choose(+e.target.value);
    if (clip) $("plate").onchange=e=>{plate=+e.target.value;paintRows();};
  }
}
function choose(index) {
  active=index;
  comparing=false;
  if (show.group==="robot") plate=Number(slot()?.versions[0]?.name?.slice(-1) || 1)-1;
  paintPreview();
  paintRows();
}
function mixLabel() {
  if (!$("mix")) return;
  $("mix").value=mix;
  $("mix").style.setProperty("--pos",mix+"%");
  $("mixValue").innerHTML=`<span>${100-mix}%</span><span>${mix}%</span>`;
}
function updateMix(n) {
  mix=n;
  active=n>50?1:0;
  mixLabel();
  playerText();
  paintChecks();
  paintRows();
}
async function play() {
  const videos=Array.from($("screen").querySelectorAll("video"));
  if (!videos.length) return;
  if (playing) {videos.forEach(v=>v.pause()); playing=false;}
  else {
    try {await Promise.all(videos.map(v=>v.play())); playing=true;}
    catch {videos.forEach(v=>v.pause()); toast("Cannot play this preview.");}
  }
  playerText();
}
$("seek").oninput=e=>{
  for(const v of $("screen").querySelectorAll("video")) if (v.duration) v.currentTime=v.duration*e.target.value/1000;
};
$("screen").onclick=play;
$("variant").onchange=e=>select(e.target.value).catch(error);


function paintChecks() {
  const p=show;
  const dirty=modified() || p.changed.length;
  const ready=p.current && !dirty && !p.limit;
  const blocked=p.issueCount>0;
  const problem = p.problems[0] || "";
  const fix = problem.startsWith("Missing ") ? "Restore "+problem.slice(8)+" in the project folder. Then check the files again." :
      problem.startsWith("Check ") ? problem+". Select Rebuild project." : problem;
  const reason=blocked ? fix : p.limit || (modified() ? "Rebuild to save the new opening mix." :
      p.changed.length ? "Rebuild changed inputs. See Changes below." : ready ?
      `${p.fileCount.toLocaleString()} files checked. Verify playback on the show Mac.` : "Build the project to check its files.");
  const state=blocked?"Blocked":p.limit?"Local only":ready?"Ready to prepare":dirty?"Rebuild needed":"Build needed";
  const tone=blocked?"bad":ready?"good":"warn";
  $("readiness").innerHTML=`<div class="row"><span class="eyebrow">Soundcheck</span><span class="version">${p.build.version||""}</span></div>
    <div class="state">${icon(ready?"check":blocked?"alert":"wait",tone)}<h2>${state}</h2></div><p>${esc(reason)}</p>`;
  const check=(title,detail,ok)=>`<div class="check">${icon(ok?"check":"wait",ok?"good":"dim")}<div><strong>${title}</strong><small>${esc(detail)}</small></div></div>`;
  const info=p.summary;
  const titles = {
    robot:["Clip Library",p.shots.length+" Clips · "+p.shots.filter(c=>c.quality==="high").length+" at high quality"],
    orchard:["Shader files",(p.components["Shader files"]?.count||0)+" files including textures"],
    swift:["Shader files",p.shots.length+" shaders and masks"],
    synth:["Blender",p.variant+" · CAM_OUT"],godot:["Godot","Colossus Scene"]
  };
  const output=info.syphon?.on ? info.syphon.name : "Syphon output off";
  let list=check("Magic project",info.scenes?[info.scenes.length+" scenes",info.osc_senders?info.osc_senders+" OSC senders":output].join(" · "):"No saved project",p.current&&!modified());
  if (editable()) {
    if(p.id==="carrier-swarm"){
      list+=`<div class="check">${icon("layers","dim")}<div><strong>Live set</strong><small>Scene A flies through Swarm. Scene B starts with Armillary and changes on each Drop.</small></div></div>`;
      list+=btn("visuals","Open live visuals","play","programButton");
    }
    list+=check("Scene host",p.shots.map(x=>x.name).join(" + ") || "Sources unavailable",p.current);
    list+=check("Preview captures",p.shots.length && p.shots.every(s=>s.matched)?"Both scenes · Test signal":"Render current scenes to review",p.shots.length===2 && p.shots.every(s=>s.matched));
    if (p.program || ((p.id==="synthetic" || p.pair) && p.current)) {
      list+=btn("program",p.program?"Watch Magic recording":"Test mix in Magic","video","programButton");
    }
  } else if (titles[p.group]) {
    list+=check(...titles[p.group],p.current && !p.limit);
  }
  if (p.id==="borg") {
    const review=p.review;
    list+=check("Syphon recording",review?.matched ? "Verified for this build" : review ? "Reference recording · "+review.version : "Record a preview after building",Boolean(review?.matched));
    if (review) {
      const fields=[["frames","Frames"],["seconds","Seconds"],["osc_packets","OSC packets"],["vehicles","Vehicles"],
        ["arrivals","Arrivals"],["waves","Waves"],["closures","Closures"],["dropped","Dropped frames"]];
      const stats=fields.filter(([key])=>Number.isFinite(review.stats[key])).map(([key,label])=>
        `<div><dt>${label}</dt><dd>${review.stats[key].toLocaleString(undefined,{maximumFractionDigits:1})}</dd></div>`);
      if (stats.length) list+=`<dl class="borg-stats" aria-label="Recording statistics">${stats.join("")}</dl>`;
    }
    list+='<div id="city-page"></div>';
  }
  list+=`<div class="check">${icon("screen","dim")}<div><strong>Show Mac</strong><small>${esc(p.needs.join(" · "))}</small></div></div>`;
  $("checks").innerHTML=list;
  if (p.id==="borg") paintCityPage();
  const rehearsed=p.rehearsal;
  const matched=rehearsed && ready && !p.delta.length;
  $("rehearsal").innerHTML=`<div class="row" style="gap:8px">${icon(matched?"check":"wait",matched?"good":"warn")}<strong>${matched?"Rehearsal confirmed":rehearsed?"Rehearsal out of date":"No rehearsal saved"}</strong></div>` +
    (rehearsed?`<p>${esc(date(rehearsed.when))} · ${esc(rehearsed.version)}</p>`:"")+
    btn("archive","Show folders","arrow","link");
  $("prepare").disabled=!ready || busy();
  $("prepare").title=ready?"Prepare a new folder":reason;
  $("build").hidden=!p.recipe;
  $("build").innerHTML=icon("rebuild")+(p.build.version?(modified()?"Rebuild with mix":"Rebuild project"):"Build project");
  $("build").disabled=busy();
  $("build").title=p.id==="borg"?"Create and verify the local show build":"";
}
function paintRows() {
  const p=show,s=slot(), rows=Object.entries(p.components);
  const delta = [...new Set([...p.changed,...p.delta,...(modified()?["Opening mix"]:[])])];
  const graph=p.graph || [];
  $("tabs").innerHTML=[["components","Components",rows.length],["changes","Changes",delta.length+p.issueCount+graph.length]].map(([id,label,n])=>
    `<button class="link ${tab===id?"active":""}" data-do="tab" data-tab="${id}">${label} <span class="count">${n}</span></button>`).join("");
  const canPreview=p.recipe && (editable() || p.id==="borg" || p.id==="robot" || p.id.startsWith("orchard7"));
  $("preview").hidden=!s || !canPreview;
  $("preview").disabled=busy() || ((editable() || p.id==="borg") && !p.current);
  $("preview").innerHTML=icon("video")+(p.id==="borg"?(p.review?"Rerender preview":"Record preview"):editable()?"Render previews":"Render preview");
  $("preview").title=p.id==="borg"?"Record the Syphon output from this build":"";
  if (tab==="changes") {
    const recent=p.rehearsal?`Compared with rehearsal ${esc(p.rehearsal.version)}.`:"No rehearsal saved. Changes are relative to the last build.";
    $("components").innerHTML=`<div class="notice">${icon("info")}<div><strong>${recent}</strong>
      ${p.problems.map(msg=>`<p class="bad">${esc(msg)}</p>`).join("")}
      ${delta.map(d=>`<p>${esc(d)} · ${p.changed.includes(d)||d==="Opening mix"&&modified()?"Rebuild needed":"Rehearse this version"}</p>`).join("")}
      ${!delta.length&&!p.issueCount?`<p>${p.build.version?"No input changes detected.":"Build to save the first comparison."}</p>`:""}
      ${graph.length?`<p><strong>Build differences from ${esc(p.build.project)}</strong></p>`+
        graph.map(field=>`<p><code>${esc(field)}</code></p>`).join(""):""}</div></div>`;
    return;
  }
  const icons={"Magic project":"file","Scene kit":"layers","Scene host":"chip",Launcher:"box",
    "Clip Library":"video","Shader files":"layers","Backdrop plates":"layers"};
  const detail={"Magic project":p.file.split("/").pop(),"Scene kit":"WebGPU · OSC contract","Scene host":"three-host · Syphon",
                Launcher:"Start Show.app","Clip Library":p.shots.length+" Clips"};
  if(editable()) for(const shot of p.shots) detail[shot.name]=shot.detail;
  let html=`<div class="fileRow head eyebrow"><span>Name</span><span class="meta">Source</span><span>Status</span><span></span></div>`;
  if (p.group==="robot" && s) {
    const plateChanged=s.versions.length && s.versions[0].name!=="Backdrop "+(plate+1);
    html+=`<div class="item" style="padding:14px 18px"><div><strong>${esc(s.name)} · ${esc(s.detail)}</strong>
      <small>${s.frames} frames · ${s.quality} quality · ${plateChanged?"Render preview for Backdrop "+(plate+1):s.solo?"Solo Move":"Exchange · Blender only"}</small></div>` +
      (s.solo && p.recipe?btn("render","Rerender Clip","rebuild","",busy()?"disabled":""):"")+"</div>";
  }
  if (s?.versions.length>1) html+=`<div class="item" style="padding:12px 18px"><div>${esc(s.name)}
       <small>Previous and current renders</small></div>${btn("compare",comparing?"Close comparison":"Compare","compare")}</div>`;
  html+=rows.map(([label,row])=>{
    const changed=p.changed.includes(label) || (label==="Magic project" && modified());
    const state=changed?"Rebuild":p.current?"Current":p.problems.length?"Check":"Source";
    return `<div class="fileRow"><div class="label">${icon(icons[label]||"layers")}<strong>${esc(label)}</strong></div>
      <div class="meta">${esc(detail[label]||row.count+" files")}</div>
      <span class="status ${state==="Current"?"good":state==="Source"?"dim":"warn"}">${state}</span>
      ${btn("component","","right","icon",`aria-label="Inspect ${esc(label)}" data-label="${esc(label)}"`)}</div>`;
  }).join("");
  $("components").innerHTML=html;
}
function showComponent(label) {
  const row=show.components[label];
  const mp=label==="Magic project";
  const msg=mp?show.file:label==="Scene kit"?"three/kit":label==="Scene host"?"three/host":label==="Launcher"?"studio/Show.swift":
    show.shots.find(s=>s.name===label)?.id||label;
  const details = mp ? `<div class="note"><strong>Scenes</strong><p>${esc((show.summary.scenes||[]).map(r=>r.name).join(" · "))}</p></div>`:"";
  modal("component",label,`<p><code>${esc(msg)}</code></p><p>${row.count} source files</p><p><small>Source SHA-256</small><code>${esc(row.hash)}</code></p>${details}`,
    (mp?btn("project","Show source","folder"):"")+(show.build.version?btn("buildFolder","Show build","folder"):""));
}


function mapDialog() {
  let last="";
  const rows=library.tools.map(([group,name,path,desc,exists],i)=>{
    const sub=last!==group?`<span class="eyebrow">${esc(group)}</span>`:"";
    last=group;
    return sub+`<div class="item"><div><strong>${esc(name)}</strong> <code class="dim">${esc(path)}</code><small>${esc(desc)}</small></div>
      ${exists?btn("tool","","folder","icon",`data-i="${i}" aria-label="Reveal ${esc(name)}"`):"Unavailable"}</div>`;
  }).join("");
  modal("map","Project map",rows,"",true);
}
async function archiveDialog() {
  folders = await api("shows");
  nav();
  const list=folders.map((f,i)=>{
    const attrs=`data-i="${i}"`;
    const tested=f.report.passed;
    return `<div class="item"><div><strong>${esc(f.title===f.variant?f.title:f.title+" · "+f.variant)}</strong>
      <small>${esc(date(f.created))} · ${esc(f.version)} · ${f.files.toLocaleString()} files</small>
      <small class="${tested?"good":tested===false?"bad":"dim"}">${tested?"Verified "+date(f.report.when):tested===false?esc(f.report.reason):"Checked at preparation"}</small></div>
      ${f.download?`<a class="nativeZip archiveZip" download href="${esc(f.download)}">Download ZIP</a>`:""}
      ${btn("folder","Reveal","folder","",attrs)}${btn("verify","Verify","","",attrs+(busy()?" disabled":""))}
      ${btn("start","Open show","","",attrs+(busy()||tested===false?" disabled":""))}
      ${btn("rehearse","Log rehearsal","","",attrs+(busy()||tested===false?" disabled":""))}</div>`;
  }).join("");
  modal("archive","Show folders",`<p>Copy the entire folder to the show Mac. Open <strong>Start Show.app</strong> there. Keep the previous folder until the rehearsal passes.</p>
    ${list||'<div class="note">No shows prepared yet. Build a project and select PREPARE SHOW.</div>'}`,"",true);
}
function prepareDialog() {
  const p=show;
  const links = p.id==="borg"?"Night Exchange, Blender runtime, live controller and OSC contract. Show Studio also saves a ZIP.":
    p.group==="three"?p.shots.map(x=>x.name).join(", ")+", three-host, Syphon and the OSC contract":
    p.group==="robot"?"Beauty and Shadow Passes with Backdrop plates. The Blender Live World is separate.":
    p.group==="synth"?p.variant+" scene, textures, Blender runtime and OSC controls.":"Shaders and their imported assets";
  modal("prepare","Prepare "+p.title,`<p>Create a new folder for build <code>${esc(p.build.version)}</code>. Existing shows stay in place.</p>
    <div class="note"><div class="row">${icon("file")}<strong>${esc(p.build.project)}</strong></div><p>${esc(links)}</p>
      <p>Start Show.app · ${p.fileCount.toLocaleString()} files to verify</p></div>
    ${p.graph?.length?`<p class="warn">Changed Magic settings: ${p.graph.map(esc).join(", ")}</p>`:""}
    <span class="eyebrow">Required on the show Mac</span><p>${esc(p.needs.join(" · "))}</p>
    <p class="dim">Check the final mix in Magic before you perform.</p>`,
    btn("close","Cancel")+btn("pack","Create folder","box","primary"));
}
function browse() {
  const clip=show.group==="robot";
  const entries=show.shots.map((s,i)=>{
    const art=s.versions[0]?.poster||s.art;
    return `<button data-do="choose" data-i="${i}">${art?`<img loading="lazy" src="${art}" alt="">`:""}
      <strong>${esc(s.name)}</strong><small>${esc(s.detail)}${clip?" · "+s.quality:""}</small></button>`;
  }).join("");
  const missing=clip?show.shots.filter(r=>!r.matched).length:0;
  const render=missing && show.recipe ? btn("missing","Render "+missing+" missing previews","video","",busy()?"disabled":""):"";
  modal("browse",show.title,`<input type="search" placeholder="Filter ${show.shots.length} items" aria-label="Filter" id="filter"><div class="shotGrid">${entries}</div>`,render,true);
  $("filter").oninput=e=>document.querySelectorAll(".shotGrid button").forEach(b=>{
    b.hidden=!b.textContent.toLowerCase().includes(e.target.value.toLowerCase());
  });
  $("filter").focus();
}
function programDialog() {
  const proof=show.program;
  const trial=show.id==="synthetic";
  const canRecord=show.current && !modified() && (show.pair || (trial && mix>1 && mix<99)) && !busy();
  const [a,b]=show.shots.map(shot=>esc(shot.name));
  if (playing) play();
  const note=proof?`<video id="programFilm" src="${proof.video}" poster="${proof.poster}" controls muted playsinline></video>
    <div class="item"><div><strong>Synthetic audio · ${100-proof.mix}% ${a} · ${proof.mix}% ${b}</strong>
    <small>Recorded from Magic on test ports · Build ${esc(proof.version)}</small></div></div>
    <p>${proof.messages[0].toLocaleString()} OSC messages to ${a} and ${proof.messages[1].toLocaleString()} to ${b}.
    The picture changed in ${proof.changes} of ${proof.samples-1} sample pairs.</p>
    ${proof.frames?`<p>The warm-up check took ${proof.warmup} s. All ${proof.frames} frames passed the brightness check.</p>`:""}`:"";
  const stale=proof && (trial || show.pair) && (proof.version!==show.build.version || proof.mix!==mix || modified() || !show.current);
  const next=show.id==="carrier-swarm"?"This records one minute at the saved mix with a synthetic test signal. Close any other Magic project first. The test host stops after the check. Magic stays open on the test project.":
    show.pair ? "This test uses the mix in Studio soundcheck.magic. Run the Synthetic audio test first and leave its project open. Your live opening mix stays unchanged." :
    trial ? (canRecord?"Record 12 seconds with a test copy. Close any other Magic project first. The host stops after the check. Magic stays open.":
    "Build the synthetic project with both scenes in the opening mix to record a new test.") :
    "This recording uses the synthetic project. Check the live audio input separately.";
  modal("program","Magic output",note+`<div class="note">${stale?'<p class="warn">Reference only. This recording is from a different build or mix.</p>':""}<p>${next}</p></div>`,
    btn("close","Close")+((trial || show.pair)?btn("capture","Record test mix","video","primary",canRecord?"":"disabled"):
    btn("trial","Synthetic project","right")),true);
}
function nativeDialog(){
  const {ready,size,version,preview}=library.native;
  const build=btn("prepareNative",ready?"Rebuild":"PREPARE SHOW",ready?"rebuild":"box",
    ready?"":"primary",busy()?"disabled":"");
  modal("native","Three Live for Mac",`
    ${preview?`<video id="programFilm" muted playsinline loop controls preload="metadata" poster="/films/media/dawn_carrier.jpg" src="/native/rehearsal.mp4" aria-label="Three Live rehearsal"></video>`:
      `<div class="nativeStrip"><img src="/films/media/crossing.jpg" alt="The Crossing">
      <img src="/films/media/swarm-grid.jpg" alt="Four Swarm views"></div>`}
    <div class="item"><div><strong>13 scenes · 83 controls · Apple silicon</strong>
      <small>Set the lens and colour grade. Press Pulse to release light and particles.</small></div>
      <span class="status ${ready?"ok":"warn"}">${ready?"Ready":"Build required"}</span></div>
    <div class="item"><div><strong>OSC input</strong><small>Send 0 to 12 to /vj/scene</small></div><code>127.0.0.1 · UDP 9201</code></div>
    <div class="item"><div><strong>Syphon output</strong><small>1920 × 1080 · Full screen</small></div><code>THREE_LIVE - three-host</code></div>
    <div class="note">The ZIP includes the app, scenes, drive model, OSC map and a Magic project for BlackHole 2ch.
    ${ready?`<div class="row"><a class="nativeZip" target="_blank" rel="noopener" href="/native/drive">Inside Dawn Carrier ↗</a>
      <a class="nativeZip" target="_blank" rel="noopener" href="/native/OSC.txt">OSC map ↗</a></div>`:""}
    <small>Source version ${esc(version)}</small></div>`,
    build+(ready?`<a class="nativeZip" download href="/native/Three-Live.zip">Download ZIP · ${(size/1048576).toFixed(1)} MB</a>`+
      btn("openNative","Open app","play","primary"):""));
}
const actionNames = {build:"Build project",prepare:"Prepare show",prepareNative:"Prepare Three Live",verify:"Verify files",rehearse:"Log rehearsal",preview:"Render preview",render:"Rerender Clip",capture:"Check Magic output"};
function activity() {
  modal("activity","Activity",`<div id="logHead"></div><pre id="log"></pre>`,"",true);
  paintJob();
}
function paintJob() {
  const running=job.state==="running";
  const failed=job.state==="failed";
  const source=library.groups.find(g=>g.variants.some(v=>v.id===job.id));
  const name=job.action==="prepareNative"?"Mac":source?.title||"";
  const text=job.state?`${name} · ${actionNames[job.action]} · ${running?"In progress":failed?"Failed":"Complete"}`:"No jobs yet.";
  $("busyDot").hidden=!running;
  $("banner").hidden=!running && !(failed && job.id===show.id);
  const desc=job.frame?`Rendered ${job.frame} frames`:job.log?.trim().split("\n").at(-1)||"";
  $("banner").innerHTML=running||failed?`${icon(running?"refresh":"alert",running?"spin":"warn")} <strong>${text}</strong>
    <span class="msg dim">${esc((failed?job.result:desc).slice(0,160))}</span>${btn("activity","Details","right","link")}
    ${failed?btn("dismiss","","close","icon",'aria-label="Dismiss"'):""}`:"";
  if (openDialog==="activity" && $("dialog").open) {
    $("logHead").textContent=text;
    $("log").textContent=job.log||"No output.";
    $("foot").innerHTML=running && ["preview","render"].includes(job.action) ?
      btn("cancel","Stop render","close"):"";
  }
}
async function post(action, extra={}) {
  const data={action,id:show.id,...extra};
  const result=await api("action",data);
  if (result.opened || result.stopping) return;
  job=result;
  $("dialog").close();
  paintJob();
  paintChecks();
  paintRows();
  setTimeout(poll,300);
}
async function poll() {
  try {
    const state=await api("job");
    if (state.started && state.started < lastJob) return;
    job=state;
    paintJob();
    if (job.state==="running") {setTimeout(poll,800);return;}
    if (!job.started || lastJob===job.started) return;
    lastJob=job.started;
    const refresh = !["verify","rehearse"].includes(job.action);
    if (refresh) library=await api("library");
    folders=await api("shows");
    if (job.id===show.id && (refresh || job.action==="rehearse")) await select(show.id,true);
    else {nav();paintChecks();paintRows();}
    if (job.id!==show.id) return;
    if (job.state==="failed") {
      if (openDialog==="activity") paintJob();
      else error(new Error(job.result));
    } else if (job.action==="prepareNative") nativeDialog();
    else if (["prepare","verify","rehearse"].includes(job.action)) await archiveDialog();
    else if (job.action==="capture" && show.id===job.id) programDialog();
    else if (job.id===show.id) toast(show.title+" · "+show.variant+" · "+actionNames[job.action]+" complete.");
  } catch(e) {error(e);}
}
document.addEventListener("click",async e=>{
  const b=e.target.closest("[data-do]");
  if (!b || b.disabled) return;
  const act=b.dataset.do, i=Number(b.dataset.i), f=folders[i];
  try {
    switch(act) {
      case "menu": $("rail").classList.add("open"); $("shade").hidden=false; break;
      case "switch": {
        $("shade").click();
        const group=library.groups.find(g=>g.id===b.dataset.group);
        await select(sessionStorage.getItem("project-"+group.id)||group.variants[0].id);
        break;
      }
      case "refresh":
        b.disabled=true; b.querySelector("svg").classList.add("spin");
        try {
          library=await api("library");folders=await api("shows");
          await select(show.id,true);
          toast("Project files checked.");
        } finally {b.disabled=false;b.querySelector("svg").classList.remove("spin");}
        break;
      case "archive": await archiveDialog(); break;
      case "map": mapDialog(); break;
      case "native":
        $("shade").click();
        library=await api("library");
        nativeDialog();break;
      case "openNative": await post(act); $("dialog").close();break;
      case "prepareNative": await post(act);break;
      case "films": location.href="/films/";break;
      case "visuals": location.href="/films/?scene=crossing&live=1";break;
      case "machines": location.href="/machines/";break;
      case "activity": activity(); break;
      case "program": programDialog();break;
      case "trial": $("dialog").close(); await select("synthetic");break;
      case "capture": await post("capture",{version:show.build.version});break;
      case "tab": tab=b.dataset.tab;paintRows();break;
      case "component": showComponent(b.dataset.label);break;
      case "close": $("dialog").close();break;
      case "play": await play();break;
      case "full": if(document.fullscreenElement)await document.exitFullscreen();else await $("player").requestFullscreen();break;
      case "tile": updateMix(i*100);break;
      case "borgShot": choose(i);break;
      case "compare": comparing=!comparing;paintPreview();paintRows();break;
      case "browse": browse();break;
      case "choose": $("dialog").close(); choose(i);break;
      case "prepare": prepareDialog();break;
      case "pack": await post("prepare",{version:show.build.version});break;
      case "build": await post("build",{mix});break;
      case "preview": await post("preview",show.id==="borg"?{version:show.build.version}:{selected:editable()?"":slot().id,plate});break;
      case "missing": await post("preview",{selected:"all"});break;
      case "render":
        modal("render","Rerender this Clip?",`<p>${esc(slot().name)} · ${esc(slot().detail)} · ${slot().frames} frames</p>
          <p>vork will render all Passes at 64 samples. This can take several minutes. The new Clip goes into the next build. Existing show folders stay unchanged.</p>`,
          btn("close","Cancel")+btn("renderNow","Rerender Clip","rebuild","primary"));break;
      case "renderNow": await post("render",{selected:slot().id,plate});break;
      case "tool": await post("tool",{index:i});break;
      case "verify": case "folder": case "start": await post(act,{id:f.id,name:f.name}); break;
      case "rehearse":
        modal("rehearse","Confirm rehearsal",`<strong>${esc(f.title)} · ${esc(f.version)}</strong><p>Only confirm if you tested this folder on the show Mac with music, checked the final output in Magic and rehearsed recovery.</p>`,
              btn("close","Cancel")+btn("confirm","I verified playback","check","primary",`data-i="${i}"`));break;
      case "confirm": await post("rehearse",{id:f.id,name:f.name});break;
      case "cancel": await post("cancel",{id:job.id});break;
      case "project": case "buildFolder": await post(act);break;
      case "dismiss": $("banner").hidden=true;break;
    }
  } catch (err) {error(err);}
});
$("shade").onclick=()=>{$("rail").classList.remove("open");$("shade").hidden=true;};
$("dialog").onclose=()=>{
  $("programFilm")?.pause();
  if (!$("dialog").open) {
    $("body").replaceChildren();
    openDialog="";
  }
};
document.addEventListener("keydown",e=>{
  if (e.key==="Escape") $("shade").click();
  if (e.code==="Space" && !$("dialog").open && e.target===document.body) {e.preventDefault(); play();}
});
async function init() {
  [library,folders,job]=await Promise.all([api("library"),api("shows"),api("job")]);
  nav();
  const key=location.hash.slice(1);
  const variants=library.groups.flatMap(g=>g.variants);
  const start=variants.some(v=>v.id===key)?key:variants[0].present===false?"island":"three";
  await select(start);
  if(key==="native" && library.native)nativeDialog();
  if(job.state==="running")poll();
}
init().catch(error);
