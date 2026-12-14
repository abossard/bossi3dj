# Show preparation

## Soundcheck

The VJ selects a project. The largest area shows its picture. The artist can change the view without sending a command to Magic. The VJ checks what is in the show before taking it to the stage.

| Part of the view | Ready to prepare | Blocked |
|---|---|---|
| Project list | Three Show selected. Other projects keep their own checks. | A missing Robot Scene file affects the Robot Scene only. |
| Picture | Swarm or Gravity Lattice. Identify the source, build and playback position. | Mark a past render as a reference. Never call it the current output. |
| Soundcheck | Show what passed, which build was last rehearsed and what still needs the venue Mac. | Name the first failed check and give the next action. Keep the last good version available. |
| Components | Show the selected Magic project, scene sources, host and assets. | A changed input names the output to rebuild. A missing file names the path to restore. |
| PREPARE SHOW | Verify the new folder before making it available. | Keep the existing folder. Do not let an absolute path in the checkout satisfy the check. |

**Ready to prepare** means the files can be assembled. **Verified** means the contents of one folder passed the file checks. Only an operator who saw that version on the show Mac can confirm a rehearsal.

## What belongs together

| Project | Inputs and dependencies | Boundary |
|---|---|---|
| Three Show | [Swarm and Gravity Lattice](../magic/three_show_magic.py), [kit](../three/kit/build.mjs), [OSC rows](../osc/contract.json), compiled [Tauri host](../three/host/src/main.rs) and Syphon.framework | [3] Magic sends OSC on 9201. The host feeds PLANET_OUT and COLOSSUS_OUT back to Magic. These slot names do not identify the original Blender and Godot scenes. |
| Robot Scene | [Render Package](../robot/package/v1/manifest.json), [vork](../robot/vork/NOTES.md), [Clip Graph and Magic generator](../robot/magic/robot_magic.py) | [3] Magic reads beauty, Shadow Pass and Backdrop files. The Depth Pass is a render input for other work. A Live World requires a separate process. |
| Night Orchard | [Editions and controls](../magic/night_orchard.py), ISF shaders and imported textures | [2] The VII MIDImix file references shaders in II, VI and VII. Copying only the VII folder loses inputs. |
| Swift Shader Library | [Local library](../magic/README.md), shader catalog, effects and MIDImix mappings | [3] Direct ISF paths must resolve at the destination. The library may be absent in another checkout. |
| Planet and island | [Blender scenes](../blender/GUIDELINES.md), external data, bridge, [Magic generator](../magic/synthwave_magic.py), optional [Art-Net](artnet-qlc.md) | [3] These require Blender with its add-ons and data. Only one scene owns the port. |
| Colossus | [Godot project](../godot/colossus/docs/GUIDELINES.md), models, [combined Magic project](../magic/show_magic.py) | [3] The original scene is parked. The model fallback can conceal absent assets. |
| Rehearsals and diagnostics | [Live reel](live-vj-rehearsal.md), [Chrome Foundry](robot-cinema.md), [OSC lab](../osc/CONTROLS.md), [EDM analysis](../magic/edm_analysis_magic.py) | [3] Reference recordings, tests and control tools stay outside the selected show unless the project uses them. |

## Architecture decision

| Operator task | Local service | New Tauri control app |
|---|---|---|
| Build with the current checkout | [3] Call the existing Python generators, Node build, Cargo and render tools directly. | [3] Expose the same tools through native commands. They must still be installed on the preparation Mac. |
| Inspect motion | [3] Play local previews. Use the existing host for a Syphon check. | [3] A native window could share the host, but closing it must leave the performance intact. |
| Take the show offline | [3] Leave the service on the preparation Mac. Take the compiled runtime and checked media. | [3] Shipping a second control app adds a dependency when the VJ only needs Magic and the scene runtime. |

Use a loopback service for preparation and keep the existing Tauri renderer for performance. Revisit the choice if an independent VJ needs to build at the venue without an installed development environment. Keep music analysis and the final mix in Magic.

## Review criteria

Use the same criteria for the ready and blocked views.

- **Picture**. The first view has a large, legible picture. The operator can identify its source without opening a log.
- **Decision**. The project name, result, next action and preparation control are visible together. A blocked state cannot be mistaken for a ready state.
- **Hierarchy**. The picture leads. Controls group by task. Differences in status have text as well as colour.
- **Fit**. The screen has no clipped labels, collisions, empty image boxes or inaccessible controls at laptop and phone widths.
- **Continuity**. Changing projects keeps the same order of information and clears the previous project's preview and results.
