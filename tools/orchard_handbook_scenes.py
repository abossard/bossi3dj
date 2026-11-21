"""Build the Night Orchard VI handbook's short, locally playable scene examples.

.venv/bin/python tools/orchard_handbook_scenes.py --out magic/showcase/edition6/handbook
The published Syphon takes and their measured Magic cue receipts are the sources.
"""
import argparse
from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import quote

from orchard_instrument_atlas import (
    ALTERNATE_TIPS, playing_note, production_render_hash, relative_link, route_inventory, solo_note,
)
import magicproj
import night_orchard as show

FPS = 24
WIDTH = 640
VERSION = 2
ATLAS = show.EDITION5 / "review/instrument"
DEFAULT = show.EDITION6 / "handbook"
LOCAL = show.SHOW / "review/local"
V_PROJECT = show.EDITION5 / "Night Orchard V MIDImix Audio Bridge.magic"
VI_PROJECT = show.EDITION6 / "Night Orchard VI MIDImix Audio Bridge.magic"
NEW_FACES = {
    "Reef Engine": ("Sun Shelf", "Withdrawal"),
    "Spore Fleet": ("High Wind", "Dehiscence"),
    "Mycelium Relay": ("Ghost Veins", "Ember Shelves"),
    "Gravity Loom": ("Jacquard mill", "Suspended silk"),
    "Clockwork Eclipse": ("Brass orrery", "Observatory iris"),
}
LANTERN = (
    ("Lantern Fair", "Paper fair", "Fair before dawn", "Run past the fairground booths. Raise Opposite to reveal the wheel above the shuttered stalls."),
    ("Briar Causeway", "Rose arch", "Winter ossuary", "Jump as the token reaches the courier. Use a wide lens to see the foreground thorns pass the distant trees."),
    ("Puppet Mill", "Puppet hoist", "Grated sluice", "Keep the courier beside the moving hoist, then open Opposite for the wheel and the barred mill sluice."),
    ("Shadow Parade", "Ibis procession", "White Usher", "Let the procession pass before revealing the seated White Usher. Hold SOLO for a steady lantern glow."),
)

def read(path):
    return json.loads(path.read_text())

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def run(*args):
    return subprocess.check_output(args, stderr=subprocess.PIPE)

def packet_hash(path):
    return run("ffmpeg","-v","error","-i",str(path),"-map","0:v:0","-c","copy",
               "-f","hash","-hash","sha256","-").decode().strip().split("=")[-1]

def video_info(path):
    return json.loads(run("ffprobe","-v","error","-show_entries",
                          "stream=codec_type,codec_name,nb_frames,avg_frame_rate,width,height,duration",
                          "-of","json",str(path)))["streams"]

def slug(s):
    return re.sub(r"[^a-z0-9]+","-",s.lower()).strip("-")

@dataclass
class Movie:
    label: str
    path: Path
    sha: str
    audio: bool
    frames: int

def movie(label, tracked, heard, silent):
    streams=video_info(tracked)
    video=next(s for s in streams if s["codec_type"]=="video")
    if video["avg_frame_rate"] != "24/1":
        raise ValueError(f"Unexpected score frame rate in {tracked}")
    use_music=False
    if not silent and heard.is_file():
        # Prefer the listening copy only when its encoded pictures still match.
        try:
            use_music = packet_hash(heard) == packet_hash(tracked) and any(
                s["codec_type"] == "audio" for s in video_info(heard)
            )
        except (OSError, ValueError, subprocess.CalledProcessError):
            use_music = False
        if not use_music:
            print(f"{label}: using the verified silent capture because the local listening copy did not match.",
                  flush=True)
    path=heard if use_music else tracked
    return Movie(label,path,digest(path),use_music,int(video["nb_frames"]))

