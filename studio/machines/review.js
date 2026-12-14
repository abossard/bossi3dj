"use strict";
const $ = id=>document.getElementById(id);
const icons = {
  back:"M20 12H4m6-6-6 6 6 6", next:"M4 12h16m-6-6 6 6-6 6",
  play:"M6 3v18l15-9z", pause:"M5 4h5v16H5zM14 4h5v16h-5z",
  signal:"M2 12h5l3-9 4 18 3-9h5",
  two:"M3 4h18v16H3zM12 2v20M8 10l-2 2 2 2m8-4 2 2-2 2",
  expand:"M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6",
  star:"m12 2 3.15 6.3 7 1-5.1 4.95 1.2 7L12 18l-6.25 3.25 1.2-7L1.85 9.3l7-1z",
  target:"M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0ZM12 2v4m10 6h-4m-6 6v4M6 12H2",
  bars:"M4 5h15M4 12h9M4 19h13",close:"m5 5 14 14M19 5 5 19",
  link:"m9 15 6-6m-5-2 3-3a5 5 0 0 1 7 7l-3 3m-3 3-3 3a5 5 0 0 1-7-7l3-3"
};
const icon = key=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[key]}"/></svg>`;
document.querySelectorAll("[data-icon]").forEach(node=>node.outerHTML=icon(node.dataset.icon));

const names=["Robot","Scale","Weight","Drop","Mix"];
const tests=["Shape and joints","Planetary landmarks","Load and recoil","Build and release","Room for a second layer"];
const rounds=["First sketch","Rematch"];
const query=new URLSearchParams(location.search);
const video=$("left"), right=$("right");
const pickKey="bossi3dj-machine-picks";
let items=[], primary, secondary, pairs=[], picked=[], pending=0, toast, tick;
let round=query.get("round")==="1"?1:2, view=query.get("view")==="close"?"close":"wide";
let comparing=false, position=Math.max(0,Math.min(11.96,Number(query.get("t"))||0));
let playing=!matchMedia("(prefers-reduced-motion: reduce)").matches && !query.has("t");
let live=false, stage, readyTimer, liveNames=[];
const commands=[];
const current=(machine,n=round)=>n===1?machine.first:machine.second;
const total=(machine,n=round)=>current(machine,n).scores.reduce((a,b)=>a+b);
const original=(machine,n)=>`${machine.key}/${n}`;
const byKey=key=>items.find(item=>item.key===key);
const file=(machine,n,extension)=>`media/${machine.id}-${n}-${view}.${extension}`;
const selected=machine=>picked.includes(original(machine,round));
const activeFilms=()=>comparing?[video,right]:[video];

function notify(text) {
  $("status").textContent=text;
  $("status").hidden=false;
  clearTimeout(toast);
  toast=setTimeout(()=>$("status").hidden=true,3300);
}

function rank(n) {
  return [...items].sort((a,b)=>total(b,n)-total(a,n) ||
    current(b,n).scores[2]-current(a,n).scores[2] || current(b,n).scores[1]-current(a,n).scores[1]);
}
function updateURL(includeTime=false) {
  const next=new URL(location.href);
  next.search="";
  const params=next.searchParams;
  params.set("entry",primary.key);
  params.set("round",round);
  params.set("view",view);
  if(comparing) params.set("with",original(secondary.item,secondary.round));
  if(includeTime)params.set("t",position.toFixed(3));
  history.replaceState(null,"",next);
}

function drawList(){
  const order=rank(round),sort=$("sort").value;
  const sorted=[...order];
  if(sort==="pick")sorted.sort((a,b)=>Number(selected(b))-Number(selected(a)));
  else if(sort!=="total")sorted.sort((a,b)=>current(b).scores[sort]-current(a).scores[sort]);
  $("entries").innerHTML=sorted.map(item=>{
    const place=order.findIndex(other=>total(other)===total(item) &&
      current(other).scores[2]===current(item).scores[2] && current(other).scores[1]===current(item).scores[1])+1;
    const detail=sort==="total"||sort==="pick" ? `${total(item)} / 20` : `${names[sort]} ${current(item).scores[sort]} / 4`;
    return `<button class="entry" data-key="${item.key}" aria-pressed="${primary===item}">
      <img src="${file(item,round,"jpg")}" alt="">
      <span class="detail"><strong>${item.title}</strong>
      <small><b>${detail}</b> ${sort==="total"?"· #"+place:""}</small></span>
      ${selected(item)?`<span class="saved">${icon("star")}</span>`:""}</button>`;
  }).join("");
  $("pick").setAttribute("aria-pressed",String(selected(primary)));
  $("pick").setAttribute("aria-label",selected(primary)?"Remove this pick":"Save this study");
}

