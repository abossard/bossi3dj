# Visual Review Rubric: Shared Three.js Dark-Booth Control Page

Frozen rubric written before screenshot capture (Round 1).

## Purpose

Verify that the shared `three-host` web control page is readable, calm, and operable at arm's length in a dark VJ booth on both 1440x900 and 1024x768 desktop screens without layout breaks, glare, or clutter competing with the live preview.

## Pass Criteria (every shot must meet all applicable criteria)

1. **Dark-booth legibility and glare control**:
   - Dark low-glare background and panel surfaces with clear tonal hierarchy (background < panel < elevated control card).
   - No harsh pure-white halation; primary labels, numeric readouts, and descriptions are crisp and readable at arm's length.
   - No decorative chrome, gradients, or neon glow competing visually with the live output preview.
2. **Pinned live preview and workspace balance**:
   - The 16:9 live output preview shows a real, non-black, properly framed scene image (not a broken image icon, blank box, or clipped frame).
   - The preview sits in the right booth rail alongside the control deck so faders remain usable next to it.
3. **Clear non-color-only state and Takeover feedback**:
   - Source badges (`OSC`, `PAGE`, `HELD`, `DEF`) are legible as explicit text pills, never distinguished by color alone.
   - Held controls show both the active `H` hold button state and the `HELD` pill/border.
   - Page-touched controls show an aligned numeric Takeover countdown (e.g. `18.4s`) without jitter or overlap.
4. **Control clarity and ergonomics**:
   - Controls are grouped in clear sections with human labels, monospace `/vj/*` addresses, short descriptions, and distinct widgets (faders for floats, discrete buttons for ints, fire pads for triggers).
   - Click/touch targets appear generous (`>= 44 px` height) and well spaced; no buttons, badges, or numeric readouts overlap or clip.
   - Beat simulator, Presets (with protected `defaults` tag and saved presets), and Check all panels are organized and legible.
5. **Check all table legibility (table shots)**:
   - The `Check all` results table displays control addresses, verdict pills (`effect`, `no effect`, `kit control`), ratio numbers, and detail notes cleanly inside the column bounds with no clipped columns or horizontal overflow.
6. **Zero horizontal overflow at both 1440 px and 1024 px**:
   - All content fits cleanly within the viewport width with no horizontal scrollbar, cut-off right edge, or broken grid wrapping.

## Fail Conditions

- Broken, blank, or all-black live preview image.
- Overlapping text, clipped labels/values, truncated badges, or horizontal overflow at 1440 px or 1024 px.
- Harsh white/neon glare or unreadable low-contrast text.
- Missing mixed provenance (`OSC`, `PAGE`, `HELD`, `DEF`) or missing countdown in populated deck shots.
- Unreadable or misaligned `Check all` results table in table shots.