def published():
    before=read(ATLAS/"performance.json")
    after=read(show.EDITION6/"review/live.json")
    acceptance=read(ATLAS/"acceptance.json")
    if not (all(acceptance["checks"].values()) and all(before["capture_checks"].values())
            and all(after["checks"].values()) and before["same_video"] and not before["failures"]):
        raise ValueError("The published capture checks are incomplete.")
    hashes=[production_render_hash(p) for p in (V_PROJECT,VI_PROJECT)]
    if (hashes != [before["render_sha256"],after["render_sha256"]]
            or hashes[0]!=acceptance["render_sha256"] or digest(V_PROJECT)!=before["production_sha256"]):
        raise ValueError("Capture receipts do not match the published projects and render assets.")
    old,new=[magicproj.read(p) for p in (V_PROJECT,VI_PROJECT)]
    routes=route_inventory()
    names=["Bathyal Engine",*(r["title"] for r in routes)]
    def shaders(tree,name):
        return [Path(n.get("isfFilename")).resolve() for n in magicproj.scene_nodes(
            magicproj.find_scene(tree,name)) if n.get("isfFilename")]
    for name in names:
        if not shaders(old,name) or shaders(old,name)!=shaders(new,name):
            raise ValueError(f"Edition VI inheritance changed in {name}")
    for title, *_ in LANTERN:
        if show.EDITION6/"shaders/LanternRun.fs" not in shaders(new,title):
            raise ValueError(f"Lantern Run generator missing from {title}")
    return routes,before,after,dict(edition_v=hashes[0],edition_vi=hashes[1],shared_scene_graphs=len(names))

@dataclass
class Cut:
    key: str
    movie: Movie
    start: int
    stop: int
    poster: int
    caption: str
    role: str
    title: str
    source: str
    crop: str=""

    def filename(self):
        return slug(self.key)

def cue_range(report, title, route, times, tests, use_age=True):
    """Check every selected picture against the nearest recorded routing/mix sample."""
    cue=report["cues"][title]
    checks=cue.get("checks",cue)
    if not checks or not all(checks.values()):
        raise ValueError(f"Unverified published cue: {title}")
    trace=report["trace"]
    clock=[p["sec"] for p in trace]
    ages=report.get("frame_times",{}).get("frame_age_ms",[])
    start,stop=times
    for frame in range(start,stop):
        sec=frame/FPS-(ages[frame]/1000 if use_age and ages else 0)
        idx=bisect_left(clock,sec)
        nearest=min(trace[max(0,idx-1):idx+1],key=lambda p:abs(sec-p["sec"]))
        if (abs(nearest["sec"]-sec)>.16 or nearest.get("RouteIndex")!=route or
                any(not lo <= nearest.get(key,0) <= hi for key,lo,hi in tests)):
            raise ValueError(f"{title} at frame {frame} failed route {route} or {tests}: {nearest}")
    return times

