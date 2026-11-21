"""Generate the offline, deep-linkable Night Orchard VII scene preview gallery."""

import argparse
from contextlib import ExitStack
from functools import lru_cache
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from PIL import Image

from isf_studio import imported_images, source_metadata
from orchard_art_review import OffscreenRenderer
from orchard_revision_review import sheet
from orchard_lantern_review import (
    BASE,
    ORIGINAL,
    displaced_edges,
    edge_mask,
    edge_neighbors,
    original,
    show,
    world_first_pass,
)
from orchard_lantern import EDITION, ROUTES, WORLD_INDEX
import magicproj as mp
import orchard_lantern as lantern

ROOT = Path(__file__).resolve().parents[1]
PROJECT = EDITION / "Night Orchard VII.magic"
OUT = EDITION / "review" / "previews"
VIEWS = ("signature", "overhead", "isometric", "low")
LABELS = ("Signature", "Overhead", "Isometric", "Low perspective")
STAGES = ("opening", "after-travel")
CLOCKS = (0.0, 58.0)
SIZE = (480, 270)
FPS = 12
FRAMES = 30

# Each camera was selected for the subject's silhouette and travel direction.
FEATURE = {
    "Destroyer Passage": "signature",
    "Echo Sounding": "signature",
    "Dune Freight": "signature",
    "Occultation Station": "isometric",
    "Twin Suns": "low",
    "Trench Run": "signature",
    "Hyperdrive": "signature",
    "Cloud City": "low",
    "Ring Shepherd": "isometric",
    "Solar Sail": "isometric",
    "Singularity": "signature",
    "Magnetar": "low",
    "Mycelium Relay": "isometric",
    "Reef Engine": "signature",
    "Glass Hive": "overhead",
    "Spore Fleet": "signature",
    "Asteroid Foundry": "low",
    "Gravity Loom": "isometric",
    "Ion Choir": "low",
    "Clockwork Eclipse": "overhead",
    "Lava Ballet": "low",
    "Paper Comet": "signature",
    "Velvet Radar": "overhead",
    "Porcelain Storm": "isometric",
    "Disco Jungle": "low",
    "Dark Buildup": "signature",
    "Peak": "isometric",
    "Release": "signature",
    "Lantern Fair": "signature",
    "Briar Causeway": "signature",
    "Puppet Mill": "low",
    "Shadow Parade": "signature",
    "Bathyal Engine": "signature",
}


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def banks():
    return (*show.banks_for_edition(7), ("Encounter", ("Bathyal Engine",)))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


@lru_cache(maxsize=None)
def shader_sources(path):
    images = imported_images(path, source_metadata(path)[2]).values()
    return {str(p.relative_to(ROOT)): digest(p) for p in [path, *images]}


def art_source(graph, title):
    """Resolve the actual default signature from branches present in the VII project."""
    nodes = mp.scene_nodes(mp.find_scene(graph, title))
    by_path = {Path(n.get("isfFilename")).resolve(): n for n in nodes if n.get("isfFilename")}
    path, vignette = ROUTES[title]
    world_file = shipping_world(title)
    if world_file.resolve() not in by_path:
        raise ValueError(f"{title} has no {world_file.name} branch in {PROJECT.name}")
    if title in original.BANK[1] and ORIGINAL in by_path:
        return ORIGINAL, {"episode": original.BANK[1].index(title)}
    # The candidate must occur as an actual generator in this edition's scene.
    expected = {title.replace(" ", "")}
    if title in show.CINEMA_SCENES:
        expected.add(show.CINEMA_SCENES[title].stem)
    if title in show.EDITION3_SHADERS:
        expected.add(show.EDITION3_SHADERS[title].stem)
    candidates = [p for p in by_path if p.stem.removesuffix("Lens") in expected and p != world_file]
    if len(candidates) == 1:
        return candidates[0], {}
    if candidates:
        raise ValueError(f"Ambiguous original generators for {title}: {candidates}")
    if path.resolve() not in by_path:
        raise ValueError(f"Unknown signature source for {title} in {PROJECT.name}")
    return path, {"vignette": vignette}


