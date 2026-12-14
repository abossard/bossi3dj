import {createControls as wireControls} from "./wire.js";

const pending=[];

export async function preloadOSC(){
  const invoke=globalThis.__TAURI__?.core?.invoke;
  if(!invoke)return ()=>{};
  const {generation}=await invoke("get_config");
  return async ()=>{
    const packets=await invoke("osc_take",{generation});
    if(packets.length)pending.push(...packets);
  };
}

export function createControls(rows){
  const controls=wireControls(rows);
  const apply=controls.apply;
  controls.apply=(messages,now)=>{
    controls.apply=apply;
    pending.push(...messages);
    apply(pending,now);
    pending.length=0;
  };
  return controls;
}
