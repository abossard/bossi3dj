from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import select
import socket
import struct
import subprocess
import sys
import time
import urllib.request

from PIL import Image, ImageOps
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from osc.lab import encode_message

MAGIC = "--soundcheck" in sys.argv
UDP = 19377 if MAGIC else 19492
PAGE = 19493
SERVER = "STUDIO_TEST_0" if MAGIC else "THREE_TEST_NATIVE"
OUT = ROOT/("studio/local/check/work" if os.environ.get("BOSSI3DJ_STUDIO_TEST")=="1" else "studio/local")/"native/check"
PROBE = ROOT/"three/tests/dist/syphon_probe"


def send(*pairs):
    bundle = b"#bundle\0" + struct.pack(">Q", 1)
    for key, value in pairs:
        message = encode_message("/vj/" + key, [value])
        bundle += struct.pack(">I", len(message)) + message
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(bundle, ("127.0.0.1", UDP))


def state():
    with urllib.request.urlopen(f"http://127.0.0.1:{PAGE}/api/state", timeout=2) as r:
        data = json.load(r)
    assert data["syphon_name"] == SERVER and data["host"]["osc_port"] == UDP
    return data


def wait_for(test, timeout=10):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        data = state()
        if test(data):
            return data
        time.sleep(.04)
    raise RuntimeError(f"Timed out at frame {data['frames']} with {data['kit']['scene_name']}")


def cut(index):
    start = time.monotonic()
    send(("scene", index), ("cam", 0), ("build", .2))
    data = wait_for(lambda d: d["kit"]["values"]["/vj/scene"]["value"] == index)
    after = wait_for(lambda d: d["frames"] > data["frames"] + 3)
    print(index, after["frames"], round(time.monotonic() - start, 3), after["kit"]["scene_name"], flush=True)
    return after


def command(player, name):
    player.stdin.write(str(name)+"\n")
    player.stdin.flush()


def response(player):
    ready, _, _ = select.select([player.stdout], [], [], 7)
    assert ready, "No reply from Three Live"
    line = player.stdout.readline().strip()
    print(line, flush=True)
    return line