const featured={video:"media/tide-inertia.mp4", poster:"media/tide-inertia.jpg", mix:40};
let recording=null;
async function updatePair(){
  const same=secondary.item===primary;
  const pair=pairs.find(p=>p.id===primary.key+"-"+secondary.item.key);
  const canLoad=!!pair && !same && round===2 && secondary.round===2;
  $("load").hidden=!canLoad;
  if(canLoad) $("load").href="/#"+pair.id;
  $("difference").textContent=same ? primary.second.watch :
    `${primary.action} and ${secondary.item.action.toLowerCase()} · Both release at 6 seconds.`;
  $("recorded").hidden=true;
  recording=null;
  if(!comparing || same || round!==2 || secondary.round!==2)return;
  const request=pending;
  if(primary.key==="tide" && secondary.item.key==="inertia"){
    recording=featured;
  } else if(canLoad) {
    try {
      const info=await fetch("/api/show?id="+pair.id).then(r=>r.json());
      if(request!==pending)return;
      if(info.current && info.program && info.program.version===info.build.version)recording=info.program;
    }catch{return;}
  }
  $("recorded").hidden=!recording;
}

function playMix(source,left,other){
  if(!source)return;
  if(live)show();
  if(playing)setPlay(false);
  $("programTitle").textContent=left.title+" + "+other.title;
  $("mixInfo").textContent=`${100-source.mix}% ${left.title} · ${source.mix}% ${other.title}`;
  $("mix").src=source.video;
  $("mix").poster=source.poster;
  $("program").showModal();
  $("mix").play().catch(()=>{});
}

function describe(){
  const study=current(primary);
  document.title=primary.title+" · Three Show";
  $("label").textContent=primary.action+"  /  "+total(primary)+" of 20";
  $("name").textContent=primary.title;
  $("pitch").textContent=primary.pitch;
  $("fullScene").hidden=primary.id!=="worldwalker"||comparing||live;
  $("watch").textContent=study.watch;
  $("instant").querySelector("span").textContent=`Watch at ${study.time.toFixed(2)} s · ${study.shot}`;
  $("desk").classList.toggle("compare",comparing);
  $("compare").setAttribute("aria-pressed",String(comparing));
  $("compare").innerHTML=comparing?icon("close")+"Exit compare":icon("two")+"Compare";
  $("second").hidden=!comparing;
  $("live").hidden=comparing || round===1 || !liveNames.includes(primary.id);
  $("live").setAttribute("aria-pressed",String(live));
  $("live").innerHTML=live?icon("close")+"End live test":icon("signal")+"Live test";
  $("theatre").classList.toggle("live",live);
  $("liveControls").hidden=!live;
  $("instant").hidden=live;
  $("copy").hidden=live;
  if(live) $("watch").textContent="Raise Build to load the mechanism. Press Drop to release it. These controls only affect this preview.";
  $("leftSelect").value=original(primary,round);
  $("rightSelect").value=original(secondary.item,secondary.round);
  document.querySelectorAll("[data-round]").forEach(el=>el.setAttribute("aria-pressed",String(+el.dataset.round===round)));
  document.querySelectorAll("[data-view]").forEach(el=>el.setAttribute("aria-pressed",String(el.dataset.view===view)));
  drawList();
  updatePair();
  updateURL(!playing);
}
function paintTime(){
  $("timeline").value=String(position);
  $("timeline").style.setProperty("--pct",position/12*100+"%");
  $("clock").textContent=position.toFixed(2);
  const start=position>=10?10:position>=6?6:position>=2?2:0;
  document.querySelectorAll("[data-time]").forEach(el=>el.setAttribute("aria-current",String(+el.dataset.time===start)));
}
function sync() {
  if(!playing)return;
  position=video.currentTime;
  if(comparing && !video.seeking && !right.seeking && Math.abs(right.currentTime-position)>.065) right.currentTime=position;
  paintTime();
  tick=requestAnimationFrame(sync);
}
function seek(t) {
  position=Math.max(0,Math.min(11.96667,t));
  for (const reel of activeFilms()) if(reel.readyState>0) reel.currentTime=position;
  paintTime();
  if(!playing)updateURL(true);
}
async function setPlay(play) {
  cancelAnimationFrame(tick);
  playing=play;
  $("play").innerHTML=icon(play?"pause":"play");
  $("play").setAttribute("aria-label",play?"Pause":"Play");
  if(!play){
    for(const reel of activeFilms())reel.pause();
    if(comparing && right.readyState>0) right.currentTime=video.currentTime;
    position=video.currentTime;
    paintTime();
    updateURL(true);
    return;
  }
  const id=pending;
  try{
    await Promise.all(activeFilms().map(reel=>reel.play()));
    if(id===pending && playing){cancelAnimationFrame(tick);updateURL();sync();}
  }catch(err){
    if(id===pending && err.name!=="AbortError"){setPlay(false);notify("Press Play to start both cameras.");}
  }
}
function loadFilm(el,item,n){
  el.pause();
  const source=file(item,n,"mp4");
  el.poster=file(item,n,"jpg");
  if(el.getAttribute("src")!==source) el.src=source;
  el.preload="auto";
  if(el.readyState>=1) return Promise.resolve();
  return new Promise((resolve,reject)=>{
    el.onloadedmetadata=()=>resolve();
    el.onerror=()=>reject(new Error(item.title+" could not load."));
  });
}
async function show(){
  cancelAnimationFrame(tick);
  stopLive();
  const id=++pending, t=position;
  if(comparing&&primary===secondary.item&&round===secondary.round){
    secondary={item:primary,round:3-round};
  }
  describe();
  try{
    const waiting=[loadFilm(video,primary,round)];
    if(comparing)waiting.push(loadFilm(right,secondary.item,secondary.round));
    else right.pause();
    await Promise.all(waiting);
    if(id!==pending)return;
    seek(t);
    await setPlay(playing);
  }catch(err){if(id===pending)notify(err.message);}
}

