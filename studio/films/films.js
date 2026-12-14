import {bindInput,connectMagic,liveFrame,stopInput} from "./input.js";

const $=id=>document.getElementById(id);
const movie=$("movie"), seek=$("seek");
const canvases=[$("first"),$("reference")].map(el=>el.getContext("2d",{alpha:false}));
const modes=document.querySelectorAll("[data-view]");
const [entries,library]=await Promise.all([fetch("entries.json").then(r=>r.json()),fetch("/api/library").then(r=>r.json())]);
$("native").hidden=!library.native;
$("liveSet").hidden=!library.groups.some(g=>g.variants.some(v=>v.id==="carrier-swarm"));
const all={id:"all",title:"All four"};
const grid={id:"swarm-grid",title:"Swarm"};
const feature=entry=>entry.id==="dawn_carrier"||entry.id==="crossing";
const variants=entries.filter(item=>!feature(item));
const specials=[
  {id:"kepler",title:"Orbital Swarm",label:"Rings"},
  {id:"all",title:"Swarm · All four",label:"All four"}
];
if(library.swarm)specials.unshift({id:"swarm",title:"Swarm",label:"Original"});
if(!entries.some(item=>item.id==="crossing"))specials.unshift({id:"crossing",title:"The Crossing",label:"Flight"});
const choose=id=>entries.find(item=>item.id===id)||specials.find(item=>item.id===id)||
  (id==="swarm"?specials.find(item=>item.id==="kepler"):null);
const angles={
  crossing:["Director","Escort","Chase","Worlds","Detail","Swarm","Shadow","Skim","Polar","Eclipse","Dive"],
  kepler:["Director","Shadow","Skim","Polar","Eclipse","Dive"],
  swarm:["Director","Skim","Survey","Crescent","Shadow","Below"]
};
$("all").hidden=variants.length!==4;
for(const entry of variants){
  const label=document.createElement("span");
  label.textContent=entry.title;
  $("labels").append(label);
}
const clock=t=>[Math.floor(t/60),Math.floor(t%60)].map(n=>String(n).padStart(2,"0")).join(":");
const previews=entry=>"media/"+entry.id;
const beats=[[0,"Orbit"],[5.7,"Build"],[7.5,"Drop"],[8.85,"Spread"],[12.5,"Return"]];
let active,other,stage,starting,timer,view="film",playing=true,ticket=0;
let previous=0,requested=0,loading=false,lastFrame=-1;
let automatic=true;

