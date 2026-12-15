BLENDER ?= /Applications/Blender.app/Contents/MacOS/Blender
GODOT   ?= /Applications/Godot_mono.app/Contents/MacOS/Godot
COLOSSUS = godot/colossus
SCENES   = blender/scenes
SCENE   ?= planet
BLEND_planet = $(SCENES)/synthwave_planet.blend
BLEND_island = $(SCENES)/synthwave_pyramids.blend

.PHONY: orchard-studio orchard-handbook help status lab test cache-prune magic-test osc-test blender-test robot-test osc-sync qlc-fixture qlc-install osc-sweep godot-test godot-smoke godot-check godot-page-test godot-capture godot-look godot-framing godot-hitch godot-warmup godot-ablate godot-cost godot-climb-light godot-grock-detail godot-fps godot-readme-pics godot-model-cost godot-models godot-wanderer-motion godot-wanderer-read godot-colossus-rig godot-shake-clips godot-shake-osc godot-import godot-lint \
        godot-open godot-kill blender-open blender-kill blender-check blender-prepare blender-rebuild blender-paths magic-build venv verify robot-render

# Blender and Godot share one GPU: a live window of one refuses to start while the other runs.
BLENDER_RUNS   = pgrep -f "Blender.app/Contents/MacOS/Blender" >/dev/null
GODOT_GUI_RUNS = pgrep -lf "Godot_mono.app/Contents/MacOS/Godot" | grep -v -e "--headless" >/dev/null

