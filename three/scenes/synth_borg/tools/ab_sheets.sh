#!/bin/zsh
# ab_sheets.sh OUTDIR FRAMES_DIR PREFIX0 PREFIX1 POSE...: one blind sheet for each pose. Tiles of 480x270:
# A and B whole, then A and B at full size (480x270 crops at the centre and at 70 % of the height).
# A or B is PREFIX0 by the first hex digit of md5(pose): repeatable. The key goes to OUTDIR/key.json.
OUT=$1; DIR=$2; P0=$3; P1=$4; shift 4
mkdir -p $OUT
F=/System/Library/Fonts/Supplemental/Arial.ttf
key=()
for pose in "$@"; do
  d=$(print -n $pose | md5 | cut -c1)
  if (( 16#$d % 2 )); then a=$P1; b=$P0; else a=$P0; b=$P1; fi
  key+=("\"$pose\": {\"A\": \"$a\", \"B\": \"$b\"}")
  args=()
  for side in A B; do
    [ $side = A ] && f=$DIR/$a-$pose.png || f=$DIR/$b-$pose.png
    args+=(-label "$side whole" "$f")
  done
  for y in 405 621; do
    for side in A B; do
      [ $side = A ] && f=$DIR/$a-$pose.png || f=$DIR/$b-$pose.png
      magick "$f" -crop 480x270+720+$y +repage PNG24:$OUT/$side-$pose-$y.png
      args+=(-label "$side full size y$y" $OUT/$side-$pose-$y.png)
    done
  done
  magick montage -font $F -pointsize 14 -geometry 480x270+2+2 -tile 2x "${args[@]}" PNG24:$OUT/sheet-$pose.png
  rm -f $OUT/[AB]-$pose-*.png
done
print "{${(j:, :)key}}" > $OUT/key.json
