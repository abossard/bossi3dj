"""Extract the original-capture stills and short cue clips for the reference comparison."""
from pathlib import Path
import subprocess


REVIEW = Path(__file__).resolve().parents[1] / "magic/showcase/edition2/review"
SHOTS = {
    # Still timestamp, cue start, cue end in the recorded program.
    "torsion": (18.25, 18.0, 22.5),
    "swimmers": (33.50, 31.25, 36.0),
    "bell": (35.75, 32.5, 36.0),
    "heliconia": (1.50, 0.0, 2.75),
    "hall": (9.25, 9.0, 13.5),
}


def main():
    destination = REVIEW / "references"
    destination.mkdir(exist_ok=True)
    for name, (seconds, start, end) in SHOTS.items():
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(seconds),
            "-i", str(REVIEW / "Night Orchard II.mp4"), "-an", "-frames:v", "1",
            "-q:v", "2", str(destination / f"{name}.jpg"),
        ], check=True)
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(start),
            "-i", str(REVIEW / "Night Orchard II.mp4"), "-t", str(end - start),
            "-an", "-c:v", "libx264", "-crf", "16", "-preset", "fast",
            "-movflags", "+faststart", str(destination / f"{name}.mp4"),
        ], check=True)


if __name__ == "__main__":
    main()
