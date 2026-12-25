# SPDX-License-Identifier: GPL-3.0-or-later
"""v0.7.6: shared VR object selection, armature/mesh pairing, vertex groups.

Keep standard Blender Object, Armature Edit, Weight Paint and Pose modes intact:
XR menu commands only prepare the native selection/mode state Blender expects.
"""
import time
import math

import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree
from . import armature_v076, menus

# Retain one short-lived spatial lookup while successive weight brush samples
# hit the same unmodified mesh. Edit Mode cannot change topology during a
# Weight Paint stroke. A small TTL bounds stale vertex-position risk.
_WEIGHT_SPATIAL_CACHE = {'key': None, 'tree': None, 'expires': 0.0}
_WEIGHT_NEIGHBOURS_CACHE = {'key': None, 'data': None, 'expires': 0.0}


def cached_weight_tree(obj):
    data = obj.data
    key = (data.as_pointer(), len(data.vertices))
    now = time.monotonic()
    cache = _WEIGHT_SPATIAL_CACHE
    if cache['key'] == key and cache['tree'] is not None and now < cache['expires']:
        return cache['tree']
    verts = data.vertices
    tree = KDTree(len(verts))
    for vert in verts:
        tree.insert(vert.co, vert.index)
    tree.balance()
    cache.update(key=key, tree=tree, expires=now + 0.20)
    return tree


def cached_weight_neighbours(obj):
    """Short-lived native mesh edge adjacency for one Smooth stroke sample.

    No geometry or attributes are created. The cache is bounded by the same
    short lifetime as the weight spatial tree and invalidated on topology
    counts or Blender datablock changes.
    """
    data = obj.data
    key = (data.as_pointer(), len(data.vertices), len(data.edges))
    now = time.monotonic()
    cache = _WEIGHT_NEIGHBOURS_CACHE
    if cache['key'] == key and cache['data'] is not None and now < cache['expires']:
        return cache['data']
    neighbours = [set() for _ in range(len(data.vertices))]
    for edge in data.edges:
        left, right = tuple(edge.vertices)
        if 0 <= left < len(neighbours) and 0 <= right < len(neighbours):
            neighbours[left].add(right)
            neighbours[right].add(left)
    result = tuple(tuple(sorted(group)) for group in neighbours)
    cache.update(key=key, data=result, expires=now + .20)
    return result


WEIGHT_PAGE = (
    ('PAINT', 'WEIGHT_BRUSH'), ('ERASE', 'WEIGHT_ERASE'),
    ('GROUP -', 'WEIGHT_GROUP_PREV'), ('GROUP +', 'WEIGHT_GROUP_NEXT'),
    ('WEIGHT -', 'WEIGHT_STRENGTH_DOWN'), ('WEIGHT +', 'WEIGHT_STRENGTH_UP'),
    ('SIZE -', 'WEIGHT_RADIUS_DOWN'), ('SIZE +', 'WEIGHT_RADIUS_UP'),
    ('PROBE', 'WEIGHT_SAMPLE'), ('PICK BONE', 'WEIGHT_PICK_BONE'),
    ('PRECISION', 'WEIGHT_PRECISION_MENU'), ('DONE', 'RIG_EXIT_PAINT'),
)

# Existing ten-entry weight page stays accessible; the precision submenu
# keeps both the classic 12-cell menu and the eight-wedge radial pagination
# within their supported capacities. No new top-level workspace is created.
WEIGHT_PRECISION_PAGE = (
    ('PROBE', 'WEIGHT_SAMPLE'), ('USE SAMPLE', 'WEIGHT_USE_SAMPLE'),
    ('TARGET PAINT', 'WEIGHT_BRUSH'), ('EXACT', 'WEIGHT_EXACT'),
    ('TARGET 0', 'WEIGHT_TARGET_ZERO'), ('TARGET .5', 'WEIGHT_TARGET_HALF'),
    ('TARGET 1', 'WEIGHT_TARGET_FULL'), ('TARGET -', 'WEIGHT_TARGET_DOWN'),
    ('TARGET +', 'WEIGHT_TARGET_UP'), ('RESET', 'WEIGHT_TARGET_CLEAR'),
    ('SMOOTH', 'WEIGHT_SMOOTH'), ('BACK', 'BACK'),
)

PARENT_PAGE = (
    ('AUTO WEIGHTS', 'PARENT_AUTO'),
    ('EMPTY GROUPS', 'PARENT_EMPTY'),
    ('ENVELOPES', 'PARENT_ENVELOPE'),
    ('ARMATURE', 'PARENT_ARMATURE'),
    ('OBJECT PARENT', 'PARENT_OBJECT'),
    ('CLEAR PARENT', 'PARENT_CLEAR'),
    ('BACK', 'BACK'),
)


def install_pages():
    # Weight Paint is a first-class Blender mode, not just a rigging action.
    mode = list(menus.PAGES['MODE_SELECT'])
    if not any(action == 'MODE_WEIGHT_PAINT' for _, action in mode):
        mode.insert(2, ('WEIGHT PAINT', 'MODE_WEIGHT_PAINT'))
    menus.PAGES['MODE_SELECT'] = tuple(mode)
    menus.PAGES['RIGGING'] = (
        ('ARMATURE', 'RIG_CREATE'), ('SELECT', 'SELECT'),
        ('EDIT BONES', 'RIG_EDIT_TOGGLE'),
        ('ADD BONE', 'RIG_ADD_BONE'), ('PARENT', 'PARENT_MENU'),
        ('WEIGHT PAINT', 'MODE_WEIGHT_PAINT'),
        ('CLEAN', 'RIG_CLEAN'), ('POSE', 'RIG_POSE'),
        ('AUDIT', 'RIG_AUDIT'), ('BACK', 'BACK'),
    )
    menus.PAGES['PARENT_RIG'] = PARENT_PAGE
    menus.PAGES['WEIGHT_PAINT'] = WEIGHT_PAGE
    menus.PAGES['WEIGHT_PRECISION'] = WEIGHT_PRECISION_PAGE
    menus.TITLES['PARENT_RIG'] = 'PARENT TO ARMATURE'
    menus.TITLES['WEIGHT_PAINT'] = 'WEIGHT PAINT MODE'
    menus.TITLES['WEIGHT_PRECISION'] = 'WEIGHT PRECISION'


def _valid(context, obj, kind):
    return (obj is not None and obj.type == kind
            and obj.name in context.view_layer.objects
            and obj.visible_get(view_layer=context.view_layer))

def mesh_for_rig(context, arm=None):
    """Resolve a mesh even when Blender currently has only the rig selected.

    A remembered mesh name is stable across Mode switches and works before
    parenting, unlike relying on context.selected_objects alone.
    """
    current = context.view_layer.objects.active
    if _valid(context, current, 'MESH'):
        return current
    if arm is None and _valid(context, current, 'ARMATURE'):
        arm = current
    # Explicit multi-selection always wins over a previously remembered pair:
    # equivalent to Blender Ctrl+P (mesh selected, armature active).
    meshes = [obj for obj in context.selected_objects
              if _valid(context, obj, 'MESH')]
    if len(meshes) == 1:
        return meshes[0]
    if len(meshes) > 1:
        raise ValueError('Select one mesh to parent at a time')
    if arm is not None:
        candidate = bpy.data.objects.get(arm.get('mesh_xr_target_mesh', ''))
        if _valid(context, candidate, 'MESH'):
            return candidate
    if arm:
        paired = [obj for obj in context.view_layer.objects
                  if obj.type == 'MESH' and obj.visible_get(view_layer=context.view_layer)
                  and (obj.parent == arm or any(
                      mod.type == 'ARMATURE' and mod.object == arm for mod in obj.modifiers))]
        if len(paired) == 1:
            return paired[0]
    visible = [obj for obj in context.view_layer.objects
               if obj.type == 'MESH' and obj.visible_get(view_layer=context.view_layer)]
    if len(visible) == 1:
        return visible[0]
    if arm and visible:
        center = arm.matrix_world.translation
        ranked = sorted(visible, key=lambda obj:
                        (obj.matrix_world.translation - center).length)
        if len(ranked) == 1 or (
            (ranked[1].matrix_world.translation - center).length -
            (ranked[0].matrix_world.translation - center).length > 0.01):
            return ranked[0]
    raise ValueError('Select the intended mesh, or bind it to the rig first')

