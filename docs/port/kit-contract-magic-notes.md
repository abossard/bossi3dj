# Kit Goal 4: three.js OSC Contract and Magic Generator Notes

Notes for `osc/contract.py`, `osc/tests/test_contract.py`, `magic/three_show_magic.py`, and `magic/tests/test_three_show.py`.

## 1. Contract Schema and Error-vs-Warning Rules

`osc/contract.json` marks rows read by three.js scenes with a `three` object:

```json
"three": {
  "scenes": ["core"],
  "effects": {
    "core": "One Markdown-safe sentence describing what the scene shows."
  }
}
```

### Hard errors (`osc/contract.py:problems()`, exit 1 on `check` and `sync`)

- `three` is present and not a JSON object.
- `three` is present on a row with `"direction": "to_magic"`.
- `three` contains any key outside `{"scenes", "effects"}` (catches typos such as `"effect"`).
- `three.scenes` is missing, not a list, empty, contains non-strings, empty/whitespace-padded strings, or duplicates.
- `three.scenes` contains a name not in `{"core"} | THREE_PLANNED_SCENES | three_built_scenes(root)`:
  - `THREE_PLANNED_SCENES = ("planet", "colossus")`.
  - `three_built_scenes(root)` lists folder names under `three/scenes/` containing `scene.js`.
  - A real typo (`"planett"`) or a folder without `scene.js` outside planned slots (`"proof"`, which uses `main.js`) fails `contract.py check`.
- `three.effects` (optional) is present and not an object, has a key not in `three.scenes` (including `"core"` if `"core"` is not in `three.scenes`, or `"planet"` if only `"core"` is in `three.scenes`), or has a value that is not a non-empty single-line string free of `|`, `\n`, and `\r`.

### Warnings (`osc/contract.py:warnings()`, printed without failing `check` or `sync`)

- A name in `THREE_PLANNED_SCENES` (`planet`, `colossus`) appears in `three.scenes`, while `three/scenes/<name>/scene.js` does not exist yet.
- Today all 15 three.js rows use `["core"]`, so `contract.py check` reports 0 errors and 0 warnings.
- Once a scene session adds `three/scenes/planet/scene.js`, any `["planet"]` row transitions automatically from warning to clean.

### Rendering in `osc/CONTROLS.md` and `README.md`

- `osc/CONTROLS.md` (`render_table()`) adds a `three.js (three/scenes)` column:
  - `not used` when `three` is absent.
  - Comma-joined scene list when `three.effects` is absent (for example `core` or `planet, colossus`).
  - Semicolon-joined `scene: effect` entries when `three.effects` is present (for example `planet: Waves rise.; colossus`).
- `README.md` (`_scenes()`) keeps existing labels for shared rows (`both`, `Blender`, `Godot`, `Blender planet`, `sent by Blender robot to Magic`) so all legacy consumers and tests stay intact. Three.js-only rows (`blender` and `godot` both `null`) render as `three.js` for `["core"]` or `three.js <scene>` (for example `three.js planet`) for scene-specific rows.
- Cross-language parity: `osc/tests/test_contract.py:ThreeScenesTests.test_python_and_build_mjs_scene_rows_parity` runs `node` against `three/kit/build.mjs:sceneRows()` and checks identical output against `osc/contract.py:three_rows()` for `planet`, `colossus`, and a synthetic scene name.

## 2. How to Add a New three.js Row (Data-Only Workflow)

1. Add or update the row in `osc/contract.json` with `"three": {"scenes": [...]}` (and optional `"effects"`).
2. Add one entry for that address to `MUSIC_TABLE` in `magic/three_show_magic.py` (`steered`, `expr`, `pulse`, optional `extra_globals`, `plain`).
3. Run `python3 osc/contract.py sync` (or `make osc-sync`) to update `osc/CONTROLS.md` and `README.md`.
4. Regenerate both projects:
   - `python3 magic/three_show_magic.py`
   - `python3 magic/three_show_magic.py --synthetic --out magic/projects/three_show_synthetic.magic`
5. Run `python3 -m unittest discover osc/tests` and `python3 -m unittest discover magic/tests`.

If a contract row is read by an active slot (`SLOTS`) and missing from `MUSIC_TABLE`, `build_project()` raises `KeyError`. If a contract row is read by no slot in `SLOTS`, no `OSCSender` or control/output Globals are generated for it.

