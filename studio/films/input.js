import {analysis,outputs} from "./analysis.js";

const $=id=>document.getElementById(id);
const defaults={level:.5,bass:0,beat:0,intensity:.5,hue:0,build:0,breakdown:0,drop_env:0,energy:.3,cam:0};
const keys=Object.keys(defaults);
const values={...defaults};
const controls=keys.map(key=>({op:"set",addr:"/vj/"+key,value:defaults[key],hold:true}));
const events=[];
let source=null,manual=0,follow=true,released=0,lastDisplay=0;
const meters=["level","bass","beat"];

function signal(text,state=""){
  if($("signal").textContent!==text)$("signal").textContent=text;
  if($("signal").dataset.state!==state)$("signal").dataset.state=state;
}
function automatic(on){
  follow=on;
  $("follow").setAttribute("aria-pressed",String(on));
}
function fire(key,strength=1){
  if(events.length===16)events.shift();
  events.push({op:"fire",addr:"/vj/"+key,strength});
}
function animateBuild(value){
  const percent=String(Math.round(100*value));
  if($("build").value!==percent)$("build").value=percent;
  if($("amount").value!==percent+"%")$("amount").value=percent+"%";
}

export function stopInput(message=""){
  const old=source;
  source=null;
  old?.stream?.getTracks().forEach(track=>track.stop());
  old?.osc?.close();
  if(old?.audio){
    old.audio.pause();
    old.audio.removeAttribute("src");
    old.audio.load();
    URL.revokeObjectURL(old.url);
    $("track").replaceChildren();
  }
  old?.context?.close().catch(()=>{});
  Object.assign(values,defaults);
  events.length=0;
  released=manual=0;
  automatic(true);
  animateBuild(0);
  for(const key of meters)$(key).value=0;
  for(const el of document.querySelectorAll("#inputs button"))el.setAttribute("aria-pressed","false");
  $("device").hidden=$("stopSound").hidden=$("follow").hidden=$("magicInput").hidden=true;
  $("device").replaceChildren();
  signal(message||"Manual control",message?"error":"");
}

function connect(kind){
  stopInput();
  source={kind,received:0};
  $("stopSound").hidden=$("follow").hidden=false;
  $(kind).setAttribute("aria-pressed","true");
  signal("Connecting…","wait");
  return source;
}

export function connectMagic(){
  if(source?.osc)return;
  const input=connect("osc");
  $("magicInput").hidden=false;
  signal("Waiting for Magic · UDP 19377","wait");
  const stream=input.osc=new EventSource("osc");
  stream.onmessage=e=>{
    if(input!==source)return;
    const [changes,hits]=JSON.parse(e.data);
    if(!Object.keys(changes).length&&!hits.length)return;
    input.received=performance.now();
    Object.assign(values,changes);
    for(const [name,strength] of hits)fire(name,strength);
    signal("Receiving Magic OSC · UDP 19377","active");
  };
  stream.addEventListener("busy",()=>{
    if(input===source)stopInput("UDP 19377 is busy. Stop the other receiver and try again.");
  });
  stream.onerror=()=>{
    if(input===source)signal("Reconnecting to Studio…","wait");
  };
}

function analyzer(context,node,play){
  const meter=context.createAnalyser();
  meter.fftSize=2048;
  meter.smoothingTimeConstant=.14;
  node.connect(meter);
  if(play)meter.connect(context.destination);
  const bins=new Float32Array(meter.frequencyBinCount);
  const edges=[20,80,320,1200,5000,20000].map(hz=>Math.min(bins.length,Math.ceil(hz*meter.fftSize/context.sampleRate)));
  const bands=new Float32Array(5);
  const tick=analysis();
  const last={shock:0,drop:0};
  const pairs=Object.entries(outputs);
  let time=context.currentTime-1/60;
  return ()=>{
    const now=context.currentTime;
    if(now-time<1/60)return;
    meter.getFloatFrequencyData(bins);
    for(let i=0;i<5;i++){
      let power=0;
      for(let j=edges[i];j<edges[i+1];j++)power+=10**(bins[j]/10);
      bands[i]=Math.min(1,Math.sqrt(power*2/.3046));
    }
    time=Math.max(time,now-.1);
    while(time+1/60<=now){
      time+=1/60;
      const state=tick(bands);
      for(const [key,name] of pairs){
        const value=state[name];
        if(key in last){
          if(value>=.5&&last[key]<.5)fire(key,value);
          last[key]=value;
        }else values[key]=Math.min(1,Math.max(0,value));
      }
    }
    return Math.max(...bands);
  };
}