@contextmanager
def launch(load=False):
    from studio.projects import mp
    OUT.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix="Three Live ") as temp:
        subprocess.run(["ditto", "-x", "-k", OUT.parent/"Three Live.zip", temp], check=True)
        app = Path(temp)/"Three Live/Three Live.app"
        subprocess.run(["codesign", "--verify", "--deep", "--strict", app], check=True)
        root = mp.read(app.parent/"Three Live.magic")
        assert not mp.check(root) and root.get("videoSharingName") == "MAGIC_OUT"
        assert any(track.get("deviceName") == "BlackHole 2ch" for track in root.iter("Track"))
        nodes = mp.node_table(root)
        senders = [{p["name"]:p["value"] for p in n["params"]} for n in nodes if n["plugin"]=="OSCSender"]
        assert len(senders)==83 and all(row["IP Addr."]=="127.0.0.1" and row["Port"]=="9201" for row in senders)
        assert [p["value"] for n in nodes if n["plugin"]=="SyphonClient"
                for p in n["params"] if p["name"]=="Server"] == ["THREE_LIVE - three-host"]
        start = time.monotonic()
        flag = "--test-soundcheck" if MAGIC else "--test"
        player = subprocess.Popen([app/"Contents/MacOS/Three Live", flag], cwd=temp,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            line = response(player).split()
            assert line[0] == "WINDOW"
            host = int(line[3])
            while time.monotonic()-start < 10:
                try:
                    if state()["host"]["pid"] == host:
                        break
                except OSError:
                    time.sleep(.1)
            send(("flight_auto",0))
            if load:
                send(("scene",3),("cam",2))
                count = 3
                for i in range(360):
                    pairs = [("level", (i+j)%100/100) for j in range(30)]
                    if i%15 == 0:
                        pairs.extend([("pulse",1), ("pulse",1), ("pulse",0)])
                    send(*pairs)
                    count += len(pairs)
                    time.sleep(.01)
            data = wait_for(lambda d: d["frames"] > 8, 65)
            assert data["backend"] == "webgpu" and data["host"]["pid"] == host
            assert {s["Message"] for s in senders} == {k for k in data["kit"]["values"] if k.startswith("/vj/")}
            print("Ready", round(time.monotonic()-start, 2), "s", data["syphon_uuid"], data["osc"], flush=True)
            if load:
                assert data["osc"]["messages"] == count
                assert data["osc"]["messages_dropped"] == data["osc"]["queue_dropped"] == 0
                print("First report", data["kit"]["values"]["/vj/level"], flush=True)
                confirmed = wait_for(lambda d:d["frames"] > data["frames"] + 15)
                values = confirmed["kit"]["values"]
                assert values["/vj/scene"]["value"] == 3 and values["/vj/cam"]["value"] == 2
                assert values["/vj/pulse"]["hits_total"] == 24
                assert abs(values["/vj/level"]["value"]-.88) < .001, values["/vj/level"]
                print(f"Kept {count} OSC messages, 24 pulses, scene 3, camera 2 and level 0.88.")
            yield player
        finally:
            player.stdin.close()
            try:
                player.wait(timeout=7)
            except subprocess.TimeoutExpired:
                player.kill()
                raise
        assert player.returncode == 0
        try:
            os.kill(host, 0)
        except ProcessLookupError:
            return
        raise RuntimeError("The renderer stayed open after Quit")


def window_grab(player, filename, action="snapshot"):
    png = OUT/(filename+".png")
    command(player, action)
    data = response(player)
    assert data.startswith("SNAPSHOT ")
    Path(data.removeprefix("SNAPSHOT ")).replace(png)
    with Image.open(png) as source:
        image = np.asarray(source.convert("RGB"))
        print(filename, source.size, image.mean().round(2), flush=True)
        if filename in ("clean", "fullscreen"):
            margin = int((source.height - source.width*9/16)/2)-4
            if margin > 0:
                assert not image[:margin].any() and not image[-margin:].any()


def grab(name, server=SERVER, app="three-host"):
    png = OUT/(name+".png")
    subprocess.run([PROBE, "grab", "--server", server, "--app", app,
                    "--timeout", "4", "--out", png], check=True, stdout=subprocess.DEVNULL)
    with Image.open(png) as source:
        if app == "three-host":
            assert source.size == (1920,1080)
        image = np.asarray(source.convert("RGB").resize((480,270)), dtype=np.float32)
    assert np.mean(image.max(axis=2)>24) > .005 and image.std() > 3, name
    print(name, round(float(image.mean()), 2), round(float(image.std()), 2), flush=True)
    return image


def sheet(name, files, columns, tile=(480,270)):
    w,h = tile
    contact = Image.new("RGB", ((w+4)*columns, (h+4)*((len(files)+columns-1)//columns)), "#242529")
    for i, key in enumerate(files):
        with Image.open(OUT/(key+".png")) as source:
            copy = ImageOps.contain(source.convert("RGB"), tile)
            contact.paste(copy, ((i%columns)*(w+4)+2, (i//columns)*(h+4)+2))
    contact.save(OUT/(name+".jpg"), quality=95)


def check_views(player):
    tiles, changes = [], []
    rows = state()["kit"]["controls"]
    assert len(rows) == 83
    for index in range(13):
        data = cut(index)
        values = data["kit"]["values"]
        assert values["/vj/scene"]["source"] == "osc"
        name = f"view-{index:02d}"
        a = grab(name+"a")
        send(("pulse",1),("pulse",1),("pulse",0))
        hit = values["/vj/pulse"]["hits_total"]+1
        wait_for(lambda d: d["kit"]["values"]["/vj/pulse"]["hits_total"] == hit)
        time.sleep(.51)
        b = grab(name+"b")
        changes.append(round(float(abs(a-b).mean()), 3))
        assert changes[-1] > .04, f"Still view {index}"
        tiles.extend([name+"a", name+"b"])
        if index in (0,3,4,12):
            window_grab(player, "desk-"+str(index))
            if index == 4:
                command(player, "clean")
                window_grab(player, "clean")
                command(player, "clean")
    sheet("views", tiles, 4)
    sheet("desk", ["desk-0","desk-3","desk-4","desk-12","clean","view-04a"], 2, (480,312))
    with Image.open(OUT/"view-04a.png") as grid:
        for i in range(4):
            x, y = 960*(i%2), 540*(i//2)
            a = np.array(grid.crop((x,y,x+960,y+540)).convert("L").resize((96,54)), float)
            with Image.open(OUT/f"view-{5+i:02d}a.png") as single:
                b = np.array(single.convert("L").resize((96,54)), float)
            direct, inverted = [np.corrcoef(v.ravel(), b.ravel())[0,1] for v in (a,a[::-1])]
            print("Tile", i, "direct", round(direct,3), "flipped", round(inverted,3))
            assert direct > inverted
    print("Motion", changes, flush=True)
    return changes


def check_controls(player):
    command(player, 3)
    wait_for(lambda d:d["kit"]["values"]["/vj/scene"]["value"] == 3)
    command(player, "camera")
    command(player, "build")
    wait_for(lambda d:d["kit"]["values"]["/vj/cam"]["value"] == 1 and
             abs(d["kit"]["values"]["/vj/build"]["value"]-.72) < .001)
    command(player, "controls")
    time.sleep(.6)
    window_grab(player,"inspector","inspect")
    command(player, "manual")
    wait_for(lambda d:d["kit"]["values"]["/vj/autofocus"]["value"] == 0 and
             abs(d["kit"]["values"]["/vj/focus"]["value"]-.43) < .001)
    command(player, "reset")
    wait_for(lambda d:d["kit"]["values"]["/vj/autofocus"]["value"] == 1)
    command(player, "compare")
    wait_for(lambda d:d["kit"]["values"]["/vj/post"]["value"] == 0)
    command(player, "compare")
    wait_for(lambda d:d["kit"]["values"]["/vj/post"]["value"] == 1)
    groups = ["Lens","Light effects","Colour grade","Pulse effects","Drive","Skin","Live"]
    for i,group in enumerate(groups):
        command(player, group)
        time.sleep(.42)
        if group == "Colour grade":
            command(player, "silver")
            wait_for(lambda d:d["kit"]["values"]["/vj/grade"]["value"] == 5)
        window_grab(player, f"page-{i}", "inspect")
        if group == "Colour grade":
            for value in (0,1):
                send(("exposure",value))
                wait_for(lambda d:d["kit"]["values"]["/vj/exposure"]["value"] == value)
                time.sleep(.27)
                window_grab(player, f"ev-{value}", "inspect")
            sheet("exposure", ["ev-0",f"page-{i}","ev-1"], 3, (480,900))
            command(player,"reset")
            wait_for(lambda d:d["kit"]["values"]["/vj/grade"]["value"] == 1)
    sheet("controls", [f"page-{i}" for i in range(len(groups))], 4, (480,900))
    command(player, "controls")
    cut(3)
    command(player,"pull")
    wait_for(lambda d:d["kit"]["values"]["/vj/gravity"]["value"] == 1 and
             abs(d["kit"]["values"]["/vj/gravity_x"]["value"]-.45) < .005 and
             abs(d["kit"]["values"]["/vj/gravity_y"]["value"]-.54) < .005)
    time.sleep(1.3)
    grab("pull")
    command(player,"drag")
    wait_for(lambda d:abs(d["kit"]["values"]["/vj/gravity_x"]["value"]-.65) < .005 and
             abs(d["kit"]["values"]["/vj/gravity_y"]["value"]-.4) < .005)
    time.sleep(.45)
    command(player,"release")
    wait_for(lambda d:d["kit"]["values"]["/vj/gravity"]["value"] == 0)
    grab("wave")
    time.sleep(.71)
    grab("release")
    rows = state()["kit"]["controls"]
    numbers = {r["name"]: .66 for r in rows if r["kind"] == "float"}
    numbers.update(cam=2,scene=2,flight_auto=0,gravity=0,post=0,autofocus=0,iris=4,grade=7)
    send(*numbers.items())
    data = wait_for(lambda d:all(abs(d["kit"]["values"]["/vj/"+k]["value"]-v) < .001 for k,v in numbers.items()))
    triggers = [r["name"] for r in rows if r["kind"]=="trigger"]
    previous = {k:data["kit"]["values"]["/vj/"+k]["hits_total"] for k in triggers}
    send(*[(k,v) for k in triggers for v in (1,1,0)])
    wait_for(lambda d:all(d["kit"]["values"]["/vj/"+k]["hits_total"]==n+1 for k,n in previous.items()))
    assert len(numbers)+len(triggers)==len(rows)
    print(f"Read back {len(numbers)} values and {len(triggers)} trigger edges", flush=True)
    send(*[(r["name"],r["default"]) for r in rows if r["kind"]!="trigger" and r["name"] not in ("scene","flight_auto")])
    command(player,0)
    data=wait_for(lambda d:d["kit"]["scene_name"]=="Ready · Swarm")
    before=data["kit"]["values"]["engine.pressure"]["value"]
    n=data["kit"]["values"]["/vj/pulse"]["hits_total"]
    command(player,"pulse")
    data=wait_for(lambda d:d["kit"]["values"]["/vj/pulse"]["hits_total"]==n+1)
    assert data["kit"]["scene_name"]=="Ready · Swarm"
    assert data["kit"]["values"]["engine.fragments"]["value"] > 0
    assert data["kit"]["values"]["engine.pressure"]["value"] < before
    command(player,"cue")
    for phase in ("Launch","Climb","Coast","In the rings","Braking","Landed"):
        wait_for(lambda d:d["kit"]["scene_name"]==phase+" · Swarm",20)
        grab(phase)
    wait_for(lambda d:d["kit"]["scene_name"]=="Ready · Dawn",8)
    command(player,"auto")
    wait_for(lambda d:d["kit"]["scene_name"]=="Launch · Dawn",7)
    grab("return")
    sheet("flight", ["pull","wave","release","Launch","Climb","Coast","In the rings","Braking","Landed","return"], 2)
    final=state()
    assert final["osc"]["messages_dropped"] == final["osc"]["queue_dropped"] == 0
    print("OSC",final["osc"],flush=True)
    return final


def look(name, **settings):
    send(*settings.items())
    data = wait_for(lambda d:all(abs(d["kit"]["values"]["/vj/"+k]["value"]-v)<.001 for k,v in settings.items()))
    wait_for(lambda d:d["frames"] > data["frames"]+4)
    grab(name)
    with Image.open(OUT/(name+".png")) as source:
        luma = np.asarray(source.convert("L"), float)
    detail = np.abs(np.diff(luma,axis=1))
    print(name, "edge", round(detail.mean(),3), "top", round(float(np.percentile(detail,99)),2),
          "white", round(float(np.mean(luma>250)),5),
          "focus",round(data["kit"]["values"]["engine.focus"]["value"],2),flush=True)
    return luma


def check_optics():
    with launch():
        cut(0)
        base=look("sharp", time_scale=0, grain=0, aperture=0, cam=11)
        tracking=look("track",aperture=.91,autofocus=1)
        near=look("near",focus=.445,autofocus=0)
        far=look("far",focus=.58)
        print("Focus deltas", np.mean(abs(base-tracking)),np.mean(abs(near-far)))
        assert np.mean(abs(base-tracking))>1 and np.mean(abs(near-far))>1
        assert np.abs(np.diff(near,axis=1)).mean() > np.abs(np.diff(far,axis=1)).mean()
        look("body",autofocus=1,cam=0,aperture=.3)
        look("ghosts",flare=.88,streak=.91,diffusion=.44)
        look("mist",mist=.6,flare=.23,streak=.24,diffusion=.13)
        look("raw",post=0)
        look("bloom",post=1,mist=.085,bloom=1,bloom_radius=.86,threshold=.19)
        sheet("lens",["sharp","track","near","far","body","ghosts","mist","raw","bloom"],3)
        look("colour",cam=1,bloom=.42,bloom_radius=.44,threshold=.43)
        prints=[]
        for i in range(8):
            print_luma=look("stock-"+str(i),grade=i,grade_mix=1)
            assert np.mean(print_luma>250)<.025
            assert all(np.mean(abs(other-print_luma))>1 for other in prints)
            prints.append(print_luma)
        sheet("stocks",["stock-"+str(i) for i in range(8)],2)
        for i in [2,3,4,9,10,11,12]:
            raw=look("plain-"+str(i),scene=i,cam=0,post=0)
            grade=look("stage-"+str(i),post=1,grade_mix=.6,grade=1,aperture=.29)
            assert np.corrcoef(raw[::4,::4].ravel(),grade[::4,::4].ravel())[0,1]>.72
            if i in (2,3,4):
                assert grade.mean() < raw.mean()+6
        sheet("stage",[p+str(i) for i in [2,3,4,9,10,11,12] for p in ("plain-","stage-")],2)


def sweep():
    changes={}
    with launch() as player:
        command(player,"controls")
        command(player,"Drive")
        time.sleep(.5)
        window_grab(player,"power")
        command(player,"model")
        time.sleep(1.7)
        window_grab(player,"model","modelShot")
        sheet("model",["power","model"],1,(480,350))
        command(player,"controls")
        defaults={r["name"]:r["default"] for r in state()["kit"]["controls"]}
        for title,settings,knobs in [
            ("lens",dict(cam=0,aperture=.4,autofocus=1,mist=.07,bloom=.53,grade=1,grade_mix=.8),
             dict(post=0,zoom=.65,aperture=.9,distortion=.05,fringe=1,bloom=1,bloom_radius=1,
                  threshold=.08,flare=1,streak=1,mist=.52,diffusion=1,halation=1,grade=6,grade_mix=0,
                  exposure=.75,contrast=.82,saturation=0,temperature=.79,tint=.14,lift=.65,shoulder=1,
                  vignette=1,grain=1)),
            ("close",dict(cam=11,aperture=.93,focus=.57,autofocus=0,iris=0,anamorphic=.2),
             dict(autofocus=1,focus=.444,iris=4,anamorphic=1)),
            ("skin",dict(cam=11,aperture=.06,autofocus=1,tissue=1),
             dict(tissue=0,wetness=0,veins=0,skin_scale=.08,iridescence=0)),
            ("burst",dict(cam=1,aperture=.1),dict(sparks=0,lasers=0,fire=0,breath=0,
                  beam_spread=.06,pulse_hue=.88,afterglow=0))]:
            if title=="burst":
                send(("time_scale",.5),("cam",1),("pulse",1),("pulse",0))
                wait_for(lambda d:d["kit"]["values"]["engine.fragments"]["value"]>0)
                time.sleep(.19)
            base=look("base-"+title,time_scale=0,**settings)
            still=look("repeat-"+title,time_scale=0)
            noise=np.mean(abs(base-still))
            print("Held difference",title,noise,flush=True)
            prev={}
            for key,value in knobs.items():
                luma=look("wire-"+key,**(prev|{key:value}))
                delta=float(np.mean(abs(luma-base)))
                changes[key]=round(delta,5)
                prev={key:settings.get(key,defaults[key])}
            send(*prev.items())
            print("Response",title,{k:changes[k] for k in knobs},flush=True)
        assert state()["osc"]["queue_dropped"]==0
    (OUT/"sweep.json").write_text(json.dumps(changes,indent=2)+"\n")
    assert min(changes.values())>0, changes


def record():
    from studio.projects import mp,read,save,sha
    from studio.build import check_movie
    from studio.preview import check_motion
    seconds=48
    movie=OUT/"Three Live.mp4"
    source=read(OUT.parent/"build.json")["sources"]
    ready=OUT/"capture.ready"
    ready.unlink(missing_ok=True)
    cues=[
        (2.85,dict(autofocus=1,aperture=.39,pulse=1)),
        (4,dict(cam=1,aperture=.22,zoom=.54)),
        (4.8,dict(pulse=1,lasers=.87,beam_spread=.8)),
        (6,dict(launch=1,wing_spread=.68,stroke=.71,throttle=.71)),
        (7.9,dict(build=0,cam=0,zoom=.49)),
        (10.5,dict(pulse=1,pulse_hue=.54,bank=.56)),
        (13.8,dict(cam=2,grade=2,grade_mix=.67)),
        (16.1,dict(pulse=1,bank=.43)),
        (17.3,dict(cam=0,grade=1,bank=.5)),
        (21.4,dict(cam=1,pulse_hue=.41,pulse=1,wing_spread=.54)),
        (24.7,dict(cam=0,grade=3,grade_mix=.64)),
        (29,dict(pulse=1,grade=1,grade_mix=.66)),
        (32.7,dict(cam=4,grade=6,grade_mix=.59,pulse=1)),
        (35.1,dict(scene=1,cam=1,grade=1,grade_mix=.71,drop=1,pulse=1)),
        (38.4,dict(scene=3,cam=0,gravity=1,gravity_x=.31,gravity_y=.43,grade=2,grade_mix=.36)),
        (40.4,dict(gravity=0,pulse=1)),
        (42.5,dict(scene=4,cam=0,grade=0,drop=1)),
        (43.4,dict(pulse=1)),
        (45.6,dict(scene=0,cam=11,grade=1,aperture=.62,pulse=1,afterglow=.9))
    ]
    with launch():
        send(("cam",11),("autofocus",0),("focus",.44),("aperture",.8),("tissue",.96),
             ("wetness",.94),("veins",.81),("cooling",.46),("collector",.91))
        wait_for(lambda d:d["kit"]["values"]["/vj/cam"]["value"]==11)
        capture=subprocess.Popen([mp.SYPHON_PYTHON,ROOT/"tools/syphon_record.py","--app","three-host",
            "--server",SERVER,"--wall-clock","--seconds",str(seconds),"--size","1920x1080","--fps","30",
            "--hardware-h264","--hardware-bitrate","28M","--ready",ready,"--vflip","--out",movie],
            env=dict(os.environ,PYTHONPATH=mp.SYPHON_PATH))
        try:
            start=time.monotonic()
            while not ready.exists():
                assert capture.poll() is None and time.monotonic()-start<12
                time.sleep(.01)
            start=time.monotonic()
            for tick in range(seconds*30):
                target=tick/30
                time.sleep(max(0,start+target-time.monotonic()))
                while cues and target>=cues[0][0]:
                    at,values=cues.pop(0)
                    send(*values.items(),*((k,0) for k in ("pulse","launch","drop") if k in values))
                    print(at,values,flush=True)
                if target<2.8:
                    send(("focus",.44+.132*target/2.8))
                elif 4<target<6:
                    send(("build",.37*(target-4)))
                elif 38.4<target<40.4:
                    send(("gravity_x",.31+.177*(target-38.4)),("gravity_y",.43+.09*(target-38.4)))
            assert capture.wait(timeout=18)==0
            data=state()
            print("Recorded cue stream",data["osc"],flush=True)
            assert data["osc"]["messages_dropped"]==data["osc"]["queue_dropped"]==0
        finally:
            if capture.poll() is None:
                capture.terminate()
                capture.wait(timeout=6)
            ready.unlink(missing_ok=True)
    check_movie(movie,seconds*30,[1920,1080],30)
    motion=check_motion(movie)
    print(motion,flush=True)
    save(movie.with_suffix(".json"),dict(sources=source,sha256=sha(movie),**motion))
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",movie,"-vf",
                    "fps=0.625,scale=480:270,tile=5x6:padding=3:margin=3","-frames:v","1","-q:v","2",OUT/"record.jpg"],check=True)


def check_magic():
    from studio.projects import mp
    project = ROOT/"studio/local/check/Crossing soundcheck.magic"
    root = mp.read(project)
    inputs = [p["value"] for n in mp.node_table(root) if n["plugin"] == "SyphonClient"
              for p in n["params"] if p["name"] == "Server"]
    assert not mp.check(root) and inputs[0] == SERVER+" - three-host"
    subprocess.run(["lsof", "-a", "-nP", "-c", "Magic", "-iUDP:19381"], check=True)
    images = []
    with launch() as player:
        initial = state()["osc"]["messages"]
        for i in (0, 3, 4, 12, 1):
            command(player, i)
            wait_for(lambda d:d["kit"]["values"]["/vj/scene"]["value"] == i)
            time.sleep(.8)
            a, b = f"host-{i}", f"magic-{i}"
            before = grab(a).mean(axis=2)
            after = grab(b, "STUDIO_TEST_CROSSING", "Magic").mean(axis=2)
            direct, inverted = [np.corrcoef(v.ravel(), after.ravel())[0,1] for v in (before,before[::-1])]
            print("Return",i,round(direct,3),"flipped",round(inverted,3))
            assert direct > max(.50, inverted)
            images.extend([a,b])
        final = state()
        print("Magic return", final["osc"],flush=True)
        assert final["osc"]["messages"] > initial + 30
        assert final["osc"]["messages_dropped"] == final["osc"]["queue_dropped"] == 0
    sheet("soundcheck", images, 2)


if __name__ == "__main__" and MAGIC:
    check_magic()
elif __name__ == "__main__" and "--sweep" in sys.argv:
    sweep()
elif __name__ == "__main__" and "--record" in sys.argv:
    record()
elif __name__ == "__main__" and "--optics" in sys.argv:
    check_optics()
elif __name__ == "__main__":
    with launch() as player:
        changes = check_views(player)
        if "--fullscreen" in sys.argv:
            command(player,"full")
            assert response(player) == "FULL"
            window_grab(player, "fullscreen")
            command(player,"full")
            assert response(player) == "WINDOWED"
            sheet("screen", ["view-12b","fullscreen"], 2, (480,312))
        final = check_controls(player)
    if "--restart" in sys.argv:
        with launch(load=True) as player:
            first = state()
            refusal = subprocess.run(player.args, input="", text=True, capture_output=True, timeout=12)
            assert f"Port {UDP} is in use" in refusal.stdout
            for i in range(52):
                last = cut((5*i+2)%13)
                assert last["syphon_uuid"] == first["syphon_uuid"] and last["host"]["pid"] == first["host"]["pid"]
            assert last["osc"]["messages_dropped"] == last["osc"]["queue_dropped"] == 0
            print("Restart, port collision and 52 cuts passed.")
    (OUT/"result.json").write_text(json.dumps(dict(motion=changes,frames=final["frames"],
                                  backend=final["backend"],osc=final["osc"]),indent=2)+"\n")
    print("Three Live closed. The renderer stopped.")
