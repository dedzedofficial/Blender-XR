# Mesh XR v0.8.5

Changes since 0.7.6, the previous version on Blender Extensions.

**Please note:** this release has passed automated tests in Blender 4.2, 4.5, 5.0, 5.2 and 5.3 on Linux, using a simulated headset. It has **not** yet been tested on a physical headset, on SteamVR hand tracking, or with Windows or macOS graphics. Save your work and report problems on GitHub.

## New in this release

**Controls and comfort**
- Radial menu on your other hand: hold its Trigger, tilt that thumbstick, release to choose. The classic menu is still available.
- Animated hands, with real finger joints from the optional SteamVR bridge when it supplies them.
- First-run guide inside the headset (again under Creator, then Travel).
- Haptic ticks when you point at a button or mesh element. Haptics are now on by default.
- Precision Grab, hand position calibration and controller diagnostics.

**Modelling**
- Knife (Edit, More, Geometry): place points and cut straight lines across visible faces. Cuts run edge to edge.
- Loop and ring selection, select similar, quick selection sets, seam and crease marking.
- Quad tools: pair triangles, fill holes, bridge, inset, grid, planarise, relax, face strips and quality checks.
- Snapping, axis snap, exact numeric movement, mirroring, even spacing, straighten, surface placement, weld preview, symmetry and topology checks.
- Booleans, Join and Separate, Mirror, Array and Curve modifiers.
- Editable curves, including drawing them with the controller.

**UV, colour and materials**
- UV island selection, matching, alignment, tile movement, texel snapping and density, winding and seam checks.
- Texture painting on overlay layers.
- Colour wheel, RGB sliders, HEX keypad and saved swatches.

**Animation and rigging**
- Timeline, markers, playback range, transform keyframes and interpolation.
- Shape keys: create, edit, rename, deform and animate.
- Two and three bone IK posing, pose comparison, weight mirroring and balancing.

**Scene**
- Searchable object hierarchy, focus and X-ray, quick layout, lights and world settings.
- Automatic recovery copies and a pre-export check.

**Platforms**
- macOS (Apple Silicon and Intel) added alongside Windows and Linux. VR on macOS is experimental.

## Fixes and performance
- Picking on dense meshes: on a 40,000-face test mesh, repeat picks fell from about 60-125 ms to under 11 ms. The first pick after an edit still takes that long.
- Menu drawing is about 15 times cheaper.
- Rotating or scaling an object no longer cancels itself.
- Cancelling or undoing a pose no longer leaves bones displaced.
- A refused Blender operation now shows a message instead of ending the VR session.
- Undo restores deleted objects together with their children.
- Command handling rebuilt as one list instead of dozens of nested layers.

---

## Historical release notes

# Mesh XR v0.7.6 — merged into main

**Compared with v0.7.5, the most recent published release.** Version 0.7.6 was merged into `main` in [PR #18](https://github.com/dedzedofficial/Blender-XR/pull/18) on 25 October 2026, and the [v0.7.6 GitHub release](https://github.com/dedzedofficial/Blender-XR/releases/tag/v0.7.6) has since been published with an installable ZIP. Blender Extensions publication has not been independently verified.

## Highlights

- **One Select tool for VR:** pick meshes, vertices, edges, faces, armatures, edit bones and pose bones with native Blender mode awareness; duplicate Select Mesh/Select Rig buttons removed.
- **Controller manipulation:** Grip to grab and move geometry and objects; Move, Scale and Rotate with Trigger; better picking for loose/small vertices and edges; session-local Undo/Redo for geometry and bone transforms.
- **Freeform armatures:** create and edit bones without the old humanoid-shape restriction; bone selection and transforms in VR, with native Blender editing operations still available.
- **Native Weight Paint Mode:** select Weight Paint from the same VR Mode menu as Object/Edit. Paint and Erase actual vertex-group weights with the controller, select groups, adjust brush strength and size, and receive feedback when the ray misses the surface.
- **Blender parenting methods:** Rigging → Parent supports Automatic Weights, Empty Groups, Envelope Weights, Armature Deform, Object Parent and Clear Parent (Keep Transform), while protecting existing painted weights.
- **Compact icon-led interface:** seven sidebar workspaces with native Blender icons, hover tooltips, collapsed advanced panels and fallback icon rendering. Existing UV, materials and modelling tools remain.
- **Compatibility:** successful automated extension packaging and full regression runs on Blender **4.2.0, 4.5.0, 5.0.0 and 5.2.2**. See [CI run #40147094901](https://github.com/dedzedofficial/Blender-XR/actions/runs/40147094901).

For a detailed breakdown, read the [v0.7.6 changelog](CHANGELOG.md). Physical OpenXR headset control feel and painting accuracy require device verification beyond Blender's background tests.

---

## v0.7.5 foundations carried forward

Mesh XR v0.7.5 expands the controller-first OpenXR workflow with a desktop headset mirror toggle, controller precision and scaling improvements, a starter rigging workflow, and non-destructive asset diagnostics.

## PC View Mode
- Toggle the current desktop 3D View between the normal Blender viewport and Blender's native live OpenXR session mirror, where supported.
- Switching the PC display does not start or stop the headset session.
- Unsupported Blender builds show a clear message instead of a nonfunctional control.
- Session cleanup attempts to restore the normal PC viewport if Mesh XR stops or the headset session ends unexpectedly.

## Controller modelling
- Optional Precision Snap quantizes supported controller-driven geometry distances and axis translations to the configured tool step.
- Two-controller object scaling lets you grab an object with one controller and use the second controller to scale it around the midpoint between your hands.
- Scaling is committed as one Mesh XR Undo/Redo entry when either grip is released.
- Optional haptic feedback gives short controller pulses after completed geometry edits and object transforms, when supported by the active OpenXR runtime.

## Rigging and weight painting
- Create a proportion-based starter humanoid armature with clearer root, pelvis, spine, chest, head, arm and leg bone names.
- Bind selected meshes to the active armature with Blender automatic weights.
- Normalize and clean vertex-group weights and enter Blender Weight Paint mode from the Mesh XR Workflow panel.
- Failure handling now attempts to clean up incomplete rig creation, restore the original selection, and report failed binding or mode changes accurately.

The starter armature is only a guide. Inspect and adjust bone placement, test deformations and correct weights before using the rig for production or export. Complex anatomy and non-human meshes require manual work.

## Asset readiness audit
- Read-only checks for open boundary edges, genuine non-manifold edges, loose vertices/edges, degenerate faces, UV availability, material slots and modifier count.
- Reports source-mesh triangle count separately from modifier-evaluated triangle count.
- Checks the configured triangle budget against evaluated triangles when Blender can provide them, and clearly falls back to the base mesh if evaluation is unavailable.
- Open boundaries are reported separately from edges shared by three or more faces.

## Reliability and compatibility
- Precision Snap, Haptic Feedback and Triangle Budget settings persist between Blender files.
- Expanded regression tests cover topology classification, modifier-evaluated triangle counts, starter-rig bone names, scaling pivot calculations and failed rig creation recovery.
- The extension package and regression suite pass the Blender 4.2.0, 4.5.0, 5.0.0 and 5.2.2 automated matrix.

## Compatibility
- Blender 4.2 or newer with OpenXR support.
- Windows and Linux extension package targets.
- Headset mirroring, controller feel and haptic behaviour still need manual confirmation on physical OpenXR hardware.
- The rigging helpers are not a production auto-rigger, and weight binding should be checked on each asset.
