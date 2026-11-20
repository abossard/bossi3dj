#!/bin/zsh
# Finder launcher for the factory MIDImix patch with BlackHole audio capture.
set -eu
cd "${0:A:h}/../.."
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ ! -x .venv/bin/python ]] || ! command -v ffmpeg >/dev/null; then
  print -u2 'Night Orchard needs the project venv (make venv) and ffmpeg in PATH.'
  exit 1
fi
open -a /Applications/Magic.app "magic/showcase/edition3/Night Orchard III MIDImix Audio Bridge.magic"
if pgrep -u "$UID" -f '[ /]tools/orchard_audio_input[.]py$' >/dev/null; then
  print 'Night Orchard III is using the running BlackHole bridge.'
  exit 0
fi
print 'Night Orchard is listening to BlackHole 2ch. Press Ctrl-C in this window to stop the audio bridge.'
exec /usr/bin/lockf -kn -t 0 "${TMPDIR:-/tmp}/night-orchard-bridge-$UID.lock" .venv/bin/python tools/orchard_audio_input.py