async function listen(id){
  if(!id&&source?.kind==="listen")return;
  const input=connect("listen");
  try{
    const context=input.context=new AudioContext();
    await context.resume();
    if(input!==source)return;
    if(!navigator.mediaDevices?.getUserMedia)throw Error("No audio device");
    const audio={echoCancellation:false,noiseSuppression:false,autoGainControl:false};
    if(id)audio.deviceId={exact:id};
    const stream=await navigator.mediaDevices.getUserMedia({audio});
    if(input!==source){stream.getTracks().forEach(track=>track.stop());return;}
    input.stream=stream;
    const [track]=stream.getAudioTracks();
    track.onended=()=>{if(input===source)stopInput("Audio input disconnected. Select another input.");};
    input.sample=analyzer(context,context.createMediaStreamSource(stream),false);
    const devices=await navigator.mediaDevices.enumerateDevices();
    if(input!==source)return;
    const current=track.getSettings().deviceId;
    const options=devices.filter(d=>d.kind==="audioinput"&&d.deviceId);
    for(const [i,d] of options.entries()){
      $("device").add(new Option(d.label||"Input "+(i+1),d.deviceId,false,current===d.deviceId));
    }
    $("device").hidden=!options.length;
  }catch(error){
    if(input===source)stopInput(error.name==="NotAllowedError"?
      "Audio permission denied. Allow an input in this browser or open a track.":
      "Cannot open this input. Check the device or open a track.");
  }
}

async function track(file){
  const input=connect("chooseTrack");
  try{
    const context=input.context=new AudioContext();
    const audio=input.audio=new Audio();
    audio.controls=true;
    audio.loop=true;
    audio.src=input.url=URL.createObjectURL(file);
    audio.onerror=()=>{if(input===source)stopInput("Cannot play this track. Try another audio file.");};
    $("track").replaceChildren(audio);
    input.name=file.name;
    input.sample=analyzer(context,context.createMediaElementSource(audio),true);
    await Promise.all([context.resume(),audio.play()]);
  }catch{
    if(input===source)stopInput("Cannot play this track. Try another audio file.");
  }
}

export function liveFrame(){
  if(!source)return;
  const now=performance.now();
  if(source.osc){
    if(source.received&&now-source.received>1500){
      Object.assign(values,defaults);
      events.length=source.received=0;
      signal("Waiting for Magic · UDP 19377","wait");
    }
  }else if(source.sample){
    const strength=source.sample();
    if(strength>.004)source.received=now;
    const active=source.received&&now-source.received<700;
    const status=source.audio?.paused?"Paused":active?"Listening":"Waiting for audio";
    signal(status+(source.name?" · "+source.name:""),active?"active":"wait");
  }
  if(now-lastDisplay>=33){
    const on=source.received&&(source.osc||now-source.received<700);
    for(const key of meters)$(key).value=on?values[key]:0;
    lastDisplay=now;
  }
}

export function bindInput(kit){
  const apply=kit.controls.apply;
  const extra=Object.hasOwn(kit.controls.c,"sun_angle")?[
    {op:"set",addr:"/vj/orbit",value:.35,hold:true},
    {op:"set",addr:"/vj/sun_angle",value:.4,hold:true}
  ]:[];
  const batch=[...controls,...extra];
  kit.controls.apply=(messages,now)=>{
    const automatic=source&&follow;
    const build=automatic?(performance.now()<released?0:values.build):manual;
    if(automatic)animateBuild(build);
    let energy=Math.max(values.energy,.31+.69*build,values.drop_env);
    for(const event of events)if(event.addr==="/vj/drop")energy=1;
    for(let i=0;i<keys.length;i++){
      const key=keys[i];
      controls[i].value=key==="build"?build:key==="energy"?energy:key==="cam"?+$("camera").value:values[key];
    }
    if(extra.length){
      extra[0].value=$("orbit").value/100;
      extra[1].value=$("sunAngle").value/100;
    }
    if(messages.length||events.length)apply([...messages,...batch,...events],now);
    else apply(batch,now);
    events.length=0;
  };
}

$("build").oninput=()=>{
  manual=+$("build").value/100;
  automatic(false);
  animateBuild(manual);
};
$("drop").onclick=()=>{
  manual=0;
  released=performance.now()+1700;
  automatic(true);
  animateBuild(0);
  fire("drop");
};
$("follow").onclick=()=>{
  manual=+$("build").value/100;
  released=0;
  automatic(!follow);
};
$("listen").onclick=()=>listen();
$("device").onchange=()=>listen($("device").value);
$("osc").onclick=connectMagic;
$("chooseTrack").onclick=()=>$("file").click();
$("file").onchange=()=>{
  const file=$("file").files[0];
  if(file)track(file);
  $("file").value="";
};
$("stopSound").onclick=()=>stopInput();
window.addEventListener("pagehide",()=>stopInput());
