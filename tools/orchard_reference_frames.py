"""Extract original Syphon frames and short cue clips for the reference comparison."""
import argparse
import json
from pathlib import Path
import subprocess


SHOW = Path(__file__).resolve().parents[1] / "magic/showcase"
SHOTS = {
    # Still timestamp, cue start, cue end in the 36-second program.
    "torsion": (18.25, 18.0, 22.5),
    "swimmers": (33.50, 31.25, 36.0),
    "bell": (35.75, 32.5, 36.0),
    "heliconia": (1.50, 0.0, 2.75),
    "hall": (9.25, 9.0, 13.5),
}


def extract(movie, destination, name, seconds, start, end):
    ffmpeg = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
    subprocess.run(ffmpeg+["-ss", str(seconds), "-i", str(movie), "-an", "-frames:v", "1",
                          "-q:v", "2", str(destination/f"{name}.jpg")], check=True)
    subprocess.run(ffmpeg+["-ss", str(start), "-i", str(movie), "-t", str(end-start), "-an",
                          "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-movflags", "+faststart",
                          str(destination/f"{name}.mp4")], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edition", type=int, choices=(2, 3), default=2)
    parser.add_argument("--studies", action="store_true", help="also extract the separately performed macro cues")
    args = parser.parse_args()
    review = SHOW / f"edition{args.edition}" / "review"
    movie = review / ("Night Orchard "+"I"*args.edition+".mp4")
    destination = review / "references"
    destination.mkdir(exist_ok=True)
    for name, (seconds, start, end) in SHOTS.items():
        extract(movie, destination, name, seconds, start, end)
    if args.studies:
        take = review/"Performance studies.mp4"
        report = json.loads((review/"macro-motion.json").read_text())
        titles = {"Starter": "sundew", "Peak": "fold", "Build": "relief", "Release": "aurelia"}
        start = 0.0
        for segment in report["segments"]:
            name = titles[segment["cue"]]
            extract(take, destination, name, start+1.5, start, start+4.5)
            start += segment["decoded_frames"]/24


if __name__ == "__main__":
    main()