## 3. Slots, Single Port, and Music Table

### Slots and video mixing (`SLOTS`, `SCENE_PORT = 9201`)

| Slot | OSC target | SyphonClient `Server` | Magic output |
|---|---|---|---|
| `planet` | `127.0.0.1:9201` | `PLANET_OUT - three-host` | `MAGIC_OUT` (1920x1080) |
| `colossus` | `127.0.0.1:9201` | `COLOSSUS_OUT - three-host` | `MAGIC_OUT` (1920x1080) |

Symmetric missing-source mixing in `Program`:
- Two `SyphonClient` nodes feed `Mix` (`Amount = SceneMix`) and a 3-way `InputSelector` (`Input #` linked to `SceneMix` with `if(x <= 0.01, 0, if(x >= 0.99, 2, 1))`):
  - Pin 0 (`SceneMix <= 0.01`): slot 1 (`PLANET_OUT - three-host`) directly; slot 2 is never drawn.
  - Pin 1 (`0.01 < SceneMix < 0.99`): `Mix(slot 1, slot 2, Amount = SceneMix)`.
  - Pin 2 (`SceneMix >= 0.99`): slot 2 (`COLOSSUS_OUT - three-host`) directly; slot 1 is never drawn.
- This fixes `show_magic.py`'s asymmetric `Mix` bypass (which only protected against slot 2 missing when `SceneMix < 0.01`, not slot 1 missing when `SceneMix >= 0.99`).

### `MUSIC_TABLE` (all 15 active core rows)

| Address | Kind | Wire default | Steered (Takeover) | Expression / Pulse |
|---|---|---|---|---|
| `/vj/level` | float | 0.5 | yes | `{ctl} + {follow}*(min(1, 0.4*EnergyNow/max(EnergyAvg, 0.02) + 0.3*BeatNow) - {ctl})` |
| `/vj/bass` | float | 0 | yes | `{ctl} + {follow}*(min(1, 0.35*Sub/max(SubLong, 0.03) + 0.5*Kick) - {ctl})` |
| `/vj/beat` | float | 0 | yes | `{ctl} + {follow}*(BeatNow - {ctl})` |
| `/vj/hue` | float | 0 | yes | `frac({ctl} + {follow}*HueDrift*(Bars/8 + Drops*0.25))` |
| `/vj/intensity` | float | 0.5 | yes | `min(1, max(0, Master*(1 - Blackout)*{ctl}*(1 + {follow}*(Auto*(0.35*DropEnv + 0.15*Build - 0.25*Breakdown) - 0.15))))` |
| `/vj/strobe` | float | 0 | yes | `Master*(1 - Blackout)*min(1, max({ctl}, {follow}*Auto*DropEnv*0.5)*BeatNow^4 + {follow}*Auto*Build*Build*Snare^4*0.6)` |
| `/vj/cam` | int (0..11) | 0 | no | `floor({ctl}*11.999)` (0..1 MIDI fader mapped to 0..11; starts at 0) |
| `/vj/shock` | trigger (0..1.5) | 0 | no | `if({ctl} > 0.5, 1.5, if(Follow > 0.05 and ShockT > 0 and Clock - ShockT < 0.05, ShockAmp, 0))` (50 ms pulse) |
| `/vj/takeover` | float | 0.33 | no | `{ctl}` (also drives `Tk*Free` timeout `CtlTakeover*60`) |
| `/vj/energy` | float | 0.3 | no | `{ctl}` |
| `/vj/hit` | trigger (0..1) | 0 | no | `if({ctl} > 0.5, 1, 0)` (manual momentary pad) |
| `/vj/build` | float | 0 | yes | `min(1, max(0, {ctl} + {follow}*(Build - {ctl})))` |
| `/vj/breakdown` | float | 0 | yes | `min(1, max(0, {ctl} + {follow}*(Breakdown - {ctl})))` |
| `/vj/drop` | trigger (0..1) | 0 | no | `if({ctl} > 0.5 or (DropPulseT > 0 and Clock - DropPulseT < 0.05), 1, 0)` (50 ms pulse; `DropPulseT = if(DropEvt > 0.5 and Follow > 0.05, max(Clock, 0.001), y)`) |
| `/vj/drop_env` | float | 0 | yes | `min(1, max(0, {ctl} + {follow}*(DropEnv - {ctl})))` |