def shipping_world(title):
    return lantern.world_shader(title)


@lru_cache(maxsize=None)
def uniform_names(source):
    return {item["NAME"] for item in source_metadata(source)[2]["INPUTS"]}


def state(title, view, travel, fixed):
    clock = BASE["motionClock"] + travel
    common = dict(BASE, motionClock=clock, fireAge=4.0, smokeAge=9.0, worldSeed=0.33)
    if view == "signature":
        return dict(common, **fixed, cameraZoom=0.5, lensZoom=0.5, structure=0.46)
    return dict(
        common,
        sceneIndex=WORLD_INDEX[title],
        projection=VIEWS.index(view),
        journeyClock=travel,
        shotJourney=travel,
        cameraZoom=0.51,
        weather=0.52,
    )


def atomic_text(path, content):
    if not path.exists() or path.read_text() != content:
        tmp = path.with_name("." + path.name + ".new")
        tmp.write_text(content)
        tmp.replace(path)


def encode(path, frames):
    height, width = frames.shape[1:3]
    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{width}x{height}",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(path),
    ]
    subprocess.run(command, input=frames.tobytes(), check=True)


def plan_scene(graph, out, title, bank, with_motion, force):
    art, fixed = art_source(graph, title)
    scene_id, featured = slug(title), FEATURE[title]
    scene = dict(id=scene_id, title=title, bank=bank, featured=featured, views={})
    media = out / "media" / scene_id
    media.mkdir(parents=True, exist_ok=True)
    groups = defaultdict(list)
    for view, label in zip(VIEWS, LABELS, strict=True):
        source = art if view == "signature" else shipping_world(title)
        valid = uniform_names(source)

        def at(clock):
            return {k: v for k, v in state(title, view, clock, fixed).items() if k in valid}

        mark = media / (view + ".json")
        saved = json.loads(mark.read_text()) if mark.exists() else {}
        prefix = "media/" + scene_id + "/" + view
        route = dict(
            title=label,
            source=str(source.relative_to(ROOT)),
            assets=shader_sources(source),
            controls=[at(t) for t in CLOCKS],
            hashes={},
        )
        # Each stage owns its cache key. Turning clips on never invalidates the posters.
        for index, key in enumerate((*STAGES, "film")):
            if key == "film" and (view != featured or not with_motion):
                continue
            start = 0.0 if view == "signature" else 30.0
            states = [
                at(t) for t in ([CLOCKS[index]] if index < 2 else [start + i / FPS for i in range(FRAMES)])
            ]
            settings = dict(
                version=3,
                sources=shader_sources(source),
                states=states,
                size=SIZE,
                export=key,
                quality=89,
                fps=FPS if index == 2 else None,
            )
            fingerprint = sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest()
            path = prefix + ("-motion.mp4" if key == "film" else "-" + key + ".jpg")
            route[key] = path
            route.setdefault("keys", {})[key] = fingerprint
            if not force and saved.get("keys", {}).get(key) == fingerprint and (out / path).is_file():
                filehash = digest(out / path)
                if saved.get("hashes", {}).get(key) == filehash:
                    route["hashes"][key] = filehash
                    if key in saved.get("provenance", {}):
                        route.setdefault("provenance", {})[key] = saved["provenance"][key]
                    continue
            groups[source].append((route, key, states))
        scene["views"][view] = route
    return scene, groups


