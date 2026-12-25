# Mesh XR testing

## Current local-first verification (since 18 November 2026)

GitHub Actions validation and release workflows have been removed from `main`.
Use `./dev-local.ps1 -Build -BlenderPath 'C:\\Program Files\\Blender Foundation\\Blender 4.5\\blender.exe'` on Windows to run the pure Python checks, build and checksum the extension ZIP, and run all Blender-dependent test scripts in fresh background processes. Change `-BlenderPath` for each supported Blender version. Omitting `-BlenderPath` skips Blender integration; omitting `-Build` skips package validation. The physical headset/platform sign-off is still manual. Historical CI references below describe earlier releases, not a currently active workflow.

## Current CI and release-gate status — 2026-11-25

**Current `main` has no active GitHub Actions workflows.** Commit [`8a8c7a8`](https://github.com/dedzedofficial/Blender-XR/commit/8a8c7a8320ceded73a616fe699bdb01ffb8e3baf), dated 18 November 2026, removed `.github/workflows/check.yml`, `.github/workflows/release.yml` and `.github/workflows/build-icon-textures.yml`. The matrix and release instructions below therefore describe the last recorded workflow design; they are not active checks or a current release gate.

### Last verified automated results

- [Validate Mesh XR run #42863367176](https://github.com/dedzedofficial/Blender-XR/actions/runs/42863367176), 10 November 2026, commit [`52e2eb8`](https://github.com/dedzedofficial/Blender-XR/commit/52e2eb8acdd3830717e1cd7abc65e097ff7174b2): Blender 4.2.0, 4.5.0, 5.0.0 and 5.2.2 validation jobs all succeeded.
- In that same run, the Windows 2022 package job, macOS 15 Apple Silicon package/integration job (Blender 5.2.2), and macOS 15 Intel package/integration job (Blender 4.5.15) all succeeded. The `preview-package` job was skipped because this was a push run.
- [Package and release Mesh XR run #42863367369](https://github.com/dedzedofficial/Blender-XR/actions/runs/42863367369), on the same commit, completed its validation jobs and release job successfully.
- The macOS jobs ran Blender in background mode on hosted macOS runners. They verify packaging and the listed Blender integration tests, **not** interactive GUI rendering, a physical OpenXR headset, Quest 3 tracking, or SteamVR controller ergonomics.
- No workflow runs were associated with the sampled open draft PR heads #110, #165, #168, #169 or #170 when checked on 25 November 2026. The older sample (#162, #163, #166 and #167) was also empty on 24 November. Treat these branches as unvalidated until their tests are actually run.
- Branch-protection status could not be independently read through the connected GitHub API permissions during the 25 November pass (the endpoint returned HTTP 403). Verify `main` protection in repository settings and require the Blender-version and package checks before merging.
- The branch inventory returned 178 branch refs (100 on page 1 and 78 on page 2). GitHub reports 101 open draft PRs in the repository. This is a large active backlog rather than a small release candidate set.

### What must happen before the next merge or release

A draft workflow restoration is now proposed in [PR #170](https://github.com/dedzedofficial/Blender-XR/pull/170). It restores the Blender matrix and desktop package validation without restoring any release/publishing workflow. It has no fresh Actions run yet; keep it draft until a user-authored push or a later merged-base run validates it.

1. Restore or replace the validation workflow and add explicit `pull_request` and `push` triggers. The workflow definition removed on 18 November only declared `workflow_dispatch` and `workflow_call`; restoring it unchanged would not automatically validate pull requests.
2. Restore the icon-generation workflow or document and run its replacement as part of package preparation.
3. Enable branch protection on `main` and require the Blender-version and desktop-package checks before merging.
4. Run the complete Blender matrix and platform packaging checks against the exact candidate commit. Do not use the 10 November result as evidence for later source changes.
5. Complete the manual OpenXR/Quest 3/SteamVR acceptance checklist below and record the exact headset, controller, transport and runtime versions before claiming hardware support.

## v0.7.6 Weight Paint Mode and Ctrl+P parenting acceptance

- Use the existing **Mode** menu and select **Weight Paint** while a rig or mesh is selected. Verify the Blender viewport actually enters Weight Paint mode and the VR hand menu changes to the Paint/Erase/Group/Strength/Size controls.
- Point at the mesh (including a posed/deformed mesh) and hold Trigger. Painting should change the active vertex group and visibly show weight colors; the VR status should report affected vertices, or **NO SURFACE HIT** when the ray misses.
- Test **Erase** reduces existing weight and choosing **Paint** after Erase restores additive painting. Change active bone group and adjust brush strength/size. Use the Object Mode menu or Done to exit.
- In **Rigging → Parent**, select **Empty Groups** to make manual weights, **Automatic Weights** to populate weights, **Envelopes** to use bone envelopes, **Armature Deform** for unweighted deformation and **Object Parent** to follow the rig without deformation. Clear Parent should keep the mesh world transform.
- Explicitly select a *different* mesh and the same armature using normal Select / additive selection, then use Parent again. The newly selected mesh must win over any cached pair. Repeating Empty Groups should not wipe existing painted weights.
- Check that Mode switching and parenting do not remove Object / Edit mesh tools, armature bone editing, Pose mode or existing Undo/Redo.
- Real OpenXR controller hit testing, visual weight display and frame-rate ergonomics require confirmation on headset before version acceptance.

## v0.7.6 single-Select / controller transform acceptance

- In **Object Mode**, point Select at a mesh, then at its armature bone. On a rig drawn over the mesh, repeated Select clicks should let you target either one. **Grip** grabs the currently aimed object; no separate Select Rig / Select Mesh menu buttons exist.
- In **Mesh Edit Mode**, change Vertex/Edge/Face mode, point at the desired element and press Select. Pick loose vertices/edges that a face ray cannot hit. Point at a selected element, hold Grip, move the controller, and release to apply the change.
- In **Move/Scale/Rotate** mode, hold Trigger while moving and/or rotating the controller. Verify full-object transformations and selection transforms, with correct pivot and no surprise mesh topology changes.
- In **Armature Edit Mode**, test Select / Move / Scale / Rotate on individual and multiple edit bones; test the Head and Tail tools on the Edit Tools page. Then Finish Editing and test the whole armature as an Object.
- In **Pose Mode**, verify that the headset Pose Bones menu offers Select, Move, Scale, Rotate and Finish Pose, with the rig and mesh still paired afterwards.
- After each transformation, use VR Undo then Redo; check that geometry, bone transformations and the active mode remain coherent. Cancel must restore the previous shape.
- Open the old Blender mesh modelling menus and confirm Inset, Extrude, Bevel, Loop Cut, Delete, Merge and materials remain accessible. No duplicated Select Rig / Select Mesh buttons should appear.
- **Automated smoke tests do not validate tracked-hand accuracy, headset latency or UX**. Sign off the physical Quest/SteamVR session separately before declaring 0.7.6 complete.

## v0.7.6 end-to-end VR rigging and paint integration

1. Select a mesh, create a rig, then use **Select Mesh** and **Select Rig** repeatedly. These must succeed even when the armature bones sit within the mesh surface.
2. Edit the bones, finish, and choose **Empty Groups** without selecting mesh+rig again. It should find the paired mesh and activate the first bone-named vertex group.
3. Choose **Weight Paint** from the headset. While pointing at the mesh, press/hold the dominant Trigger to paint the selected native group. Check group previous/next, brush radius/strength and Erase.
4. Use Done to exit Weight Paint, then Pose to test deformation, press Pose again to return to Object Mode, and return to Mesh Edit Mode.
5. Check controller Grip+Trigger adds a second Object Mode selection without clearing the first. The underlying mesh Edit Mode tool behavior should remain unchanged.
6. Try a low-polygon mesh with sparse vertices; the brush should still affect the nearest vertex when its ray strikes a polygon.
7. Record headset-specific pointer/brush inaccuracies for further v0.7.6 testing. Automated tests cover Blender data and modes, but cannot prove VR ergonomics.

## v0.7.6 direct headset armature editing

- In Object Mode aim the controller directly at a visible bone on an armature in front of a mesh; **Select** should activate the armature, not the underlying mesh.
- In the Rigging page press **Select Rig** if clicking bone geometry is difficult; when multiple rigs exist, select a specific bound mesh first.
- Choose **Edit Bones**; point to bones and press Trigger in **Select**, or use Move/Head/Tail and hold/release Trigger to adjust them. Confirm selection and transforms appear in Blender's Edit Mode.
- Use **Select Tools** to select all/none/inverse/linked/parent/child/mirror, and hide/reveal. Use **Edit Tools** for subdivide, symmetrize, parenting, roll, delete, fill and other operations; **Settings** toggles connected/deform/lock and names.
- Choose **Finish** to return to Object Mode. Test empty-group binding, Weight Paint and pose as before; test re-entering armature edit mode.
- On desktop open the Model workspace, select the rig, choose Edit Armature, then expand **Edit Bone Tools** and the **All Blender Armature Edit Tools** native menu.
- Ensure none of the mesh Edit Mode workflows lose their menu actions, selection or undo. Some native operations require valid selections and may be unavailable in certain contexts.
- Hardware XR ray, dragging, visibility and menu hit-testing must be signed off by a tester; automation alone is not enough.

## v0.7.6 freeform rigging regression checklist

- Create Armature on a wide cube, a planar mesh and no selected object. None should produce an upright humanoid error.
- From Model → Rigging, add bones, enter native armature Edit Mode, move/extrude/parent bones and finish editing.
- Select the mesh and armature (armature active). **Empty Groups** should create a bone group per deforming bone with no weights; Paint should enter Blender Weight Paint on the mesh.
- Paint weights, pose the armature to test deformation, and check Clean Weights does not destroy the rig.
- Run the original Auto Weights action separately to confirm it remains available.
- In VR, verify Create Armature, Add Bone and Empty Groups icons work, and confirm that precise bone positioning in Blender's native Edit Mode is clearly documented.

## v0.7.6 preview acceptance checks

**Icon completion criteria:** all seven desktop workspaces, their advanced subpanels and every actionable in-headset page must show a symbol. Test both with texture images working normally and (where practical) when individual texture loading fails, to verify vector fallback. Hover and active highlighting must never paint over the icons. The six intentionally blank HSL slider cells are permitted, because they are slider overlays rather than menu buttons. Keep this at v0.7.6 and draft-only until the checks pass on real OpenXR hardware.


The historical v0.7.6 preview used the installable `mesh-xr-v0.7.6.zip` from the `preview-package` Actions job, not the GitHub repository source ZIP. That job is not currently available on `main`; see **Current CI and release-gate status** above. For a local candidate, generate the icon textures, run `python scripts/build.py`, and install the resulting `dist/mesh-xr-v<version>.zip` into a clean Blender profile.

- Visit all seven native-icon workspaces at narrow and wide sidebar sizes; check hover tooltips and keyboard navigation.
- Start and stop a headset session, change controller/hand settings while stopped, toggle the PC headset mirror while running, and recover from tracking loss.
- Test object/Edit geometry operations, snap, precision and two-hand scaling using real controllers.
- In Model, audit a mesh; create a starter armature; bind and clean weights; test Paint/Pose modes.
- In Material, edit color/shading and expand Materials + Textures to exercise slots, images and presets.
- In UV Edit Mode, unwrap and transform UVs; confirm advanced UV tools only show in the UV workspace.
- In Travel, check movement, turn settings, turbo, flight and grab-air.
- In Project, save a new and existing .blend and confirm live scene statistics.
- With SteamVR and supported controllers, verify the external skeletal bridge and haptic feedback.
- Report reproducible failures with Blender version, headset/runtime, steps, logs and screenshots.

Automated command: `blender --background --factory-startup --python-exit-code 1 --python tests/test_ui_v076.py`.

Before merging a new preview, restore an automatic CI workflow and require passing Blender 4.2.0, 4.5.0, 5.0.0 and 5.2.2 checks. Headset testing must be reviewed separately; the historical green matrix is not evidence for new commits.

---

# Mesh XR validation

Mesh XR uses automated Blender regression tests plus manual headset/runtime checks. Background Blender can validate geometry, data, UI registration and package behavior, but it cannot prove stereo readability, physical controller feel or runtime-specific tracking behavior.

## Historical automated matrix

The last recorded successful GitHub Actions matrix (10 November 2026, run [#42863367176](https://github.com/dedzedofficial/Blender-XR/actions/runs/42863367176)) used official Linux Blender binaries for:

- Blender 4.2.0
- Blender 4.5.0
- Blender 5.0.0
- Blender 5.2.2

Blender 5.0.1 remains intentionally blocked because of its known VR crash.

In the removed workflow, every matrix job built the installer, installed it into a clean extension profile, verified registration, and ran the modeling/navigation/material/UV regression suites. These steps are not currently scheduled by GitHub Actions on `main`.

## Core regression coverage

Automated checks cover:

- Registration, unregistration and re-registration.
- Extension ZIP identity/version metadata and clean-profile installation.
- Forbidden packaged `threading` / `queue` import checks.
- Face/vertex/edge selection and additive selection.
- Extrude, Bevel, Inset, Delete, Merge, Subdivide, Duplicate and normals operations.
- Selected geometry Move/Scale and adaptive X/Y/Z/Size handles.
- Preview cancellation and session-local Undo/Redo.
- Six primitive types, placement previews and creation history.
- Flight/walk, turbo, snap/smooth turning, vertical movement and grab-air navigation.
- Mesh switching and edit-mode guards.
- Real `.blend` saving, first-save paths, collision guards and private-history omission.
- HSL color conversion, slider targeting/dragging, Pick/Apply and per-face color history.
- Scene/object statistics and shading helpers.
- Blender 5.2-safe deferred preference restoration.

## v0.6.1 materials + UV regression suite

`tests/test_v060.py` validates the completed v0.6 Materials + UV milestone:

- v0.6 runtime patch and Materials/UV menu routing.
- Material creation, duplication, deletion and rename behavior.
- Material slot creation/removal/cycling.
- Selected-face slot assignment and select-faces-by-active-slot.
- Principled Metallic, Roughness, Alpha and Emission values.
- Generated numbered checker, directional and color-grid images.
- Apply and clear Base Color image textures.
- UV layer creation.
- Planar Project, Smart Project, Cube Project and Unwrap.
- Seam marking and clearing.
- UV U/V movement, rotation and scaling.
- Reset UVs and Pack Islands.
- UV preview-segment generation.
- VR page navigation among Materials, properties, UV transform and UV preview.

Historically, the v0.6 suite was included in all four Blender matrix jobs, and the release workflow separately ran it on Blender 5.2.2 before GitHub/Blender Extensions upload. Those workflows were removed from `main` on 18 November 2026.

## v0.6.5 modeling + icon UI regression suite

The v0.6.5 coverage verifies the new modeling and interface layer in addition to the existing v0.6 tests:

- Object/Edit mode selector routing.
- Icon-first primary Object and Edit menus.
- Vertex / Edge / Face selector routing from the icon UI.
- Raycast hover state and delayed tooltip behavior.
- Inset Faces remaining directly reachable from the primary Edit toolbar.
- Loop Cut ring detection on valid continuous quad topology.
- Loop Cut rejection on invalid/non-quad topology.
- Loop Cut preview state, cut count and single-cut positioning.
- Loop Cut Undo/Redo integration.
- Object Mode Delete Object behavior.
- Separation of Delete Object from Edit Mode Delete Geometry.
- Delete Object Undo/Redo restoration behavior.

The historical release workflow ran the v0.6.5 regression coverage before creating or refreshing a GitHub release and submitting the package to Blender Extensions. The release workflow is not currently present on `main`.

## v0.7.5 PC View Mode validation

Automated package checks verify that the Mesh XR sidebar uses Blender's native `SpaceView3D.mirror_xr_session` property and guards unsupported builds. Manual validation is still required for the actual XR compositor output.

1. Open the Mesh XR sidebar in a 3D View with VR stopped; confirm **Show VR View on PC** is disabled and the normal viewport remains visible.
2. Start Mesh XR and confirm the toggle becomes enabled.
3. Enable it and verify the PC 3D View shows the live XR session mirror while the headset session continues running.
4. Disable it and verify the normal desktop viewport returns without stopping VR.
5. Stop/restart VR, switch workspaces, and repeat. Confirm no stale toggle state or accidental session stop.
6. On a build without `mirror_xr_session`, confirm the UI reports mirroring as unsupported rather than showing a nonfunctional toggle.

## v0.7.5 workflow expansion

`tests/test_v075_features.py` checks the read-only asset audit, open-boundary versus true non-manifold classification, base versus modifier-evaluated triangle counts, standard starter-rig bone names, two-hand scaling pivot math, operator registration and rig-preflight failure recovery. This test was included in the historical supported-Blender matrix; no current workflow runs it automatically.

Manual checks still required:

1. Start Mesh XR and verify PC View Mode can mirror the live OpenXR viewport, then return to normal desktop view without stopping VR.
2. Enable Precision Snap and verify controller geometry distances and axis translation quantize to the configured tool step; disable it and confirm smooth movement returns.
3. Enable Haptic Feedback on a supported controller/runtime and verify a short pulse follows a completed edit or transform. Confirm unsupported runtimes do not interrupt the operation.
4. Run **Audit Selected Mesh** on a clean mesh and on meshes with open boundaries, edges shared by three or more faces, loose vertices, missing UVs and missing materials. Confirm open boundaries are reported separately from true non-manifold edges and that the audit does not modify mesh data.
5. Create a starter rig on an upright humanoid mesh. Check the standard root, pelvis, spine, chest, neck, head, arm and leg bone names, then inspect placement and adjust it before binding; the generated proportions are only a starting point. Try an invalid flat mesh and confirm it leaves selection/mode intact and creates no partial armature.
6. Bind with Automatic Weights, enter Weight Paint, test deformations, and normalize/clean weights. Confirm failed binding reports an error without claiming success.
7. Verify the Workflow panel is collapsed by default and its tools respect Blender's active-object and mode requirements. Test that failed setup restores the selected objects and active object, and that weight tools return to the prior selection when finished.
8. Add a Subdivision, Mirror or Solidify modifier, then rerun the audit. Verify it displays base and evaluated triangle counts and checks the configured triangle budget against the evaluated count.
9. Stop the XR session externally and confirm cleanup promptly restores the PC viewport to normal mode without leaving a stale mirror toggle.

The starter rig is not a production auto-rigger. Complex anatomy, multiple disconnected parts, non-human meshes and export-specific rig conventions require manual review.

## v0.7.1 regression and validation

`tests/test_v071.py` validates object rotation, grid snapping, modifier history, modifier-preserving object duplication, safe material deletion, selected-geometry rotation and UV command history. The removed release workflow called the reusable `check.yml` matrix; restore an equivalent required gate before publishing another version.

**Known release gate:** The v0.6.5 modeling/UI regression previously triggered a Blender 4.2 process crash. Before publishing v0.7.1, isolate and resolve this crash on the CI matrix; do not waive that test.

## Manual headset checklist — v0.7.1

1. In Object Mode open Mode > Object Tools. Verify X/Y/Z rotation, snap, reset and duplication.
2. Open Modifiers and create Mirror X/Y/Z, Array and Solidify. Change count/thickness, toggle and remove them; Undo/Redo after each.
3. In Edit Mode choose V/E/F selection then More Edit > Geometry Tools. Rotate selected mesh elements about their center.
4. On suitable boundary/loop geometry test Fill Hole, Dissolve and Bridge, including rejected invalid selections.
5. Modify UVs, mark seams and assign a material slot to faces. Check Undo and Redo, save and reopen.
6. Disconnect/reconnect tracking while aiming at the hand menu, and confirm no stale hover/accidental edit.
7. Validate clean install and VR functionality on each claimed headset/runtime and Blender version.

## Manual headset checklist — core workflow

Repeat on each runtime/controller combination you want to claim as physically verified.

1. Confirm Blender version, Mesh XR version, active OpenXR runtime and controller tracking.
2. Start from a simple cube and test both dominant-hand settings.
3. Confirm the menu follows the non-dominant hand, appears in both eyes and all icons are readable/clickable.
4. Raycast over several icons and confirm immediate hover highlighting plus the delayed tooltip name/description.
5. Switch Object/Edit modes from the mode selector and test Vertex, Edge and Face selection, including grip + trigger additive selection.
6. Test Move Selection, Scale Selection, Extrude, Bevel, Inset Faces, Delete Geometry, Merge, Subdivide, Duplicate and normals tools.
7. Confirm preview commit/cancel behavior and Undo/Redo.
8. Test Shapes, object grab, Delete Object, flight/walk, turbo, snap/smooth turning, vertical movement and grab-air navigation.
9. Save, reopen, stop/restart VR and disable/re-enable the extension.
10. Disconnect/reconnect controllers and stop the runtime mid-session to confirm safe cleanup.

## Manual headset checklist — v0.6.5 Loop Cut + object deletion

1. Enter Edit Mode, select an edge on a simple quad grid and open Loop Cut.
2. Confirm the detected continuous ring is previewed in orange before applying.
3. Test one cut and move its position from 5% through 95%.
4. Test several multi-cut counts up to 16 and confirm even spacing.
5. Try Loop Cut on deliberately invalid/non-quad topology and confirm it is rejected cleanly.
6. Apply a valid cut, then Undo and Redo it.
7. Return to Object Mode and delete a mesh with Delete Object.
8. Undo the deletion and confirm the object and expected data return; Redo and confirm it is removed again.
9. Enter Edit Mode and confirm Delete Geometry still removes selected mesh elements rather than the whole object.

## Manual headset checklist — Materials + UV

1. Open **Materials** in Object Mode and create/duplicate/delete materials.
2. Open **Properties** and adjust Metallic, Roughness, Alpha and Emission; confirm the material updates visually.
3. Toggle **Material Preview** and confirm the viewport/headset result is useful on the active runtime.
4. Enter Edit Mode/Face selection, create at least two material slots and assign different slots to different faces.
5. Use **Select Faces** for the active slot and confirm the expected faces become selected.
6. Load a texture image using the desktop file picker, then cycle/apply/clear images from the VR Texture page.
7. Apply Checker, Direction and Color Grid diagnostics and confirm they are visible on the material.
8. Mark seams, run Unwrap, Smart, Cube and Planar projections and inspect the result in Blender's UV Editor after stopping VR.
9. Test U/V move, ±15° rotate, scale, Reset and Pack.
10. Open **UV Preview** and confirm its wireframe is readable in both eyes and follows the selected faces closely enough for practical inspection.
11. Save and reopen the `.blend`; confirm packed diagnostic images and material/UV data persist.

## Experimental finger-input checks

Finger-touch shortcuts and the SteamVR skeletal bridge remain experimental.

- Verify normal controllers first with finger options disabled.
- Test both dominant-hand choices.
- Confirm one event per held finger-touch gesture and no false activations.
- For the SteamVR bridge, confirm the external helper receives skeletal input while Blender has focus.
- Release both hands before arming; test pinch selection/tool use and finger-curl object grabbing.
- Stop the helper during previews/grabs and confirm unfinished operations cancel rather than commit.
- Tracking loss or stale/estimated data must not drive destructive edits.

## Reporting physical compatibility

Automated tests are not a substitute for headset validation. When reporting a compatibility result, include:

- Mesh XR version.
- Blender version.
- Headset/controllers.
- PCVR transport.
- Active OpenXR runtime.
- Whether standard controllers or the experimental finger bridge were used.
- Exact steps and result, preferably with logs/video for failures.

Use the public issue tracker for reproducible problems: https://github.com/dedzedofficial/Blender-XR/issues


## 0.8.5 completion checks

Run `blender --background --factory-startup --python-exit-code 1 --python tests/test_authoring_completion_v085.py`.
It covers Curve modifier targets/axes/history, headset HEX preview/cancel, RGB and wheel
mapping, temperature undo, native flicker keys/history, selected-geometry extraction,
and vertex-group preservation after redo. Run existing hierarchy/search, colour,
modifier, curve, light, atmosphere, assembly, Boolean, join and paint regressions too.

Headset acceptance still required: wheel hit/draw alignment, keypad paging, nested
hierarchy search, Curve target choice, selected mesh split, flicker preview, undo/redo,
tracking interruption and repeated mode/session changes. Test on a copy of a scene
with multiple materials, UVs, groups and hidden/locked objects. Record exact hardware,
Blender/runtime versions and results. No physical test is claimed by automated checks.

Local validation recorded 15 November 2026 for the completion branch:
all 37 `tests/test_*.py` scripts passed using Blender 4.5.0 for Blender-dependent
checks and Python for the pure/package checks. The authoring and colour regressions
also passed after the final hue-preservation adjustment. `scripts/build.py` and
`git diff --check` passed. Selected new/existing authoring checks also passed on
Blender 4.3.2. This does not claim the complete 4.2/4.5/5.0/5.2 and Windows/macOS
matrix or any physical headset acceptance.


## 0.8.5 package and preview follow-up

The package metadata now identifies 0.8.5, with RELEASE_CHANNEL set to development.
`test_modifier_preview_v085.py` checks Apply/Cancel, one-history-entry commits,
tracking/session-loss rollback, exclusive command capture and protection of external
modifier edits. `test_release_readiness.py` checks package/document version consistency
and rejects non-stable publication. The complete local suite has 39 test scripts.
All 39 passed with Blender 4.5.0 for Blender tests and Python for pure/package tests
(the stale hand-test version assertion was updated and rerun successfully).
The extension builds as `mesh-xr-v0.8.5.zip`. The earlier CI validation included
preview packaging; present validation is local because the workflows were removed.

Headset testing must additionally exercise preview button aiming, offhand cancellation,
release/rearm, active-object changes and returning to regular radial controls.

Final Linux matrix for the 0.8.5 follow-up: all 39 scripts passed on Blender
4.2.0, 4.5.0, 5.0.0 and 5.2.2 (Python used for pure/package scripts).
The 4.5 run's stale version assertion was corrected and its failing test passed
on rerun; the other three complete matrix runs each reported 39 passed, 0 failed.
Package integrity, workflow YAML parsing and `git diff --check` also passed.
Native Windows/macOS jobs and physical headset acceptance remain unverified.