def ensure_object_mode(context):
    current = context.view_layer.objects.active
    if current and current.mode != 'OBJECT':
        result = bpy.ops.object.mode_set(mode='OBJECT')
        if 'FINISHED' not in result:
            raise ValueError('Could not leave ' + current.mode + ' mode')

def _deselect_selected(context):
    """Clear native Blender selection before changing the active rig/mesh."""
    for selected in context.selected_objects:
        selected.select_set(False)


def paired_selection(context, arm, target, *, mesh_active=False):
    """Atomic Blender-style Object Mode selection for the two rigging targets."""
    ensure_object_mode(context)
    if not _valid(context, arm, 'ARMATURE') or not _valid(context, target, 'MESH'):
        raise ValueError('A visible mesh and armature are required')
    if arm.library or arm.data.library or target.library or target.data.library:
        raise ValueError('Linked assets cannot be rigged')
    _deselect_selected(context)
    arm.select_set(True)
    target.select_set(True)
    context.view_layer.objects.active = target if mesh_active else arm
    arm['mesh_xr_target_mesh'] = target.name
    return arm, target

def select_mesh(context):
    active = context.view_layer.objects.active
    arm = active if _valid(context, active, 'ARMATURE') else None
    target = mesh_for_rig(context, arm)
    ensure_object_mode(context)
    _deselect_selected(context)
    target.select_set(True)
    if arm:
        arm.select_set(True)
        arm['mesh_xr_target_mesh'] = target.name
    context.view_layer.objects.active = target
    return target

def ensure_deform_groups(mesh, arm):
    """Extend, never replace existing paint when bones are added to a rig."""
    for bone in arm.data.bones:
        if bone.use_deform and mesh.vertex_groups.get(bone.name) is None:
            mesh.vertex_groups.new(name=bone.name)
    return active_group(mesh)


def already_bound(mesh, arm):
    return (mesh.parent == arm
            and any(mod.type == 'ARMATURE' and mod.object == arm
                    for mod in mesh.modifiers))


def resolve_pair(context):
    """Use regular Blender selection or remembered armature/mesh pairing."""
    current = context.view_layer.objects.active
    if _valid(context, current, 'ARMATURE'):
        arm = current
    elif _valid(context, current, 'MESH'):
        arm = armature_v076.activate_armature(context)
    else:
        raise ValueError('Select a mesh or armature with the normal Select tool')
    mesh = mesh_for_rig(context, arm)
    return arm, mesh


def parent_to_armature(context, method):
    """Blender Ctrl+P types, including parenting without deformation."""
    if method not in {'ARMATURE_AUTO', 'ARMATURE_NAME', 'ARMATURE_ENVELOPE',
                      'ARMATURE', 'OBJECT'}:
        raise ValueError('Unsupported parenting method: ' + str(method))
    ensure_object_mode(context)
    arm, target = resolve_pair(context)
    if target.parent and target.parent != arm:
        raise ValueError('Mesh has a different parent; clear that relationship first')
    paired_selection(context, arm, target)
    if method != 'OBJECT' and already_bound(target, arm):
        # Reparenting must never wipe vertex weights the artist has painted.
        ensure_deform_groups(target, arm)
        return target, arm, False
    if method == 'OBJECT' and target.parent == arm:
        return target, arm, False
    result = bpy.ops.object.parent_set(type=method, keep_transform=True)
    if 'FINISHED' not in result or target.parent != arm:
        raise ValueError('Blender could not parent the mesh to the armature')
    if method == 'ARMATURE_NAME':
        ensure_deform_groups(target, arm)
    return target, arm, True


def clear_mesh_parent(context):
    """Native Blender Clear Parent (Keep Transform); retain any weight groups."""
    ensure_object_mode(context)
    target = mesh_for_rig(context)
    if target.parent is None:
        raise ValueError('Selected mesh has no parent')
    _deselect_selected(context)
    target.select_set(True)
    context.view_layer.objects.active = target
    result = bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    if 'FINISHED' not in result or target.parent is not None:
        raise ValueError('Clear Parent failed')
    return target


def enter_weight_mode(context):
    """Enter native Weight Paint without implicitly parenting anything."""
    ensure_object_mode(context)
    active = context.view_layer.objects.active
    arm = active if _valid(context, active, 'ARMATURE') else None
    if arm is None and _valid(context, active, 'MESH'):
        target = active
        try:
            arm = armature_v076.activate_armature(context)
        except ValueError:
            arm = None
    else:
        target = mesh_for_rig(context, arm)
    if target is None or target.type != 'MESH':
        raise ValueError('Select a mesh to enter Weight Paint mode')
    if arm is not None:
        arm['mesh_xr_target_mesh'] = target.name
        ensure_deform_groups(target, arm)
    if not target.vertex_groups:
        target.vertex_groups.new(name='Group')
    for item in context.selected_objects:
        item.select_set(False)
    target.select_set(True)
    context.view_layer.objects.active = target
    active_group(target)
    result = bpy.ops.blender_xr.weight_paint()
    if 'FINISHED' not in result or target.mode != 'WEIGHT_PAINT':
        raise ValueError('Blender refused Weight Paint mode; see its error report')
    context.view_layer.update()
    return target


def active_group(obj):
    if not obj.vertex_groups:
        raise ValueError('Mesh has no vertex groups; use Empty Groups to bind it')
    group = obj.vertex_groups.active
    if group is None or group.index < 0:
        obj.vertex_groups.active_index = 0
        group = obj.vertex_groups.active
    if group is None:
        raise ValueError('Could not activate a vertex group')
    return group


def weight_surface_point(obj, world_origin, world_direction):
    """Find a point on the same active mesh surface targeted by the VR brush.

    Use the evaluated ray hit for deformed meshes, falling back to the mesh
    cage just as the existing weight brush does. Returns object-local coords.
    """
    inv = obj.matrix_world.inverted_safe()
    local_origin = inv @ Vector(world_origin)
    local_direction = (inv.to_3x3() @ Vector(world_direction)).normalized()
    try:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        found, world_point, _normal, _face, surface, _matrix = (
            bpy.context.scene.ray_cast(depsgraph, world_origin, world_direction))
        if found and surface.original == obj:
            return inv @ world_point
    except (AttributeError, RuntimeError, TypeError, ValueError):
        pass
    found, local_point, _normal, _face_index = (
        obj.ray_cast(local_origin, local_direction))
    return local_point if found else None


