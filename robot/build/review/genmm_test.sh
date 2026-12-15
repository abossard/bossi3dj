#!/bin/bash
# GenMM test runs (docs/port/robot-motion-genmm-test.md). Needs the GenMM checkout with its venv in
# robot/build/probe/genmm and the source BVH files from fbx_to_bvh.py in robot/build/probe/genmm_test/<bvh_dir>.
# Writes robot/build/probe/genmm_test/<set>/runs/<run>/{syn.bvh,syn.bvh.contact.npy,syn_fixed.bvh} and times.tsv.
#   bash robot/build/review/genmm_test.sh cm bvh      (Mixamo centimetres)
#   bash robot/build/review/genmm_test.sh m bvh_m     (metres, root OFFSET 0)
set -euo pipefail
REPO=$(cd "$(dirname "$0")/../../.." && pwd)
G=$REPO/robot/build/probe/genmm
S=$1; IN=$REPO/robot/build/probe/genmm_test/$2
T=$REPO/robot/build/probe/genmm_test/$S
cd "$G"
. .venv/bin/activate
rm -rf "$T"; mkdir -p "$T/runs"; : > "$T/times.tsv"
now() { python3 -c 'import time; print(time.time())'; }
timed() {  # run step command...
  local run=$1 step=$2; shift 2; local t0; t0=$(now)
  "$@" > "$T/runs/$run.$step.log" 2>&1
  python3 -c "print('$run\t$step\t%.2f' % ($(now) - $t0))" >> "$T/times.tsv"
}
gen() {  # run input seed extra-args...
  local run=$1 input=$2 seed=$3; shift 3
  timed "$run" generate python -W ignore run_random_generation.py -i "$input" -d cpu -o "$T/tmp" \
    --skeleton_name mixamo --requires_contact 1 -s "$seed" "$@"
  mv "$T/tmp"/*/*/ "$T/runs/$run"; rm -rf "$T/tmp"
}
fix() {  # the command run_random_generation.py's --post_precess runs (os.system) after generating
  timed "$1" fix_contact python -W ignore fix_contact.py --prefix "$T/runs/$1" --name syn --skeleton_name=mixamo
}
uptime > "$T/load.txt"
for s in 1 2 3; do gen ffa_var_s$s "$IN/fist_fight_a.bvh" $s --num_frames 1x_nframes; done
for s in 1 2; do gen idle_loop_s$s "$IN/fight_idle.bvh" $s --num_frames 2x_nframes --loop 1; done
timed ffa_control source python -W ignore "$REPO/robot/build/review/genmm_source.py" "$IN/fist_fight_a.bvh" "$T/runs/ffa_control"
timed idle_control source python -W ignore "$REPO/robot/build/review/genmm_source.py" "$IN/fight_idle.bvh" "$T/runs/idle_control"
for r in ffa_var_s1 ffa_var_s2 ffa_var_s3 idle_loop_s1 idle_loop_s2 ffa_control idle_control; do fix $r; done
uptime >> "$T/load.txt"
cat "$T/times.tsv"
