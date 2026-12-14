# One place to prepare a show

Analyze `bossi3dj` as a product owner, a 3D artist and a professional performing VJ.

Design one application that takes this project from creative work to a show that I can confidently perform.

## Start with the finished product

Show me a detailed, annotated mockup of the application at soundcheck. Use actual scenes, assets and terminology from this repository. Show both a ready show and a show that cannot start.

I want to understand immediately

- What will the audience see?
- Which components belong to this show?
- What has changed since the last successful rehearsal?
- What needs rendering, regeneration or repair?
- Can I trust this version tonight?

## Work backwards from that experience

- Inspect the actual generators, scene sources, rendered media, manifests, `.magic` files, compiled binaries and recorded output. Reconcile them with the documentation.
- Map every project component into the same interface. Distinguish existing functionality, unfinished work and concepts.
- Follow one real creative change through its entire lifecycle. Show how I discover its consequences, rerender affected assets, compare moving previews, rebuild Magic projects and verify the final picture.
- Define how the application knows that a preview represents the exact version going into the show.

## Design the `PREPARE SHOW` button

Specify exactly what it collects, builds, checks and delivers. Include the Magic projects, compiled application, required assets and configuration. Identify external prerequisites explicitly.

Explain how it detects missing files, stale renders, incorrect paths and incompatible versions. Preserve the last working show if preparation fails.

## Choose the architecture last

Compare a local web service and a Tauri application against this same workflow. Examine what the existing host and control pages can already provide. Recommend one architecture and identify the evidence that would change your recommendation.

## Define how we prove it works

Design a repeatable rehearsal with an independent VJ, a separate Mac, no access to the development checkout and a real song. Include deliberate failures. Verify the actual moving picture, music response, performance and recovery.

Deliver the product design first, followed by the dependency map, architecture decision and smallest implementation sequence that proves the complete workflow.

Mark findings with their evidence level. Separate observations, assumptions and unresolved decisions.

Stay within the existing product scope.

## Live review

- [4] On 2026-12-14 the user approved building and running the application for local review. This replaces the original instruction to stop before implementation.
