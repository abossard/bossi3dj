#!/bin/zsh
# Finder launcher for the factory MIDImix patch with BlackHole audio capture.
set -eu
cd "${0:A:h}/../.."
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ ! -x .venv/bin/python ]] || ! command -v ffmpeg >/dev/null; then
  print -u2 'Night Orchard needs the project venv (make venv) and ffmpeg in PATH.'
  exit 1
fi
open -a /Applications/Magic.app "magic/showcase/Night Orchard MIDImix Audio Bridge.magic"
print 'Night Orchard is listening to BlackHole 2ch. Press Ctrl-C in this window to stop the audio bridge.'
exec .venv/bin/python tools/orchard_audio_input.py
