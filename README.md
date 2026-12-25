# Mesh XR v0.8.5 (development alpha)

**Development roadmap:** [one-page release plan](ROADMAP.md) · [0.8.5 completion checklist](docs/archive/V0_8_5_PLAN.md). Version 0.8.5 is not yet released.

**Local build and regression checks:** GitHub Actions workflows were removed to keep this a local-first desktop project. On Windows run `./dev-local.ps1 -Build -BlenderPath 'C:\\Program Files\\Blender Foundation\\Blender 4.5\\blender.exe'` to test Python, verify the ZIP and execute all Blender integration scripts. Repeat with the other supported Blender versions. See [local publishing and release gates](PUBLISHING.md). These checks do not replace physical headset validation.

**Mac desktop support:** Mesh XR v0.8 adds macOS **Apple Silicon** and **Intel** compatibility to the existing Windows x64 / Linux x64 add-on. Intel Macs require Blender 4.5 LTS or earlier; Apple Silicon Macs can use current Blender. macOS VR remains experimental and needs a compatible OpenXR runtime. No iOS/iPadOS or standalone mobile app is planned. See [macOS compatibility](PLATFORM_COMPATIBILITY.md).


**Experimental v0.8 branch: articulated controller hands and non-dominant-hand radial menu.** Hold the offhand Trigger, tilt the **same offhand thumbstick** toward a tool, and release to activate; return to centre to cancel. Category recentering opens submenus. The other controller is free for modelling. When the radial menu is active, stick locomotion and turn are suspended.

Lightweight animated hands replace Blender controller indicators when **Hands** is enabled. Trigger and Grip animate estimated finger bends; **true per-joint hand tracking is not yet implemented**. Switch back to **Classic ray menu** and **Native controllers** in the Session workspace.

This is an **alpha development build**, not the published 0.7.6 release. It still requires real Quest 3 PC-VR acceptance testing.


### Creator Hub — unified v0.8 addon

Use **Creator** in the headset's main menu for quick access to **Travel,
Scene Focus/X-Ray, Quick Layout, Object Tools, Modifiers, Rigging, Weight
Paint, Shapes, Materials and UV**, plus **Delete Object** and Back. Undo and Redo remain on the main menu. These point to
the existing Blender-native tools, not duplicate implementations or separate
addons. Category Back returns to Creator when launched from the hub. The
12-cell menu cap is enforced so Quick Layout is no longer hidden below the
Object Tools button grid. **Rigging and Travel now open from Creator** rather
than taking separate main-menu slots. Edit Mode's Rotate Selection is in
**More**, and step-size decrease/increase are grouped in **More → Step**
so Materials, Undo and the modelling tools stay accessible.

**Controller command safety:** The merged input-ownership check now also
guards every XR menu command before it reaches the older mode-specific
handlers. An active Weight Paint stroke, object grab, bone drag, transform
or tracking-loss rearm rejects unrelated edits and save/undo commands.
The offhand radial menu can issue actions only from its own captured
selection event. Read-only Scene Pulse/Input State remain available.
This is a tested intermediate dispatcher layer, not yet a wholesale
rewrite of the legacy runtime.

The alpha installer ZIP builds all current development features together,
including atomic VR Weight Paint Undo, tracking-loss neutral rearm,
Input State, Scene Pulse, read-only Weight Probe and the articulated/radial
interface. A successful automated package build is not hardware VR
certification.


## v0.8.6 selected-mesh reflection development preview

**Mesh Edit → More → Options → Reflect** mirrors selected native vertices
across the X, Y or Z plane without duplicating geometry or adding a
modifier. Choose **Local / World** to change the coordinate frame and
**Median / Cursor** to choose the reflection plane's position. The cursor
uses Blender's native 3D cursor. World reflection accounts for rotated and
non-uniformly scaled object transforms.