function stopLive(){
  clearInterval(readyTimer);
  stage?.remove();
  stage=null;
  live=false;
  commands.length=0;
}
function control(addr,value){
  commands.push({op:"set",addr:"/vj/"+addr,value,hold:true});
}
function loadForce(n){
  $("build").value=n;
  $("build").style.setProperty("--pct",n+"%");
  $("charge").value=n+"%";
  control("build",n/100);
  control("energy",.25+.65*n/100);
}
function startLive(){
  if(live) return show();
  ++pending;
  setPlay(false);
  live=true;
  describe();
  $("build").disabled=$("drop").disabled=true;
  stage=document.createElement("iframe");
  stage.title=primary.title+" live test";
  stage.src="live/"+primary.id+"/index.html?seed=9&scale=0.75";
  video.after(stage);
  const start=performance.now();
  readyTimer=setInterval(()=>{
    const kit=stage.contentWindow?.__kit;
    if(kit?.error || performance.now()-start>20000){
      notify("The renderer did not start. You can still play the recording.");
      show();
    }else if(kit?.ready && kit.frames>1){
      clearInterval(readyTimer);
      const apply=kit.controls.apply;
      kit.controls.apply=(messages,now)=>{
        if(!commands.length)return apply(messages,now);
        apply([...messages,...commands],now);
        commands.length=0;
      };
      control("cam",view==="close"?1:0);
      loadForce(0);
      $("build").disabled=$("drop").disabled=false;
      stage.classList.add("rendering");
    }
  },80);
}