def render_group(gpu, source, jobs, out, work):
    program = world_first_pass(source, work) if source_metadata(source)[2].get("PASSES") else source
    states = [frame for _, _, frames in jobs for frame in frames]
    expected = jobs[0][0]["assets"]

    def verify_sources():
        if any(digest(ROOT / name) != fingerprint for name, fingerprint in expected.items()):
            raise ValueError(f"{source.name} or one of its textures changed during rendering; run again")

    verify_sources()
    spool = work / "frames.rgba"
    with spool.open("wb") as stream:
        gpu.write_rgba(program, states, size=SIZE, output=stream)
    verify_sources()
    w, h = SIZE
    if spool.stat().st_size != len(states) * w * h * 4:
        raise IOError(f"Incomplete image stream from {source.name}")
    opened = np.memmap(spool, mode="r", dtype=np.uint8, shape=(len(states), h, w, 4))
    cursor = 0
    for route, key, states in jobs:
        frames = opened[cursor : cursor + len(states), ::-1, :, :3]
        cursor += len(states)
        dest = out / route[key]
        with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
            tmp = Path(scratch) / dest.name
            if key == "film":
                if not np.any(frames[0] != frames[-1]):
                    raise ValueError(f"{dest.name} has zero motion")
                encode(tmp, frames)
            else:
                Image.fromarray(frames[0]).save(tmp, quality=89, subsampling=0, optimize=True)
            tmp.replace(dest)
        route["hashes"][key] = digest(dest)
        # Checkpoint each successful media file even if a later render is interrupted.
        mark = dest.parent / (next(name for name in VIEWS if dest.name.startswith(name + "-")) + ".json")
        atomic_text(mark, json.dumps(route, indent=2) + "\n")
    del frames, opened
    spool.unlink()


STYLE = """
:root{color-scheme:dark;font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:#101313;color:#edf0e9}
*{box-sizing:border-box}body{margin:0}main{max-width:1360px;margin:auto;padding:32px clamp(18px,4vw,64px) 72px}
header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #46504a;padding-bottom:18px}
header a{font-weight:650;color:#f0f3ec;text-decoration:none}header span,.source{font-size:.8rem;color:#b5c1b7}
h1{font-size:clamp(2.1rem,4vw,3.8rem);line-height:1.05;font-weight:540;letter-spacing:-.055em;margin:.7em 0 .5em}h2{font-size:1.15rem;font-weight:540;margin:2.1rem 0 .75rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:15px}.card{color:inherit;text-decoration:none;display:block}.card img,figure img,video{display:block;width:100%;aspect-ratio:16/9;object-fit:contain;background:#060807}
.card b{display:block;margin-top:.55em;font-size:.96rem;font-weight:540}.card:hover b,.card:focus-visible b,nav a:hover{color:#d1ef81}
a:focus-visible{outline:2px solid #d1ef81;outline-offset:4px}.card img,figure img,video{border:1px solid #404a43}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 20px}nav a,.back{font-size:.87rem;color:#d5dfd6;text-decoration:none;border:1px solid #435047;padding:7px 12px;border-radius:30px}
nav a[aria-current=page]{background:#d1ef81;color:#192215;border-color:#d1ef81}.back{display:inline-block;margin-top:24px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}figure{margin:0}figcaption{color:#c5cfc6;margin:.5em 0;font-size:.9rem}
video{max-width:760px}.source{margin-top:20px}.galleryLabel{margin-top:32px}
[hidden]{display:none!important}@media(max-width:700px){main{padding-top:18px}.pair{grid-template-columns:1fr}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.source{word-break:break-all}}
"""