help:
	@echo "  orchard-studio    play the Outer Rim scenes outside Magic (STUDIO=magic/showcase/edition4/studio.json for IV)"
	@echo "  orchard-handbook  regenerate the offline Night Orchard VI handbook and cached video excerpts"
	@echo "bossi3dj: Magic -> OSC -> Blender scene + Godot scene -> Syphon -> Magic"
	@echo ""
	@echo "  studio            prepare shows, review renders and check bundles on http://127.0.0.1:8770"
	@echo "  three-live        build the Three Live Mac app, Magic project and OSC map in studio/local/native"
	@echo "  status            what runs now: Blender, bridge, Syphon, Godot, Magic, relay, lock, load"
	@echo "  lab               optional OSC debug relay and page: udp 9200 -> the scene on 9201, http 8765 (the show sends to 9201 directly)"
	@echo "  test              magic-test + osc-test + blender-test + robot-test + godot-test + godot-check (no GUI, no GPU)"
	@echo "  magic-test        Magic project tooling and generator unit tests"
	@echo "  osc-test          contract table, CONTROLS.md and sweep tests"
	@echo "  blender-test      the bridge's wire-to-scene scaling, without Blender"
	@echo "  robot-test        Robot Manifest, Clip Graph, Magic generator and Move build tests, without Blender or Magic"
	@echo "  magic-build       rebuild the scene projects, EDM analysis, Night Orchard projects and handbook tables"
	@echo "  osc-sync          rewrite the CONTROLS.md table and the bridge's SCALES block from osc/contract.json"
	@echo "  qlc-fixture       write the QLC+ fixture and workspace (qlc/) for Art-Net and the channel table in docs/artnet-qlc.md from the contract"
	@echo "  qlc-install       copy the fixture into QLC+'s user fixtures folder (~/Library/Application Support/QLC+/Fixtures); prints what it did, never starts QLC+"
	@echo "  osc-sweep         walk every /vj/* address through min, default, max (ARGS=\"--target godot --seconds 2\", ARGS=--dry-run)"
	@echo "  godot-test        Colossus logic tests, headless"
	@echo "  godot-smoke       one full Colossus Arc, headless, own OSC port and Syphon name"
	@echo "  godot-check       feature self-check headless on page port 19211: one row per control, JSON to CHECK_OUT (default /tmp/colossus-feature-check.json)"
	@echo "  godot-page-test   headless scene on 19211, then HTTP requests against its control page and its Check all"
	@echo "  godot-open        run the Colossus Scene in a window: OSC 9201, Syphon COLOSSUS_OUT (refuses while Blender runs)"
	@echo "  godot-kill        end every Godot window (headless runs are left alone)"
	@echo "  godot-capture     render one frame per Phase on Metal into OUT=<dir> (opens a window, refuses while Blender runs)"
	@echo "  godot-look        render the look matrix on Metal into OUT=<dir>: five pinned shots, fog, fog_height and intensity ends (refuses while Blender runs)"
	@echo "  godot-framing     Metal: Colossus height in px and Wanderer in frame per shot and distance, close grip through a Shake (pass/fail)"
	@echo "  godot-hitch       Metal: frame times across one Arc, every frame above 30 ms with its Phase (the Reset hitch)"
	@echo "  godot-warmup      Metal: luma and flat-black share of the output frame from the first draw and after a new Colossus"
	@echo "  godot-ablate      Metal: flat-black share per renderer feature switched off (ARGS=name prefix of one variant)"
	@echo "  godot-cost        Metal: median frame time with the fill light on and off, alternating in one run"
	@echo "  godot-climb-light Metal: luma and near-black share of the climb shots per lighting variant, with frame time (ARGS=variant label prefix)"
	@echo "  godot-grock-detail Metal: Grock's surface detail in the wide frames per layer (flat, model normal, rock detail), frames into OUT=<dir>"
	@echo "  godot-fps         Metal: the frame-time table: per director shot and Phase, one Arc, vsync on, features switched off (FPS_OUT=<json>, ARGS=shots|arc|vsync|features)"
	@echo "  godot-readme-pics Metal: the frames of the README's OSC manual per address (low and high), the Shake and each pinned shot, PNG into OUT=<dir>"
	@echo "  godot-model-cost  Metal: what the real Wanderer and Colossus cost against their stand-ins at three shot distances (MODEL_COST_OUT=<json>)"
	@echo "  godot-wanderer-motion  headless: the Nomad's pose, foot sliding, pops at state changes, hands on the grips (needs the models)"
	@echo "  godot-colossus-rig     headless: the first Colossus on its rig: Grab Path, feet while walking, stands while carrying, ragdoll on flat and sloped land"
	@echo "  godot-shake-clips headless: Grock's Attack and Defend clips as a Shake: hands from their IK target, grip travel (needs the models)"
	@echo "  godot-wanderer-read    Metal: Wanderer height and contrast in the low hero shot on the long walk, frames into OUT=<dir>"
	@echo "  godot-models      unpack the Nomad and Grock archives from DOWNLOADS (default ~/Downloads), prepare them in headless Blender, copy the Mixamo clips"
	@echo "  godot-shake-osc   Metal: real /vj/shock packets over udp into a Climb, the Shake and the drop mark (pass/fail)"
	@echo "  godot-import      re-import the Godot project after adding assets or addons"
	@echo "  godot-lint        gdlint + gdformat --check on the project's own scripts"
	@echo "  blender-open      open SCENE=planet|island with scripts allowed, then wait until the start state holds (start_check.py; refuses a second Blender or a Godot window)"
	@echo "  blender-kill      end the running Blender (unsaved state is lost)"
	@echo "  blender-check     feature check of the running scene: one row per control, contract cross-check, JSON in blender/review/out (ARGS=--only vj_fog)"
	@echo "  blender-prepare   headless: island start state (loader text block, camera view, Rendered shading); run before blender-rebuild"
	@echo "  blender-rebuild   headless: rebuild synthwave_planet.blend from the island scene (no Blender may run)"
	@echo "  robot-render      Robot Clip Library into robot/package/v1: QUALITY=low (Eevee, minutes) or high (Cycles, hours); rerun resumes, FORCE=1 renders all"
	@echo "  blender-paths     list the external files each .blend points at"
	@echo "  cache-prune       drop the swiftvj-flight bakes no current .blend reads (blender-open runs it)"
	@echo "  venv              .venv with numpy and Pillow for the verify scripts"
	@echo "  verify            pure-model checks of the star system, the Director blends, the energy and the Path Camera (needs venv)"

.PHONY: studio three-live
studio:
	python3 -m studio.server

three-live:
	python3 -m studio.native.build

status:
	@python3 tools/vj_status.py

lab:
	@python3 osc/lab.py

test: magic-test osc-test blender-test robot-test godot-test godot-check

magic-test:
	python3 -m unittest discover magic/tests

osc-test:
	python3 -m unittest discover osc/tests

blender-test:
	python3 -m unittest discover blender/tests

robot-test:
	python3 -m unittest discover -s robot/magic/tests
	python3 -m unittest discover robot/build/tests

osc-sync:
	python3 osc/contract.py sync

qlc-fixture:
	python3 osc/qlc_fixture.py sync

QLC_FIXTURES = $(HOME)/Library/Application Support/QLC+/Fixtures

qlc-install:
	@python3 osc/qlc_fixture.py check || { echo "the fixture is out of step with the contract: make qlc-fixture first"; exit 1; }
	@mkdir -p "$(QLC_FIXTURES)"
	@cp qlc/bossi3dj-Synthwave-Planet.qxf "$(QLC_FIXTURES)/"
	@echo "installed: $(QLC_FIXTURES)/bossi3dj-Synthwave-Planet.qxf"
	@echo "workspace to open in QLC+: $(CURDIR)/qlc/bossi3dj-Synthwave-Planet.qxw"
	@if pgrep -f "QLC\+.app/Contents/MacOS" >/dev/null; then echo "QLC+ runs: quit it and start it again, it reads fixtures at the start"; fi