def sample_vertex_weight(obj, world_origin, world_direction):
    """Read the closest vertex's exact active-group weight without modifying it.

    A visible mesh hit with an unassigned vertex returns weight zero, not an
    error. A ray miss returns None so the controller can display feedback.
    """
    if obj is None or obj.type != 'MESH' or obj.mode != 'WEIGHT_PAINT':
        raise ValueError('Use a mesh in Weight Paint mode to probe weights')
    if obj.hide_get() or not obj.visible_get():
        raise ValueError('The weight mesh is hidden')
    group = active_group(obj)
    if len(obj.data.vertices) == 0:
        return None
    local_point = weight_surface_point(obj, world_origin, world_direction)
    if local_point is None:
        return None
    nearest = cached_weight_tree(obj).find(local_point)
    if nearest is None:
        return None
    _position, index, _distance = nearest
    try:
        weight = group.weight(index)
    except RuntimeError:
        weight = 0.0
    return index, float(weight), group.name



def pick_weight_group_from_bone(context, origin, direction):
    """Pick a deform bone on the painted mesh's *actual* linked armature.

    Ray-test posed bones rather than rest coordinates, without changing bone
    selection, creating groups or overwriting any native vertex assignments.
    """
    obj = context.view_layer.objects.active
    if obj is None or obj.type != 'MESH' or obj.mode != 'WEIGHT_PAINT':
        raise ValueError('Enter Weight Paint on the skinned mesh first')
    armatures = {}
    arm = getattr(obj, 'parent', None)
    if arm is not None and arm.type == 'ARMATURE':
        armatures[arm.as_pointer()] = arm
    for modifier in obj.modifiers:
        if modifier.type == 'ARMATURE' and modifier.object is not None:
            target = modifier.object
            if target.type == 'ARMATURE':
                armatures[target.as_pointer()] = target
    if not armatures:
        raise ValueError('This mesh has no paired armature or Armature modifier')
    origin = Vector(origin)
    direction = Vector(direction)
    if direction.length_squared < 1e-10 or not all(
            math.isfinite(float(v)) for v in (*origin, *direction)):
        raise ValueError('Aim at a valid deform bone')
    direction.normalize()
    nearest = None
    for arm in armatures.values():
        if not arm.visible_get(view_layer=context.view_layer) or arm.hide_get():
            continue
        for bone in arm.pose.bones:
            if not bone.bone.use_deform or bone.bone.hide or bone.bone.hide_select:
                continue
            head = arm.matrix_world @ bone.head
            tail = arm.matrix_world @ bone.tail
            picked = armature_v076._closest_segment(origin, direction, head, tail)
            if picked is None:
                continue
            distance, depth, _location, _portion = picked
            tolerance = max(.03, min(.14, depth * .018))
            if depth <= 0 or distance > tolerance:
                continue
            if nearest is None or (depth, distance) < nearest[0]:
                nearest = ((depth, distance), bone.name)
    if nearest is None:
        return None
    group = obj.vertex_groups.get(nearest[1])
    if group is None:
        raise ValueError('Bone ' + nearest[1] + ' has no matching vertex group')
    obj.vertex_groups.active_index = group.index
    return group.name



def _vertex_weight(group, index):
    try:
        return float(group.weight(index))
    except RuntimeError:
        return None


def _write_weight(group, index, value):
    if value is None:
        group.remove([index])
    else:
        group.add([index], max(0.0, min(1.0, float(value))), 'REPLACE')


def _same_weight(a, b):
    """Compare real Blender assignments, including the distinction from zero."""
    if a is None or b is None:
        return a is b
    return abs(a - b) <= 1e-5


def _weight_scope(obj, group=None):
    """Session-only, pointer-checked identity for a sampled paint target."""
    group = group if group is not None else active_group(obj)
    return (obj.name, obj.as_pointer(), obj.data.name, obj.data.as_pointer(),
            group.name, group.as_pointer())


def _weight_target_context(context):
    obj = context.view_layer.objects.active
    if obj is None or obj.type != 'MESH' or obj.mode != 'WEIGHT_PAINT':
        raise ValueError('Enter Weight Paint on the sampled mesh first')
    if obj.hide_get() or not obj.visible_get():
        raise ValueError('Show the mesh before probing its weights')
    # Probing and choosing a target never write Blender data. Keep them
    # available on read-only or locked groups; the actual brush enforces locks.
    group = active_group(obj)
    return obj, group, _weight_scope(obj, group)


class WeightStroke:
    """Keep a guarded, rollback-capable native vertex-group transaction."""

    def __init__(self, obj):
        group = active_group(obj)
        if obj.data.users > 1 or obj.library or obj.data.library:
            raise ValueError('Make the painted mesh local and single-user first')
        if group.lock_weight or obj.hide_select:
            raise ValueError('Unlock the vertex group and mesh to paint')
        self.object = obj
        self.mesh_data = obj.data
        self.group = group
        self.group_name = group.name
        self.object_name = obj.name
        self.mesh_name = obj.data.name
        self.mesh_shape = (len(obj.data.vertices), len(obj.data.edges),
                           len(obj.data.polygons))
        self.before = {}
        self.written = {}
        self.positions = {}

    def _assert_target(self):
        obj = self.object
        if (obj.type != 'MESH' or obj.data != self.mesh_data
                or obj.name != self.object_name
                or self.mesh_data.name != self.mesh_name
                or (len(self.mesh_data.vertices), len(self.mesh_data.edges),
                    len(self.mesh_data.polygons)) != self.mesh_shape
                or obj.vertex_groups.get(self.group_name) != self.group
                or obj.library or self.mesh_data.library
                or self.mesh_data.users != 1):
            raise ValueError('Paint mesh topology, datablock or group changed')
        if self.group.lock_weight:
            raise ValueError('Paint vertex group was locked during the stroke')

    def _check_vertex(self, index):
        if tuple(self.mesh_data.vertices[index].co) != self.positions[index]:
            raise ValueError('Painted vertex positions changed outside XR')
        if not _same_weight(_vertex_weight(self.group, index),
                            self.written.get(index, self.before[index])):
            raise ValueError('Painted weights changed outside XR')

    def _preflight(self):
        # Check every affected vertex before rolling anything back. External
        # edits must not be overwritten by an interrupted XR brush.
        self._assert_target()
        for index in self.before:
            self._check_vertex(index)

    def record(self, index):
        self._assert_target()
        if index not in self.before:
            self.positions[index] = tuple(self.mesh_data.vertices[index].co)
            self.before[index] = _vertex_weight(self.group, index)
        else:
            self._check_vertex(index)

    def mark_written(self, index):
        # Store the actual Blender-assigned value rather than a rounded input.
        self.written[index] = _vertex_weight(self.group, index)

    def unchanged_target(self, context):
        obj = context.view_layer.objects.active
        return (obj == self.object and obj.data == self.mesh_data
                and obj.name == self.object_name and obj.mode == 'WEIGHT_PAINT'
                and obj.vertex_groups.get(self.group_name) == self.group
                and obj.vertex_groups.active == self.group
                and not self.group.lock_weight and not obj.hide_select
                and not obj.library and not self.mesh_data.library
                and self.mesh_data.users == 1
                and (len(self.mesh_data.vertices), len(self.mesh_data.edges),
                     len(self.mesh_data.polygons)) == self.mesh_shape)

    def discard(self):
        self.before.clear()
        self.written.clear()
        self.positions.clear()

    def cancel(self):
        if not self.before:
            return
        self._preflight()
        for index, value in self.before.items():
            _write_weight(self.group, index, value)
        self.mesh_data.update()
        bpy.context.view_layer.update()
        self.discard()

    def finish(self):
        # Keep before-values alive until the session history push succeeds.
        # A failed history write must still be able to undo the live stroke.
        self._preflight()
        changes = []
        for index, value in sorted(self.before.items()):
            after = self.written.get(index, value)
            if not _same_weight(value, after):
                changes.append((index, value, after))
        return ('WEIGHT_STROKE', self.object_name, self.mesh_name,
                self.group_name, tuple(changes), self.object, self.mesh_data,
                self.group, self.mesh_shape,
                tuple(sorted(self.positions.items()))) if changes else None