def scored_cuts(routes, before, after, tapes, out):
    banks=[dict(title=name,scenes=[]) for name,_ in show.banks_for_edition(6)]
    cuts=[]
    def add(scene, tape, key, start, stop, poster, caption, role, title, source, crop=""):
        cut=Cut(key,tapes[tape],start,stop,poster,caption,role,title,source,crop)
        if not 0<=start<=poster<stop<=cut.movie.frames:raise ValueError(cut)
        cuts.append(cut)
        name=cut.filename()
        scene["variants"].append(dict(title=title,role=role,video=quote("scenes/"+name+".mp4"),
            poster=quote("scenes/"+name+".jpg"),caption=caption,
            source=source+(" · with music" if cut.movie.audio else " · silent")))
    provenance="Edition V seven-bank Syphon tour · shader shared with Edition VI"
    for r in routes:
        title=r["title"];bank=r["bank"];slot=r["slot"];target=bank*4+slot
        scene=dict(id=slug(title),title=title,slot=slot,tip=r["tip"],variants=[])
        banks[bank]["scenes"].append(scene)
        cue=before["cues"][title]
        base=cue["begin_sec"]*FPS
        a,b=NEW_FACES.get(title,(r["a"],r["b"]))
        main_tests=[("EncounterMix",0,.001)] if title=="Destroyer Passage" else []
        if 1<=bank<=5:main_tests.append(("ArchivePrintMix",0,.001))
        if bank==6:main_tests.append(("ImmersionFocus" if title=="Release" else "MacroFocus",0,.001))
        start,stop=cue_range(before,title,target,(base+22,base+86),main_tests)
        add(scene,"tour",title,start,stop,cue["sampled_frames"][0]["frame"],
            f"Watch Opposite move from {a} to {b}. {playing_note('Main', r)} "
            f"{solo_note(r['generators'][0], r)}", "Main", f"{a} → {b}", provenance)
        for generator in r["generators"][1:]:
            role=generator["role"];label=generator["title"];subject=generator["stem"]
            cname=label if role=="Encounter" else title
            alternate=before["cues"][cname]
            base=alternate["begin_sec"]*FPS
            field={"Encounter":"EncounterMix","Archive":"ArchivePrintMix",
                   "Macro":"ImmersionFocus" if title=="Release" else "MacroFocus"}[role]
            if role=="Encounter":
                span=(base+24,base+140)
            elif role=="Macro" and title!="Peak":
                span=(base+112,base+142)
            else:
                span=(base+120,base+142)
            start,stop=cue_range(before,cname,target,span,[(field,.995,1.001)])
            add(scene, "tour", title+" "+subject, start, stop, alternate["sampled_frames"][2]["frame"],
                f"{ALTERNATE_TIPS[subject]} {playing_note(role, r)}",
                {"Macro":"Study"}.get(role,role), label, provenance)
            if role == "Archive":
                credits = generator["source"]
                current = scene["variants"][-1]
                current["source"] = [current["source"], {
                    "label": f"Archive credit · {credits['credit']}",
                    "url": relative_link(out, show.EDITION4 / "archive" / credits["manifest"]),
                }]
        if title=="Destroyer Passage":
            receipt=read(show.EDITION5/"review/Destroyer eclipse drop.json")
            assert_checks(receipt,title)
            if digest(show.EDITION5/"optics/DestroyerPassageLens.fs")!=receipt["project"]["shader_sha256"]:
                raise ValueError("Eclipse excerpt has a different optical shader")
            contact=round(receipt["first_open_solar_frame"]*FPS)
            add(scene,"eclipse","destroyer held eclipse",contact-120,contact+84,contact-24,
                "Hold SOLO through totality and release it as the star emerges behind the hull.",
                "Performance","Totality and release","Edition V eclipse performance · current shared optical shader")
        elif title=="Echo Sounding":
            receipt=read(show.EDITION5/"review/Echo Sounding comparison.json")
            if (receipt["new"]!="right" or receipt["failures"] or
                digest(show.EDITION5/"optics/EchoCrossingLens.fs")!=receipt["paired_project"]["new"]["sha256"]):
                raise ValueError("Walker comparison no longer describes the revised right panel")
            add(scene,"walker","echo walker crossing",8*FPS,17*FPS,13*FPS,
                "Watch the walking survey machine cross the ice as the lens closes in.",
                "Performance","Walker crossing","Edition V walker comparison · revised right-hand picture","crop=896:504:992:0")
        elif title=="Dune Freight":
            receipt=read(show.EDITION5/"review/Dune Freight bend comparison.json")
            assert_checks(receipt,title)
            if receipt["comparison_layout"]["right"]!="revised road bend":
                raise ValueError("Unexpected road bend comparison layout")
            mid=round(receipt["transitions"][1]["midpoint"]*FPS)
            add(scene,"bend","dune bent road",mid-6*FPS,mid+6*FPS,mid+2*FPS,
                "The crawler rounds the bend as the near outcrop uncovers the mesa.",
                "Earlier performance","Road bend study","Earlier Edition V road-bend comparison · revised right-hand picture","crop=960:540:960:0")
    for slot,(title,a,b,tip) in enumerate(LANTERN):
        scene=dict(id=slug(title),title=title,slot=slot,tip=tip,variants=[])
        banks[-1]["scenes"].append(scene)
        base=slot*10*FPS; target=28+slot
        for face,name,s,e,post,lo,hi in (("A",a,24,124,40,.07,.09),("B",b,144,232,178,.93,.95)):
            start,stop=cue_range(after,title,target,(base+s,base+e),
                [("RetroMix",.999,1.001),("FaceMix",lo,hi)],False)
            # Catch a real airborne sprite for each A poster.
            if face=="A":
                points=[p for p in after["trace"] if (start+1)/FPS<=p["sec"]<(stop-2)/FPS]
                peak=max(points,key=lambda p:p.get("RetroLeap",0))
                if peak.get("RetroLeap",0)>.60:post=round(peak["sec"]*FPS)+1-base
            add(scene,"lantern",title+" "+face,start,stop,base+post,tip if face=="A" else
                f"The courier crosses {name.lower()} with Opposite raised.","Face "+face,name,"Edition VI Lantern Run Syphon rehearsal")
    if [len(b["scenes"]) for b in banks] != [4]*8 or len({c.key for c in cuts})!=len(cuts):
        raise ValueError("Scene catalogue has missing routes or repeated media keys")
    return banks,cuts

def assert_checks(receipt,title):
    if not receipt["checks"] or not all(receipt["checks"].values()):
        raise ValueError(f"Performance score did not pass for {title}")