osc-sweep:
	python3 osc/sweep.py $(ARGS)

STUDIO ?= magic/showcase/edition5/studio.json
orchard-studio:
	python3 tools/isf_studio.py "$(STUDIO)"

orchard-handbook:
	.venv/bin/python tools/orchard_handbook.py $(HANDBOOK_ARGS)

magic-build:
	python3 magic/synthwave_magic.py
	python3 magic/show_magic.py
	python3 magic/edm_analysis_magic.py
	python3 magic/night_orchard.py
	python3 magic/night_orchard.py --midimix
	python3 magic/night_orchard.py --midimix --bridge
	python3 magic/night_orchard.py --edition 2
	python3 magic/night_orchard.py --edition 2 --midimix
	python3 magic/night_orchard.py --edition 2 --midimix --bridge
	python3 magic/night_orchard.py --edition 3
	python3 magic/night_orchard.py --edition 3 --midimix
	python3 magic/night_orchard.py --edition 3 --midimix --bridge
	python3 magic/night_orchard.py --edition 4
	python3 magic/night_orchard.py --edition 4 --midimix
	python3 magic/night_orchard.py --edition 4 --midimix --bridge
	python3 magic/night_orchard.py --edition 5
	python3 magic/night_orchard.py --edition 5 --midimix
	python3 magic/night_orchard.py --edition 5 --midimix --bridge
	python3 magic/night_orchard.py --edition 6
	python3 magic/night_orchard.py --edition 6 --midimix
	python3 magic/night_orchard.py --edition 6 --midimix --bridge
	python3 magic/night_orchard.py --edition 7
	python3 magic/night_orchard.py --edition 7 --midimix
	python3 magic/night_orchard.py --edition 7 --midimix --bridge
	python3 magic/magic_manual.py sync

godot-test:
	$(GODOT) --headless --path $(COLOSSUS) --script res://tests/run_tests.gd

godot-smoke:
	$(GODOT) --headless --path $(COLOSSUS) --script res://tests/smoke.gd

CHECK_OUT ?= /tmp/colossus-feature-check.json
godot-check:
	$(GODOT) --headless --path $(COLOSSUS) --script res://tests/check.gd -- $(CHECK_OUT)

godot-page-test:
	python3 tools/godot_page_test.py

OUT ?= /tmp/colossus-capture
godot-capture:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/capture.gd -- $(OUT)

godot-look:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/look.gd -- $(OUT)

godot-framing:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/framing.gd -- $(ARGS)

godot-hitch:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/hitch.gd -- $(ARGS)

godot-warmup:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/warmup.gd -- $(ARGS)

godot-ablate:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/ablate.gd -- $(ARGS)

godot-cost:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/cost.gd

godot-climb-light:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/climb_light.gd -- $(ARGS)

godot-grock-detail:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/grock_detail.gd -- $(OUT) $(ARGS)

godot-readme-pics:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/readme_pics.gd -- $(OUT) $(ARGS)

FPS_OUT ?= /tmp/colossus-fps.json
godot-fps:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	@python3 tools/vj_status.py | jq -c '{before: {load_1m, fps_trustworthy}}'
	$(GODOT) --path $(COLOSSUS) --script res://tests/fps.gd -- $(FPS_OUT) $(ARGS)
	@python3 tools/vj_status.py | jq -c '{after: {load_1m, fps_trustworthy}}'

MODEL_COST_OUT ?= /tmp/colossus-model-cost.json
godot-model-cost:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/model_cost.gd -- $(MODEL_COST_OUT)

godot-wanderer-motion:
	$(GODOT) --headless --path $(COLOSSUS) --script res://tests/wanderer_motion.gd

godot-shake-clips:
	$(GODOT) --headless --path $(COLOSSUS) --script res://tests/shake_clips.gd -- $(ARGS)

godot-colossus-rig:
	$(GODOT) --headless --path $(COLOSSUS) --script res://tests/colossus_rig.gd

godot-wanderer-read:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/wanderer_read.gd -- $(OUT)

