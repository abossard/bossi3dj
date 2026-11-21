"""Render the local Night Orchard handbook as a standalone HTML document.

    python3 tools/orchard_handbook_page.py manifest.json --out index.html
    python3 tools/orchard_handbook_page.py --verify index.html --chrome /path/to/Chrome

The normal renderer needs only Python's standard library. Browser verification
uses Playwright and an installed Chromium browser; it does not change the page.
"""

import argparse
import json
from pathlib import Path


def render(data: dict) -> str:
    """Embed the supplied catalogue without changing its paths or media."""
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    for literal, escaped in (("&", r"\u0026"), ("<", r"\u003c"), (">", r"\u003e")):
        payload = payload.replace(literal, escaped)
    return PAGE.replace("<!-- CATALOGUE -->", payload)


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; media-src 'self' file:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; base-uri 'none'; object-src 'none'">
<title>Night Orchard VI · Performance handbook</title>
<style>
:root{--paper:#111510;--panel:#1b201a;--black:#0a0d0a;--line:#3e463c;--ink:#f3f0e5;--sub:#c2c6b9;--dim:#a6b09d;--accent:#e2ed94;--border:1px solid var(--line);font:16px/1.48 Inter,system-ui,sans-serif;color:var(--ink);background:var(--paper)}
*{box-sizing:border-box}
body{margin:0}
button,input,select{font:inherit;color:inherit}
button,select{cursor:pointer}
button,.button{border:var(--border);background:var(--panel);border-radius:4px;padding:.45rem .85rem}
button:hover,select:hover,.button:hover{border-color:var(--dim)}
button:disabled{cursor:default;opacity:.5}
button[aria-pressed=true]{color:var(--accent);border-color:var(--accent)}
:focus-visible{outline:2px solid var(--accent);outline-offset:4px}
[hidden]{display:none!important}
a{color:var(--accent);overflow-wrap:anywhere;text-underline-offset:3px}
h1,h2,h3,p,figure{margin:0}
h1,h2{font-family:Baskervville,Georgia,serif;font-weight:400}
h1{font-size:clamp(2.3rem,4.2vw,4rem);letter-spacing:-.045em;line-height:1.07}
h2{font-size:clamp(2rem,3.4vw,3.55rem);line-height:1.03;letter-spacing:-.04em;overflow-wrap:anywhere}
h3{font-size:1rem;letter-spacing:.005em}
body>header,main,footer{width:min(100%,101rem);margin:0 auto;padding-inline:clamp(1rem,4.4vw,4.75rem)}
body>header{display:flex;justify-content:space-between;align-items:flex-end;gap:1.25rem;padding-block:clamp(1.45rem,3.6vw,3.2rem) 1.25rem;border-bottom:var(--border)}
.mast p,.metadata,.group-name,.media-info,.options>label,.state label,.search label{color:var(--sub);font-size:.88rem}
.mast p{margin-top:.24rem}.mast .catalog-counts{font-size:.78rem;color:var(--dim);margin-top:.35rem}
.mode{display:flex;border:var(--border);border-radius:5px;overflow:hidden;flex:none}
.mode button{border:0;border-radius:0;background:transparent;color:var(--sub);padding:.55rem 1.1rem}
.mode button[aria-pressed=true]{background:var(--accent);color:#1c2413}
.mode button:focus-visible{outline-offset:-4px;outline-color:currentColor}
main{padding-block:1.7rem 3rem;min-height:58vh}
.workspace{display:grid;grid-template-columns:minmax(0,1fr) minmax(16rem,22rem);gap:clamp(1.5rem,3.4vw,4rem);align-items:start}
.viewer{min-width:0}
.metadata{margin-bottom:.35rem;overflow-wrap:anywhere}
.detail-heading{margin-bottom:1rem}
.options{display:flex;align-items:end;flex-wrap:wrap;gap:.7rem;margin-bottom:.85rem}
select,input[type=search]{background:#20261f;border:var(--border);border-radius:4px;min-height:2.45rem;padding:.45rem .65rem;max-width:100%;min-width:0}
select{padding-right:1.65rem}
label:has(select),.search label{display:grid;gap:.25rem}
.options select{margin:0}
.media-grid{display:grid;grid-template-columns:minmax(0,1fr);gap:1rem}
.media-grid.paired{grid-template-columns:repeat(2,minmax(0,1fr))}
.shot{min-width:0}
.stage{position:relative;background:var(--black);aspect-ratio:16/9;display:grid;place-items:center;overflow:hidden;border:1px solid #343c32}
.stage video,.stage img{display:block;width:100%;height:100%;object-fit:contain}
.stage .empty,.media-error{padding:.8rem;color:var(--sub);font-size:.9rem}
.media-error{background:var(--panel)}
figcaption{padding-block:.55rem .2rem}
.media-info{margin-top:.25rem}
figcaption strong{font-size:.98rem}
.caption,.context,.tip{color:var(--sub);margin-top:.45rem;max-width:72ch}
.tip{font-size:1.04rem;line-height:1.6}
.transport{display:flex;flex-wrap:wrap;align-items:center;gap:.6rem;margin:.55rem 0 .9rem;padding:.6rem 0;border-block:var(--border)}
.transport input[type=range]{flex:1;min-width:4.5rem;accent-color:var(--accent)}
.transport output{font: .83rem ui-monospace,monospace;color:var(--sub);white-space:nowrap}
aside{border-left:var(--border);padding-left:clamp(1rem,2.3vw,2rem)}
.navigation{display:grid;gap:1rem}
.navigation>h3{font-family:Baskervville,Georgia,serif;font-size:1.6rem;font-weight:400}
.scene-list,.control-list{display:grid;gap:.3rem}
.scene-choice,.control-choice{display:flex;align-items:center;width:100%;text-align:left;gap:.85rem;padding:.42rem .5rem;color:var(--ink);background:transparent;border:1px solid transparent}
.scene-choice img{display:block;width:72px;aspect-ratio:16/9;object-fit:cover;background:var(--black)}
.scene-choice .words,.control-choice .words{display:grid;line-height:1.24;min-width:0}
.words small{color:var(--dim);font-size:.78rem;margin-top:.2rem}
.scene-choice[aria-pressed=true],.control-choice[aria-pressed=true]{background:#293025;border-color:#647156;color:var(--accent)}
.search{display:grid;gap:.7rem}
.control-list{max-height:63vh;overflow:auto;padding:.22rem .4rem .4rem .22rem;scrollbar-color:#6d7864 var(--paper)}
.group-name{font-size:.8rem;font-weight:650;margin:.7rem 0 .2rem .5rem}
.control-choice{font-size:.93rem;padding:.5rem}
.mapping{font:inherit;color:var(--accent);overflow-wrap:anywhere}
.control-facts{padding:.9rem 0;border-bottom:var(--border);margin-bottom:1rem}
.control-facts .context{font-size:.94rem}
.empty-list{color:var(--dim);font-size:.9rem}
footer{display:flex;flex-wrap:wrap;gap:.7rem 1.3rem;align-items:center;border-top:var(--border);color:var(--dim);padding-block:1rem 2rem;font-size:.83rem;overflow-wrap:anywhere}
.skip{position:absolute;left:0;top:-10rem;padding:.75rem;background:var(--black);z-index:5}
.skip:focus{top:0}
@media(max-width:890px){.workspace{grid-template-columns:minmax(0,1fr) minmax(13.5rem,17rem);gap:1rem}.media-grid.paired{grid-template-columns:1fr}.scene-choice img{width:52px}}
@media(max-width:700px){body>header{align-items:center}.mode button{padding:.48rem .68rem}main{padding-top:1rem}.workspace{grid-template-columns:1fr}.viewer{grid-row:2}aside{grid-row:1;border-left:0;border-bottom:var(--border);padding:0 0 .85rem}.navigation{gap:.65rem}.navigation>h3{display:none}.navigation>label{display:flex;align-items:center;gap:.65rem}.navigation>label select{flex:1}.scene-list{display:flex;overflow-x:auto;padding:.2rem .12rem .4rem}.scene-choice{width:auto;flex:none;max-width:180px;padding:.42rem .55rem}.scene-choice img{display:none}.words small{font-size:.73rem}.search{grid-template-columns:2fr 1fr;gap:.55rem}.control-list{max-height:10.5rem}.media-grid.paired{grid-template-columns:repeat(2,minmax(0,1fr));gap:.48rem}.paired figcaption{font-size:.88rem}.transport button{padding:.35rem .56rem}.transport output{font-size:.72rem}body>header{padding-top:1.15rem}.detail-heading{margin-bottom:.75rem}}
@media(max-width:395px){.mast p{font-size:.78rem}.mode{flex-direction:column}.mode button{padding:.25rem .65rem}.transport input[type=range]{flex-basis:40%}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;animation:none!important;transition:none!important}}
</style>
</head>
<body>
<a class="skip" href="#content">Skip to handbook</a>
<header><div class="mast"><h1>Night Orchard VI</h1><p>Performance handbook</p><p id="catalog-counts" class="catalog-counts"></p><p id="edition-note" hidden></p></div>
<nav class="mode" aria-label="Handbook sections"><button type="button" id="scene-mode">Scenes</button><button type="button" id="control-mode">Controls</button></nav></header>
<main id="content" tabindex="-1">
<div class="workspace">
<section class="viewer" aria-labelledby="subject"><div class="detail-heading"><p id="location" class="metadata"></p><h2 id="subject"></h2></div>
<div id="facts"></div><div class="options" id="options"></div><div id="media"></div><div id="notes"></div></section>
<aside aria-label="Handbook navigation">
<div id="scene-nav" class="navigation"><h3>Scene banks</h3><label class="metadata">Bank<select id="banks"></select></label><div id="scene-list" class="scene-list" aria-label="Scenes in this bank"></div></div>
<div id="control-nav" class="navigation" hidden><h3>Find a control</h3><div class="search"><label>Search functions<input id="query" type="search" autocomplete="off" placeholder="Name or mapping"></label><label>Control group<select id="groups"></select></label></div><div id="control-list" class="control-list" aria-label="Matching controls"></div></div>
</aside></div><noscript>Enable JavaScript to select a scene or control in this local handbook.</noscript>
</main><footer id="project"></footer>
<script type="application/json" id="catalogue"><!-- CATALOGUE --></script>
<script>
'use strict';
const data=JSON.parse(document.getElementById('catalogue').textContent);
const banks=Array.isArray(data.banks)?data.banks:[];
const controls=Array.isArray(data.controls)?data.controls:[];
const $=id=>document.getElementById(id);
const allScenes=banks.flatMap((bank,b)=> (bank.scenes||[]).map((scene,s)=>({bank:b,scene:s,id:scene.id})));
const groups=[...new Set(controls.map(c=>c.group).filter(Boolean))];
$('catalog-counts').textContent=[banks.length+' '+(banks.length===1?'bank':'banks'),allScenes.length+' '+(allScenes.length===1?'route':'routes'),controls.length+' '+(controls.length===1?'control':'controls')].join(' · ');
if(data.edition_note){$('edition-note').textContent=data.edition_note;$('edition-note').hidden=false}
const state={mode:'scenes',bank:0,scene:0,control:0,left:0,right:1,compare:false,group:'',query:''};
let dispose=()=>{};
function element(tag,cls,text){const item=document.createElement(tag);if(cls)item.className=cls;if(text!=null)item.textContent=text;return item}
function prose(value){if(value==null)return '';if(Array.isArray(value))return value.map(prose).filter(Boolean).join(' · ');return typeof value==='string'||typeof value==='number'?String(value):''}
function containedUrl(raw){
  if(typeof raw!=='string'||!raw.trim())return '';
  try{const uri=new URL(raw,location.href);
    if(uri.protocol==='file:'&&location.protocol==='file:')return uri.href;
    if(['http:','https:'].includes(uri.protocol)&&uri.origin===location.origin)return uri.href;
  }catch(e){}return '';
}
function evidence(value){
  if(!value)return null;
  const obj=typeof value==='object';
  const label=obj?prose(value.label||value.title||value.text):prose(value);
  const raw=obj?value.url||value.href||value.path:label;
  const looksLikeLink=obj&&raw||typeof raw==='string'&&(/^(\.\.?\/|\/|#)/.test(raw)||/^[^\s]+\.(?:html?|md|json|magic|fs|pdf|mp4|jpg|png)(?:[#?].*)?$/i.test(raw));
  let url=looksLikeLink?containedUrl(raw):'';
  if(!url&&typeof raw==='string'&&/^https?:\/\//i.test(raw))url=raw;
  if(!url)return label?element('span','',label):null;
  const name=typeof raw==='string'?raw.split('/').pop().split(/[?#]/)[0]:'';
  let readable=name;try{readable=decodeURIComponent(name)}catch(e){}
  const a=element('a','',obj&&label?label:readable||label);a.href=url;return a;
}
function sourceLine(target,value,prefix){
  const sources=Array.isArray(value)?value:[value];const items=sources.map(evidence).filter(Boolean);if(!items.length)return;
  const line=element('p','media-info');line.append(document.createTextNode(prefix+' '));items.forEach((item,i)=>{if(i)line.append(document.createTextNode(' · '));line.append(item)});target.append(line)
}
function button(text,active,action){const b=element('button','',text);b.type='button';b.setAttribute('aria-pressed',String(active));b.addEventListener('click',action);return b}
function fillSelect(select,items,value){
  select.replaceChildren(...items.map(([key,label])=>new Option(label,key)));
  select.value=String(value);
}
function labelledSelect(caption,values,value,change){
  const label=element('label','',caption);const s=element('select');fillSelect(s,values,value);
  s.addEventListener('change',()=>change(Number(s.value)));label.append(s);return label;
}
function selectedScene(){return banks[state.bank]?.scenes?.[state.scene]}
function selectedControl(){return controls[state.control]}
function symbol(scene){return scene?.slot==null?'':'Slot '+(Number(scene.slot)+1)}
function titleOf(v,i){return prose(v?.label||v?.title||v?.role)||'State '+(i+1)}
function items(){return state.mode==='scenes'?(selectedScene()?.variants||[]):(selectedControl()?.states||[])}
function updateHash(){
  const id=state.mode==='scenes'?selectedScene()?.id:selectedControl()?.id;if(!id)return;
  const p=new URLSearchParams();p.set(state.mode==='scenes'?'scene':'control',id);
  if(state.left)p.set('view',state.left+1);if(state.compare&&items().length>1)p.set('with',state.right+1);
  const next='#'+p.toString();if(location.hash!==next)history.replaceState(null,'',next);
}
function chooseScene(b,s=0){state.mode='scenes';state.bank=b;state.scene=s;resetViews();draw()}
function chooseControl(index){state.mode='controls';state.control=index;resetViews();draw()}
function resetViews(){state.left=0;state.right=1;state.compare=state.mode==='controls'&&items().length>1}
function restore(){
  const hash=new URLSearchParams(location.hash.slice(1));
  const findScene=allScenes.find(entry=>String(entry.id)===hash.get('scene'));
  const findControl=controls.findIndex(c=>String(c.id)===hash.get('control'));
  if(findScene){state.mode='scenes';state.bank=findScene.bank;state.scene=findScene.scene}
  else if(findControl>=0){state.mode='controls';state.control=findControl}
  else if(!banks.length&&controls.length){state.mode='controls'}
  resetViews();const list=items(),left=Number(hash.get('view'))-1,right=Number(hash.get('with'))-1;
  if(left>=0&&left<list.length)state.left=left;
  if(right>=0&&right<list.length&&right!==state.left){state.right=right;state.compare=true}
  if(state.right===state.left)state.right=state.left===0?1:0;
  draw();
}
function sceneNav(){
  fillSelect($('banks'),banks.map((b,i)=>[i,b.title]),state.bank);
  const list=$('scene-list');list.replaceChildren();
  (banks[state.bank]?.scenes||[]).forEach((scene,i)=>{
    const b=button('',i===state.scene,()=>chooseScene(state.bank,i));b.className='scene-choice';b.dataset.scene=scene.id;
    const poster=containedUrl(scene.variants?.[0]?.poster);if(poster){const im=element('img');im.src=poster;im.alt='';im.loading='lazy';im.decoding='async';b.append(im)}
    const words=element('span','words',scene.title);if(symbol(scene))words.append(element('small','',symbol(scene)));b.append(words);list.append(b);
  });
}
function filteredControls(){
  const q=state.query.toLocaleLowerCase().trim();
  return controls.map((c,i)=>[c,i]).filter(([c])=>(!state.group||c.group===state.group)&&(!q||
    [c.id,c.title,c.mapping,c.description,c.context,c.group].map(prose).join(' ').toLocaleLowerCase().includes(q)));
}
function controlNav(matches){
  const list=$('control-list');list.replaceChildren();let lastGroup;
  const ordered=[...new Set(matches.map(([c])=>c.group||''))];
  ordered.forEach(group=>{
    if(group&&group!==lastGroup)list.append(element('h3','group-name',group));lastGroup=group;
    matches.filter(([c])=>(c.group||'')===group).forEach(([c,i])=>{
      const b=button('',i===state.control,()=>chooseControl(i));b.dataset.control=c.id;b.className='control-choice';
      const words=element('span','words',c.title);if(c.mapping)words.append(element('small','',prose(c.mapping)));b.append(words);list.append(b);
    });
  });
  if(!matches.length)list.append(element('p','empty-list','No matching controls. Try another name or group.'));
}
function chooseView(side,value){const other=side==='left'?'right':'left';
  if(state[other]===value)state[other]=state[side];state[side]=value;draw();
}
function viewerOptions(list){
  const box=$('options');box.replaceChildren();if(list.length<2)return;
  const values=list.map((v,i)=>[i,titleOf(v,i)]);
  box.append(labelledSelect(state.mode==='scenes'?'Artwork':'First state',values,state.left,v=>chooseView('left',v)));
  if(state.compare)box.append(labelledSelect('Compare with',values,state.right,v=>chooseView('right',v)));
  const toggle=button('Compare',state.compare,()=>{state.compare=!state.compare;draw()});
  toggle.id='compare';box.append(toggle);
}
function part(item,index,paired){
  const fig=element('figure','shot');const stage=element('div','stage');fig.append(stage);
  const url=containedUrl(item.video),poster=containedUrl(item.poster);let video=null;
  if(url){
    video=element('video');video.setAttribute('playsinline','');video.preload='metadata';video.controls=!paired;
    video.setAttribute('aria-label',titleOf(item,index));if(poster)video.poster=poster;
    video.addEventListener('error',()=>{if(!fig.isConnected)return;const error=element('p','media-error','The video could not be loaded.');error.setAttribute('role','status');fig.append(error)},{once:true});
    video.src=url;stage.append(video);
  }else if(poster){const img=element('img');img.src=poster;img.alt=titleOf(item,index);stage.append(img)}
  else{stage.append(element('p','empty',item.availability||'No recording for this state.'))}
  const cap=element('figcaption');const label=titleOf(item,index);
  cap.append(element('strong','',item.role&&item.role!==label?label+' · '+item.role:label));
  if(item.caption)cap.append(element('p','caption',prose(item.caption)));
  sourceLine(cap,item.source,'Source');fig.append(cap);return {fig,video};
}
function seconds(value){const s=Math.floor(Math.max(0,value||0));return Math.floor(s/60)+':'+String(s%60).padStart(2,'0')}
function pairTransport(box,videos){
  const bar=element('div','transport');bar.setAttribute('aria-label','Comparison playback');
  const play=element('button','','Play both');play.type='button';
  const mute=element('button','','Mute');mute.type='button';
  const slider=element('input');slider.type='range';slider.min='0';slider.max='0';slider.step='.01';slider.value='0';slider.setAttribute('aria-label','Comparison time');
  const time=element('output');time.setAttribute('aria-label','Playback time');
  bar.append(play,mute,slider,time);box.append(bar);
  let muted=false,running=false,frame=0,at=0,origin=0,destroyed=false;
  const span=()=>Math.max(0,...videos.map(v=>Number.isFinite(v.duration)?v.duration:0));
  function detail(){
    const end=span();slider.max=String(end);slider.disabled=!end;slider.value=String(at);
    time.textContent=seconds(at)+' / '+seconds(end);play.textContent=running?'Pause both':end&&at>=end-.03?'Replay both':'Play both';
    mute.textContent=muted?'Unmute':'Mute';mute.setAttribute('aria-pressed',String(muted));
  }
  function volumes(){videos.forEach((v,i)=>{v.muted=muted||i!==0})}
  function align(force){
    videos.forEach(v=>{
      if(v.readyState<1||!Number.isFinite(v.duration))return;
      const target=Math.min(at,v.duration);
      if(force||Math.abs(v.currentTime-target)>.14)v.currentTime=target;
      if(v.duration<=at+.015){if(!v.paused)v.pause()}
      else if(running&&v.paused)v.play().catch(()=>{});
    });
  }
  function tick(now){
    if(destroyed||!running)return;const end=span();at=(now-origin)/1000;
    if(end&&at>=end){at=end;running=false;align(true);detail();return}
    align(false);detail();frame=requestAnimationFrame(tick);
  }
  function stop(){running=false;cancelAnimationFrame(frame);videos.forEach(v=>v.pause());detail()}
  play.addEventListener('click',()=>{
    if(running){stop();return}const end=span();if(end&&at>=end-.03)at=0;
    running=true;origin=performance.now()-at*1000;volumes();align(true);videos.forEach(v=>{
      if(!v.error&&(!Number.isFinite(v.duration)||at<v.duration))v.play().catch(()=>{});
    });detail();frame=requestAnimationFrame(tick);
  });
  mute.addEventListener('click',()=>{muted=!muted;volumes();detail()});
  slider.addEventListener('input',()=>{at=Number(slider.value);origin=performance.now()-at*1000;align(true);detail()});
  videos.forEach(v=>v.addEventListener('loadedmetadata',detail));volumes();detail();
  return ()=>{destroyed=true;stop()};
}
function drawMedia(list){
  dispose();const box=$('media');box.replaceChildren();
  if(!list.length){box.append(element('p','empty-list','No demonstration recorded.'));dispose=()=>{};return}
  const paired=state.compare&&list.length>1;const indices=paired?[state.left,state.right]:[state.left];
  const grid=element('div','media-grid'+(paired?' paired':''));box.append(grid);
  const videos=[];indices.forEach(i=>{const side=part(list[i],i,paired);grid.append(side.fig);if(side.video)videos.push(side.video)});
  let endPair=()=>{};
  if(paired&&videos.length===2)endPair=pairTransport(box,videos);
  else videos.forEach(v=>v.controls=true);
  dispose=()=>{endPair();videos.forEach(v=>{v.pause();v.removeAttribute('src');v.load()})};
}
function draw(){
  const isScene=state.mode==='scenes';$('scene-mode').setAttribute('aria-pressed',String(isScene));
  $('control-mode').setAttribute('aria-pressed',String(!isScene));$('scene-nav').hidden=!isScene;$('control-nav').hidden=isScene;
  let matches=[];if(isScene)sceneNav();else{matches=filteredControls();if(!matches.some(([,i])=>i===state.control)){state.control=matches[0]?.[1]??-1;resetViews()}controlNav(matches)}
  const subject=isScene?selectedScene():selectedControl();const facts=$('facts'),notes=$('notes');facts.replaceChildren();notes.replaceChildren();
  if(!subject){$('location').textContent='';$('subject').textContent=isScene?'No scenes available':'No control selected';viewerOptions([]);dispose();$('media').replaceChildren();dispose=()=>{};return}
  $('location').textContent=isScene?[banks[state.bank].title,symbol(subject)].filter(Boolean).join(' / '):prose(subject.group);
  $('subject').textContent=subject.title;
  if(!isScene){
    const f=element('div','control-facts');
    if(subject.mapping)f.append(element('p','mapping',prose(subject.mapping)));
    if(subject.description)f.append(element('p','caption',prose(subject.description)));
    if(subject.context)f.append(element('p','context',prose(subject.context)));
    sourceLine(f,subject.source,'Source');facts.append(f);
  }else if(subject.tip)notes.append(element('p','tip',prose(subject.tip)));
  viewerOptions(items());drawMedia(items());updateHash();
}
$('banks').addEventListener('change',()=>chooseScene(Number($('banks').value)));
$('query').addEventListener('input',()=>{state.query=$('query').value;draw()});
$('groups').addEventListener('change',()=>{state.group=$('groups').value;draw()});
fillSelect($('groups'),[['','All groups'],...groups.map(group=>[group,group])],'');
$('scene-mode').addEventListener('click',()=>{if(state.mode!=='scenes'){state.mode='scenes';resetViews();draw()}});
$('control-mode').addEventListener('click',()=>{if(state.mode!=='controls'){state.mode='controls';resetViews();draw()}});
if(data.guide){const guide=evidence(data.guide);if(guide)$('project').append(guide)}
if(data.project)sourceLine($('project'),data.project,'Project');if(data.revision)$('project').append(element('span','', 'Revision '+prose(data.revision)));
window.addEventListener('hashchange',()=>{if(location.hash.startsWith('#scene=')||location.hash.startsWith('#control='))restore()});restore();
</script></body></html>"""


def verify(page_path: Path, chrome: Path) -> dict:
    """Read-only check of every catalogue entry, plus real desktop/mobile playback."""
    from urllib.parse import parse_qs, urlsplit

    from playwright.sync_api import sync_playwright

    page_path = Path(page_path).resolve()
    source = page_path.with_name("manifest.json")
    if not source.is_file():
        raise ValueError(f"Cannot compare the published catalogue with {source}")
    original = json.loads(source.read_text(encoding="utf-8"))
    counts = dict(
        banks=0,
        scenes=0,
        variants=0,
        controls=0,
        control_states=0,
        posters=0,
        decoded_videos=0,
        comparisons=0,
        mobile_widths=0,
    )
    videos_seen = set()
    images_seen = set()
    page_errors = []
    console_csp = []
    requests = []

    def insist(condition, message):
        if not condition:
            raise AssertionError(message)

    def metadata(page, entry=None):
        media = page.locator("#media video")
        if entry is not None and entry.get("video"):
            insist(media.count() == 1, "Expected a single selected video")
            expected = page.evaluate("url=>new URL(url,location.href).href", entry["video"])
            insist(media.first.evaluate("v=>v.src") == expected, f"Wrong clip for {entry}")
        for video in media.all():
            video.evaluate("""async v=>{
              if(v.readyState>=1)return;
              await new Promise((resolve,reject)=>{
                const timer=setTimeout(()=>end(new Error('metadata timeout: '+v.src)),8500);
                function end(e){clearTimeout(timer);v.removeEventListener('loadedmetadata',ready);
                  v.removeEventListener('error',failed);e?reject(e):resolve()}
                function ready(){end()}function failed(){end(new Error('video '+v.error?.code+': '+v.src))}
                if(v.error){failed();return}v.addEventListener('loadedmetadata',ready);v.addEventListener('error',failed);
              });
            }""")
            info = video.evaluate("v=>[v.currentSrc,v.videoWidth,v.videoHeight,v.duration]")
            insist(info[1] > 0 and info[2] > 0 and info[3] > 0, f"Invalid video metadata {info}")
            if info[0] not in videos_seen:
                # Seeking forces an actual frame decode even with preload=metadata.
                decoded = video.evaluate("""async v=>{
                  const t=Math.min(.27,v.duration*.23);
                  await new Promise((resolve,reject)=>{
                    const timer=setTimeout(()=>end(new Error('seek timeout: '+v.src)),8500);
                    function end(e){clearTimeout(timer);v.removeEventListener('seeked',moved);
                      v.removeEventListener('error',failed);e?reject(e):resolve()}
                    function moved(){end()}function failed(){end(new Error('decode failed: '+v.src))}
                    v.addEventListener('seeked',moved);v.addEventListener('error',failed);v.currentTime=t;
                  });
                  const canvas=document.createElement('canvas');canvas.width=16;canvas.height=9;
                  const g=canvas.getContext('2d',{willReadFrequently:true});g.drawImage(v,0,0,16,9);
                  const pixels=g.getImageData(0,0,16,9).data;
                  return Array.from(pixels).some((value,i)=>i%4===3&&value===255);
                }""")
                insist(decoded, f"No opaque decoded frame for {info[0]}")
                videos_seen.add(info[0])
        if entry is not None and entry.get("poster"):
            url = entry["poster"]
            if url not in images_seen:
                size = page.evaluate(
                    """async url=>{const image=new Image();image.src=url;await image.decode();
                  return [image.naturalWidth,image.naturalHeight]}""",
                    url,
                )
                insist(min(size) > 0, f"Unreadable poster: {url}")
                images_seen.add(url)

    def pair_playback(page):
        bar = page.locator(".transport")
        videos = page.locator("#media video")
        insist(videos.count() == 2 and bar.is_visible(), "Comparison requires two videos and transport")
        durations = videos.evaluate_all("clips=>clips.map(v=>v.duration)")
        slider = bar.get_by_role("slider")
        shorter = min(durations)
        target = min(0.38, shorter * 0.22)
        slider.evaluate("(e,t)=>{e.value=t;e.dispatchEvent(new Event('input'))}", target)
        page.wait_for_function(
            "t=>[...document.querySelectorAll('#media video')].every(v=>!v.seeking&&Math.abs(v.currentTime-t)<.12)",
            arg=target,
        )
        bar.get_by_role("button", name="Play both").click()
        page.wait_for_function(
            "t=>[...document.querySelectorAll('#media video')].every(v=>v.currentTime>t+.07)", arg=target
        )
        bar.get_by_role("button", name="Pause both").click()
        times = videos.evaluate_all("clips=>clips.map(v=>v.currentTime)")
        insist(abs(times[0] - times[1]) < 0.19, "Comparison clocks diverged")
        insist(videos.evaluate_all("clips=>clips.every(v=>v.paused)"), "Comparison pause failed")
        bar.get_by_role("button", name="Mute", exact=True).click()
        insist(videos.evaluate_all("clips=>clips.every(v=>v.muted)"), "Comparison mute failed")
        bar.get_by_role("button", name="Unmute", exact=True).click()
        insist(videos.evaluate_all("clips=>!clips[0].muted&&clips[1].muted"), "Comparison plays double audio")
        if max(durations) - shorter > 0.15:
            target = shorter + 0.1
            slider.evaluate("(e,t)=>{e.value=t;e.dispatchEvent(new Event('input'))}", target)
            page.wait_for_function(
                "t=>[...document.querySelectorAll('#media video')].every(v=>!v.seeking&&Math.abs(v.currentTime-Math.min(v.duration,t))<.13)",
                arg=target,
            )
        counts["comparisons"] += 1

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=str(chrome),
            headless=True,
            args=["--disable-gpu", "--mute-audio", "--allow-file-access-from-files"],
        )
        context = browser.new_context(
            offline=True, viewport={"width": 1440, "height": 950}, reduced_motion="reduce"
        )
        page = context.new_page()
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        page.on(
            "console",
            lambda msg: console_csp.append(msg.text) if "Content Security Policy" in msg.text else None,
        )
        page.on(
            "request",
            lambda req: requests.append(req.url) if req.url.startswith(("https:", "http:")) else None,
        )
        page.goto(page_path.as_uri())
        embedded = json.loads(page.locator("#catalogue").text_content())
        insist(embedded == original, "Published catalogue differs from manifest.json")
        banks = original.get("banks", [])
        controls = original.get("controls", [])
        shown = page.locator("#catalog-counts").inner_text()
        expected = [
            (len(banks), "bank"),
            (sum(len(b.get("scenes", [])) for b in banks), "route"),
            (len(controls), "control"),
        ]
        insist(
            shown == " · ".join(f"{n} {name}{'' if n == 1 else 's'}" for n, name in expected),
            "Visible catalogue totals differ from manifest",
        )
        guide = original.get("guide")
        if isinstance(guide, dict) and guide.get("url"):
            expected_url = page.evaluate("s=>new URL(s,location.href).href", guide["url"])
            insist(
                page.locator("footer a").evaluate_all(
                    "(links,url)=>links.some(link=>link.href===url)", expected_url
                ),
                "Missing guide link",
            )
        insist(page.locator("#banks option").count() == len(banks), "Bank count differs from manifest")
        for bank_index, bank in enumerate(banks):
            page.locator("#banks").select_option(str(bank_index))
            counts["banks"] += 1
            scenes = bank.get("scenes", [])
            insist(
                page.locator("#scene-list button").count() == len(scenes), f"Missing slots in {bank['title']}"
            )
            for index, scene in enumerate(scenes):
                page.locator("#scene-list button").nth(index).click()
                insist(page.locator("#subject").inner_text() == scene["title"], f"Wrong scene: {scene['id']}")
                insist(
                    f"Slot {int(scene['slot']) + 1}" in page.locator("#location").inner_text(),
                    "Wrong physical slot",
                )
                insist(
                    parse_qs(urlsplit(page.url).fragment).get("scene") == [str(scene["id"])],
                    "Scene hash mismatch",
                )
                counts["scenes"] += 1
                variants = scene.get("variants", [])
                for i, entry in enumerate(variants):
                    if len(variants) > 1:
                        page.locator("#options select").first.select_option(str(i))
                    metadata(page, entry)
                    counts["variants"] += 1
        if controls:
            page.get_by_role("button", name="Controls", exact=True).click()
            insist(page.locator("#control-list button").count() == len(controls), "Missing control functions")
        chosen_control = None
        for i, control in enumerate(controls):
            # The display groups related functions; the catalogue may be otherwise ordered.
            identifier = str(control["id"])
            index = page.locator("#control-list button").evaluate_all(
                "(bs,id)=>bs.findIndex(b=>b.dataset.control===id)", identifier
            )
            insist(index >= 0, f"Missing control {identifier}")
            page.locator("#control-list button").nth(index).click()
            insist(page.locator("#subject").inner_text() == control["title"], f"Wrong control: {identifier}")
            counts["controls"] += 1
            states = control.get("states", [])
            if len(states) > 1:
                metadata(page)
                if chosen_control is None and all(s.get("video") for s in states[:2]):
                    pair_playback(page)
                    chosen_control = identifier
                page.locator("#compare").click()
            if not states:
                insist(page.locator("#media video").count() == 0, "Empty state retains old video")
            for n, entry in enumerate(states):
                if len(states) > 1:
                    page.locator("#options select").first.select_option(str(n))
                metadata(page, entry)
                counts["control_states"] += 1
        if controls:
            groups = list(dict.fromkeys(c.get("group") for c in controls if c.get("group")))
            if groups:
                group = groups[-1]
                page.locator("#groups").select_option(group)
                insist(
                    page.locator("#control-list button").count()
                    == sum(c.get("group") == group for c in controls),
                    "Group filter mismatch",
                )
                page.locator("#groups").select_option("")
            page.locator("#query").fill("xx_unmatched_handbook_query_xx")
            insist(
                page.locator("#control-list button").count() == 0
                and page.locator("#media video").count() == 0,
                "Empty search retains a concealed video",
            )
            needle = str(controls[-1]["id"])
            page.locator("#query").fill(needle)
            insist(page.locator("#control-list button").count() > 0, "Function ID search failed")
            page.locator("#query").fill("")
        if banks:
            target = next(
                (scene for bank in reversed(banks) for scene in reversed(bank.get("scenes", []))), None
            )
            if target:
                from urllib.parse import urlencode

                deep = page_path.as_uri() + "#" + urlencode({"scene": target["id"]})
                page.goto(deep)
                page.wait_for_function(
                    "name=>document.querySelector('#subject').textContent===name", arg=target["title"]
                )
                page.reload()
                page.wait_for_function(
                    "name=>document.querySelector('#subject').textContent===name", arg=target["title"]
                )
        if chosen_control:
            from urllib.parse import urlencode

            deep = page_path.as_uri() + "#" + urlencode({"control": chosen_control, "with": 2})
            page.goto(deep)
            page.wait_for_selector(".transport")
        for width in (390, 320):
            page.set_viewport_size({"width": width, "height": 844})
            for mode in ("Scenes", "Controls"):
                page.get_by_role("button", name=mode, exact=True).click()
                overflow = page.evaluate(
                    "document.documentElement.scrollWidth-document.documentElement.clientWidth"
                )
                insist(overflow <= 1, f"Mobile horizontal overflow {overflow}px at {width}px in {mode}")
            counts["mobile_widths"] += 1
        counts["posters"] = len(images_seen)
        counts["decoded_videos"] = len(videos_seen)
        insist(not page_errors, f"Browser errors: {page_errors}")
        insist(not console_csp, f"Local asset blocked: {console_csp}")
        insist(not requests, f"Unexpected network requests: {requests}")
        context.close()
        browser.close()
    print("Offline handbook passed", json.dumps(counts, sort_keys=True))
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", nargs="?", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--verify", type=Path, help="Exercise an existing local handbook in offline Chromium")
    parser.add_argument(
        "--chrome", type=Path, default=Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    )
    args = parser.parse_args()
    if args.verify:
        verify(args.verify, args.chrome)
        return
    if not args.manifest or not args.out:
        parser.error("Supply a manifest and --out, or --verify PAGE")
    args.out.write_text(render(json.loads(args.manifest.read_text())), encoding="utf-8")


if __name__ == "__main__":
    main()
