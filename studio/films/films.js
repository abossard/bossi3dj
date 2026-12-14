const $=id=>document.getElementById(id);
const movie=$("movie"), reference=$("reference"), seek=$("seek");
const modes=document.querySelectorAll("[data-view]");
const entries=await fetch("entries.json").then(r=>r.json());
const choose=id=>entries.find(item=>item.id===id);
const feature=entry=>entry.id==="dawn_carrier";
const variants=entries.filter(item=>!feature(item));
$("swarm").previousElementSibling.hidden=!variants.length;
const clock=t=>[Math.floor(t/60),Math.floor(t%60)].map(n=>String(n).padStart(2,"0")).join(":");
const previews=entry=>"media/"+entry.id;
const beats=[[0,"Orbit"],[5.7,"Build"],[7.5,"Drop"],[8.85,"Peak"],[12.5,"Return"]];
let active,other,stage,timer,view="film",playing=true,queue=[],ticket=0;
let previous=0;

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
  document.title=active.title+" · Three Show";
  $("name").textContent=active.title;
  $("other").hidden=$("comparison").hidden=!side;
  $("live").hidden=!live;
  $("playback").hidden=movie.hidden=live;
  for(const el of modes){
    el.hidden=el.dataset.view==="compare"&&(feature(active)||variants.length<2);
    el.setAttribute("aria-pressed",String(el.dataset.view===view));
  }
  for(const link of document.querySelectorAll("#library a")){
    link.setAttribute("aria-current",String(link.dataset.id===active.id));
  }
  $("second").replaceChildren(...variants.filter(x=>x!==active).map(x=>new Option(x.title,x.id,false,x===other)));
  $("duration").value=clock(active.seconds);
  seek.max=active.seconds-1/60;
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
  $("description").textContent=live?"Raise Build. Press Drop to release the "+(feature(active)?"wings.":"swarm.")+
    " The controls affect this preview only.":active.description;
  $("details").textContent=live?"WebGPU · Local preview":(side?active.title+" / "+other.title+" · ":"")+
    "1080p · 60 fps · "+(feature(active)?32:8)+" bars at 128 BPM";
  $("download").href=active.master?"master/"+active.id+".mp4":previews(active)+".mp4";
  $("download").download=active.title+(active.master?" 4K":" 1080p")+".mp4";
  $("download").querySelector("span").textContent=active.master?"Download 4K":"Download 1080p";
}
function position(t){
  $("clock").value=clock(t);
  seek.value=t;
}
function jump(sec){
  const t=Math.max(0,Math.min(+seek.max,sec));
  if(movie.readyState)movie.currentTime=t;
  if(view==="compare"&&reference.readyState)reference.currentTime=t;
  position(t);
}
function playback(on){
  playing=on;
  $("play").setAttribute("aria-label",on?"Pause":"Play");
  $("symbol").setAttribute("d",on?"M5 3h5v18H5zM14 3h5v18h-5z":"M6 3v18l15-9z");
  for(const el of [movie,reference]){
    if(!on||el===reference&&view!=="compare")el.pause();
    else el.play().catch(e=>{if(e.name==="NotAllowedError")playback(false);});
  }
}
function sync(){
  if(view!=="live"&&movie.readyState>=2){
    position(movie.currentTime);
    if(view==="compare"&&!reference.seeking&&reference.readyState>=2){
      const delta=movie.currentTime-reference.currentTime;
      if(Math.abs(delta)>.079)reference.currentTime=movie.currentTime;
      reference.playbackRate=playing?Math.max(.965,Math.min(1.035,1+delta*.5)):1;
    }
  }
  requestAnimationFrame(sync);
}