Each real change is one guarded XR-local mesh Undo/Redo transaction;
no-op operations leave history unchanged. Reflections reverse the shape of
the selected coordinates, but do not change mesh topology, face winding or
materials. Use a Mirror modifier if duplicate symmetric geometry is wanted.
Creator-owned testing remains pending.

## v0.8.6 precision mesh snapping development preview

From **Mesh Edit → More → Options → Snap**, snap selected native Blender
vertices, edges or faces to world/local tool-step grids. **Local Grid**
and **World Grid** snap each selected vertex independently (which may change
shape); **Local Centre** and **World Centre** move the selection *as a group*
to the closest grid intersection without changing its internal proportions.
**To 3D Cursor**, **To Object Origin** and **To World Origin** also preserve
the shape while moving the selection's centre to the chosen native reference.

Grid spacing follows the existing **Step +/−** control (or the presets
under Axis Nudge). World-space operations correctly account for rotated,
scaled objects using the full object transform. Every actual change is
recorded as one existing guarded XR mesh snapshot for Undo/Redo; a no-op
adds no history. The tool never changes UV layers, modifiers, object
transforms or user files, and does not create new mesh copies in the scene.

The branch is **source-implemented, awaiting creator-owned testing**.

## v0.8.6 edge-loop and edge-ring selection development preview

In **Mesh Edit Mode → Edge Select**, use **More → Options → Selection →
Edge Flows**. **Edge Loop** follows an unbroken path through regular quad
vertices. **Edge Ring** follows the opposite edge across successive quad
faces. The additional **Boundary Chain**, **Seam Chain** and **Sharp Chain**
actions trace connected open-boundary, native UV seam and hard-shaded
edge markings, stopping rather than branching at ambiguous junctions.

The implementation deliberately stops when encountering mesh poles,
triangles, non-manifold ambiguities or hidden geometry. Every operation
starts from selected visible edges, adds the traversed result to the current
edge selection, and records the normal XR-local selection Undo/Redo history
with its existing connectivity/visibility checks. It does not change mesh
topology, create duplicate elements or require Blender editor operators.

This is source implementation only. Creator testing is still required.

## v0.8.6 native Flatten / Align to Plane development preview

From **Mesh Edit → More → Options → Flatten**, choose **X**, **Y** or
**Z** to flatten the selected Blender geometry onto a plane without
changing object transforms or mesh topology. The same tool works for
vertices selected directly, or vertices implied by selected edges/faces.

Choose **Local** to align in editable mesh coordinates or **World**
to align on an actual world axis, even when the object has a rotated or
non-uniformly scaled transform. Choose the reference for that plane:
**Centre** (average coordinate), **Minimum**, **Maximum**, or the
native **3D Cursor**. An action only changes selected vertex positions;
unselected vertices, modifiers, UVs and the object's transform are left
alone. Every real edit creates an existing guarded XR mesh snapshot for
Undo/Redo; a no-op does not create history.

This is development source code, not a tested or released headset feature.
The project owner retains all Blender, Windows and controller testing.

## v0.8.6 native mesh-selection tools development preview

In **Mesh Edit Mode**, open **More → Options → Selection** from the XR
wrist/radial controls. **Select All**, **None**, **Invert**, **Linked**,
**Grow**, **Shrink**, **Mesh Boundary**, **Non-Manifold**, **Loose** and
**Sharp** operate directly on Blender's native BMesh vertex, edge or
face selection (according to the current mode). Linked finds connected
components, Grow adds one ring, and Shrink contracts a selected region.
Boundary and non-manifold commands find open topology and topology that
does not have exactly two attached faces. Loose and Sharp apply in
vertex/edge modes; they report an explanatory error in face mode.

Every completed selection change forms one **XR-local Undo/Redo** action,
and undo refuses to restore indices if the original mesh identity,
connectivity, element visibility, selection mode, or expected selection
state changed outside XR. The previous selection is not cleared until the
entire proposed destination has passed validation. The existing geometry
modelling commands are preserved; their formerly named **Step** submenu
is now **Options**, containing Step +/−, Precision Pick, Axis Nudge
and Selection. No mesh data duplicates, modifiers, hidden custom properties
or external assets are created by these selection actions.