Sender clamping and boot publishing (`sender_expr()`):
- Every `OSCSender` wraps its input in `min(max, max(min, ...))`.
- Trigger rows (`kind == "trigger"`) have **zero startup jitter**, because `three/kit/runtime/controls.js` fires on `v > 0 && prev <= 0` (unlike Blender/Godot's `> 0.5`).
- Non-trigger rows apply a 2 s inward `0.001*frac(Clock*13)` jitter so change-only `OSCSender` publishes initial defaults at boot, then stop jittering at `Clock >= 2` and emit the exact default once. Because `0.001 << 0.5` and points inward toward `(min + max) / 2`, `int` rows always round to their exact integer value and `float` rows stay strictly inside `[min, max]`.
- No `Smooth` modifier is placed on `calc` output Globals (eliminating the silent-audio asymptotic drift seen on `/vj/fog` and `/vj/height` in `docs/port/osc/record-2026-12-02-no-audio.log`).
- All audio-driven outputs gate on `Follow` (`Live * React`) or `Tk*Follow` (`Follow * Tk*Free`), so silence (`Live = 0`) and `React = 0` hold exact contract defaults with zero drift and zero false triggers.

## 4. Global Naming Scheme and Frame-Lag Table

### Naming and collision resolution (`resolve_row_names()`)

All imported analysis Globals from `synthwave_magic.analysis_globals()` keep their original names (`Sub`, `Low`, `Mid`, `HiMid`, `Air`, `Build`, `Breakdown`, `DropEvt`, `DropEnv`, `Bars`, etc.). Every active three.js contract row `/vj/<slug>` gets disjoint prefixes:
- Control Global (manual, initialized to contract default): `Ctl<Pascal>` (for example `/vj/build` -> `CtlBuild`, `/vj/drop_env` -> `CtlDropEnv`, future `/vj/low` -> `CtlLow`, future `/vj/sin` -> `CtlSin`).
- Output Global (`calc`): `Out<Pascal>`.
- Takeover helpers (only when `steered=True`): `Tk<Pascal>Prev`, `Tk<Pascal>Touch`, `Tk<Pascal>Free`, `Tk<Pascal>Follow`.
- Disambiguator: all candidates are checked case-insensitively against reserved/analysis Globals and `magicproj.EXPRTK_WORDS`. If a stem still collides (for example hypothetical `/vj/a_b` and `/vj/ab`), a pure alphabetic suffix (`A`, `B`, ..., `Aa`, ...) is appended with zero digits so no numeric-suffix regex issue can occur.
- `synthwave_magic.analysis_globals()` expects internal inputs `Buildup`, `Drop`, and `Shock`: `three_show_magic.py` binds `Buildup = 0`, `Shock = 0` (since `OutShock` reads `CtlShock` directly), and `Drop = if(CtlDrop > 0.5, 1, 0)` (so pressing `CtlDrop` also feeds `DropEvt`/`DropEnv`), avoiding duplicate manual faders.

### Exact frame lag (Magic 3 double-buffered semantics: +1 frame per Global hop, +1 frame to `OSCSender`)

| Signal / Address | Source path | Hops (frames) | Notes |
|---|---|---:|---|
| `/vj/bass` (sub) | `Sub` -> `OutBass` -> `OSCSender` | 2 | Direct sub-bass component; kick component is 7 frames |
| `/vj/level` (energy) | `Sub..Air` -> `EnergyNow` -> `OutLevel` -> `OSCSender` | 3 | `EnergyAvg` denominator is 4 frames; `BeatNow` component is 8 frames |
| `/vj/strobe` (snare) | `HiMid` -> `SFast` -> `SnOn` -> `Snare` -> `OutStrobe` -> `OSCSender` | 5 | `BeatNow` path is 8 frames; `DropEnv` path is 9 frames |
| `/vj/breakdown` (highs) | `HiMid/Air` -> `Avg` -> `HiAvg` -> `HiRise` -> `Breakdown` -> `OutBreakdown` -> `OSCSender` | 6 | `NoKick` path after last kick is 10 frames |
| `/vj/build` (highs) | `HiMid/Air` -> `Avg` -> `HiAvg` -> `HiRise` -> `BuildAuto` -> `Build` -> `OutBuild` -> `OSCSender` | 7 | `NoKick` path after last kick is 11 frames |
| `/vj/beat` (kick) | `Sub/Low` -> `KickBand` -> `KFast` -> `KRaw` -> `KOn` -> `Kick` -> `BeatNow` -> `OutBeat` -> `OSCSender` | 8 | OSC `/audio/beat/onbeat` -> `ExtBeat` -> `BeatNow` -> `OutBeat` -> `OSCSender` is 3 frames |
| `/vj/shock` (kick) | `Sub/Low` -> `KickBand` -> `KFast` -> `KRaw` -> `KOn` -> `ShockOn` -> `ShockT/Amp` -> `OutShock` -> `OSCSender` | 8 | 50 ms pulse |
| `/vj/drop` | `Sub/Low` -> `KickBand` -> `KFast` -> `KRaw` -> `KOn` -> `GapAtKick` -> `DropEvt` -> `DropPulseT` -> `OutDrop` -> `OSCSender` | 9 | **Aligned (0-frame skew)** with `/vj/drop_env`, drop `/vj/shock`, and drop `/vj/hue` |
| `/vj/drop_env` | `Sub/Low` -> ... -> `DropEvt` -> `DropEnv` -> `OutDropEnv` -> `OSCSender` | 9 | **Aligned (0-frame skew)** with `/vj/drop`; decays 1.0 -> 0.5 (+3.0 s) -> 0.0 (+6.0 s) |
| `/vj/shock` (drop) | `Sub/Low` -> ... -> `DropEvt` -> `ShockT/Amp` -> `OutShock` -> `OSCSender` | 9 | **Aligned (0-frame skew)** with `/vj/drop` (strength 1.5) |
| `/vj/intensity` (drop) | `Sub/Low` -> ... -> `DropEvt` -> `DropEnv` -> `OutIntensity` -> `OSCSender` | 9 | Aligned with `/vj/drop_env` |
| `/vj/hue` (drop step) | `Sub/Low` -> ... -> `DropEvt` -> `Drops` -> `OutHue` -> `OSCSender` | 9 | Bar step lags 5 frames from `Phase` wrap |
| Manual non-steered (`/vj/cam`, `/vj/takeover`, `/vj/energy`, `/vj/hit`, manual `/vj/shock`, manual `/vj/drop`) | `Ctl*` -> `Out*` -> `OSCSender` | 2 | Direct manual path |
| Manual Takeover touch (steered rows) | `Ctl*` -> `Tk*Touch` -> `Tk*Free` -> `Tk*Follow` -> `Out*` -> `OSCSender` | 5 | Suspends music for `CtlTakeover * 60` s |

Note on `synthwave_magic.SYNTHETIC`: in the imported 24-bar synthetic song, `SYNTHETIC["Low"]` steps discontinuously from `0.03` to `0.08` at bar 12 (22.5 s) while `Sub == 0`. That step crosses `KRaw`'s threshold after the 7.5 s breakdown gap (`> 6 s`), firing `synthwave_magic`'s unmodified `DropEvt` once at bar 12 (~22.6 s) before the real bar-16 drop (~30.1 s). Both drops stay 0-frame aligned between `/vj/drop` and `/vj/drop_env`, and `DropEnv` decays back to 0 before bar 16.

## 5. Multi-Port `OSCSender` Finding (Fact vs Open)

- **Fact (repo documentation):** `.claude/skills/magic-projects/references/inputs.md` cites Magic's User's Guide as stating: *"One IP address and one port for all OSCSender modules in a project (guide)."* `.claude/skills/magic-projects/references/modules.md` repeats: *"One IP and port per project."* `three/kit/API.md` (v0.2) already adopts the single-port design (both slots receive OSC on udp 9201 through one `three-host` receiver).
- **Open (binary and UsersGuide inspection):** Direct reads of `/Applications/MagicBeta.app/Contents/MacOS/UsersGuide/Magic_UsersGuide.html` and `/Applications/MagicBeta.app/Contents/MacOS/Modules/Special/OSCSender.dylib` were denied by host filesystem permissions outside the repository in this non-interactive session. Whether `OSCSender.dylib` enforces one global UDP socket/destination in code or only recommends it in the guide remains **Open** until inspected locally (commands in section 7).
- **Design decision:** `three_show.magic` sends every `OSCSender` to one target (`127.0.0.1:9201`), which is guaranteed safe regardless of `OSCSender.dylib` internals and matches `three/kit/API.md` v0.2.

## 6. Recommended `magic/magicproj.py` Diff (Not Applied)

Another session has uncommitted edits in `magic/magicproj.py`, so it was not modified here. Note that commit `52429e42` already fixed the multi-digit suffix regex in `expression_identifiers()` (`(?<![A-Za-z_0-9])`). The remaining blind spots are:
1. `check()` checks duplicate Global names and `EXPRTK_WORDS` case-sensitively, whereas ExprTk identifiers are case-insensitive.
2. `check()` does not validate ExprTk parentheses balance or `if(cond, a, b)` 3-argument arity.
3. `set_osc_target()` rewrites all matching senders regardless of existing port; adding an optional `from_port` filter prevents collapsing distinct ports if ever needed.

Exact suggested diff:

```diff
diff --git a/magic/magicproj.py b/magic/magicproj.py
index a60d8c67..00000000 100644
--- a/magic/magicproj.py
+++ b/magic/magicproj.py
@@ -427,15 +427,21 @@ def check(root, base_dir="."):
             err("InputValue id %s used %d times (%s)" % (i, len(names), ", ".join(names[:4])))
     gids = global_names(root)
     gnames = list(gids.values())
-    for name in sorted({n for n in gnames if gnames.count(n) > 1}):
-        err("Global name %r is used twice; links and expressions become ambiguous" % name)
+    by_lower = {}
+    for n in gnames:
+        by_lower.setdefault((n or "").lower(), []).append(n)
+    for low, hits in sorted(by_lower.items()):
+        if len(hits) > 1:
+            err("Global name %r collides case-insensitively (%s); ExprTk names are case-insensitive" % (hits[0], ", ".join(hits)))
+    exprtk_lower = {w.lower() for w in EXPRTK_WORDS}
     for name in gnames:
-        if name in ("x", "y"):
+        if (name or "").lower() in ("x", "y"):
             err("Global %r: x and y are reserved" % name)
         elif not re.fullmatch(r"[A-Za-z_]\w*", name or ""):
             warn("Global %r cannot be used in expressions (spaces or symbols)" % name)
-        elif name in EXPRTK_WORDS:
+        elif name.lower() in exprtk_lower:
             warn("Global %r shadows an ExprTk function or keyword" % name)
     for iv in ivs:
         if iv.get("linked") == "1" and iv.get("layerID") == str(GLOBAL_LAYER) and iv.get("globalsUseID", "1") == "1" \
@@ -445,8 +451,14 @@ def check(root, base_dir="."):
             if not 0 <= t < len(MODIFIERS):
                 err("%s has unknown modifier type %s" % (_where(root, iv), t))
             elif t == EXPRESSION:
+                expr_txt = op.get("paramString") or ""
+                depth = 0
+                for ch in expr_txt:
+                    depth += 1 if ch == "(" else -1 if ch == ")" else 0
+                    if depth < 0:
+                        err("%s expression has unbalanced parentheses: %r" % (_where(root, iv), expr_txt)); break
+                if depth > 0:
+                    err("%s expression has unbalanced parentheses: %r" % (_where(root, iv), expr_txt))
                 # ExprTk names are case-insensitive.
                 known = EXPRTK_WORDS | {n.lower() for n in gnames}
-                unknown = {w for w in expression_identifiers(op.get("paramString") or "") if w.lower() not in known}
+                unknown = {w for w in expression_identifiers(expr_txt) if w.lower() not in known}
                 if unknown:
                     err("%s expression uses unknown names %s: %r" % (_where(root, iv), sorted(unknown), expr_txt))
@@ -653,11 +665,13 @@ def set_syphon(root, on=True, name=None, size=None):
     return root


-def set_osc_target(root, ip=None, port=None, prefix=""):
+def set_osc_target(root, ip=None, port=None, prefix="", from_port=None):
     root = _copy(root)
     for n in root.iter("Node"):
         if n.get("pluginName") != "OSCSender":
             continue
+        if from_port is not None and (param(n, "Port") is None or param(n, "Port").get("value") != str(from_port)):
+            continue
         msg = param(n, "Message")
         if msg is not None and not (msg.get("value") or "").startswith(prefix):
             continue
```

## 7. Live-Magic Verification Checklist (Free Test Ports)

Run only when Magic is available and no show is active. Never bind `9201`, `9202`, `9203`, or `6454`.

### A. Resolve `OSCSender.dylib` multi-port question locally (read-only)

```bash
APP=/Applications/MagicBeta.app
grep -i -C 4 "OSCSender" "$APP/Contents/MacOS/UsersGuide/Magic_UsersGuide.html"
nm -gU "$APP/Contents/MacOS/Modules/Special/OSCSender.dylib" | c++filt | head -n 60
strings "$APP/Contents/MacOS/Modules/Special/OSCSender.dylib" | grep -iE "port|socket|osc|ip|host|sender" | head -n 60
otool -L "$APP/Contents/MacOS/Modules/Special/OSCSender.dylib"
```

### B. Silence/boot check (zero trigger misfires, zero drift)

```bash
lsof -nP -iUDP:19201 || true
python3 magic/magicproj.py set magic/projects/three_show.magic -o /tmp/three_show_test.magic --osc-target 127.0.0.1:19201
python3 magic/magicproj.py load /tmp/three_show_test.magic
python3 magic/magicproj.py listen 19201 --seconds 12
```

Expect:
- 0 packets for `/vj/shock`, `/vj/hit`, `/vj/drop`.
- Non-trigger rows emit boot jitter for ~2 s, send exact defaults at ~2 s, then emit 0 packets from 2.5 s to 12 s.

### C. Synthetic 24-bar song check

```bash
python3 magic/magicproj.py set magic/projects/three_show_synthetic.magic -o /tmp/three_show_syn_test.magic --osc-target 127.0.0.1:19201
python3 magic/magicproj.py load /tmp/three_show_syn_test.magic
python3 magic/magicproj.py listen 19201 --seconds 46
```

Expect:
- `/vj/breakdown` rises during 15..22.5 s; `/vj/build` rises during 22.5..30 s.
- `/vj/drop` pulses `1.0` then `0.0` at ~30 s alongside `/vj/drop_env` jumping to `1.0` and decaying to `0.0` over ~6 s.
- `/vj/shock` pulses `0.6..1.5` then `0.0`; all values stay inside contract `[min, max]`.

### D. Symmetric Syphon mixing check (missing slot 1 or slot 2)

1. Start only one `three-host` publishing `PLANET_OUT` (so `COLOSSUS_OUT - three-host` is absent). Set `SceneMix = 0.0`, grab `MAGIC_OUT`:
   ```bash
   python3 magic/magicproj.py grab --server MAGIC_OUT --out /tmp/slot1_only.png
   ```
   Expect non-black Planet pixels (mean RGB > 0).
2. Stop Planet `three-host` and start only Colossus `three-host` publishing `COLOSSUS_OUT` (so `PLANET_OUT - three-host` is absent). Retarget a copy with `--value SceneMix=1.0`, load it, and grab `MAGIC_OUT`:
   ```bash
   python3 magic/magicproj.py set /tmp/three_show_test.magic -o /tmp/three_show_slot2.magic --value SceneMix=1.0
   python3 magic/magicproj.py load /tmp/three_show_slot2.magic
   python3 magic/magicproj.py grab --server MAGIC_OUT --out /tmp/slot2_only.png
   ```
   Expect non-black Colossus pixels (proving missing slot 1 does not black out slot 2).
3. With both slots running and `SceneMix = 0.5`, grab `MAGIC_OUT` and verify blended output.
4. Reload the user's prior Magic project afterwards.

## 8. Open Questions and Follow-Ups

1. **Contract additions (`osc/contract.json`):** not edited in this pass per brief rules. Once Planet and Colossus scene sessions finalize their scene-specific rows and descriptions:
   - Add per-scene rows (`"three": {"scenes": ["planet"]}` / `["colossus"]`) and optional `three.effects` sentences in `osc/contract.json`, plus matching entries in `three_show_magic.py:MUSIC_TABLE`.
   - Add planned band/bar rows (`/vj/low`, `/vj/mid`, `/vj/high`, bar) when requested; `CtlLow`/`CtlMid`/`CtlHigh`/`CtlBars` already resolve cleanly without clashing with analysis Globals.
2. **`synthwave_magic.SYNTHETIC["Low"]` step at bar 12:** `SYNTHETIC["Low"]` steps from `0.03` to `0.08` at bar 12, tripping `DropEvt` once before bar 16. Left unmodified to keep `synthwave_magic.py` and `show.magic` untouched; worth deciding if a ramped `Low` transition in a future synthetic song cleanup is desired.
3. **Live Magic verification of `OSCSender.dylib` and symmetric `InputSelector`:** confirm locally via section 7 when Magic is running.