function address(){
  const query=new URLSearchParams({scene:active.id});
  if(view==="compare")query.set("compare",other.id);
  if(view==="live")query.set("live","1");
  return "?"+query;
}
function announce(text=""){
  $("status").hidden=!text;
  $("status").textContent=text;
}
function paint(){
  const live=view==="live",side=view==="compare";
  const title=side&&other===all?"Swarm":active.title;
  document.title=title+" · Three Show";
  $("name").textContent=title;
  $("comparison").hidden=!side;
  $("screens").classList.toggle("compare",side);
  $("screens").classList.toggle("grid",side&&other===all);
  $("labels").hidden=!(side&&other===all||live&&active.id==="all");
  $("first").hidden=$("other").hidden=!side||other===all;
  $("primary").dataset.title=active.title;
  $("other").dataset.title=other?.title||"";
  $("sound").hidden=$("live").hidden=!live;
  $("playback").hidden=movie.hidden=live;
  $("journey").hidden=!live||active.id!=="crossing";
  $("orbitControls").hidden=!live||active.id!=="swarm";
  $("primary").classList.toggle("gravity",live&&active.id==="kepler");
  $("drop").textContent=active.id==="crossing"?"Launch":"Drop";
  const shots=angles[active.id]||["Director","Wide","Close","Orbit"];
  const index=+$("camera").value;
  const options=shots.map((name,i)=>new Option(name,i,false,i===index));
  if(active.id==="crossing"){
    const flight=document.createElement("optgroup"),orbit=document.createElement("optgroup");
    flight.label="Flight";
    orbit.label="Swarm cutaways";
    flight.append(...options.slice(0,5));
    orbit.append(...options.slice(5));
    $("camera").replaceChildren(flight,orbit);
  }else $("camera").replaceChildren(...options);
  for(const el of modes){
    el.hidden=(el.dataset.view==="compare"&&(feature(active)||variants.length<2))||
      (!active.seconds&&el.dataset.view!=="live"&&active.id!=="all")||
      (active.id==="all"&&el.dataset.view==="film");
    el.setAttribute("aria-pressed",String(el.dataset.view===view));
  }
  for(const link of document.querySelectorAll("#library a")){
    link.setAttribute("aria-current",String(link.dataset.id===active.id));
  }
  const choices=variants.filter(x=>x!==active);
  if(variants.length===4)choices.unshift(all);
  $("second").replaceChildren(...choices.map(x=>new Option(x.title,x.id,false,x===other)));
  $("duration").value=clock(active.seconds||0);
  seek.max=(active.seconds||15)-1/60;
  $("cues").replaceChildren();
  if(!live){
    for(const [t,label] of active.cues||beats){
      const cue=document.createElement("button"),time=document.createElement("small");
      time.textContent=clock(t);
      cue.append(time,label);
      cue.onclick=()=>jump(t);
      $("cues").append(cue);
    }
  }
  $("description").textContent=live&&active.id==="kepler"?
    "Drag across the rings to draw fragments together. Release to send a wave through the dust. Choose Skim for a close pass.":
    live&&active.id==="crossing"?
    "Turn off Auto flight to wait for Launch or a musical drop. Use Pulse in flight to disturb the dust.":
    live?"Choose an input or use Build and Drop. Switch scenes without stopping the music. Audio stays on this device.":
    side?"All views share the playhead. Select Film to see "+active.title+" on its own.":active.description;
  $("details").textContent=live?"WebGPU · Local preview":
    "1080p · 60 fps · "+(feature(active)?32:8)+" bars at 128 BPM";
  const file=side&&other===all?grid:active;
  $("download").hidden=!active.seconds&&active.id!=="all";
  if(active.id==="all"){
    $("download").href=previews(grid)+".mp4";
    $("download").download="Swarm 1080p.mp4";
    $("download").querySelector("span").textContent="Download film grid";
    return;
  }
  $("download").href=file.master?"master/"+file.id+".mp4":previews(file)+".mp4";
  $("download").download=file.title+(file.master?" 4K":" 1080p")+".mp4";
  $("download").querySelector("span").textContent="Download "+(side?file.title+" ":"")+(file.master?"4K":"1080p");
}
function position(t){
  $("clock").value=clock(t)+"."+String(Math.floor(100*t+.0001)%100).padStart(2,"0");
  seek.value=t;
}
function jump(sec){
  const t=Math.max(0,Math.min(+seek.max,sec));
  requested=t;
  if(movie.readyState)movie.currentTime=t;
  position(t);
}
function playback(on){
  playing=on;
  $("play").setAttribute("aria-label",on?"Pause":"Play");
  $("symbol").setAttribute("d",on?"M5 3h5v18H5zM14 3h5v18h-5z":"M6 3v18l15-9z");
  if(!on)movie.pause();
  else movie.play().catch(e=>{if(e.name==="NotAllowedError")playback(false);});
}
function pair(){
  if(view!=="compare"||other===all||loading||movie.seeking||movie.readyState<2)return;
  for(let i=0;i<2;i++){
    const n=variants.indexOf(i?other:active);
    canvases[i].drawImage(movie,n%2*960,Math.floor(n/2)*540,960,540,0,0,960,540);
  }
  lastFrame=movie.currentTime;
}
function sync(){
  if(view==="live")liveFrame();
  const flight=view==="live"&&active.id==="crossing"&&stage?.contentWindow?.__kit?.post?.flight;
  if(flight){
    flight.auto=automatic;
    $("distance").value=flight.progress;
    const travel=flight.phase==="Ready"?"Launch":"Pulse";
    if($("drop").textContent!==travel)$("drop").textContent=travel;
    if($("phase").value!==flight.phase)$("phase").value=flight.phase;
    if($("destination").textContent!==flight.destination)$("destination").textContent=flight.destination;
  }
  if(!loading&&view!=="live"&&movie.readyState>=2){
    position(movie.currentTime);
    if(lastFrame!==movie.currentTime)pair();
  }
  requestAnimationFrame(sync);
}

function startLive(){
  announce(stage?"":"Starting live preview…");
  $("build").disabled=$("drop").disabled=$("camera").disabled=true;
  starting=document.createElement("iframe");
  starting.title=active.title+" live preview";
  const source=active.id==="swarm"?"swarm":feature(active)||active.id==="kepler"?"dawn_carrier":"swarm_variations";
  starting.src="/machines/live/"+source+"/index.html?seed=9&live=1&formation="+active.id;
  $("primary").prepend(starting);
  const start=performance.now();
  timer=setInterval(()=>{
    const kit=starting.contentWindow?.__kit;
    if(kit?.error||performance.now()-start>30000){
      clearInterval(timer);
      starting.remove();
      starting=null;
      stopInput();
      announce("Live preview could not start. Select Film to play the recording.");
    }else if(kit?.ready&&kit.frames>1){
      clearInterval(timer);
      stage?.remove();
      stage=starting;
      starting=null;
      bindInput(kit);
      $("build").disabled=$("drop").disabled=$("camera").disabled=false;
      $("details").textContent=kit.backend.toUpperCase()+" · Local preview";
      announce();
    }
  },80);
}

function load(el,item){
  const url=new URL(previews(item)+".mp4",document.baseURI).href;
  if(el.readyState>=2&&el.currentSrc===url){
    el.currentTime=requested;
    return;
  }
  return new Promise((resolve,reject)=>{
    el.onloadeddata=()=>{
      el.currentTime=requested;
      resolve();
    };
    el.onerror=()=>reject(new Error("Cannot load "+item.title+"."));
    el.poster=previews(item)+".jpg";
    el.src=url;
  });
}