function scores(){
  $("scoreTitle").textContent=primary.title;
  const row=(n,i)=>`<tr><td>${n}<small>${tests[i]}</small></td>
    <td>${primary.first.scores[i]}</td><td>${primary.second.scores[i]}</td></tr>`;
  $("ratingTable").innerHTML=`<table><thead><tr><th>Review</th><th>First sketch</th><th>Rematch</th></tr></thead>
    <tbody>${names.map(row).join("")}</tbody><tfoot><tr><td>Total</td><td>${total(primary,1)}/20</td>
    <td>${total(primary,2)}/20</td></tr></tfoot></table>`;
  $("risk").textContent=rounds[round-1]+" · "+current(primary).limit;
  $("review").showModal();
}
function switchEntry(item){
  const resume=live && liveNames.includes(item.id);
  if(resume)stopLive();
  primary=item;
  if(resume)startLive();else show();
}
function choose(value){
  const [key,n]=value.split("/");
  return {item:byKey(key),round:Number(n)};
}
function init(){
  try { picked=JSON.parse(localStorage.getItem(pickKey)||"[]"); }catch{picked=[];}
  if(!Array.isArray(picked))picked=[];
  const options=items.flatMap(item=>rounds.map((r,i)=>`<option value="${original(item,i+1)}">${item.title} · ${r}</option>`));
  $("leftSelect").innerHTML=$("rightSelect").innerHTML=options.join("");
  primary=byKey(query.get("entry"))||rank(round)[0];
  const other=choose(query.get("with")||"");
  comparing=!!other.item && [1,2].includes(other.round);
  secondary=comparing?other:{item:rank(round).find(m=>m!==primary),round};
  $("leftSelect").onchange=e=>{const x=choose(e.target.value);primary=x.item;round=x.round;show();};
  $("rightSelect").onchange=e=>{secondary=choose(e.target.value);show();};
  $("entries").onclick=e=>{const card=e.target.closest("[data-key]"); if(card)switchEntry(byKey(card.dataset.key));};
  $("sort").onchange=drawList;
  $("pick").onclick=()=>{
    const id=original(primary,round);
    picked=selected(primary)?picked.filter(x=>x!==id):[...picked,id];
    try {localStorage.setItem(pickKey,JSON.stringify(picked));} catch {notify("Picks are only available in this tab.");}
    drawList();
  };
  $("ratings").onclick=scores;
  $("feature").onclick=()=>playMix(featured,byKey("tide"),byKey("inertia"));
  $("recorded").onclick=()=>playMix(recording,primary,secondary.item);
  $("closeProgram").onclick=()=>$("program").close();
  $("program").onclose=()=>$("mix").pause();
  $("live").onclick=startLive;
  $("build").oninput=e=>loadForce(Number(e.target.value));
  $("drop").onclick=()=>{
    commands.push({op:"fire",addr:"/vj/drop",strength:1});
    loadForce(0);
  };
  $("dismiss").onclick=()=>$("review").close();
  $("compare").onclick=()=>{
    comparing=!comparing;
    if(comparing)secondary={item:rank(round).find(m=>m!==primary),round};
    show();
  };
  $("before").onclick=()=>{secondary={item:primary,round:3-round}; comparing=true;show();};
  $("instant").onclick=()=>{
    const cut=current(primary);
    position=cut.time;
    view=cut.shot;
    playing=false;
    show();
  };
  $("play").onclick=()=>setPlay(!playing);
  for(const frame of document.querySelectorAll(".frame"))frame.onclick=()=>setPlay(!playing);
  $("timeline").oninput=e=>seek(Number(e.target.value));
  $("expand").onclick=()=>document.fullscreenElement?document.exitFullscreen():$("theatre").requestFullscreen();
  document.querySelectorAll("[data-round]").forEach(el=>el.onclick=()=>{
    round=+el.dataset.round;
    if(comparing)secondary.round=primary===secondary.item?3-round:round;
    show();
  });
  document.querySelectorAll("[data-view]").forEach(el=>el.onclick=()=>{
    view=el.dataset.view;
    if(live){control("cam",view==="close"?1:0);describe();}else show();
  });
  document.querySelectorAll("[data-time]").forEach(el=>el.onclick=()=>seek(+el.dataset.time));
  $("copy").onclick=async()=>{
    updateURL(true);
    try {await navigator.clipboard.writeText(location.href);notify("Copied the current cameras and time.");}
    catch{notify("Copy the address from the browser.");}
  };
  document.addEventListener("keydown",e=>{
    if($("review").open||$("program").open||e.altKey||e.metaKey||e.ctrlKey||e.target.matches("input,select,button,a"))return;
    if(e.key===" "){e.preventDefault();if(live)$("drop").click();else setPlay(!playing);}
    if(["1","2","3"].includes(e.key))$("entries").children[+e.key-1].click();
    if(!live&&["ArrowRight","ArrowLeft"].includes(e.key)){e.preventDefault();seek(position+(e.key==="ArrowRight"?1:-1)/30);}
  });
  show().then(()=>{if(query.get("mix")==="1")$("feature").click();});
}
Promise.all([fetch("entries.json").then(r=>r.json()),fetch("/api/library").then(r=>r.json()).catch(()=>null)])
  .then(([data,library])=>{
    items=data;
    pairs=library?.groups.find(g=>g.id==="three")?.variants||[];
    liveNames=library?.live||[];
    init();
  })
  .catch(e=>notify("Unable to open the studies. "+e.message));