def install_weight_history():
    """One Undo item per held-trigger stroke, including missing assignments."""
    from . import mesh
    if getattr(mesh.History, '_weight_stroke_history', False):
        return
    previous_step = mesh.History.step
    previous_release = mesh.History.release

    def step(self, backwards=True):
        source, dest = (self.undo, self.redo) if backwards else (self.redo, self.undo)
        if not source or source[-1][0] != 'WEIGHT_STROKE':
            return previous_step(self, backwards)
        _kind, object_name, mesh_name, group_name, changes = source[-1][:5]
        obj = bpy.data.objects.get(object_name)
        if (obj is None or obj.type != 'MESH' or obj.data.name != mesh_name
                or obj.mode not in {'OBJECT', 'WEIGHT_PAINT'} or obj.hide_select
                or obj.library or obj.data.library or obj.data.users > 1):
            raise ValueError('Restore the local painted mesh before Weight Undo/Redo')
        group = obj.vertex_groups.get(group_name)
        if group is None or group.lock_weight:
            raise ValueError('Original weight group was removed or locked')
        if len(source[-1]) >= 10:
            identity, original_data, original_group, shape, positions = source[-1][5:10]
            if (obj != identity or obj.data != original_data or
                    group != original_group or
                    (len(obj.data.vertices), len(obj.data.edges),
                     len(obj.data.polygons)) != shape):
                raise ValueError('Paint topology or datablock changed outside XR')
            for index, original_position in positions:
                if (index >= len(obj.data.vertices) or
                        tuple(obj.data.vertices[index].co) != original_position):
                    raise ValueError('Painted vertex positions changed outside XR')
        # Fail without a partial overwrite if another editor changed these weights.
        for index, before, after in changes:
            if index >= len(obj.data.vertices):
                raise ValueError('Mesh topology changed since the painted stroke')
            actual = _vertex_weight(group, index)
            expected = after if backwards else before
            if actual is None or expected is None:
                if actual is not expected:
                    raise ValueError('Vertex weights changed outside XR history')
            elif abs(actual - expected) > 1e-5:
                raise ValueError('Vertex weights changed outside XR history')
        for index, before, after in changes:
            _write_weight(group, index, before if backwards else after)
        obj.data.update()
        bpy.context.view_layer.update()
        dest.append(source.pop())
        return True

    def release(entry):
        if entry[0] != 'WEIGHT_STROKE':
            return previous_release(entry)

    mesh.History.step = step
    mesh.History.release = staticmethod(release)
    mesh.History._weight_stroke_history = True


def _paint_weight_index(group, index, value, recorder=None):
    """Apply one changed native assignment with XR stroke rollback bookkeeping.

    None represents an absent group assignment, unlike an assigned zero.
    Failure after the Blender write still records the last live value so
    cancel can restore the original state rather than leaking a partial dab.
    """
    previous = _vertex_weight(group, index)
    if _same_weight(previous, value):
        return False
    if recorder is not None:
        recorder.record(index)
    try:
        _write_weight(group, index, value)
    finally:
        if recorder is not None:
            recorder.mark_written(index)
    return True


def paint_vertices(obj, world_origin, world_direction, radius, strength, erase=False,
                   recorder=None, target_weight=None, exact=False, smooth=False):
    """Paint real Blender vertex-group assignments from a controller ray.

    The legacy Paint and Erase modes behave as before. An explicitly selected
    target blends weight toward the user's sampled/preset value. Exact mode
    writes that value to only the closest visible vertex on the ray-hit face.
    Every change uses the same atomic XR weight-stroke history transaction.
    """
    if obj.type != 'MESH' or obj.mode != 'WEIGHT_PAINT':
        raise ValueError('Activate a mesh in Blender Weight Paint mode')
    if getattr(obj, 'hide_select', False) or obj.hide_get() or not obj.visible_get():
        raise ValueError('Unlock and show the object before painting weights')
    group = active_group(obj)
    if group.lock_weight:
        raise ValueError('Active vertex group is locked')
    if obj.library or obj.data.library or obj.data.users > 1:
        raise ValueError('Make the weight mesh local and single-user before editing')
    if recorder is not None and (recorder.object != obj or recorder.group != group):
        raise ValueError('Stroke mesh or vertex group changed')
    if target_weight is not None:
        target = float(target_weight)
        if not math.isfinite(target) or not 0.0 <= target <= 1.0:
            raise ValueError('Brush target weight must be between zero and one')
    else:
        target = 1.0
    if exact and target_weight is None:
        raise ValueError('Choose a target weight before using Paint Exact')
    if smooth and (exact or erase):
        raise ValueError('Smooth must use its own native brush mode')
    radius = float(radius)
    strength = float(strength)
    if (not math.isfinite(radius) or radius <= 0.0 or
            not math.isfinite(strength) or not 0.0 <= strength <= 1.0):
        raise ValueError('Brush radius and strength must be valid')

    local_point = weight_surface_point(obj, world_origin, world_direction)
    if local_point is None:
        return 0
    verts = obj.data.vertices
    if not verts:
        return 0
    tree = cached_weight_tree(obj)
    if smooth:
        # Plan every dab from one snapshot so smoothing does not depend on
        # vertex iteration order. Touch only the vertices inside the brush,
        # and never replace unrelated groups or other native mesh data.
        world_point = obj.matrix_world @ local_point
        scale = max(1e-6, min(abs(v) for v in obj.matrix_world.to_scale()))
        search_radius = radius / scale
        choices = []
        for _co, index, _dist in tree.find_range(local_point, search_radius):
            falloff = 1.0 - (obj.matrix_world @ verts[index].co - world_point).length / radius
            if falloff > 0:
                choices.append((index, falloff))
            if len(choices) >= 256:
                break
        if not choices:
            nearest = tree.find(local_point)
            if nearest:
                _co, index, _dist = nearest
                if ((obj.matrix_world @ verts[index].co - world_point).length
                        <= max(radius * 3.0, .025)):
                    choices.append((index, .5))
        if not choices:
            return 0
        neighbours = cached_weight_neighbours(obj)
        ids = {idx for idx, _falloff in choices}
        for index, _falloff in choices:
            ids.update(neighbours[index])
        weights = {idx: _vertex_weight(group, idx) for idx in ids}
        changed = 0
        for index, falloff in choices:
            adjacent = neighbours[index]
            if not adjacent:
                continue  # Loose vertices have no topology to smooth.
            current = weights[index] or 0.0
            average = sum(weights[other] or 0.0 for other in adjacent) / len(adjacent)
            influence = min(1.0, max(0.0, strength * falloff))
            value = max(0.0, min(1.0, current + (average - current) * influence))
            if _paint_weight_index(group, index, None if value <= 1e-8 else value,
                                   recorder=recorder):
                changed += 1
        if changed:
            obj.data.update()
            bpy.context.view_layer.update()
        return changed
    if exact:
        nearest = tree.find(local_point)
        if nearest is None:
            return 0
        _co, index, _dist = nearest
        # Do not select an arbitrarily distant vertex on a huge polygon.
        world_point = obj.matrix_world @ local_point
        if (obj.matrix_world @ verts[index].co - world_point).length > max(radius * 3.0, .025):
            return 0
        value = None if target <= 0.0 else target
        if not _paint_weight_index(group, index, value, recorder):
            return 0
        obj.data.update()
        bpy.context.view_layer.update()
        return 1

    scale = max(1e-6, min(abs(v) for v in obj.matrix_world.to_scale()))
    search_radius = radius / scale
    changes = 0
    world_point = obj.matrix_world @ local_point

    def apply(index, influence):
        before = _vertex_weight(group, index)
        current = 0.0 if before is None else before
        amount = min(1.0, max(0.0, influence))
        result = (current * (1.0 - amount) if erase
                  else current + (target - current) * amount)
        result = min(1.0, max(0.0, result))
        # Painting with zero target should never manufacture empty 0.0
        # assignments, and an exact full-strength zero can remove one.
        value = (None if result <= 1e-8 and
                 (before is None or (not erase and target == 0.0
                                     and amount >= 1.0 - 1e-6))
                 else result)
        return _paint_weight_index(group, index, value, recorder)

    for _co, index, _dist in tree.find_range(local_point, search_radius):
        falloff = 1.0 - (obj.matrix_world @ verts[index].co - world_point).length / radius
        if falloff <= 0.0:
            continue
        if apply(index, strength * falloff):
            changes += 1
        if changes >= 256:
            break
    if not changes:
        # Low-poly geometry can have no nearby vertex inside the brush
        # circle.
        nearest = tree.find(local_point)
        if nearest:
            _co, index, _dist = nearest
            distance = (obj.matrix_world @ verts[index].co - world_point).length
            # Plain Paint/Erase must always react to a visible hit; only a
            # chosen target value refuses to jump to a distant corner.
            if ((target_weight is None or distance <= max(radius * 3.0, .025))
                    and apply(index, strength * .5)):
                changes = 1
    if changes:
        obj.data.update()
        bpy.context.view_layer.update()
    return changes