def publish_clip(cut, directory, *, force=False):
    """Store compact seekable excerpts and a poster, keyed by the source and frame range."""
    name = cut.filename()
    movie_path = directory / (name + ".mp4")
    poster_path = directory / (name + ".jpg")
    stamp = directory / (name + ".json")
    key = dict(version=VERSION, sha=cut.movie.sha, start=cut.start, stop=cut.stop,
               poster=cut.poster, audio=cut.movie.audio, crop=cut.crop, width=WIDTH)
    if not force and stamp.is_file() and movie_path.is_file() and poster_path.is_file():
        try:
            cached = read(stamp)
            if cached.get("inputs") == key and cached.get("outputs") == {
                "movie": digest(movie_path), "poster": digest(poster_path),
            }:
                return False
        except (OSError, ValueError, AttributeError):
            pass
    scale = f"scale={WIDTH}:-2:flags=" + ("neighbor" if "Lantern Run" in cut.movie.label else "lanczos")
    graphic = ",".join(filter(None, (cut.crop, scale, "setsar=1")))
    with tempfile.TemporaryDirectory(prefix=name + "-", dir=directory) as temp:
        temp = Path(temp)
        staged_movie = temp / "clip.mp4"
        staged_poster = temp / "poster.jpg"
        command = [
            "ffmpeg", "-nostdin", "-v", "error", "-filter_threads", "1",
            "-ss", f"{cut.start/FPS:.7f}", "-i", str(cut.movie.path),
            "-t", f"{(cut.stop-cut.start)/FPS:.7f}", "-map", "0:v:0",
            "-vf", graphic, "-c:v", "libx264", "-threads", "1", "-preset", "veryfast",
            "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        ]
        if cut.movie.audio:
            command.extend(("-map", "0:a:0", "-c:a", "aac", "-b:a", "112k"))
        else:
            command.append("-an")
        run(*command, str(staged_movie))
        run("ffmpeg", "-nostdin", "-v", "error", "-filter_threads", "1",
            "-ss", f"{(cut.poster-cut.start)/FPS:.7f}", "-i", str(staged_movie),
            "-frames:v", "1", "-threads", "1", "-q:v", "3", str(staged_poster))
        info = video_info(staged_movie)
        video = next(s for s in info if s["codec_type"] == "video")
        if (int(video["nb_frames"]) != cut.stop-cut.start or video["codec_name"] != "h264"
                or any(s["codec_type"] == "audio" for s in info) != cut.movie.audio):
            raise ValueError(f"Wrong media in {name}: {info}")
        staged_movie.replace(movie_path)
        staged_poster.replace(poster_path)
        source = temp / "stamp.json"
        outputs = {"movie": digest(movie_path), "poster": digest(poster_path)}
        source.write_text(json.dumps({"inputs": key, "outputs": outputs}, sort_keys=True)+"\n")
        source.replace(stamp)
    return True


def parallel_clips(cuts, directory, force):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".build.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as job:
            return sum(job.map(lambda cut: publish_clip(cut, directory, force=force), cuts))


def build(out: Path, *, force=False, silent=False):
    routes, before, after, provenance = published()
    v = show.EDITION5 / "review"
    tapes = {
        "tour": movie("Edition V seven-bank capture", ATLAS / "Play the seven banks.mp4",
                      LOCAL / "edition5/Play the seven banks with music.mp4", silent),
        "lantern": movie("Edition VI Lantern Run capture", show.EDITION6 / "review/Lantern Run.mp4",
                         LOCAL / "edition6/Lantern Run with music.mp4", silent),
        "eclipse": movie("Held eclipse performance", v / "Destroyer eclipse drop.mp4",
                         LOCAL / "edition5/Destroyer eclipse drop with music.mp4", silent),
        "walker": movie("Ice walker comparison", v / "Echo Sounding comparison.mp4",
                         LOCAL / "edition5/Echo Sounding comparison with music.mp4", silent),
        "bend": movie("Dune bend comparison", v / "Dune Freight bend comparison.mp4",
                       LOCAL / "edition5/Dune Freight bend comparison with music.mp4", silent),
    }
    banks, cuts = scored_cuts(routes, before, after, tapes, out)
    count = parallel_clips(cuts, out / "scenes", force)
    evidence = dict(**provenance, cuts=[
        dict(key=c.key, tape=c.movie.label, frames=[c.start,c.stop-1], poster=c.poster, music=c.movie.audio)
        for c in cuts
    ])
    destination = out / "scenes/evidence.json"
    content = json.dumps(evidence, indent=2)+"\n"
    if not destination.is_file() or destination.read_text() != content:
        destination.write_text(content)
    print(f"{len(cuts)} scene excerpts · {count} rebuilt", flush=True)
    return banks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--silent", action="store_true")
    args = parser.parse_args()
    build(args.out, force=args.force, silent=args.silent)