# Each archive into its own new, empty folder (git-ignored); the source .blend opens with scripts off.
DOWNLOADS ?= $(HOME)/Downloads
INCOMING = $(COLOSSUS)/assets/incoming
godot-models:
	@if $(BLENDER_RUNS); then echo "a Blender is running: make blender-kill first"; exit 1; fi
	rm -rf $(INCOMING)/nomad_source $(INCOMING)/grock_source
	mkdir -p $(INCOMING) $(INCOMING)/nomad_source $(INCOMING)/grock_source && touch $(INCOMING)/.gdignore
	unzip -q -n $(DOWNLOADS)/nomad-marksman-rig.zip -d $(INCOMING)/nomad_source
	unzip -q -n $(DOWNLOADS)/grock-endboss.zip -d $(INCOMING)/grock_source
	$(BLENDER) -b --factory-startup --disable-autoexec --python tools/godot_prepare_models.py -- nomad $(INCOMING)/nomad_source/source/Hunter106.blend $(COLOSSUS)/assets/models/nomad/nomad.gltf
	$(BLENDER) -b --factory-startup --disable-autoexec --python tools/godot_prepare_models.py -- grock $(INCOMING)/grock_source/source/master.blend $(COLOSSUS)/assets/models/grock/grock.gltf
	python3 -I tools/godot_mixamo_copy.py $(DOWNLOADS) $(COLOSSUS)/assets/mixamo
	$(GODOT) --headless --path $(COLOSSUS) --import
	python3 -I tools/godot_model_import.py $(COLOSSUS)/assets/models
	$(MAKE) godot-import

godot-shake-osc:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) --script res://tests/shake_osc.gd

godot-open:
	@if $(BLENDER_RUNS); then echo "Blender runs and shares the GPU: make blender-kill first (make status)"; exit 1; fi
	@if $(GODOT_GUI_RUNS); then echo "a Godot window is already running (make status)"; exit 1; fi
	$(GODOT) --path $(COLOSSUS) &

godot-kill:
	-pgrep -lf "Godot_mono.app/Contents/MacOS/Godot" | grep -v -e "--headless" | cut -d" " -f1 | xargs kill

godot-import:
	$(GODOT) --headless --path $(COLOSSUS) --import
	@git status --short $(COLOSSUS)/project.godot

godot-lint:
	cd $(COLOSSUS) && find . -name '*.gd' -not -path './addons/*' -print0 | xargs -0 gdlint
	cd $(COLOSSUS) && find . -name '*.gd' -not -path './addons/*' -print0 | xargs -0 gdformat --check

blender-open:
	@if $(BLENDER_RUNS); then echo "a Blender is already running (make status)"; exit 1; fi
	@if $(GODOT_GUI_RUNS); then echo "a Godot window runs and shares the GPU: make godot-kill first (make status)"; exit 1; fi
	@python3 tools/cache_prune.py
	open -a /Applications/Blender.app --args --enable-autoexec "$(CURDIR)/$(BLEND_$(SCENE))"
	python3 blender/review/start_check.py

blender-check:
	python3 blender/review/feature_check.py $(ARGS)

blender-kill:
	-pkill -f "Blender.app/Contents/MacOS/Blender"
	@python3 tools/blender_lock.py release --force

blender-prepare:
	@if pgrep -f "Blender.app/Contents/MacOS/Blender" >/dev/null; then echo "a Blender is running: make blender-kill first"; exit 1; fi
	$(BLENDER) -b --factory-startup --disable-autoexec $(BLEND_island) --python blender/review/prepare_scene.py

blender-rebuild:
	@if pgrep -f "Blender.app/Contents/MacOS/Blender" >/dev/null; then echo "a Blender is running: make blender-kill first"; exit 1; fi
	cd $(SCENES)/planet_proto && $(BLENDER) -b --factory-startup -Y ../synthwave_pyramids.blend --python build_planet.py -- --graft

blender-paths:
	@if pgrep -f "Blender.app/Contents/MacOS/Blender" >/dev/null; then echo "a Blender is running: make blender-kill first"; exit 1; fi
	@for f in $(BLEND_island) $(BLEND_planet); do $(BLENDER) -b --disable-autoexec $$f --python tools/blend_paths.py 2>/dev/null | sed -n 's/^BLEND_PATHS //p'; done

cache-prune:
	python3 tools/cache_prune.py $(ARGS)

venv:
	uv venv .venv
	uv pip install --python .venv/bin/python numpy pillow

verify:
	.venv/bin/python docs/research/synthwave-star-system/verify_star_system.py
	.venv/bin/python docs/research/synthwave-flight/verify_flight.py
	.venv/bin/python blender/review/verify_paths.py

# Robot Scene Clip Library: build, check, render each Clip in its own headless Blender, encode, export, validate.
# Resumable: a Clip complete at this QUALITY is skipped. Progress in robot/build/probe/library/progress.txt.
QUALITY ?= low
robot-render:
	@if $(BLENDER_RUNS); then echo "a Blender runs; one at a time"; exit 1; fi
	QUALITY=$(QUALITY) FORCE=$(FORCE) nice -n 5 zsh robot/build/review/library_render.sh