class BXR_OT_select_mesh(bpy.types.Operator):
    bl_idname = 'blender_xr.select_mesh'
    bl_label = 'Select Rigging Mesh'
    bl_description = 'Activate the mesh paired with the active armature'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        try:
            target = select_mesh(context)
            active_group(target) if target.vertex_groups else None
            self.report({'INFO'}, 'Mesh selected: ' + target.name)
            return {'FINISHED'}
        except (ValueError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class BXR_OT_bind_paired(bpy.types.Operator):
    bl_idname = 'blender_xr.bind_paired'
    bl_label = 'Bind Rig and Mesh'
    bl_description = 'Select the paired armature and mesh, then bind in Blender'
    bl_options = {'REGISTER', 'UNDO'}
    binding: bpy.props.StringProperty(default='EMPTY')

    def execute(self, context):
        try:
            ensure_object_mode(context)
            current = context.view_layer.objects.active
            arm = (current if _valid(context, current, 'ARMATURE')
                   else armature_v076.activate_armature(context))
            mesh = mesh_for_rig(context, arm)
            paired_selection(context, arm, mesh)
            if already_bound(mesh, arm):
                ensure_deform_groups(mesh, arm)
                self.report({'INFO'}, 'Already bound; existing painted weights preserved')
                return {'FINISHED'}
            result = (bpy.ops.blender_xr.bind_empty_weights() if self.binding == 'EMPTY'
                      else bpy.ops.blender_xr.bind_auto_weights())
            if 'FINISHED' not in result:
                raise ValueError('Binding failed; inspect the Blender operator report')
            ensure_deform_groups(mesh, arm)
            self.report({'INFO'}, 'Bound ' + mesh.name + ' to ' + arm.name)
            return {'FINISHED'}
        except (ValueError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class BXR_OT_parent_paired(bpy.types.Operator):
    bl_idname = 'blender_xr.parent_paired'
    bl_label = 'Parent Mesh to Armature'
    bl_description = 'Blender-style Ctrl+P parenting: automatic, empty, envelope, deform or object'
    bl_options = {'REGISTER', 'UNDO'}
    parent_type: bpy.props.StringProperty(default='ARMATURE_NAME')

    def execute(self, context):
        try:
            target, arm, changed = parent_to_armature(context, self.parent_type)
            self.report({'INFO'}, ('Parented ' if changed else 'Already parented: ') +
                        target.name + ' → ' + arm.name)
            return {'FINISHED'}
        except (RuntimeError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class BXR_OT_clear_mesh_parent(bpy.types.Operator):
    bl_idname = 'blender_xr.clear_mesh_parent'
    bl_label = 'Clear Parent (Keep Transform)'
    bl_description = 'Use Blender Clear Parent while retaining the mesh world transform'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        try:
            mesh = clear_mesh_parent(context)
            self.report({'INFO'}, 'Cleared parent of ' + mesh.name)
            return {'FINISHED'}
        except (RuntimeError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class BXR_OT_weight_mode(bpy.types.Operator):
    bl_idname = 'blender_xr.weight_mode'
    bl_label = 'Weight Paint Mode'
    bl_description = 'Switch to native Blender Weight Paint mode (like Object/Edit Mode)'
    bl_options = {'REGISTER', 'UNDO'}
    enabled: bpy.props.BoolProperty(default=True)

    def execute(self, context):
        try:
            if self.enabled:
                target = enter_weight_mode(context)
                self.report({'INFO'}, 'Weight Paint: ' + active_group(target).name)
            else:
                ensure_object_mode(context)
            return {'FINISHED'}
        except (ValueError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class BXR_OT_select_weight_group(bpy.types.Operator):
    bl_idname = 'blender_xr.select_weight_group'
    bl_label = 'Select Vertex Group'
    bl_options = {'REGISTER', 'UNDO'}
    direction: bpy.props.IntProperty(default=1)

    def execute(self, context):
        try:
            obj = context.view_layer.objects.active
            if not obj or obj.type != 'MESH':
                obj = select_mesh(context)
            active_group(obj)
            obj.vertex_groups.active_index = (
                obj.vertex_groups.active_index + self.direction) % len(obj.vertex_groups)
            self.report({'INFO'}, 'Vertex group: ' + active_group(obj).name)
            return {'FINISHED'}
        except (ValueError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


def patch_runtime(Runtime):
    if getattr(Runtime, '_v076_rigging_paired', False):
        return
    install_weight_history()
    original_command = Runtime.command
    original_select = Runtime.select
    original_begin = Runtime.begin_tool
    original_tick = Runtime.tick
    original_cancel = Runtime.cancel_work

    def cancel_stroke(self):
        stroke = getattr(self, '_weight_stroke', None)
        if stroke is not None:
            self._weight_stroke = None
            stroke.cancel()
            self.status = 'WEIGHT STROKE CANCELLED'

    def commit_stroke(self):
        stroke = getattr(self, '_weight_stroke', None)
        if stroke is None:
            return
        try:
            if not stroke.unchanged_target(self.context):
                raise ValueError('Weight target changed before stroke release')
            entry = stroke.finish()
            if entry:
                history = getattr(self, 'history', None)
                if history is None:
                    raise ValueError('Weight history unavailable; cannot commit')
                history.push(entry)
        except Exception:
            try:
                stroke.cancel()
            finally:
                self._weight_stroke = None
            raise
        self._weight_stroke = None
        stroke.discard()
        if entry:
            self.status = 'WEIGHT STROKE / ' + str(len(entry[4])) + ' VERTICES / UNDO READY'

    def clear_weight_target(self, clear_sample=True):
        self._xr_weight_target = None
        self._xr_weight_target_scope = None
        if clear_sample:
            self._xr_weight_probe = None

    def use_weight_target(self, context, value):
        obj, group, scope = _weight_target_context(context)
        if group.lock_weight or obj.library or obj.data.library or obj.data.users != 1:
            raise ValueError('Weight target needs an editable local mesh and group')
        value = float(value)
        if not math.isfinite(value) or not 0.0 <= value <= 1.0:
            raise ValueError('Weight target must be from 0.0 to 1.0')
        self._xr_weight_target = value
        self._xr_weight_target_scope = scope
        self.settings.weight_erase = False
        return value

    def get_weight_target(self, obj):
        target = getattr(self, '_xr_weight_target', None)
        if target is None:
            return None
        if getattr(self, '_xr_weight_target_scope', None) != _weight_scope(obj):
            clear_weight_target(self)
            raise ValueError('Paint target changed; sample or choose a weight again')
        return target

    def cancel_work(self):
        rollback_blocked = False
        try:
            cancel_stroke(self)
        except (ValueError, RuntimeError, ReferenceError):
            # Another editor may have changed a painted vertex. Do not
            # overwrite it, but still cancel every other XR gesture owner.
            rollback_blocked = True
        try:
            return original_cancel(self)
        finally:
            if rollback_blocked:
                self.status = 'WEIGHT ROLLBACK BLOCKED / EXTERNAL CHANGES / REVIEW MESH'

    def stroke_sample(self, obj, origin, direction):
        stroke = getattr(self, '_weight_stroke', None)
        if stroke is None:
            stroke = WeightStroke(obj)
            self._weight_stroke = stroke
        try:
            if not stroke.unchanged_target(self.context):
                raise ValueError('Weight group or painted object changed during stroke')
            target = (None if self.settings.weight_erase or
                      self.tool == 'WEIGHT_SMOOTH'
                      else get_weight_target(self, obj))
            return paint_vertices(
                obj, origin, direction, self.settings.weight_brush_radius,
                self.settings.weight_brush_strength, self.settings.weight_erase,
                recorder=stroke, target_weight=target,
                exact=(self.tool == 'WEIGHT_EXACT'),
                smooth=(self.tool == 'WEIGHT_SMOOTH'))
        except Exception:
            # A brush dab can fail after modifying an earlier vertex; keep
            # its before-values until cancellation has attempted rollback.
            cancel_stroke(self)
            raise

    def select(self, context, origin, direction, additive=False):
        obj = context.view_layer.objects.active
        if additive and (obj is None or obj.mode == 'OBJECT'):
            if self.transaction or self.grab or self.axis_move or self.air_grab:
                raise ValueError('Finish the current tool before selecting')
            hit = self.object_hit(context, origin, direction)
            if not hit:
                self.status = 'AIM AT A MESH OR BONE'
                return
            selected = hit[0]
            if not selected.select_get():
                selected.select_set(True)
            # Grip + Trigger extends selection without losing either object.
            if selected.type == 'ARMATURE':
                context.view_layer.objects.active = selected
            elif not any(other.type == 'ARMATURE' for other in context.selected_objects):
                context.view_layer.objects.active = selected
            arm = next((other for other in context.selected_objects
                        if other.type == 'ARMATURE'), None)
            mesh = next((other for other in context.selected_objects
                         if other.type == 'MESH'), None)
            if arm and mesh:
                arm['mesh_xr_target_mesh'] = mesh.name
            self.status = 'ADDED ' + selected.name.upper()
            return
        # When selecting a rig by pointing at a bone, keep the mesh paired:
        # unlike conventional object picking, binding needs both objects.
        prior_mesh = obj if obj and obj.type == 'MESH' and obj.mode == 'OBJECT' else None
        result = original_select(self, context, origin, direction, additive=additive)
        active = context.view_layer.objects.active
        if prior_mesh and active and active.type == 'ARMATURE':
            active['mesh_xr_target_mesh'] = prior_mesh.name
            prior_mesh.select_set(True)
        return result

    def command(self, context, action):
        if (getattr(self, '_weight_stroke', None) is not None
                and action not in {'FOCUS_STATS', 'FOCUS_INPUT'}):
            # Mutating menu/group/mode actions cannot continue painting onto
            # another target. Pure diagnostics must never discard a stroke:
            # the outer input guard explicitly permits them during capture.
            cancel_stroke(self)
        if action == 'PARENT_MENU':
            ensure_object_mode(context)
            self.menu.page = 'PARENT_RIG'
            self.status = 'CHOOSE BLENDER PARENTING METHOD'
            return
        if action == 'BACK' and self.menu.page == 'PARENT_RIG':
            self.menu.page = 'RIGGING'
            return
        parent_type = {
            'PARENT_AUTO': 'ARMATURE_AUTO',
            'PARENT_EMPTY': 'ARMATURE_NAME',
            'PARENT_ENVELOPE': 'ARMATURE_ENVELOPE',
            'PARENT_ARMATURE': 'ARMATURE',
            'PARENT_OBJECT': 'OBJECT',
        }.get(action)
        if parent_type:
            target, arm, _changed = parent_to_armature(context, parent_type)
            self.menu.page = 'RIGGING'
            self.status = 'PARENTED ' + target.name.upper() + ' TO ' + arm.name.upper()
            return
        if action == 'PARENT_CLEAR':
            target = clear_mesh_parent(context)
            self.menu.page = 'RIGGING'
            self.status = 'CLEARED PARENT / ' + target.name.upper()
            return
        if action in {'MODE_WEIGHT_PAINT', 'RIG_WEIGHT'}:
            target = enter_weight_mode(context)
            clear_weight_target(self)
            self.tool = 'WEIGHT_BRUSH'
            self.menu.page = 'WEIGHT_PAINT'
            self.status = 'PAINT MODE / ' + active_group(target).name.upper()
            self._weight_last_sample = 0.0
            return
        if action == 'MODE_OBJECT' and context.view_layer.objects.active:
            if context.view_layer.objects.active.mode == 'WEIGHT_PAINT':
                ensure_object_mode(context)
                clear_weight_target(self)
                self.tool = 'SELECT'
                self.menu.page = 'TOOLS'
                self.status = 'OBJECT MODE'
                return
        if action == 'MODE_EDIT' and context.view_layer.objects.active:
            if context.view_layer.objects.active.mode == 'WEIGHT_PAINT':
                ensure_object_mode(context)
                clear_weight_target(self)
        if action == 'RIG_CREATE':
            source = context.view_layer.objects.active
            result = original_command(self, context, action)
            arm = context.view_layer.objects.active
            if source and source.type == 'MESH' and arm and arm.type == 'ARMATURE':
                paired_selection(context, arm, source)
            return result
        if action == 'RIG_SELECT_MESH':
            target = select_mesh(context)
            self.menu.page = 'RIGGING'
            self.tool = 'SELECT'
            self.status = 'MESH: ' + target.name.upper()
            return
        if action == 'RIG_SELECT_ARMATURE':
            ensure_object_mode(context)
            result = original_command(self, context, action)
            self.menu.page = 'RIGGING'
            self.tool = 'SELECT'
            return result
        if action in {'RIG_BIND', 'RIG_BIND_EMPTY'}:
            ensure_object_mode(context)
            current = context.view_layer.objects.active
            arm = (current if _valid(context, current, 'ARMATURE')
                   else armature_v076.activate_armature(context))
            target = mesh_for_rig(context, arm)
            paired_selection(context, arm, target)
            if already_bound(target, arm):
                ensure_deform_groups(target, arm)
                self.status = 'ALREADY BOUND / PAINTED WEIGHTS PRESERVED'
                return
            result = original_command(self, context, action)
            arm['mesh_xr_target_mesh'] = target.name
            ensure_deform_groups(target, arm)
            self.status = 'BOUND ' + target.name.upper() + ' / GROUP ' + active_group(target).name.upper()
            return result
        if action == 'RIG_EXIT_PAINT':
            ensure_object_mode(context)
            clear_weight_target(self)
            self.tool = 'SELECT'
            self.menu.page = 'TOOLS'
            self.status = 'OBJECT MODE / WEIGHT PAINT FINISHED'
            return
        if action == 'WEIGHT_PRECISION_MENU':
            obj, group, _scope = _weight_target_context(context)
            self.menu.page = 'WEIGHT_PRECISION'
            self.status = 'WEIGHT PRECISION / ' + group.name.upper()
            return
        if action == 'WEIGHT_PICK_BONE':
            _weight_target_context(context)
            self.tool = 'WEIGHT_PICK_BONE'
            self.status = 'PICK GROUP / AIM AT DEFORM BONE / TRIGGER'
            return
        if action == 'WEIGHT_SAMPLE':
            obj, group, scope = _weight_target_context(context)
            # A stale brush target from another group cannot later erase
            # the new read-only sample when the next XR frame is processed.
            if (getattr(self, '_xr_weight_target', None) is not None and
                    getattr(self, '_xr_weight_target_scope', None) != scope):
                clear_weight_target(self)
            self.tool = 'WEIGHT_SAMPLE'
            self.status = 'WEIGHT PROBE / AIM AT MESH AND PRESS TRIGGER'
            return
        if action == 'WEIGHT_USE_SAMPLE':
            obj, group, scope = _weight_target_context(context)
            sampled = getattr(self, '_xr_weight_probe', None)
            if sampled is None:
                raise ValueError('Probe a vertex first, then choose Use Sample')
            old_scope, index, position, original_weight, shape = sampled
            if (old_scope != scope or
                    shape != (len(obj.data.vertices), len(obj.data.edges),
                              len(obj.data.polygons)) or
                    index < 0 or index >= len(obj.data.vertices) or
                    tuple(obj.data.vertices[index].co) != position or
                    not _same_weight(_vertex_weight(group, index), original_weight)):
                self._xr_weight_probe = None
                raise ValueError('Weight sample changed; probe the vertex again')
            value = use_weight_target(self, context, 0.0 if original_weight is None
                                      else original_weight)
            self.tool = 'WEIGHT_BRUSH'
            self.status = 'SAMPLED BRUSH / {:.4f} / PAINT TO TARGET'.format(value)
            return
        target_presets = {
            'WEIGHT_TARGET_ZERO': 0.0,
            'WEIGHT_TARGET_HALF': 0.5,
            'WEIGHT_TARGET_FULL': 1.0,
        }
        if action in target_presets or action in {'WEIGHT_TARGET_DOWN',
                                                   'WEIGHT_TARGET_UP'}:
            obj, group, scope = _weight_target_context(context)
            if action in target_presets:
                value = target_presets[action]
            else:
                current = (getattr(self, '_xr_weight_target', None)
                           if getattr(self, '_xr_weight_target_scope', None) == scope
                           else 1.0)
                value = min(1.0, max(0.0, round(
                    current + (-0.05 if action.endswith('DOWN') else 0.05), 4)))
            use_weight_target(self, context, value)
            self.tool = 'WEIGHT_BRUSH'
            self.status = 'WEIGHT TARGET {:.4f} / PAINT TO TARGET'.format(value)
            return
        if action == 'WEIGHT_TARGET_CLEAR':
            _weight_target_context(context)
            clear_weight_target(self, clear_sample=False)
            self.settings.weight_erase = False
            self.tool = 'WEIGHT_BRUSH'
            self.status = 'WEIGHT TARGET CLEARED / NORMAL PAINT'
            return
        if action == 'WEIGHT_SMOOTH':
            obj, group, _scope = _weight_target_context(context)
            if group.lock_weight:
                raise ValueError('Unlock the vertex group before smoothing')
            self.tool = 'WEIGHT_SMOOTH'
            self.settings.weight_erase = False
            self.status = 'SMOOTH WEIGHTS / HOLD TRIGGER / ' + group.name.upper()
            return
        if action == 'WEIGHT_EXACT':
            obj, group, scope = _weight_target_context(context)
            value = get_weight_target(self, obj)
            if value is None:
                raise ValueError('Probe and Use Sample, or choose a target first')
            if group.lock_weight:
                raise ValueError('Unlock the vertex group to paint')
            self.settings.weight_erase = False
            self.tool = 'WEIGHT_EXACT'
            self.status = 'PAINT EXACT {:.4f} / AIM AT A VERTEX'.format(value)
            return
        if action in {'WEIGHT_BRUSH', 'WEIGHT_ERASE'}:
            obj, group, _scope = _weight_target_context(context)
            self.tool = 'WEIGHT_BRUSH'
            self.settings.weight_erase = (action == 'WEIGHT_ERASE')
            value = None if self.settings.weight_erase else get_weight_target(self, obj)
            if not self.settings.weight_erase and value is not None:
                self.status = 'PAINT TARGET {:.4f} / '.format(value) + group.name.upper()
            else:
                self.status = ('ERASE ' if self.settings.weight_erase else 'PAINT ') + group.name.upper()
            return
        if action in {'WEIGHT_GROUP_PREV', 'WEIGHT_GROUP_NEXT'}:
            obj = context.view_layer.objects.active
            if not obj or obj.type != 'MESH' or obj.mode != 'WEIGHT_PAINT':
                raise ValueError('Select a weighted mesh in Weight Paint')
            active_group(obj)
            count = len(obj.vertex_groups)
            delta = -1 if action.endswith('PREV') else 1
            obj.vertex_groups.active_index = (obj.vertex_groups.active_index + delta) % count
            clear_weight_target(self)
            if self.tool == 'WEIGHT_EXACT':
                self.tool = 'WEIGHT_BRUSH'
            self.status = 'GROUP ' + active_group(obj).name.upper() + ' / TARGET RESET'
            return
        if action in {'WEIGHT_STRENGTH_UP', 'WEIGHT_STRENGTH_DOWN'}:
            factor = 1.25 if action.endswith('UP') else 0.8
            self.settings.weight_brush_strength = min(1.0, max(0.01,
                                               self.settings.weight_brush_strength * factor))
            self.status = 'STRENGTH ' + str(round(self.settings.weight_brush_strength, 2))
            return
        if action in {'WEIGHT_RADIUS_UP', 'WEIGHT_RADIUS_DOWN'}:
            factor = 1.25 if action.endswith('UP') else 0.8
            self.settings.weight_brush_radius = min(3.0, max(0.01,
                                              self.settings.weight_brush_radius * factor))
            self.status = 'BRUSH SIZE ' + str(round(self.settings.weight_brush_radius, 3))
            return
        if action in {'RIG_CLEAN', 'RIG_AUDIT'}:
            ensure_object_mode(context)
            target = select_mesh(context)
            result = original_command(self, context, action)
            self.menu.page = 'RIGGING'
            self.status = action.replace('_', ' ') + ' / ' + target.name.upper()
            return result
        if action == 'RIG_POSE':
            active = context.view_layer.objects.active
            if active and active.type == 'ARMATURE' and active.mode == 'POSE':
                return command(self, context, 'RIG_EXIT_POSE')
            ensure_object_mode(context)
            current = context.view_layer.objects.active
            if not _valid(context, current, 'ARMATURE'):
                armature_v076.activate_armature(context)
            result = original_command(self, context, action)
            self.tool = 'SELECT'
            self.menu.page = 'RIGGING'
            return result
        if action == 'RIG_EXIT_POSE':
            ensure_object_mode(context)
            self.menu.page = 'RIGGING'
            self.tool = 'SELECT'
            self.status = 'OBJECT MODE'
            return
        if action == 'RIG_EDIT_TOGGLE':
            current = context.view_layer.objects.active
            if current and current.mode == 'POSE':
                ensure_object_mode(context)
            return original_command(self, context, action)
        if action == 'BACK' and self.menu.page == 'WEIGHT_PRECISION':
            self.menu.page = 'WEIGHT_PAINT'
            self.status = 'WEIGHT PAINT / PRECISION CLOSED'
            return
        if action == 'BACK' and self.menu.page == 'WEIGHT_PAINT':
            return command(self, context, 'RIG_EXIT_PAINT')
        return original_command(self, context, action)

    def begin_tool(self, context, origin, rotation):
        obj = context.view_layer.objects.active
        if obj and obj.type == 'MESH' and obj.mode == 'WEIGHT_PAINT':
            if self.tool == 'WEIGHT_PICK_BONE':
                group_name = pick_weight_group_from_bone(
                    context, origin, rotation @ Vector((0, 0, -1)))
                if group_name is None:
                    self.status = 'PICK GROUP / NO DEFORM BONE HIT'
                else:
                    clear_weight_target(self)
                    self.status = 'ACTIVE GROUP / ' + group_name.upper()
                return
            if self.tool == 'WEIGHT_SAMPLE':
                result = sample_vertex_weight(
                    obj, origin, rotation @ Vector((0, 0, -1)))
                if result is None:
                    self._xr_weight_probe = None
                    self.status = 'WEIGHT PROBE / NO MESH SURFACE HIT'
                else:
                    index, weight, name = result
                    group = active_group(obj)
                    self._xr_weight_probe = (
                        _weight_scope(obj, group), index,
                        tuple(obj.data.vertices[index].co),
                        _vertex_weight(group, index),
                        (len(obj.data.vertices), len(obj.data.edges),
                         len(obj.data.polygons)))
                    self.status = '{} / V{} = {:.4f} / USE SAMPLE'.format(
                        name.upper(), index, weight)
                return
            if self.tool not in {'WEIGHT_BRUSH', 'WEIGHT_EXACT', 'WEIGHT_SMOOTH'}:
                raise ValueError('Use Paint, Erase, Smooth or Probe from the weight menu')
            changes = stroke_sample(self, obj, origin,
                                    rotation @ Vector((0, 0, -1)))
            self._weight_last_sample = time.monotonic()
            label = ('SMOOTHED' if self.tool == 'WEIGHT_SMOOTH' else
                     'EXACT' if self.tool == 'WEIGHT_EXACT' else
                     'ERASED' if self.settings.weight_erase else 'PAINTED')
            self.status = '{} {} VERTS / {}'.format(
                label, changes, active_group(obj).name.upper())
            return
        return original_begin(self, context, origin, rotation)

    def tick(self, context):
        # Recover from external mode/selection/group changes before any
        # additional brush sample. Never carry a stroke onto another mesh.
        stroke = getattr(self, '_weight_stroke', None)
        if stroke is not None and not stroke.unchanged_target(context):
            cancel_stroke(self)
        # Native Weight Paint can also be entered via Blender or a mode menu.
        # Always synchronize the VR controller brush with the actual mode.
        obj = context.view_layer.objects.active if hasattr(context, 'view_layer') else None
        if obj and obj.type == 'MESH' and obj.mode == 'WEIGHT_PAINT':
            if (getattr(self, '_xr_weight_target', None) is not None or
                    getattr(self, '_xr_weight_probe', None) is not None):
                try:
                    scope = _weight_scope(obj)
                    if (getattr(self, '_xr_weight_target', None) is not None and
                            getattr(self, '_xr_weight_target_scope', None) != scope or
                            getattr(self, '_xr_weight_probe', None) is not None and
                            self._xr_weight_probe[0] != scope):
                        clear_weight_target(self)
                        if self.tool == 'WEIGHT_EXACT':
                            self.tool = 'WEIGHT_BRUSH'
                        self.status = 'WEIGHT TARGET RESET / OBJECT OR GROUP CHANGED'
                except (ValueError, ReferenceError):
                    clear_weight_target(self)
            if self.tool not in {'WEIGHT_BRUSH', 'WEIGHT_SAMPLE', 'WEIGHT_EXACT',
                                  'WEIGHT_PICK_BONE', 'WEIGHT_SMOOTH'}:
                self.tool = 'WEIGHT_BRUSH'
            if self.menu.page not in {'WEIGHT_PAINT', 'WEIGHT_PRECISION', 'MODE_SELECT'}:
                self.menu.page = 'WEIGHT_PAINT'
        elif (getattr(self, '_xr_weight_target', None) is not None or
              getattr(self, '_xr_weight_probe', None) is not None):
            clear_weight_target(self)
        result = original_tick(self, context)
        obj = context.view_layer.objects.active if hasattr(context, 'view_layer') else None
        stroke = getattr(self, '_weight_stroke', None)
        if stroke is not None and (not self.trigger.down or
                                   self.tool not in {'WEIGHT_BRUSH', 'WEIGHT_EXACT',
                                                     'WEIGHT_SMOOTH'}):
            if self.tool in {'WEIGHT_BRUSH', 'WEIGHT_EXACT', 'WEIGHT_SMOOTH'}:
                commit_stroke(self)
            else:
                cancel_stroke(self)
        if (obj and obj.type == 'MESH' and obj.mode == 'WEIGHT_PAINT'
                and self.tool in {'WEIGHT_BRUSH', 'WEIGHT_EXACT', 'WEIGHT_SMOOTH'}
                and self.trigger.down and not self.hover and self.ray):
            now = time.monotonic()
            if now - getattr(self, '_weight_last_sample', 0.0) >= 0.045:
                origin, direction = self.ray
                count = stroke_sample(self, obj, origin, direction)
                self._weight_last_sample = now
                label = ('SMOOTH ' if self.tool == 'WEIGHT_SMOOTH' else
                         'EXACT ' if self.tool == 'WEIGHT_EXACT' else
                         'ERASE ' if self.settings.weight_erase else 'PAINT ')
                self.status = (label + active_group(obj).name.upper() + ' / ' +
                               (str(count) + ' VERTICES' if count else
                                'NO TARGET VERTEX - AIM AT MESH'))
        return result

    Runtime.command = command
    Runtime.select = select
    Runtime.begin_tool = begin_tool
    Runtime.tick = tick
    Runtime.cancel_work = cancel_work
    Runtime._v076_rigging_paired = True


CLASSES = (BXR_OT_select_mesh, BXR_OT_bind_paired, BXR_OT_parent_paired,
           BXR_OT_clear_mesh_parent, BXR_OT_weight_mode, BXR_OT_select_weight_group)