Source-implemented as a stacked development draft. Blender, Windows and
headset verification remain the owner's responsibility.

## v0.8.6 controller recovery development preview

Controller actions are now activated before the first XR input frame; fresh
sessions require **two complete neutral trigger/grip snapshots** before
accepting a new edit. When either controller loses tracking, a trigger/grip
sample is missing or non-finite, or competing XR gestures conflict, the
runtime cancels the active edit and requires a deliberate release/rearm.
An incomplete input sample is **never treated as a trigger release** or as
permission to apply a transform. A validated two-hand snapshot is reused
through the legacy selection and direct-transform handlers in each frame.

The same recovery gate also protects exclusive modifier previews, Curve
point placement, Light aiming and texture-paint strokes, which bypass the
normal radial input path while editing. Their shared controller sampler now
uses validated per-frame data; malformed thumbsticks cannot move or rotate
the viewer. New nested Scene Hierarchy, Precision Pick and Axis Nudge menus
also remain reachable through the radial controller navigation.

This is **source implementation awaiting creator testing**, not a verified
Blender/SteamVR/Quest release. The creator owns all software and hardware
testing and release acceptance.

## v0.8.6 exact-step movement development preview

In Mesh Edit Mode choose **More → Step → Axis Nudge**, or in Object
Mode choose **Creator → Layout → Axis Nudge**. Move along **X, Y, or Z**
with one deliberate fixed displacement per button press. Switch between
**World** and **Local** coordinates. Quick distance buttons set the same
native Blender tool step to **0.001, 0.01, 0.1 or 1 Blender unit**,
nominally 1 mm, 1 cm, 10 cm or 1 m when one Blender unit is one metre.

In Edit Mode, the nudge changes selected native vertices (including those
selected via edges/faces) without moving the object origin, and records a
native mesh XR Undo/Redo transaction. In Object Mode, it moves the active
unparented, unconstrained, unanimated local mesh with an XR Undo/Redo entry.
Both operations refuse unsafe linked/locked objects. Local mesh-vertex steps
use local mesh units; global steps are true world-space distances even on
scaled objects. The system never needs a live controller drag to move a
fixed distance.

Source implementation only; actual Blender, Windows and controller testing
remains the creator's responsibility.

## v0.8.6 precision selection development preview

In **Mesh Edit Mode**, open **More → Step → Precision** to enable an optional
controller-ray picker for vertices and edges. Choose **Narrow (12 mm)**,
**Normal (30 mm)**, **Wide (70 mm)** or **Extra Wide (120 mm)**. The radius
is measured in Blender world units (assuming 1 Blender unit = 1 metre).
**Front / Through** controls whether geometry behind the first visible
surface can be picked. With **Select** active, aim at an element and press
trigger. **Next Hit** and **Previous Hit** cycle the candidates under that
recorded ray, rechecking the current mesh instead of reusing stale elements.
Cycle chooses one element; ordinary additive selection remains available
with controller modifiers. Face selection and all other tools keep the
existing behavior. The preference is session-local, off until enabled,
and does not create any proprietary mesh data.

This is source-implemented development work in a stacked draft branch. It
has not received Blender, Windows, headset or controller acceptance testing.

## v0.8.6 hierarchy development preview

From **Creator → Scene Hierarchy**, choose a Blender object and use **Parent** or **Children** to move through actual native Blender parent relationships. **Rename** opens a controller keyboard: **More Keys** switches pages, **Lowercase/Uppercase** changes typed letter case, **Delete/Clear** edits the proposed name, and **Save/Cancel** commits or discards it. Names must be unique, no longer than 63 UTF-8 bytes and belong to a visible unlocked local object. If earlier Mesh XR undo/redo entries exist, the interface asks before clearing them; rename itself can then be undone with XR Undo. No object name changes while typing. Development feature; physical/headset acceptance belongs to the tester.