RESOLVE = """
function selection(hash, scenes) {
  const parts = hash.replace(/^#/, '').split('/');
  if (!hash || hash === '#') return null;
  const scene = scenes.find(item => item.id === parts[0]);
  const view = parts[1] || (scene && scene.featured);
  if (parts.length > 2 || !scene || !Object.hasOwn(scene.views,view)) return null;
  return {scene, view};
}
"""
SCRIPT = """
const scenes = JSON.parse(document.querySelector('#manifest').textContent);
const gallery = document.querySelector('#gallery'), detail = document.querySelector('#detail');
const video = document.querySelector('video');
function showRoute() {
  const picked = selection(location.hash, scenes);
  video.pause(); video.removeAttribute('src'); video.removeAttribute('poster'); video.load();
  gallery.hidden = Boolean(picked); detail.hidden = !picked;
  if (!picked) { document.title = 'Scenes · Night Orchard VII'; return; }
  const {scene, view} = picked, item = scene.views[view];
  document.title = scene.title + ' · ' + item.title + ' · Night Orchard VII';
  document.querySelector('#subject').textContent = scene.title;
  document.querySelector('#bank').textContent = scene.bank;
  const nav = document.querySelector('nav'); nav.replaceChildren();
  for (const [id, camera] of Object.entries(scene.views)) {
    const a=document.createElement('a'); a.textContent=camera.title; a.href='#'+scene.id+'/'+id;
    if (id === view) a.setAttribute('aria-current','page'); nav.append(a);
  }
  for (const name of ['opening','after-travel']) {
    const img = document.querySelector('#'+name), available = Boolean(item[name]);
    img.hidden = !available;
    img.closest('figure').querySelector('.pending').hidden = available;
    if (available) { img.src = item[name]; img.alt = scene.title + ' · ' + item.title + ' · ' + name.replace('-', ' '); }
    else img.removeAttribute('src');
  }
  document.querySelector('#motion').hidden = !item.film;
  const filmLink=document.querySelector('#motion-switch'), featured=scene.views[scene.featured];
  filmLink.hidden=Boolean(item.film) || !featured.film;
  if(!filmLink.hidden) { filmLink.href='#'+scene.id+'/'+scene.featured; filmLink.textContent='Watch the '+featured.title.toLowerCase()+' clip'; }
  if (item.film) { video.poster=item.opening;video.src=item.film; }
  document.querySelector('#source').textContent = 'Silent offscreen shader render · ' + item.source.split('/').pop();
}
window.addEventListener('hashchange', () => {showRoute();window.scrollTo(0,0);});
showRoute();
"""