function control(name,value){
  queue.push({op:"set",addr:"/vj/"+name,value,hold:true});
}
function build(value){
  $("build").value=value;
  $("amount").value=value+"%";
  control("build",value/100);
  control("energy",.31+.69*value/100);
}
function startLive(){
  announce("Starting live preview…");
  $("build").disabled=$("drop").disabled=$("camera").disabled=true;
  stage=document.createElement("iframe");
  stage.title=active.title+" live preview";
  const source=feature(active)?active.id:"swarm_variations";
  stage.src="/machines/live/"+source+"/index.html?seed=9&formation="+active.id;
  $("primary").prepend(stage);
  const start=performance.now();
  timer=setInterval(()=>{
    const kit=stage.contentWindow?.__kit;
    if(kit?.error||performance.now()-start>30000){
      clearInterval(timer);
      announce("Live preview could not start. Select Film to play the recording.");
    }else if(kit?.ready&&kit.frames>1){
      clearInterval(timer);
      const apply=kit.controls.apply;
      kit.controls.apply=(messages,now)=>{
        if(!queue.length)return apply(messages,now);
        apply([...messages,...queue],now);
        queue.length=0;
      };
      control("cam",+$("camera").value);
      build(+$("build").value);
      $("build").disabled=$("drop").disabled=$("camera").disabled=false;
      $("details").textContent=kit.backend.toUpperCase()+" · Local preview";
      announce();
    }
  },80);
}

function load(el,item,t){
  return new Promise((resolve,reject)=>{
    el.onloadeddata=()=>{
      el.currentTime=t;
      resolve();
    };
    el.onerror=()=>reject(new Error("Cannot load "+item.title+"."));
    el.poster=previews(item)+".jpg";
    el.src=previews(item)+".mp4";
  });
}

async function select(item,mode="film",partner,record=true){
  const request=++ticket;
  if(view!=="live")previous=movie.currentTime;
  const t=active&&active.seconds===item.seconds?Math.min(previous,item.seconds-1/60):0;
  clearInterval(timer);
  stage?.remove();
  stage=null;
  queue.length=0;
  movie.pause();
  reference.pause();
  other=partner&&partner!==item&&variants.includes(partner)?partner:variants.find(x=>x!==item);
  active=item;
  view=(feature(item)||!other)&&mode==="compare"?"film":mode;
  if(record)history.pushState(null,"",address());
  paint();
  position(t);
  if(view==="live")return startLive();
  announce();
  const buffers=[load(movie,active,t)];
  if(view==="compare")buffers.push(load(reference,other,t));
  try{
    await Promise.all(buffers);
    if(ticket===request)playback(playing);
  }catch(e){
    if(ticket===request)announce(e.message);
  }
}

for(const item of entries){
  const link=document.createElement("a");
  link.href="?scene="+item.id;
  link.dataset.id=item.id;
  link.innerHTML=`<img src="${previews(item)}.jpg" alt=""><span><strong>${item.title}</strong><small>${clock(item.seconds)}</small></span>`;
  link.onclick=e=>{
    if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
    e.preventDefault();
    select(item,view,item===other?active:other);
  };
  $(feature(item)?"feature":"swarm").append(link);
}
for(const el of modes)el.onclick=()=>{if(el.dataset.view!==view)select(active,el.dataset.view,other);};
$("second").onchange=()=>select(active,"compare",choose($("second").value));
$("play").onclick=movie.onclick=reference.onclick=()=>playback(!playing);
seek.oninput=()=>jump(+seek.value);
$("build").oninput=()=>build(+$("build").value);
$("camera").onchange=()=>control("cam",+$("camera").value);
$("drop").onclick=()=>{
  build(0);
  control("energy",1);
  queue.push({op:"fire",addr:"/vj/drop",strength:1});
};
$("full").onclick=()=>{
  if(document.fullscreenElement)document.exitFullscreen();
  else if($("screens").requestFullscreen)$("screens").requestFullscreen();
  else if(view==="film")movie.webkitEnterFullscreen?.();
};
window.addEventListener("keydown",e=>{
  if(e.metaKey||e.ctrlKey||e.altKey||e.target.closest("select,input")||e.repeat&&e.key===" ")return;
  if(e.key===" "&&!e.target.closest("button")){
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
  const compare=choose(query.get("compare"));
  select(choose(query.get("scene"))||entries[0],query.get("live")==="1"?"live":compare?"compare":"film",compare,false);
}
window.addEventListener("popstate",restore);
restore();
sync();