async function select(item,mode="film",partner,record=true){
  const request=++ticket;
  if(view!=="live")previous=loading?requested:movie.currentTime;
  requested=active&&item.seconds&&active.seconds===item.seconds?Math.min(previous,item.seconds-1/60):0;
  if(!item.seconds)mode="live";
  clearInterval(timer);
  starting?.remove();
  starting=null;
  if(mode!=="live"){
    stage?.remove();
    stage=null;
    if(view==="live")stopInput();
  }
  movie.pause();
  lastFrame=-1;
  other=partner===all&&variants.length===4?all:
    partner&&partner!==item&&variants.includes(partner)?partner:variants.find(x=>x!==item);
  active=item;
  view=(feature(item)||!other)&&mode==="compare"?"film":mode;
  if(record)history.pushState(null,"",address());
  paint();
  position(requested);
  loading=view!=="live";
  if(view==="live")return startLive();
  announce();
  try{
    await load(movie,view==="compare"?grid:active);
    if(ticket===request){
      loading=false;
      pair();
      playback(playing);
    }
  }catch(e){
    if(ticket===request)announce(e.message);
  }
}

for(const item of [...entries,...specials]){
  const link=document.createElement("a");
  link.href="?scene="+item.id+(item.seconds?"":"&live=1");
  link.dataset.id=item.id;
  if(!item.seconds){
    link.textContent=item.label;
    link.title=item.title+" live";
    link.setAttribute("aria-label",link.title);
  }else link.innerHTML=`<img src="${previews(item)}.jpg" alt=""><span><strong>${item.title}</strong><small>${clock(item.seconds)}</small></span>`;
  link.onclick=e=>{
    if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
    e.preventDefault();
    select(item,view==="compare"&&other===all?"film":view,item===other?active:other);
  };
  $(item.seconds?(feature(item)?"feature":"swarm"):"liveViews").append(link);
}
for(const el of modes)el.onclick=()=>{
  if(el.dataset.view===view)return;
  if(active.id==="all")select(variants[0],"compare",all);
  else select(active,el.dataset.view,other);
};
$("shuttle").onclick=()=>{
  automatic=!automatic;
  $("shuttle").setAttribute("aria-pressed",String(automatic));
};
$("all").onclick=()=>select(variants.includes(active)?active:variants[0],"compare",all);
$("second").onchange=()=>select(active,"compare",$("second").value==="all"?all:choose($("second").value));
$("play").onclick=()=>playback(!playing);
movie.onseeked=pair;
movie.onclick=$("first").onclick=$("reference").onclick=$("play").onclick;
function pointGravity(event){
  const well=stage?.contentWindow?.__kit?.post?.gravity;
  if(!well)return;
  const area=$("primary").getBoundingClientRect();
  well.x=(event.clientX-area.left)/area.width*2-1;
  well.y=1-(event.clientY-area.top)/area.height*2;
  well.held=true;
}
$("primary").onpointerdown=event=>{
  if(active.id!=="kepler"||!event.isPrimary||event.button!==0)return;
  $("primary").setPointerCapture(event.pointerId);
  pointGravity(event);
};
$("primary").onpointermove=event=>{
  if($("primary").hasPointerCapture(event.pointerId))pointGravity(event);
};
$("primary").onlostpointercapture=()=>{
  const well=stage?.contentWindow?.__kit?.post?.gravity;
  if(well)well.held=false;
};
seek.oninput=()=>jump(+seek.value);
$("full").onclick=()=>{
  if(document.fullscreenElement)document.exitFullscreen();
  else if($("screens").requestFullscreen)$("screens").requestFullscreen();
  else if(view==="film")movie.webkitEnterFullscreen?.();
};
window.addEventListener("keydown",e=>{
  if(e.metaKey||e.ctrlKey||e.altKey||(!document.fullscreenElement&&e.target.closest("select,input,audio"))||e.repeat&&e.key===" ")return;
  if(view==="live"&&/^[1-9]$/.test(e.key)&&+e.key<=$("camera").length){
    $("camera").value=+e.key-1;
    e.preventDefault();
  }else if(e.key===" "&&(document.fullscreenElement||!e.target.closest("button"))){
    e.preventDefault();
    if(view==="live")$("drop").click();else playback(!playing);
  }else if(view!=="live"&&["ArrowRight","ArrowLeft"].includes(e.key)){
    e.preventDefault();
    playback(false);
    jump(movie.currentTime+(e.key==="ArrowRight"?1:-1)/60);
  }
});
function restore(){
  const query=new URLSearchParams(location.search);
  const compare=query.get("compare")==="all"?all:choose(query.get("compare"));
  select(choose(query.get("scene"))||entries[0],query.get("live")==="1"?"live":compare?"compare":"film",compare,false);
  if(view==="live"&&query.get("input")==="magic")connectMagic();
}
window.addEventListener("popstate",restore);
restore();
sync();