def page(scenes):
    cards = []
    for bank, titles in banks():
        group = [s for s in scenes if s["bank"] == bank]
        if not group:
            continue
        cards.append("<section><h2>" + escape(bank) + '</h2><div class="grid">')
        for scene in group:
            face = scene["featured"]
            title = escape(scene["title"])
            cards.append(
                f'<a class="card" href="#{scene["id"]}/{face}"><img loading="lazy" width="480" height="270" alt="" src="{scene["views"][face].get("opening") or scene["views"][face]["after-travel"]}"><b>{title}</b></a>'
            )
        cards.append("</div></section>")
    payload = json.dumps(scenes, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Scenes · Night Orchard VII</title><style>{STYLE}</style>
<main><header><a href="#">Night Orchard VII</a><span>Scene previews</span></header>
<div id="gallery"><h1>Scenes</h1>{"".join(cards)}</div>
<section id="detail" hidden><a class="back" href="#">All scenes</a><p id="bank" class="galleryLabel"></p><h1 id="subject"></h1>
<nav aria-label="Camera"></nav><div class="pair">
<figure><img id="opening" width="480" height="270"><p class="pending" hidden>Frame pending</p><figcaption>Opening</figcaption></figure>
<figure><img id="after-travel" width="480" height="270"><p class="pending" hidden>Frame pending</p><figcaption>After travel</figcaption></figure>
</div><section id="motion" hidden><h2>Motion preview</h2><video controls loop muted playsinline preload="metadata"></video></section>
<a id="motion-switch" class="back" hidden></a><p id="source" class="source"></p></section></main>
<script type="application/json" id="manifest">{payload}</script><script>{RESOLVE}{SCRIPT}</script></html>
"""


class AssetsInPage(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cards = []
        self.payload = None
        self.in_data = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("class") == "card":
            self.cards.append(a["href"])
        if tag == "script" and a.get("id") == "manifest":
            self.in_data = True

    def handle_data(self, data):
        if self.in_data:
            self.payload = json.loads(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_data = False


def validate(out, scenes, *, complete=True):
    shader_sources.cache_clear()
    reader = AssetsInPage()
    reader.feed((out / "index.html").read_text())
    if scenes != reader.payload:
        raise ValueError("The embedded page manifest differs from the published manifest")
    if complete and {s["title"] for s in scenes} != set(ROUTES):
        raise ValueError("The gallery must cover every routed subject and the Bathyal encounter")
    if len(reader.cards) != len(scenes) or len(set(reader.cards)) != len(scenes):
        raise ValueError("The gallery contains duplicate or missing scene links")
    ids = set()
    hashes = {view: set() for view in VIEWS}
    all_paths = set()
    selectors = []
    clip_hashes = set()
    edge_table = {v: {} for v in VIEWS}
    for scene in scenes:
        sid = scene["id"]
        if (
            sid != slug(scene["title"])
            or sid in ids
            or not set(scene["views"]).issubset(VIEWS)
            or (complete and list(scene["views"]) != list(VIEWS))
        ):
            raise ValueError(f"Invalid scene or missing view on {sid}")
        ids.add(sid)
        if "#" + sid + "/" + scene["featured"] not in reader.cards:
            raise ValueError(f"Missing card for {sid}")
        for name, view in scene["views"].items():
            selectors.append((sid, name))
            expected = view.get("assets", {})
            if not expected or expected != shader_sources(ROOT / view["source"]):
                raise ValueError(f"Stale shader or texture receipt on {sid}/{name}")
            visible = [key for key in STAGES if key in view]
            if not visible or (complete and len(visible) != 2):
                raise ValueError(f"Missing {name} frame on {sid}")
            poster = view["hashes"][visible[0]]
            if poster in hashes[name]:
                raise ValueError(f"Repeated {name} poster on {sid}")
            hashes[name].add(poster)
            for key in (*visible, *(() if "film" not in view else ("film",))):
                file = view[key]
                if file in all_paths or not file.startswith(f"media/{sid}/{name}-"):
                    raise ValueError(f"Shared or misrouted media URL for {sid}/{name}")
                p = out / file
                if digest(p) != view["hashes"][key]:
                    raise ValueError(f"Invalid preview media {file}")
                if key in STAGES:
                    with Image.open(p) as im:
                        if im.size != SIZE or im.format != "JPEG":
                            raise ValueError(f"Invalid still {file}")
                        if key == visible[0]:
                            edges = edge_mask(im)
                            edge_table[name][sid] = (edges, edge_neighbors(edges))
                else:
                    if view["hashes"][key] in clip_hashes:
                        raise ValueError(f"Repeated film content on {sid}")
                    clip_hashes.add(view["hashes"][key])
                    args = [
                        "ffprobe",
                        "-v",
                        "error",
                        "-select_streams",
                        "v:0",
                        "-show_entries",
                        "stream=codec_name,width,height,nb_frames",
                        "-of",
                        "json",
                        str(p),
                    ]
                    stream = json.loads(subprocess.check_output(args))["streams"][0]
                    if (
                        stream["codec_name"],
                        stream["width"],
                        stream["height"],
                        int(stream["nb_frames"]),
                    ) != ("h264", *SIZE, FRAMES):
                        raise ValueError(f"Invalid film stream in {file}")
                all_paths.add(file)
    # Execute the exact browser route resolver for every link, including unknown/stale hashes.
    js = (
        RESOLVE
        + """
const {scenes,selectors}=JSON.parse(require('fs').readFileSync(0,'utf8'));
for(const [scene,view] of selectors){
 const result=selection('#'+scene+'/'+view,scenes);
 if(!result || result.scene.id!==scene || result.view!==view)process.exit(1);
}
if(selection('#bad-scene/low',scenes)||selection('#'+scenes[0].id+'/bad-view',scenes))process.exit(2);
"""
    )
    subprocess.run(
        ["node", "-e", js], input=json.dumps(dict(scenes=scenes, selectors=selectors)).encode(), check=True
    )
    nearest = {}
    for view, images in edge_table.items():
        pairs = [
            (displaced_edges(a, b), left, right)
            for i, (left, a) in enumerate(images.items())
            for right, b in list(images.items())[i + 1 :]
            if np.any(a[0]) or np.any(b[0])
        ]
        if pairs:
            score, left, right = min(pairs)
            nearest[view] = dict(left=left, right=right, displaced_edges=score, pairs=len(pairs))
    return dict(
        scenes=len(scenes),
        view_urls=len(selectors),
        unique_media=len(all_paths),
        clips=len(clip_hashes),
        closest_opening_edges=nearest,
    )


def low_camera_sheet(out, scenes):
    """Twelve late, low-camera views of the actual published routes."""
    titles = (
        "Ring Shepherd",
        "Solar Sail",
        "Gravity Loom",
        "Glass Hive",
        "Ion Choir",
        "Bathyal Engine",
        "Echo Sounding",
        "Dune Freight",
        "Magnetar",
        "Lava Ballet",
        "Puppet Mill",
        "Spore Fleet",
    )
    lookup = {scene["title"]: scene for scene in scenes}
    rows = []
    for start in range(0, len(titles), 3):
        row = []
        for title in titles[start : start + 3]:
            view = lookup[title]["views"]["low"]
            with Image.open(out / view["after-travel"]) as image:
                row.append((np.array(image.convert("RGB")), f"{title} / low / travel {CLOCKS[1]:g}"))
        rows.append(row)
    dest = out / "Low camera after travel.jpg"
    with tempfile.TemporaryDirectory(dir=out) as folder:
        new = Path(folder) / dest.name
        sheet(new, rows)
        if not dest.is_file() or digest(new) != digest(dest):
            new.replace(dest)
    return dest


BROWSER_CHECK = r"""
const fs=require('node:fs'), {spawn}=require('node:child_process');
const {browser, profile, page, cases}=JSON.parse(fs.readFileSync(0,'utf8'));
const child=spawn(browser,['--headless','--disable-gpu','--disable-background-networking','--no-first-run',
  '--remote-debugging-pipe','--user-data-dir='+profile],{stdio:['ignore','ignore','ignore','pipe','pipe']});
let id=0, buff=''; const waiting=new Map();
child.stdio[4].on('data',chunk=>{
  buff+=chunk.toString(); let end;
  while((end=buff.indexOf('\0'))>=0){
    const message=JSON.parse(buff.slice(0,end)); buff=buff.slice(end+1);
    if(waiting.has(message.id)) {const [ok,bad]=waiting.get(message.id);waiting.delete(message.id);
      if(message.error)bad(new Error(message.error.message));else ok(message.result);}
  }
});
function call(method,params={},sessionId){return new Promise((ok,bad)=>{
  const seq=++id;waiting.set(seq,[ok,bad]);
  child.stdio[3].write(JSON.stringify({id:seq,method,params,sessionId})+'\0');
});}
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
(async()=>{
  const {targetId}=await call('Target.createTarget',{url:'about:blank'});
  const {sessionId}=await call('Target.attachToTarget',{targetId,flatten:true});
  const checked=[];
  for(const entry of cases){
    await call('Page.navigate',{url:page+entry.hash},sessionId);
    let actual=null;
    for(let i=0;i<60;i++){
      const q=await call('Runtime.evaluate',{expression:`(() => {
        const a=document.querySelector('#opening'),b=document.querySelector('#after-travel');
        return a&&b ? [document.title,a.getAttribute('src'),b.getAttribute('src'),
          a.complete&&a.naturalWidth,b.complete&&b.naturalWidth] : null;
      })()`,returnByValue:true},sessionId);
      actual=q.result.value;
      if(JSON.stringify(actual)===JSON.stringify(entry.expected))break;
      await pause(120);
    }
    if(JSON.stringify(actual)!==JSON.stringify(entry.expected))throw Error(entry.hash+' selected '+JSON.stringify(actual));
    checked.push(entry.hash);
  }
  console.log(JSON.stringify(checked));
})().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>child.kill());
"""


def validate_browser(out, scenes, executable):
    """Verify three real offline links through an isolated Chromium debugging pipe."""
    lookup = {s["id"]: s for s in scenes}
    desired = [("dune-freight", "isometric"), ("lantern-fair", "signature"), ("bathyal-engine", "overhead")]
    ready = [(sid, v) for sid, v in desired if sid in lookup and v in lookup[sid]["views"]]
    if not ready:
        ready = [(s["id"], s["featured"]) for s in scenes[:3]]
    cases = []
    for sid, view in ready:
        scene = lookup[sid]
        item = scene["views"][view]
        if not all(stage in item for stage in STAGES):
            continue
        cases.append(
            dict(
                hash="#" + sid + "/" + view,
                expected=[
                    f"{scene['title']} · {item['title']} · Night Orchard VII",
                    item["opening"],
                    item["after-travel"],
                    SIZE[0],
                    SIZE[0],
                ],
            )
        )
    with tempfile.TemporaryDirectory(prefix="orchard-browser-") as profile:
        job = dict(
            browser=str(executable),
            profile=profile,
            page=(out / "index.html").resolve().as_uri(),
            cases=cases,
        )
        run = subprocess.run(
            ["node", "-e", BROWSER_CHECK], input=json.dumps(job), text=True, capture_output=True, timeout=45
        )
        if run.returncode:
            raise ValueError(f"Browser validation failed: {run.stderr}")
        return json.loads(run.stdout)


def published_scenes(out, plans, *, complete):
    ready = []
    for scene in plans:
        views = {}
        for view, item in scene["views"].items():
            if not any(key in item["hashes"] for key in STAGES):
                continue
            if complete and set(item["keys"]) != set(item["hashes"]):
                continue
            views[view] = {k: v for k, v in item.items() if k not in item["keys"] or k in item["hashes"]}
        if views and (not complete or len(views) == len(VIEWS)):
            face = scene["featured"] if scene["featured"] in views else next(iter(views))
            ready.append({**scene, "views": views, "featured": face})
    if not ready:
        if complete:
            raise ValueError("No complete route previews were available")
        return []
    if complete and len(ready) != len(plans):
        raise ValueError("The render did not complete every requested view")
    atomic_text(out / "manifest.json", json.dumps(ready, indent=2) + "\n")
    atomic_text(out / "index.html", page(ready))
    return ready


def adopt_signature_boards(review_dir, out, scenes, groups):
    """Reuse unchanged signature stills from a measured Edition VII review."""
    receipt = json.loads((review_dir / "Render checks.json").read_text())
    if receipt.get("resolution") != [320, 180]:
        raise ValueError("Unrecognised board resolution")
    accepted = 0
    for scene in scenes:
        title = scene["title"]
        signature = scene["views"]["signature"]
        if title not in receipt["routes"] or "opening" in signature["hashes"]:
            continue
        path = ROOT / signature["source"]
        if not all(
            receipt["assets"].get(Path(name).name) == value for name, value in shader_sources(path).items()
        ):
            continue
        jobs = groups.get(path, [])
        found = next(
            (i for i, item in enumerate(jobs) if item[0] is signature and item[1] == "opening"), None
        )
        if found is None:
            continue
        bank, titles = next((b, t) for b, t in banks() if title in t)
        board = review_dir / (bank + ".jpg")
        row = titles.index(title)
        if not board.is_file():
            continue
        with Image.open(board) as im:
            expected_width = (5 if bank == "Lantern Run" else 4) * 480
            if im.size != (expected_width, 303 * len(titles)):
                raise ValueError(f"Unexpected layout in {board.name}")
            poster = im.crop((0, row * 303, 480, row * 303 + 270))
            dest = out / signature["opening"]
            with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                pending = Path(tmp) / dest.name
                poster.save(pending, quality=89, subsampling=0, optimize=True)
                pending.replace(dest)
        signature["hashes"]["opening"] = digest(dest)
        signature.setdefault("provenance", {})["opening"] = dict(
            board=board.name, sha256=digest(board), row=row, column=0
        )
        atomic_text(dest.parent / "signature.json", json.dumps(signature, indent=2) + "\n")
        jobs.pop(found)
        if not jobs:
            groups.pop(path)
        accepted += 1
    print(f"Accepted {accepted} individually traced Signature posters", flush=True)


def build(out, *, force=False, with_motion=True, titles=(), publish_only=False, review_dir=None):
    out.mkdir(parents=True, exist_ok=True)
    selected = set(titles)
    if selected - set(ROUTES):
        raise ValueError(f"Unknown routes {sorted(selected - set(ROUTES))}")
    if set(FEATURE) != set(ROUTES):
        raise ValueError("Assign an individual featured camera to each new route")
    graph = mp.read(PROJECT)
    scenes = []
    groups = defaultdict(list)
    for bank, group in banks():
        for title in group:
            if selected and title not in selected:
                continue
            scene, jobs = plan_scene(graph, out, title, bank, with_motion, force)
            scenes.append(scene)
            for source, items in jobs.items():
                groups[source].extend(items)
    if review_dir:
        adopt_signature_boards(review_dir, out, scenes, groups)
    if publish_only:
        published = published_scenes(out, scenes, complete=False)
        if not published:
            raise ValueError("No complete, current route receipts in the preview media directory")
    else:
        with tempfile.TemporaryDirectory(prefix="lantern-preview-world-") as scratch, ExitStack() as stack:
            gpu = stack.enter_context(OffscreenRenderer(accelerated=True)) if groups else None
            sources = sorted(groups, key=lambda s: (s.name.startswith("LanternWorldViews"), s.name))
            for n, source in enumerate(sources, 1):
                jobs = groups[source]
                print(
                    f"{n}/{len(sources)} {source.name} · {sum(len(item[2]) for item in jobs)} frames",
                    flush=True,
                )
                render_group(gpu, source, jobs, out, Path(scratch))
                published_scenes(out, scenes, complete=False)
        published = published_scenes(out, scenes, complete=True)
    receipt = validate(out, published, complete=not selected and not publish_only)
    atomic_text(out / "validation.json", json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument(
        "--force", action="store_true", help="Render again even when source and media hashes match"
    )
    p.add_argument("--stills-only", action="store_true", help="Skip the featured motion preview")
    p.add_argument(
        "--scene", action="append", default=[], help="Build selected scenes in a separate output directory"
    )
    p.add_argument(
        "--review-boards",
        type=Path,
        help="Reuse independently rendered, source-matched VII Signature posters from these labeled boards",
    )
    p.add_argument(
        "--publish-partial",
        action="store_true",
        help="Publish locally completed, source-verified routes without rendering",
    )
    p.add_argument(
        "--low-sheet",
        action="store_true",
        help="Export twelve verified late-travel low-camera scenes for visual review",
    )
    p.add_argument(
        "--browser",
        type=Path,
        help="Verify real file URLs and image decoding with this headless Chromium executable",
    )
    p.add_argument("--check", action="store_true", help="Validate an existing complete gallery")
    args = p.parse_args()
    if args.scene and args.out.resolve() == OUT.resolve():
        p.error("Use a separate --out for a partial gallery")
    if args.check:
        scenes = json.loads((args.out / "manifest.json").read_text())
        checks = validate(args.out, scenes)
        if args.low_sheet:
            checks["low_camera_sheet"] = low_camera_sheet(args.out, scenes).name
        if args.browser:
            checks["browser_decodes"] = validate_browser(args.out, scenes, args.browser)
        atomic_text(args.out / "validation.json", json.dumps(checks, indent=2) + "\n")
        print(json.dumps(checks), flush=True)
    else:
        build(
            args.out,
            force=args.force,
            with_motion=not args.stills_only,
            titles=args.scene,
            publish_only=args.publish_partial,
            review_dir=args.review_boards,
        )
