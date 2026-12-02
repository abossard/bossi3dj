#!/bin/sh
# Baseline contact sheets for the look question of the tool move (Gate 0 d), one per scene.
# Tiles are 480x270, four per row, from frames in the checkout (the robot grabs are local, not in git). Writes docs/port/look/<scene>-baseline.jpg.
#     sh tools/port_look_sheets.sh
set -e
cd "$(dirname "$0")/.."
OUT=docs/port/look
mkdir -p "$OUT"

sheet() {  # sheet NAME FILE...
    name=$1; shift
    n=$#; rows=$(( (n + 3) / 4 ))
    args=""; i=0
    for f in "$@"; do args="$args -i $f"; i=$((i + 1)); done
    chain=""; labels=""; i=0
    for f in "$@"; do
        chain="$chain[$i:v]scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2,setsar=1[t$i];"
        labels="$labels[t$i]"; i=$((i + 1))
    done
    # shellcheck disable=SC2086
    ffmpeg -v error -y $args -filter_complex "${chain}${labels}xstack=inputs=$n:grid=4x$rows:fill=black" \
        -frames:v 1 -q:v 3 "$OUT/$name-baseline.jpg"
    echo "$OUT/$name-baseline.jpg: $n frames"
}

sheet planet docs/images/readme/planet-orbit.jpg docs/images/readme/planet-coast.jpg docs/images/readme/planet-river.jpg \
    docs/images/readme/planet-valley-day.jpg docs/images/readme/planet-sunset-valley.jpg docs/images/readme/planet-sunset-pyramid.jpg \
    docs/images/readme/planet-pyramid-orbit.jpg docs/images/readme/planet-fog.jpg docs/images/readme/planet-flight-skim.jpg \
    docs/images/2026-11-12/planet-round13-day.jpg docs/images/2026-11-12/planet-round13-night.jpg docs/images/readme/planet-flamingos.jpg
sheet colossus docs/images/readme/colossus-low-hero-450m.jpg docs/images/readme/colossus-low-hero-1000m.jpg \
    docs/images/readme/colossus-approach-low-hero.jpg docs/images/readme/colossus-approach-over-shoulder.jpg \
    docs/images/readme/colossus-climb-aerial.jpg docs/images/readme/colossus-climb-over-shoulder.jpg \
    docs/images/readme/colossus-climb-close-grip.jpg docs/images/readme/colossus-fall-toppling.jpg
sheet robot robot/magic/live/fx_grab_1.png robot/magic/live/fx_grab_2.png robot/magic/live/fx_grab_3.png robot/magic/live/fx_grab_4.png