## New in 0.8 alpha 2 — for testing

- Calibrate the 3D hands from Session; enable fine controller grabs from Model.
- Project has **safe local recovery** checkpoints and confirmed restore-as-new; automatic checkpoints wait for Blender Object Mode and completed gestures.
- Model includes **Measurements**, a read-only **Pre-Export Check**, and a **Quick Inspector** with native selection locking.
- Session includes optional input/hand-tracking diagnostics; hot Weight Paint lookup data is cached briefly for responsiveness.
- Radial thumbstick remains on the **non-dominant** hand, without favourites. Tracking loss now requires a release before a new radial command can start.
- This is an alpha: automated Blender tests do **not** establish physical VR headset suitability. The complete 0.8 plan remains in progress.

## Previous v0.7.6 release


**Free VR mesh modeling and scene building inside Blender, by Ded Zed.**

Mesh XR adds a controller-first OpenXR modeling workflow to Blender. One hand carries a compact tool menu while the other points, selects, edits, transforms, places primitives, manages materials and textures, edits UVs, and moves around the scene.

[Latest Release](https://github.com/dedzedofficial/Blender-XR/releases/latest) · [Blender Extensions](https://extensions.blender.org/add-ons/blender-xr/) · [Report Issues](https://github.com/dedzedofficial/Blender-XR/issues) · [Icon Guide](ICON_GUIDE.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Testing](TESTING.md)

## v0.7.6 — updated VR modelling and rigging (merged)

- Unified **Select** picks objects, editable mesh geometry, edit bones and pose bones; separate mesh/armature selection buttons are removed.
- Controller **Grip** grabs and moves mesh geometry or objects; Move, Scale and Rotate with Trigger support meshes, armatures and bones, with VR-local Undo/Redo.
- Normal Blender freeform armatures replace the proportion-limited humanoid rig, with headset bone editing, native edit menus and Pose Mode tools.
- **Weight Paint** is now its own Blender mode in the VR Mode selector, with controller Paint/Erase, vertex groups, strength and radius.
- **Rigging → Parent** offers Blender Ctrl+P parenting types: Automatic Weights, Empty Groups, Envelopes, Armature Deform, Object Parent and Clear Parent.
- Seven icon-led sidebar workspaces keep Materials, UV, Workflow, Travel and Project tools accessible without large stacked panels.
- Automated builds and regressions passed Blender **4.2, 4.5, 5.0 and 5.2**; see the [full comparison with v0.7.5](CHANGELOG.md).
- **Released on GitHub 25 October 2026** after merging into `main`. [Get the v0.7.6 installable ZIP](https://github.com/dedzedofficial/Blender-XR/releases/tag/v0.7.6). Blender Extensions publication has not been separately verified; OpenXR device behaviour still needs hands-on confirmation.

## v0.7.5 development highlights

- **PC View Mode:** Toggle the active desktop 3D View between the normal Blender viewport and the live OpenXR headset mirror, without ending the VR session. Requires Blender's `mirror_xr_session` viewport support.
- **Precision Snap:** Optional controller-driven move/tool quantization using the configured tool step.
- **Two-handed object scaling:** Grab an object with one controller, grab it with the other, then move your hands apart or together to scale it. Releasing either grip commits the change to XR Undo/Redo. The pivot math is regression-tested.
- **Optional haptic feedback:** Short controller pulses after completed geometry edits and object transforms when enabled and supported by the OpenXR runtime.
- **Rigging starter workflow:** Create a proportion-based humanoid armature, bind selected meshes with Blender automatic weights, enter Weight Paint, and normalize/clean groups. Failed setup steps restore the original selection and report the error.
- **Asset readiness audit:** Read-only report for non-manifold/boundary edges, loose geometry, degenerate faces, UV availability, material slots, source and modifier-evaluated triangle counts, with a configurable budget checked against the evaluated mesh.
- **Workflow workspace:** A collapsible Mesh XR Workflow panel groups asset checks, rigging, weight painting and controller-modeling guidance.

## v0.7.1 highlights

- **Object Tools:** Rotate objects in 15° increments around world X/Y/Z, reset world rotation, snap to the current step grid, and duplicate local objects with XR Undo/Redo.
- **Geometry Tools:** Rotate selected vertices, edges or faces around their selection center on local X/Y/Z; dissolve geometry, fill boundary holes, bridge selected edge loops and recalculate normals.
- **Modifiers:** Add and manage Mesh XR Mirror (X/Y/Z), Array and Solidify modifiers. Adjust Array count or Solidify thickness, toggle viewport display and remove the most recently managed modifier, with XR-local Undo/Redo.
- **Undo improvements:** UV projection/transform/seam edits and selected-face material-slot assignment now use mesh snapshots for XR-local Undo/Redo.
- **Reliability:** Safer material deletion, explicit quad-ring validation, tracking-loss tooltip cleanup and full Blender version matrix gating for releases.
- **Blender Extensions:** Verified new versions are submitted through the official API. Updates on users' computers remain managed by Blender's built-in Extensions preferences.

Open **Mode > Object Tools** in Object Mode, **More Edit > Geometry Tools** in Edit Mode, or **Object Tools > Modifiers** for the new commands.

## v0.6.5 highlights

v0.6.5 introduced a modeling and usability update built on the complete v0.6 Materials + UV workflow and the v0.6.4 Blender Extensions packaging fixes.

- Replaces long main-toolbar labels with a compact **icon-first VR interface**.
- Adds **raycast hover highlighting** plus delayed tooltips with the tool name and explanation.
- Adds a Blender-style **Object Mode / Edit Mode selector** at the start of the toolbar.
- Keeps dedicated **Vertex / Edge / Face** selection icons in Edit Mode.
- Restores **Inset Faces** directly to the main Edit toolbar.
- Adds **Loop Cut** with quad-ring detection, orange preview, 1–16 cuts and adjustable single-cut position.
- Adds a dedicated **Delete Object** operation in Object Mode while keeping **Delete Geometry** separate in Edit Mode.
- Loop Cut and Delete Object participate in Mesh XR session Undo/Redo.
- Includes `ICON_GUIDE.md` with an icon-by-icon explanation of the current VR controls.
- Retains the bundled verified `openvr==2.12.1401` wheel required by the optional SteamVR skeletal hand bridge.

## Launch

Mesh XR can be started from either:

- **3D Viewport > Sidebar (`N`) > Blender XR > Start VR**
- **3D Viewport > View > Start Blender XR**

Blender's separate **VR Scene Inspection** extension provides Blender's own Start VR Session control; Mesh XR does not remove or replace it.

## VR interface

The headset menu uses larger, text-first controls with wider raycast targets to avoid homemade glyphs colliding with labels. Blender's native icon IDs remain in the desktop sidebar and rigging panels. Tooltips occupy a dedicated strip above the headset menu, so they do not cover the buttons.

Point the menu ray at an icon to highlight it. Keep the ray on that control for roughly half a second to show its tool name and short explanation.

The first control switches between **Object Mode** and **Edit Mode**. Edit Mode then exposes **Vertex**, **Edge** and **Face** selection directly.

See [ICON_GUIDE.md](ICON_GUIDE.md) for the current icon and tooltip reference.

## Core modeling features

- Vertex, edge and face selection in VR.
- Add/remove from the selection with grip + trigger.
- Move and scale selected vertices, edges and faces.
- Extrude vertices, edges and faces.
- Bevel vertex/edge selections and face boundaries.
- Inset selected faces.
- Loop Cut across valid continuous quad rings with preview and configurable cut count.
- Delete selected geometry without confusing it with whole-object deletion.
- Delete whole mesh objects from Object Mode with Undo/Redo support.
- Merge, subdivide and duplicate selected geometry.
- Recalculate and flip face normals.
- Object movement and uniform scaling.
- Distance-aware X/Y/Z and Size gizmos.
- Primitive placement: cube, sphere, cylinder, cone, torus and plane.
- Full-scene flight, snap/smooth turning and grab-air navigation.
- Session Undo / Redo and Save Blend from VR.

## Materials, colors and textures

Open **Materials** from Object Mode or Edit Mode. The headset hub provides Base Color/HSL, material properties, material slots, textures, UV tools and Material Preview.

The color page keeps the full-width **Hue**, **Saturation** and **Lightness** sliders, Pick/Apply controls, White/Black lightness shortcuts and optional color presets. In Edit Mode, Face selection allows different faces on one mesh to retain different materials/colors.

Material tools include:

- Create, duplicate and delete materials in VR.
- Auto-name materials in VR or enter a custom name from the desktop panel.
- Add/remove/cycle material slots.
- Assign the active slot to selected faces or select faces that use the active slot.
- Base Color, Metallic, Roughness, Alpha and Emission controls.
- Load an image from disk on desktop, then cycle/apply available Blender images in VR.
- Clear the managed image texture without deleting the Blender image datablock.
- Built-in numbered checker, directional and color-grid diagnostics.

Generated diagnostic images are packed into the `.blend` so they are self-contained.

## Read-only Weight Probe in VR

In **Weight Paint**, choose **Probe** from the headset tool menu, aim the
controller at the skinned mesh, and press Trigger. Mesh XR reports the nearest
vertex index, the active native vertex-group name, and its exact 0.0–1.0 weight.
An unassigned vertex reads as zero. Nothing is painted, normalized, rebound or
changed by a sample. The sampled value is a readout, **not** a brush strength or
a request to overwrite other vertices. Choose Paint/Erase to resume editing.
This is useful when verifying bone influences on low-poly avatar meshes.

## Safer VR weight strokes and Scene Focus (v0.8 development)

**Weight Paint strokes:** Holding Trigger now groups native vertex-group
Paint/Erase samples into one XR-local Undo/Redo entry on release. Each touched
vertex retains its prior exact assignment, including whether it was previously
unassigned. Cancelling an unfinished stroke restores those weights. Locked
groups, linked/shared meshes and mid-stroke group changes are guarded. This
does not retroactively add history to native Blender desktop painting actions.

**Scene Focus:** Open **Travel → Focus** in the headset to isolate the current
selection (automatically retaining a deforming armature/mesh pairing). A second
Isolate activation or **Restore** puts original per-view-layer hidden states
back. **X-Ray** temporarily enables the active 3D View's native X-Ray shading
and puts armatures in front, restoring the earlier display on toggle or XR
shutdown. **Pick Bone** (available while X-Ray is enabled) prioritises bones
of the active armature behind visible meshes; through-selection of arbitrary
back-side mesh vertices is a later precision-picking task.

**Input State (new):** The Focus menu also displays which input action owns the
controllers (Idle, Radial, Weight Stroke, Transform, Grab or Tracking Rearm).
The same pure ownership rule now controls radial capture and safe checkpointing;
this is a staged migration, not yet removal of all legacy Runtime wrappers.

**Scene Pulse (new):** The same Focus menu has a read-only **Scene Pulse**
action which immediately reports scene object count, selected count, number
of meshes and base-mesh triangle count in the headset status. It neither
changes scene geometry nor adds helper objects.

**Controller recovery:** After invalid hand tracking, editing is cancelled
and input stays disarmed until Trigger and Grip are released. The offhand
radial menu also cannot open in the middle of a weight stroke.

These features are newly merged **development code**, not evidence of
physical Quest 3 or SteamVR headset acceptance. A stable v0.8 release still
requires headset validation.

## UV mapping

UV tools operate on selected mesh faces in Edit Mode:

- Unwrap, Smart Project, Cube Project and Planar Project.
- Mark and Clear seams.
- Move U/V, rotate and scale UVs.
- Reset UVs and Pack Islands.
- Open a compact VR UV wireframe preview.

Mesh XR uses Blender's native UV operators where their context is available and falls back to deterministic projection/packing behavior where needed, including restricted/background contexts.

The desktop **UV Mapping** panel exposes the same practical operations with buttons and an adjustable UV move step.

## Mesh editing

Switch to **Edit Mode** from the mode icon and choose **VERT**, **EDGE** or **FACE**.

The primary edit toolbar exposes selection, Move Selection, Scale Selection, Extrude, Bevel, Inset Faces and Materials. Secondary commands such as Loop Cut, Delete Geometry, Merge, Subdivide, Duplicate, normals tools and Redo remain grouped where appropriate to keep the main toolbar compact.

Loop Cut detects a continuous quad edge ring from the selected edge. The ring is previewed in orange before applying. You can choose 1–16 cuts; a single cut can be positioned from 5% to 95% in 5% steps, while multiple cuts are evenly distributed. Invalid/non-quad rings are rejected instead of applying an unpredictable cut.

## Scene building and movement

Use **Shapes** to add cube, sphere, cylinder, cone, torus or plane meshes directly in VR. A placement preview appears before creation.

Object Mode includes a dedicated **Delete Object** action. This is intentionally separate from Edit Mode's Delete Geometry operation.

**Quick Layout (new):** In Object Mode, select two or more mesh objects and keep the reference object active. Open **Object Tools → Layout** in VR, or **Model → Quick Layout** on the desktop. **Align X/Y/Z** moves selected origins to the active object's origin along that world axis; the active object stays in place. With three or more objects, **Space X/Y/Z** evenly distributes origins along the axis between the two outermost selected objects. Rotation, scaling, mesh geometry, UVs, modifiers, materials and rigging stay untouched. VR actions use one grouped Undo/Redo entry. Linked, locked, constrained and parented objects are rejected rather than moved unpredictably. The feature uses object origins, not bounding-box edges.

## Experimental controller-drawn Curves (development preview)

Open **Shapes → Curve → Draw Path**. Release the dominant Trigger to arm the stroke, then hold it and move the controller grip through the scene. Releasing Trigger shows an orange GPU-only preview. **Confirm** creates one editable native 3D Bézier spline, **Close Path** toggles a cyclic spline, and **Cancel** discards the preview. No Curve datablock or helper object is created before confirmation.

The stroke uses the validated controller grip pose, filters very short samples, applies a light smoothing pass and is capped at 128 points. Creation is one Mesh XR Undo/Redo entry; the Curve is saved as ordinary Blender data and can be edited with the existing Curve point/handle tools. Tracking loss cancels an unfinished stroke and uses the existing neutral-input rearm.

This is a **draft development-branch feature in [PR #171](https://github.com/dedzedofficial/Blender-XR/pull/171)**, not part of a published release. Blender-version regression execution and real Quest 3/SteamVR acceptance remain outstanding. See [controller-drawn Curve authoring](docs/CURVE_STROKE_AUTHORING_V090.md) for the detailed workflow and safety boundaries.

Use **Travel** for Fly/Walk, Turbo, Faster/Slower, Snap/Smooth turning and Reset View. The left stick controls movement and the right stick handles turning and vertical travel.

## Saving

Use **Save Blend** from the VR menu or desktop sidebar.

- Existing projects save to their current file.
- Unsaved projects default to a timestamped file in `Documents/BlenderXR` for backwards-compatible storage paths.
- A custom first-save path can be chosen before starting VR.
- Private Mesh XR session-history snapshots are not stored in the `.blend` file.

## Install

### Blender Extensions

Install/update Mesh XR from the official Blender Extensions listing:

https://extensions.blender.org/add-ons/blender-xr/

### GitHub package

1. Open [Latest Releases](https://github.com/dedzedofficial/Blender-XR/releases/latest).
2. Download the ZIP for the release you intend to install (the latest stable release is separate from the v0.8 development alpha).
3. In Blender open **Edit > Preferences > Add-ons / Extensions**.
4. Choose **Install from Disk** and select the ZIP.
5. Enable **Mesh XR**.
6. In the 3D Viewport press **N** and open the **Mesh XR** tab, or open the **View** menu.
7. Pick your dominant hand and press **Start VR**.

The extension is free, open source and licensed under **GPL-3.0-or-later**.

## Requirements

- Blender **4.2+** with OpenXR support.
- PCVR-capable hardware.
- Two tracked controllers for the standard controller workflow.
- One active OpenXR runtime.

Automated validation covers Blender **4.2.0, 4.5.0, 5.0.0 and 5.2.2**. Blender 5.0.1 remains blocked because of its known VR crash.

## Experimental finger input

Finger-touch shortcuts and the optional SteamVR skeletal bridge remain experimental and are not required for standard controller use. Standard controller operation does not depend on OpenVR.

Mesh XR ships the required OpenVR Python wheel inside the Blender Extension package. The helper runs as a separate system-Python process so SteamVR polling remains outside Blender's Python process, while reusing the dependency installed with Mesh XR. The add-on itself remains free of `threading` and `queue`.

## Current limits

- The starter humanoid rig is a proportion-based guide, not an automatic production rig; inspect and adjust bone placement before binding.
- Loop Cut currently requires a valid continuous quad ring.
- One local editable mesh at a time for topology work.
- Shared/linked mesh data and shape-key meshes are rejected for topology edits.
- Editing operates on the base mesh cage, not evaluated modifier geometry.
- Scene Statistics reports base-mesh geometry rather than evaluated modifier output.
- VR Undo/Redo is session-local. UV operations, slot assignments, mesh changes, transforms, duplication and Mesh XR-managed modifier changes are tracked; not every material or texture edit has its own history entry.
- Texture management currently targets a practical single Base Color image workflow rather than arbitrary shader-node authoring.
- Custom text naming and browsing arbitrary files use Blender's desktop dialogs; VR provides auto-name and image cycling instead.
- Full animation editing, full numeric transforms, direct controller edit manipulation and generic third-party modifier management remain future roadmap features. Basic armature editing, rigging and Weight Paint tools are already available.
- Physical headset/runtime behavior can vary even when automated Blender tests pass.

## Development

For the current implementation-backed roadmap, dependencies, release gates and
additional creator ideas, see [Creator Development Plan](CREATOR_DEVELOPMENT_PLAN.md).
This distinguishes code already merged to `main` from proposed features.


Build the extension with:

```sh
python scripts/build.py
```

The build verifies manifest/version/package metadata, Mesh XR branding, runtime/modeling layers, material/UV modules and menu routing, checks the pinned OpenVR wheel against its published SHA-256, verifies the wheel is present in the final ZIP, and rejects packaged imports of `threading` or `queue`.

The GitHub test matrix validates Mesh XR against Blender 4.2.0, 4.5.0, 5.0.0 and 5.2.2, including a clean-profile install of the generated extension ZIP, bundled OpenVR import, v0.6 material/UV regression coverage and v0.6.5 modeling/UI regression coverage.

See [TESTING.md](TESTING.md), [ROADMAP.md](ROADMAP.md), [ICON_GUIDE.md](ICON_GUIDE.md) and [CHANGELOG.md](CHANGELOG.md).

Independent project by Ded Zed. Not affiliated with the Blender Foundation, Freebird XR or the earlier MARUI BlenderXR project.
