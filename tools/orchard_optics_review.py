"""Measure Edition V's inverse range, finite aperture, chromatic aberration and Echo fault lights off-air.

    .venv/bin/python tools/orchard_optics_review.py

Source ISFs and their textures are compiled into a temporary directory. Every
test pair shares one native-size ray field; no show application or network is used.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

import numpy as np
from PIL import Image

from orchard_art_review import OffscreenRenderer
from orchard_cinema_review import ART, compile_lens, show
from orchard_revision_review import sheet


SIZE = (960, 540)
SOURCES = show.EDITION5/"shaders"
BASE = {"TIME": 8.0, "motionClock": 8.0, "opposite": .23, "structure": .48, "instrumentMix": .28,
        "lensZoom": .43, "lensX": .5, "lensY": .5, "lensRoll": .5, "worldSeed": .37,
        "shape": .5, "detail": .55, "bass": 0, "kick": 0, "snare": 0, "hats": 0, "width": 0, "energy": 0}
SUBJECT, FAR = .50, .06


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def header(path):
    return json.loads(path.read_text().split("*/", 1)[0].strip()[2:])


def bind_focus(folder, beauty, depth):
    """Replace the two live image sockets with captured textures; the GLSL text stays byte-identical."""
    source = SOURCES/"CinemaFocus.fs"
    meta = header(source)
    images = {"beauty": beauty, "depthImage": depth}
    if {v["NAME"] for v in meta["INPUTS"] if v["TYPE"] == "image"} != images.keys():
        raise ValueError("CinemaFocus image sockets changed")
    meta["INPUTS"] = [item for item in meta["INPUTS"] if item["TYPE"] != "image"]
    meta["IMPORTED"] = {}
    for name, rgb in images.items():
        destination = folder/(name+".png")
        Image.fromarray(rgb).save(destination, compress_level=1)
        meta["IMPORTED"][name] = {"PATH": destination.name}
    bound = folder/"CinemaFocus.fs"
    bound.write_text("/*"+json.dumps(meta)+"*/"+source.read_text().split("*/", 1)[1])
    return bound


def delta(a, b):
    return np.abs(a.astype(np.float32)-b.astype(np.float32))


def luma(rgb):
    return rgb @ np.array([.2126,.7152,.0722], np.float32)


def edge_strength(rgb):
    y = luma(rgb)
    dx = np.diff(y, axis=1, append=y[:, -1:])
    dy = np.diff(y, axis=0, append=y[-1:])
    return np.hypot(dx,dy)


def number(value):
    return round(float(value), 4)


def mean_where(array, mask):
    return number(array[mask].mean()) if mask.any() else None


def focus_metrics(beauty, depth, subject, far):
    d = depth[:,:,0].astype(np.float32)/255
    raw_edge = edge_strength(beauty)
    result = {}
    for name, center, spread in (("subject",SUBJECT,.075),("far",FAR,.08)):
        layer = np.abs(d-center) <= spread
        # Measure contrast where there was structure in the pinhole render.
        mask = layer & (raw_edge >= 2)
        result[name] = {"depth_pixel_share": number(layer.mean()), "measured_edge_pixels": int(mask.sum()),
                        "edge_contrast_pinhole": mean_where(raw_edge, mask),
                        "edge_contrast_subject_focus": mean_where(edge_strength(subject),mask),
                        "edge_contrast_far_focus": mean_where(edge_strength(far),mask)}
    return result


def dispersion(plain, glass):
    """Compare chromatic aberration with field curvature held at zero and identical source pixels."""
    h,w = plain.shape[:2]
    yy,xx = np.mgrid[:h,:w]
    radius = np.hypot(2*(xx+.5)/w-1, 2*(yy+.5)/h-1)
    changed = delta(plain,glass)
    edges = edge_strength(plain) >= 2
    result = {"green_max_delta": int(changed[:,:,1].max())}
    for name, region in (("center",radius <= .30),("periphery",radius >= .82)):
        edge = region & edges
        result[name] = {"pixel_mean_rgb_delta": mean_where(changed,region), "edge_pixels": int(edge.sum()),
                        "mean_rgb_delta_on_edges": mean_where(changed,edge),
                        "mean_red_blue_delta_on_edges": mean_where(changed[:,:,(0,2)],edge)}
    # Choose one native-resolution 16:9 detail by the average change on the outer field.
    # All three images use that same rectangle and the same enlargement to 480 px.
    cw,ch = w//4,h//4
    score = np.mean(changed,axis=2)*(radius>=.82)
    windows = ((score[y:y+ch,x:x+cw].mean(),x,y)
               for y in range(0,h-ch+1,max(1,ch//3)) for x in range(0,w-cw+1,max(1,cw//3)))
    _, x, y = max(windows)
    result["crop_xywh_top_left"] = [x,y,cw,ch]
    crop = np.s_[y:y+ch,x:x+cw]
    return result, [plain[crop],glass[crop],np.clip(changed[crop]*6,0,255).astype(np.uint8)]


def lighting(gpu,lens,controls,frames):
    base,bass,laser = frames
    changes = [delta(base,image) for image in (bass,laser)]
    result = {}
    masks = []
    for name, step in zip(("bass_only","laser_only"),changes):
        amplitude = step.mean(axis=2)
        mask = amplitude>4
        masks.append(mask)
        result[name] = {"mean_abs_rgb_delta": number(step.mean()), "mean_abs_channels": [number(v) for v in step.mean(axis=(0,1))],
                        "share_over_four_rgb_codes": number(mask.mean()),
                        "mean_upper_half_delta": number(amplitude[:SIZE[1]//2].mean()),
                        "mean_lower_half_delta": number(amplitude[SIZE[1]//2:].mean())}
    result["active_pixel_jaccard"] = number((masks[0]&masks[1]).sum()/max(1,(masks[0]|masks[1]).sum()))
    # A second matched pair attributes the bass response to the fault material
    # separately from the chassis lift, plume and other parts that also use bass.
    # The three audience pictures stay untouched. This diagnostic is scratch-only.
    neutral = lens.with_name("EchoWithoutFaultLight.fs")
    body,n = re.subn(r"(vec3\s+faultLight\s*\([^{}]*\)\s*\{)",r"\1return col; ",lens.read_text())
    if n != 1:
        raise ValueError("Cannot isolate Echo's named fault-light function")
    neutral.write_text(body)
    no_fault = gpu.render(neutral,[dict(controls,depthView=0,bass=b,laserGain=0) for b in (0,1)],size=SIZE)
    no_fault_response = no_fault[1].astype(float)-no_fault[0].astype(float)
    total_response = bass.astype(float)-base.astype(float)
    fault = np.abs(total_response-no_fault_response)
    attributed = fault.mean(axis=2)>4
    result["fault_material"] = {"method":"Difference of signed bass-minus-quiet images with faultLight enabled and bypassed; all other shader paths remain active.",
                                "mean_abs_rgb_delta":number(fault.mean()), "share_over_four_rgb_codes":number(attributed.mean()),
                                "lower_half_share_of_abs_delta": number(fault[SIZE[1]//2:].sum()/max(1,fault.sum())),
                                "remaining_bass_response_mean_abs_rgb":number(np.abs(no_fault_response).mean())}
    return result, [[(base,"Echo / quiet"),(bass,"Bass only 1.00"),(laser,"Laser only 1.00")],
                    [(np.clip(fault*4,0,255).astype(np.uint8),"Bass / fault material change ×4"),
                     (np.clip(np.abs(no_fault_response)*4,0,255).astype(np.uint8),"Bass / remaining scene change ×4"),
                     (np.clip(changes[1]*4,0,255).astype(np.uint8),"Laser / absolute RGB change ×4")]]


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    focus_rows, aberration_rows = [], []
    report = {"resolution": list(SIZE), "controls": BASE, "aperture": 1, "subject_plane": SUBJECT, "far_plane": FAR,
              "lighting": "The five focus/aberration shots use silent bands. Authored laser intensity is 0.62 where available.",
              "depth": "Unitless inverse range from each scene's production depthView. Larger values are closer.",
              "edge_measure": "Mean magnitude of neighboring luminance differences on pinhole edges >=2 codes, in 8-bit units.",
              "glass_method": "Published SpectralGlass body, aberration 0 vs 1, aperture 0 in both; its input is subject focus at aperture 1.",
              "focus_sha256": digest(SOURCES/"CinemaFocus.fs"), "glass_sha256": digest(SOURCES/"SpectralGlass.fs"), "scenes": {}}
    failures = []
    with tempfile.TemporaryDirectory(prefix="orchard-optics-") as tmp, OffscreenRenderer(accelerated=True) as gpu:
        root = Path(tmp)
        for name, source in ART.items():
            work = root/source.stem
            source_hash = digest(source)
            lens = compile_lens(source, work)
            available = {p["NAME"] for p in header(lens)["INPUTS"]}
            if not {"worldSeed", "depthView"} <= available:
                raise ValueError(f"{name} needs the seeded world and depth output before validation")
            fixture = dict(BASE)
            if "laserGain" in available:
                fixture["laserGain"] = .62
            frames = [dict(fixture,depthView=d) for d in (0,1)]
            if name == "Echo Sounding":
                frames.extend(dict(fixture,depthView=0,bass=b,laserGain=l) for b,l in ((0,0),(1,0),(0,1)))
            frames = gpu.render(lens,frames,size=SIZE)
            beauty,depth = frames[:2]
            if np.any(depth[:,:,0] != depth[:,:,1]) or np.any(depth[:,:,0] != depth[:,:,2]):
                raise RuntimeError(f"{name} returned a colored depth pass")
            bound = bind_focus(work,beauty,depth)
            subjects = [{"aperture":0,"focusPlane":SUBJECT},{"aperture":1,"focusPlane":SUBJECT},
                        {"aperture":1,"focusPlane":FAR}]
            registered,subject,far = gpu.render(bound,subjects,size=SIZE)
            identity = delta(beauty,registered)
            if identity.mean()>.04:
                raise RuntimeError(f"{name}: pinhole registration failed, mean delta {identity.mean():.3f}")
            clean,glass = gpu.render(bound,[subjects[1],subjects[1]],size=SIZE,finish=SOURCES/"SpectralGlass.fs",
                                     finish_values=[{"aberration":a,"aperture":0} for a in (0,1)])
            ca,crops = dispersion(clean,glass)
            planes = focus_metrics(beauty,depth,subject,far)
            focus_rows.append([(depth,name+" / inverse range"),(subject,"Subject focus 0.50"),(far,"Far focus 0.06")])
            aberration_rows.append([(crops[0],name+" / glass 0"),(crops[1],"Same detail / glass 1"),
                                    (crops[2],"Absolute RGB difference ×6")])
            row = {"source": source.name, "source_sha256": source_hash, "lens_sha256": digest(lens),
                   "depth_p0_p10_p50_p90_p100": [number(q/255) for q in np.quantile(depth[:,:,0],[0,.1,.5,.9,1])],
                   "pinhole_input_roundtrip_mean_delta": number(identity.mean()),
                   "focus_rack_mean_rgb_delta": number(delta(subject,far).mean()), "focus": planes, "aberration": ca}
            if name == "Echo Sounding":
                row["echo_light_isolation"], echo_rows = lighting(gpu,lens,fixture,frames[2:])
                sheet(output/"Echo fault and lasers.jpg",echo_rows)
            for plane,opposite in (("subject","far"),("far","subject")):
                stats = planes[plane]
                if stats["measured_edge_pixels"] < 15 or stats["edge_contrast_"+plane+"_focus"] <= stats["edge_contrast_"+opposite+"_focus"]:
                    failures.append(f"{name}: {plane} focus did not restore local contrast")
            if ca["green_max_delta"] or ca["periphery"]["mean_rgb_delta_on_edges"] <= ca["center"]["mean_rgb_delta_on_edges"]:
                failures.append(f"{name}: spectral separation was not isolated at the edge")
            if digest(source) != source_hash:
                failures.append(f"{name}: source changed during review")
            report["scenes"][name] = row
            print(f"{name}: focus {row['focus_rack_mean_rgb_delta']:.2f}, periphery/center edges "
                  f"{ca['periphery']['mean_rgb_delta_on_edges']} / {ca['center']['mean_rgb_delta_on_edges']}",flush=True)
        report["renderer"] = gpu.renderer_name
    sheet(output/"Focus rack.jpg",focus_rows)
    sheet(output/"Chromatic aberration.jpg",aberration_rows)
    report["failures"] = failures
    (output/"Optics.json").write_text(json.dumps(report,indent=2)+"\n")
    if failures:
        raise RuntimeError("; ".join(failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=show.EDITION5/"review/optics")
    run(parser.parse_args().out)
