# SPDX-License-Identifier: GPL-3.0-or-later
"""World-space menu drawn in XR, with no helper objects in the user's scene."""
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Vector
from . import materials, menus, version, icon_textures

# Official Blender UI artwork, rasterized to transparent PNGs by the asset build.
_ICON_BY_ACTION = {
    'XR_MODIFIER_MANAGE': 'properties', 'XR_MODIFIER_PREVIEW': 'modifier',
    'XR_MODIFIER_APPLY': 'checkmark', 'XR_MODIFIER_CANCEL': 'cancel',
    'XR_MODIFIER_RESUME': 'modifier',
    # 0.8.5 authoring and wrist keyboard actions.
    'MOD_CURVE_EDIT_MENU': 'modifier',
    'XR_CURVE_NEW': 'add',
    'CURVE_STROKE_START': 'object_data',
    'CURVE_STROKE_CONFIRM': 'checkmark',
    'CURVE_STROKE_CYCLE': 'object_data',
    'CURVE_STROKE_CANCEL': 'cancel',
    'XR_CURVE_NEXT': 'properties',
    'XR_CURVE_TARGET': 'cursor',
    'XR_CURVE_TARGET_CLEAR': 'cancel',
    'XR_JOIN_SELECTED': 'mesh_data',
    'XR_JOIN_EXTRACT': 'duplicate',
    'XR_LIGHT_FLICKER': 'light_data',
    'STUDIO_WHEEL': 'material',
    'STUDIO_WHEEL_PICK': 'material',
    'STUDIO_RGB': 'material',
    'STUDIO_HEX_INPUT': 'properties',
    'STUDIO_HEX_CANCEL': 'cancel',
    'STUDIO_HEX_ACCEPT': 'checkmark',
    'STUDIO_HEX_DELETE': 'delete',
    'STUDIO_HEX_NEXT': 'properties',
    'STUDIO_VALUE_UP': 'material',
    'STUDIO_VALUE_DOWN': 'material',
    'XR_NUDGE_MENU': 'transform_move',
    'XR_NUDGE_X_POS': 'transform_move', 'XR_NUDGE_X_NEG': 'transform_move',
    'XR_NUDGE_Y_POS': 'transform_move', 'XR_NUDGE_Y_NEG': 'transform_move',
    'XR_NUDGE_Z_POS': 'transform_move', 'XR_NUDGE_Z_NEG': 'transform_move',
    'XR_NUDGE_SPACE': 'transform_rotate',
    'XR_NUDGE_1MM': 'transform_move', 'XR_NUDGE_1CM': 'transform_move',
    'XR_NUDGE_10CM': 'transform_move', 'XR_NUDGE_1M': 'transform_move',
    'XR_REFLECT_MENU': 'transform_scale',
    'XR_REFLECT_X': 'transform_scale',
    'XR_REFLECT_Y': 'transform_scale',
    'XR_REFLECT_Z': 'transform_scale',
    'XR_REFLECT_SPACE': 'object_data',
    'XR_REFLECT_PIVOT': 'cursor',
    'XR_SNAP_MENU': 'cursor',
    'XR_SNAP_LOCAL_VERTS': 'cursor',
    'XR_SNAP_WORLD_VERTS': 'cursor',
    'XR_SNAP_LOCAL_CENTER': 'cursor',
    'XR_SNAP_WORLD_CENTER': 'cursor',
    'XR_SNAP_CENTER_CURSOR': 'cursor',
    'XR_SNAP_CENTER_OBJECT': 'object_data',
    'XR_SNAP_CENTER_WORLD': 'world',
    'XR_SPACING_MENU': 'transform_scale',
    'XR_SPACING_X': 'transform_scale',
    'XR_SPACING_Y': 'transform_scale',
    'XR_SPACING_Z': 'transform_scale',
    'XR_SPACING_LOCAL': 'object_data',
    'XR_SPACING_WORLD': 'world',
    'XR_SPACING_PREVIEW': 'properties',
    'XR_SPACING_COMMIT': 'checkmark',
    'XR_SPACING_CANCEL': 'cancel',
    'XR_CHAIN_SPACING_MENU': 'mesh_data',
    'XR_CHAIN_SPACING_GENTLE': 'properties',
    'XR_CHAIN_SPACING_MEDIUM': 'properties',
    'XR_CHAIN_SPACING_STRONG': 'properties',
    'XR_CHAIN_SPACING_PREVIEW': 'properties',
    'XR_CHAIN_SPACING_COMMIT': 'checkmark',
    'XR_CHAIN_SPACING_CANCEL': 'cancel',
    'XR_STRAIGHT_CHAIN_MENU': 'mesh_data',
    'XR_STRAIGHT_PROJECT': 'transform_scale',
    'XR_STRAIGHT_EVEN': 'transform_scale',
    'XR_STRAIGHT_LOCAL': 'object_data',
    'XR_STRAIGHT_WORLD': 'world',
    'XR_STRAIGHT_FINE': 'properties',
    'XR_STRAIGHT_WIDE': 'properties',
    'XR_STRAIGHT_CHAIN_PREVIEW': 'properties',
    'XR_STRAIGHT_CHAIN_COMMIT': 'checkmark',
    'XR_STRAIGHT_CHAIN_CANCEL': 'cancel',
    'XR_FLAT_MENU': 'transform_scale',
    'XR_FLAT_X': 'transform_scale', 'XR_FLAT_Y': 'transform_scale',
    'XR_FLAT_Z': 'transform_scale',
    'XR_FLAT_LOCAL': 'object_data', 'XR_FLAT_WORLD': 'object_data',
    'XR_FLAT_CENTER': 'cursor', 'XR_FLAT_MIN': 'cursor',
    'XR_FLAT_MAX': 'cursor', 'XR_FLAT_CURSOR': 'cursor',
    'XR_FLAT_ACTIVE': 'cursor',
    'XR_FACE_PLANE_MENU': 'mesh_data',
    'XR_FACE_PLANE_LOCAL': 'object_data',
    'XR_FACE_PLANE_WORLD': 'world',
    'XR_FACE_PLANE_FINE': 'properties',
    'XR_FACE_PLANE_WIDE': 'properties',
    'XR_FACE_PLANE_PREVIEW': 'properties',
    'XR_FACE_PLANE_COMMIT': 'checkmark',
    'XR_FACE_PLANE_CANCEL': 'cancel',
    'XR_SEL_LOOPS_MENU': 'mesh_data',
    'XR_SEL_EDGE_LOOP': 'mesh_data', 'XR_SEL_EDGE_RING': 'mesh_data',
    'XR_SEL_BOUNDARY_CHAIN': 'mesh_data',
    'XR_SEL_SEAM_CHAIN': 'mesh_data', 'XR_SEL_SHARP_CHAIN': 'mesh_data',
    'XR_SEL_MENU': 'cursor',
    'XR_SEL_ALL': 'cursor',
    'XR_SEL_NONE': 'cancel',
    'XR_SEL_INVERT': 'cursor',
    'XR_SEL_LINKED': 'mesh_data',
    'XR_SEL_GROW': 'add',
    'XR_SEL_SHRINK': 'delete',
    'XR_SEL_BOUNDARY': 'mesh_data',
    'XR_SEL_NONMANIFOLD': 'mesh_data',
    'XR_SEL_LOOSE': 'mesh_data',
    'XR_SEL_SHARP': 'mesh_data',
    'XR_EDGE_MARK_MENU': 'mesh_data',
    'XR_EDGE_MARK_SEAM': 'mesh_data',
    'XR_EDGE_CLEAR_SEAM': 'delete',
    'XR_EDGE_MARK_SHARP': 'mesh_data',
    'XR_EDGE_CLEAR_SHARP': 'delete',
    'XR_WELD_MENU': 'mesh_data',
    'XR_WELD_PREVIEW': 'properties',
    'XR_WELD_APPROVE': 'checkmark',
    'XR_WELD_CANCEL': 'cancel',
    'XR_WELD_TINY': 'properties',
    'XR_WELD_SMALL': 'properties',
    'XR_WELD_MEDIUM': 'properties',
    'XR_TOPO_AUDIT_MENU': 'mesh_data',
    'XR_QUAD_PAIR_MENU': 'mesh_data',
    'XR_QUAD_PAIR_PREVIEW': 'properties',
    'XR_QUAD_PAIR_COMMIT': 'checkmark',
    'XR_QUAD_PAIR_CANCEL': 'cancel',
    'XR_QUAD_HOLE_MENU': 'mesh_data',
    'XR_QUAD_HOLE_PREVIEW': 'properties',
    'XR_QUAD_HOLE_COMMIT': 'checkmark',
    'XR_QUAD_HOLE_CANCEL': 'cancel',
    'XR_BRIDGE_QUADS_MENU': 'mesh_data',
    'XR_BRIDGE_QUADS_PREVIEW': 'properties',
    'XR_BRIDGE_QUADS_COMMIT': 'checkmark',
    'XR_BRIDGE_QUADS_CANCEL': 'cancel',
    'XR_BRIDGE_TWIST_NEG2': 'properties',
    'XR_BRIDGE_TWIST_NEG1': 'properties',
    'XR_BRIDGE_TWIST_ZERO': 'properties',
    'XR_BRIDGE_TWIST_POS1': 'properties',
    'XR_BRIDGE_TWIST_POS2': 'properties',
    'XR_QUAD_QUALITY_MENU': 'mesh_data',
    'XR_QUAD_QUALITY_REPORT': 'properties',
    'XR_QUAD_QUALITY_STRETCHED': 'mesh_data',
    'XR_QUAD_QUALITY_CORNERS': 'mesh_data',
    'XR_QUAD_QUALITY_WARPED': 'mesh_data',
    'XR_QUAD_QUALITY_ALL': 'mesh_data',
    'XR_QUAD_QUALITY_STRICT': 'properties',
    'XR_QUAD_QUALITY_NORMAL': 'properties',
    'XR_QUAD_QUALITY_LENIENT': 'properties',
    'XR_QUAD_INSET_MENU': 'mesh_data',
    'XR_QUAD_INSET_TINY': 'properties',
    'XR_QUAD_INSET_SMALL': 'properties',
    'XR_QUAD_INSET_MEDIUM': 'properties',
    'XR_QUAD_INSET_PREVIEW': 'properties',
    'XR_QUAD_INSET_COMMIT': 'checkmark',
    'XR_QUAD_INSET_CANCEL': 'cancel',
    'XR_QUAD_GRID_MENU': 'mesh_data',
    'XR_QUAD_GRID_PREVIEW': 'properties',
    'XR_QUAD_GRID_COMMIT': 'checkmark',
    'XR_QUAD_GRID_CANCEL': 'cancel',
    'XR_QUAD_PLANARIZE_MENU': 'mesh_data',
    'XR_QUAD_FLAT_FINE': 'properties',
    'XR_QUAD_FLAT_WIDE': 'properties',
    'XR_QUAD_PLANARIZE_PREVIEW': 'properties',
    'XR_QUAD_PLANARIZE_COMMIT': 'checkmark',
    'XR_QUAD_PLANARIZE_CANCEL': 'cancel',
    'XR_QUAD_RELAX_MENU': 'mesh_data',
    'XR_QUAD_RELAX_GENTLE': 'properties',
    'XR_QUAD_RELAX_MEDIUM': 'properties',
    'XR_QUAD_RELAX_STRONG': 'properties',
    'XR_QUAD_RELAX_PREVIEW': 'properties',
    'XR_QUAD_RELAX_COMMIT': 'checkmark',
    'XR_QUAD_RELAX_CANCEL': 'cancel',
    'XR_QUAD_POLE_MENU': 'mesh_data',
    'XR_QUAD_POLE_REPORT': 'properties',
    'XR_QUAD_POLE_3': 'mesh_data',
    'XR_QUAD_POLE_5': 'mesh_data',
    'XR_QUAD_POLE_BOUNDARY': 'mesh_data',
    'XR_QUAD_POLE_NONQUAD': 'mesh_data',
    'XR_QUAD_POLE_NONMANIFOLD': 'mesh_data',
    'XR_QUAD_POLE_ALL': 'mesh_data',
    'XR_QUAD_FACE_STRIP_MENU': 'mesh_data',
    'XR_QUAD_FACE_STRIP_REPORT': 'properties',
    'XR_QUAD_FACE_STRIP_ALL': 'mesh_data',
    'XR_QUAD_FACE_STRIP_A': 'mesh_data',
    'XR_QUAD_FACE_STRIP_B': 'mesh_data',
    'XR_QUAD_FACE_STRIP_ADD': 'properties',
    'XR_TOPO_REPORT': 'properties',
    'XR_TOPO_SELECT_NONQUADS': 'mesh_data',
    'XR_TOPO_SELECT_TRIANGLES': 'mesh_data',
    'XR_TOPO_SELECT_NGONS': 'mesh_data',
    'XR_TOPO_SELECT_ZERO_AREA': 'mesh_data',
    'XR_TOPO_SELECT_POLES': 'mesh_data',
    'XR_TOPO_SELECT_LOOSE': 'mesh_data',
    'XR_SYMMETRY_AUDIT_MENU': 'mesh_data',
    'XR_SYMMETRY_REPORT': 'properties',
    'XR_SYMMETRY_AXIS_X': 'mesh_data',
    'XR_SYMMETRY_AXIS_Y': 'mesh_data',
    'XR_SYMMETRY_AXIS_Z': 'mesh_data',
    'XR_SYMMETRY_TOL_FINE': 'properties',
    'XR_SYMMETRY_TOL_MEDIUM': 'properties',
    'XR_SYMMETRY_TOL_BROAD': 'properties',
    'XR_SYMMETRY_SELECT_MISSING': 'mesh_data',
    'XR_SYMMETRY_SELECT_VALENCE': 'mesh_data',
    'XR_UV_ISLAND_MENU': 'uv',
    'XR_UV_ISLAND_REPORT': 'properties',
    'XR_UV_ISLAND_SELECT_ACTIVE': 'uv',
    'XR_UV_ISLAND_SELECT_LARGEST': 'uv',
    'XR_UV_ISLAND_SELECT_SMALLEST': 'uv',
    'XR_UV_DENSITY_MENU': 'uv',
    'XR_UV_DENSITY_REPORT': 'properties',
    'XR_UV_DENSITY_COLLAPSED': 'uv',
    'XR_UV_DENSITY_UNEVEN': 'uv',
    'XR_UV_DENSITY_ALL': 'uv',
    'XR_UV_MATCH_MENU': 'uv',
    'XR_UV_MATCH_PREVIEW': 'properties',
    'XR_UV_MATCH_APPLY': 'checkmark',
    'XR_UV_MATCH_CANCEL': 'cancel',
    'XR_UV_BOUNDARY_MENU': 'uv',
    'XR_UV_BOUNDARY_REPORT': 'properties',
    'XR_UV_BOUNDARY_SPLITS': 'uv',
    'XR_UV_BOUNDARY_SEAMS': 'uv',
    'XR_UV_BOUNDARY_ALL': 'uv',
    'XR_UV_ORIENT_MENU': 'uv',
    'XR_UV_ORIENT_CW': 'uv',
    'XR_UV_ORIENT_CCW': 'uv',
    'XR_UV_ORIENT_HALF': 'uv',
    'XR_UV_ORIENT_ALIGN_U': 'uv',
    'XR_UV_ORIENT_ALIGN_V': 'uv',
    'XR_UV_ORIENT_FLIP_U': 'uv',
    'XR_UV_ORIENT_FLIP_V': 'uv',
    'XR_UV_ORIENT_PREVIEW': 'properties',
    'XR_UV_ORIENT_APPLY': 'checkmark',
    'XR_UV_ORIENT_CANCEL': 'cancel',
    'XR_UV_TILE_MOVE_MENU': 'uv',
    'XR_UV_TILE_LEFT': 'uv',
    'XR_UV_TILE_RIGHT': 'uv',
    'XR_UV_TILE_UP': 'uv',
    'XR_UV_TILE_DOWN': 'uv',
    'XR_UV_TILE_UL': 'uv',
    'XR_UV_TILE_UR': 'uv',
    'XR_UV_TILE_DL': 'uv',
    'XR_UV_TILE_DR': 'uv',
    'XR_UV_TILE_PREVIEW': 'properties',
    'XR_UV_TILE_APPLY': 'checkmark',
    'XR_UV_TILE_CANCEL': 'cancel',
    'XR_UV_TEXEL_MENU': 'uv',
    'XR_UV_TEXEL_512': 'properties',
    'XR_UV_TEXEL_1024': 'properties',
    'XR_UV_TEXEL_2048': 'properties',
    'XR_UV_TEXEL_EDGE': 'uv',
    'XR_UV_TEXEL_CENTER': 'uv',
    'XR_UV_TEXEL_PREVIEW': 'properties',
    'XR_UV_TEXEL_APPLY': 'checkmark',
    'XR_UV_TEXEL_CANCEL': 'cancel',
    'XR_UV_WINDING_MENU': 'uv',
    'XR_UV_WINDING_REPORT': 'properties',
    'XR_UV_WINDING_MIXED': 'uv',
    'XR_UV_WINDING_COLLAPSED': 'uv',
    'XR_UV_WINDING_ALL': 'uv',
    'XR_UV_DENSITY_FINE': 'properties',
    'XR_UV_DENSITY_NORMAL': 'properties',
    'XR_UV_DENSITY_BROAD': 'properties',
    'XR_PICK_MENU': 'cursor',
    'XR_PICK_TOGGLE': 'cursor',
    'XR_PICK_NARROW': 'cursor',
    'XR_PICK_NORMAL': 'cursor',
    'XR_PICK_WIDE': 'cursor',
    'XR_PICK_EXTRA_WIDE': 'cursor',
    'XR_PICK_THROUGH': 'mesh_data',
    'XR_PICK_PRIORITY': 'properties',
    'XR_PICK_NEXT': 'properties',
    'XR_PICK_PREV': 'properties',
    'XR_PICK_CLEAR': 'cancel',
    'HIER_SEARCH': 'cursor',
    'HIER_PARENT': 'bone_data',
    'HIER_CHILDREN': 'object_data',
    'HIER_RENAME': 'properties',
    'HIER_CHILD_NEXT': 'properties',
    'HIER_CHILD_PREV': 'properties',
    'HIER_RENAME_NEXT': 'properties',
    'HIER_RENAME_CASE': 'properties',
    'HIER_RENAME_DELETE': 'delete',
    'HIER_RENAME_CLEAR': 'cancel',
    'HIER_RENAME_SAVE': 'checkmark',
    'HIER_RENAME_CANCEL': 'cancel',
    'HIER_RENAME_CONFIRM': 'checkmark',
    'HIER_RENAME_EDIT': 'properties',
    'HIER_SEARCH_DONE': 'checkmark',
    'HIER_SEARCH_NEXT': 'properties',
    'HIER_SEARCH_DELETE': 'delete',
    'XR_CURVE_AXIS_POS_X': 'transform_move',
    'XR_CURVE_AXIS_POS_Y': 'transform_move',
    'XR_CURVE_AXIS_POS_Z': 'transform_move',
    'XR_CURVE_AXIS_NEG_X': 'transform_move',
    'XR_CURVE_AXIS_NEG_Y': 'transform_move',
    'XR_CURVE_AXIS_NEG_Z': 'transform_move',
    'XR_LIGHT_KELVIN_2700': 'light_data',
    'XR_LIGHT_KELVIN_4000': 'light_data',
    'XR_LIGHT_KELVIN_6500': 'light_data',
    'STUDIO_RGB_R_UP': 'material',
    'STUDIO_RGB_R_DOWN': 'material',
    'STUDIO_RGB_G_UP': 'material',
    'STUDIO_RGB_G_DOWN': 'material',
    'STUDIO_RGB_B_UP': 'material',
    'STUDIO_RGB_B_DOWN': 'material',
    'STUDIO_HEX_CHAR_0': 'properties',
    'STUDIO_HEX_CHAR_1': 'properties',
    'STUDIO_HEX_CHAR_2': 'properties',
    'STUDIO_HEX_CHAR_3': 'properties',
    'STUDIO_HEX_CHAR_4': 'properties',
    'STUDIO_HEX_CHAR_5': 'properties',
    'STUDIO_HEX_CHAR_6': 'properties',
    'STUDIO_HEX_CHAR_7': 'properties',
    'STUDIO_HEX_CHAR_8': 'properties',
    'STUDIO_HEX_CHAR_9': 'properties',
    'STUDIO_HEX_CHAR_A': 'properties',
    'STUDIO_HEX_CHAR_B': 'properties',
    'STUDIO_HEX_CHAR_C': 'properties',
    'STUDIO_HEX_CHAR_D': 'properties',
    'STUDIO_HEX_CHAR_E': 'properties',
    'STUDIO_HEX_CHAR_F': 'properties',
    'HIER_CHAR_0': 'properties',
    'HIER_CHAR_1': 'properties',
    'HIER_CHAR_2': 'properties',
    'HIER_CHAR_3': 'properties',
    'HIER_CHAR_4': 'properties',
    'HIER_CHAR_5': 'properties',
    'HIER_CHAR_6': 'properties',
    'HIER_CHAR_7': 'properties',
    'HIER_CHAR_8': 'properties',
    'HIER_CHAR_9': 'properties',
    'HIER_CHAR_10': 'properties',
    'HIER_CHAR_11': 'properties',
    'HIER_CHAR_12': 'properties',
    'HIER_CHAR_13': 'properties',
    'HIER_CHAR_14': 'properties',
    'HIER_CHAR_15': 'properties',
    'HIER_CHAR_16': 'properties',
    'HIER_CHAR_17': 'properties',
    'HIER_CHAR_18': 'properties',
    'HIER_CHAR_19': 'properties',
    'HIER_CHAR_20': 'properties',
    'HIER_CHAR_21': 'properties',
    'HIER_CHAR_22': 'properties',
    'HIER_CHAR_23': 'properties',
    'HIER_CHAR_24': 'properties',
    'HIER_CHAR_25': 'properties',
    'HIER_CHAR_26': 'properties',

    # Main object/edit workflows.
    'MODE_MENU': 'object_datamode', 'MODE': 'object_datamode',
    'MODE_OBJECT': 'object_data', 'MODE_EDIT': 'mesh_data',
    'MODE_WEIGHT_PAINT': 'mod_vertex_weight', 'PARENT_MENU': 'mod_armature',
    'PARENT_AUTO': 'mod_armature', 'PARENT_EMPTY': 'mod_vertex_weight',
    'PARENT_ENVELOPE': 'mod_armature', 'PARENT_ARMATURE': 'armature_data',
    'PARENT_OBJECT': 'object_data', 'PARENT_CLEAR': 'delete',
    'SELECT': 'cursor', 'SELECT_VERT': 'mesh_data',
    'SELECT_EDGE': 'object_data', 'SELECT_FACE': 'mesh_cube',
    'MOVE': 'transform_move', 'MOVE_EDIT': 'transform_move',
    'SCALE': 'transform_scale', 'SCALE_EDIT': 'transform_scale',
    'ROTATE': 'transform_rotate', 'ADD_MENU': 'add',
    'ADD_CUBE': 'mesh_cube', 'ADD_SPHERE': 'mesh_uvsphere',
    'ADD_CYLINDER': 'mesh_cylinder', 'ADD_CONE': 'mesh_cone',
    'ADD_TORUS': 'mesh_torus', 'ADD_PLANE': 'mesh_plane',
    'DUPLICATE': 'duplicate', 'UNDO': 'undo', 'REDO': 'redo',
    'SAVE': 'save_as', 'STOP': 'cancel', 'BACK': 'undo',
    'LESS': 'transform_scale', 'MORE': 'transform_scale',
    'EDIT_MORE': 'properties', 'LOOP_CUT_MENU': 'mesh_data',
    'STEP_MENU': 'transform_scale',
    'LOOP_CUT_LESS': 'transform_scale', 'LOOP_CUT_MORE': 'transform_scale',
    'LOOP_POS_LEFT': 'transform_move', 'LOOP_POS_RIGHT': 'transform_move',
    'LOOP_CUT_APPLY': 'checkmark',
    # Modeling / mesh diagnostics.
    'EXTRUDE': 'extrude_region', 'BEVEL': 'bevel', 'INSET': 'inset_faces',
    'DELETE_GEOM': 'delete', 'DELETE_OBJECT': 'delete',
    'MERGE': 'mesh_data', 'SUBDIVIDE': 'mesh_cube',
    'RECALC': 'mesh_data', 'FLIP_NORMALS': 'mesh_data',
    'RIG_AUDIT': 'mesh_data',
    'RIG_SELECT_MESH': 'mesh_data',
    'ROTATE_EDIT': 'transform_rotate',
    'BONE_SCALE': 'transform_scale', 'BONE_ROTATE': 'transform_rotate',
    'BONE_IK_2': 'pose_hlt', 'BONE_IK_3': 'pose_hlt',
    'BONE_POSE_RESET_SELECTED': 'undo',
    'BONE_POSE_RESET_ALL': 'undo',
    'XR_POSE_SHOW_REST': 'armature_data',
    'XR_POSE_SHOW_POSE': 'pose_hlt',
    'WEIGHT_BRUSH': 'brush_data', 'WEIGHT_ERASE': 'delete',
    'WEIGHT_SAMPLE': 'brush_data', 'WEIGHT_PICK_BONE': 'armature_data',
    'WEIGHT_SMOOTH': 'brush_data',
    'WEIGHT_TUNE_MENU': 'brush_data',
    'WEIGHT_MIRROR_MENU': 'modifier',
    'WEIGHT_MIRROR_NEG_POS': 'modifier',
    'WEIGHT_MIRROR_POS_NEG': 'modifier',
    'WEIGHT_MIRROR_1MM': 'transform_scale',
    'WEIGHT_MIRROR_5MM': 'transform_scale',
    'WEIGHT_MIRROR_2CM': 'transform_scale',
    'WEIGHT_NORMALIZE_ALL': 'mod_vertex_weight',
    'WEIGHT_LIMIT_FOUR': 'mod_vertex_weight',
    'WEIGHT_INFLUENCE_AUDIT': 'mesh_data',
    'WEIGHT_PRECISION_MENU': 'mod_vertex_weight',
    'WEIGHT_USE_SAMPLE': 'brush_data', 'WEIGHT_EXACT': 'mod_vertex_weight',
    'WEIGHT_TARGET_ZERO': 'mod_vertex_weight',
    'WEIGHT_TARGET_HALF': 'mod_vertex_weight',
    'WEIGHT_TARGET_FULL': 'mod_vertex_weight',
    'WEIGHT_TARGET_DOWN': 'transform_move',
    'WEIGHT_TARGET_UP': 'transform_move',
    'WEIGHT_TARGET_CLEAR': 'undo',
    'XR_SLOT_MENU': 'mesh_data',
    'XR_SLOT_SAVE_A': 'save_as', 'XR_SLOT_SAVE_B': 'save_as',
    'XR_SLOT_SAVE_C': 'save_as',
    'XR_SLOT_LOAD_A': 'mesh_data', 'XR_SLOT_LOAD_B': 'mesh_data',
    'XR_SLOT_LOAD_C': 'mesh_data',
    'XR_SLOT_CLEAR_A': 'delete', 'XR_SLOT_CLEAR_B': 'delete',
    'XR_SLOT_CLEAR_C': 'delete', 'XR_SLOT_MODE': 'properties',
    'XR_PERSIST_MENU': 'mesh_data',
    'XR_PERSIST_SAVE_A': 'save_as',
    'XR_PERSIST_SAVE_B': 'save_as',
    'XR_PERSIST_SAVE_C': 'save_as',
    'XR_PERSIST_LOAD_A': 'mesh_data',
    'XR_PERSIST_LOAD_B': 'mesh_data',
    'XR_PERSIST_LOAD_C': 'mesh_data',
    'XR_PERSIST_CLEAR_A': 'delete',
    'XR_PERSIST_CLEAR_B': 'delete',
    'XR_PERSIST_CLEAR_C': 'delete',
    'XR_PERSIST_MODE': 'properties',
    'XR_SEL_SIMILAR_MENU': 'mesh_data',
    'XR_SEL_DIAGNOSTICS_MENU': 'mesh_data',
    'XR_SIM_VERT_VALENCE': 'mesh_data',
    'XR_SIM_EDGE_LENGTH': 'transform_scale',
    'XR_SIM_EDGE_SEAM': 'mesh_data',
    'XR_SIM_EDGE_SHARP': 'mesh_data',
    'XR_SIM_FACE_AREA': 'mesh_data',
    'XR_SIM_FACE_NORMAL': 'mesh_data',
    'XR_SIM_FACE_SIDES': 'mesh_data',
    'XR_SIM_FINE': 'properties',
    'XR_SIM_MEDIUM': 'properties',
    'XR_SIM_BROAD': 'properties',
    'XR_SIM_MODE': 'properties',
    'XR_SNAP_AXIS_MENU': 'transform_move',
    'XR_SNAP_AXIS_X': 'transform_move',
    'XR_SNAP_AXIS_Y': 'transform_move',
    'XR_SNAP_AXIS_Z': 'transform_move',
    'XR_SNAP_AXIS_CURSOR': 'properties',
    'XR_SNAP_AXIS_OBJECT': 'properties',
    'XR_SNAP_AXIS_WORLD': 'properties',
    'XR_SNAP_AXIS_ACTIVE': 'mesh_data',
    'XR_NUMERIC_MOVE_MENU': 'transform_move',
    'XR_NUMERIC_MOVE_DIGITS': 'properties',
    'XR_NUMERIC_MOVE_SPACE': 'transform_move',
    'XR_NUMERIC_MOVE_SIGN': 'properties',
    'XR_NUMERIC_MOVE_APPLY': 'checkmark',
    'XR_NUMERIC_MOVE_DELETE': 'delete',
    'XR_NUMERIC_MOVE_CLEAR': 'delete',
    'XR_NUMERIC_MOVE_DONE': 'checkmark',
    'XR_NUMERIC_MOVE_DECIMAL': 'properties',
    'XR_NUMERIC_MOVE_AXIS_X': 'transform_move',
    'XR_NUMERIC_MOVE_AXIS_Y': 'transform_move',
    'XR_NUMERIC_MOVE_AXIS_Z': 'transform_move',
    'XR_SNAP_AXIS_LOCAL': 'properties',
    'XR_SNAP_AXIS_GLOBAL': 'properties',
    'XR_SURFACE_MENU': 'transform_move',
    'XR_SURFACE_PLACE': 'transform_move',
    'XR_SURFACE_ALIGN': 'transform_rotate',
    'XR_SURFACE_OFFSET_DOWN': 'transform_move',
    'XR_SURFACE_OFFSET_UP': 'transform_move',
    'XR_MEASURE_MENU': 'transform_move',
    'XR_MEASURE_CAPTURE': 'cursor',
    'XR_MEASURE_SPACE': 'transform_rotate',
    'XR_MEASURE_CLEAR': 'undo',
    'XR_SHAPE_MENU': 'mesh_data',
    'XR_SHAPE_PREVIOUS': 'mesh_data', 'XR_SHAPE_NEXT': 'mesh_data',
    'XR_SHAPE_VALUE_ZERO': 'mesh_data', 'XR_SHAPE_VALUE_HALF': 'mesh_data',
    'XR_SHAPE_VALUE_ONE': 'mesh_data',
    'XR_SHAPE_VALUE_DOWN': 'transform_scale', 'XR_SHAPE_VALUE_UP': 'transform_scale',
    'XR_SHAPE_VALUE_FINE_DOWN': 'transform_scale',
    'XR_SHAPE_VALUE_FINE_UP': 'transform_scale',
    'XR_SHAPE_MUTE': 'properties',
    'XR_SHAPE_RENAME_MENU': 'properties',
    'XR_SHAPE_RENAME_SAVE': 'checkmark',
    'XR_SHAPE_RENAME_CANCEL': 'cancel',
    'XR_SHAPE_RENAME_DELETE': 'delete',
    'XR_SHAPE_RENAME_CLEAR': 'delete',
    'XR_SHAPE_RENAME_NEXT': 'redo',
    'XR_SHAPE_RENAME_CASE': 'properties',
    'XR_SHAPE_MANAGE_MENU': 'mesh_data',
    'XR_SHAPE_CREATE_BASIS': 'mesh_data',
    'XR_SHAPE_CREATE_KEY': 'mesh_data',
    'XR_SHAPE_DUPLICATE': 'duplicate',
    'XR_SHAPE_CREATE_CONFIRM': 'checkmark',
    'XR_SHAPE_CREATE_CANCEL': 'cancel',
    'XR_SHAPE_DEFORM_MENU': 'mesh_data',
    'XR_SHAPE_RESET': 'undo',
    'XR_SHAPE_MIRROR_NEG_POS': 'modifier',
    'XR_SHAPE_MIRROR_POS_NEG': 'modifier',
    'XR_SHAPE_TOL_1MM': 'transform_scale',
    'XR_SHAPE_TOL_5MM': 'transform_scale',
    'XR_SHAPE_TOL_2CM': 'transform_scale',
    'XR_SHAPE_KEYFRAMES_MENU': 'mesh_data',
    'XR_SHAPE_KEY_CURRENT': 'mesh_data',
    'XR_SHAPE_KEY_0': 'mesh_data',
    'XR_SHAPE_KEY_HALF': 'mesh_data',
    'XR_SHAPE_KEY_1': 'mesh_data',
    'XR_SHAPE_KEY_INFO': 'properties',
    'XR_ANIM_OBJECT_MENU': 'properties', 'XR_ANIM_POSE_MENU': 'pose_hlt',
    'XR_ANIM_KEY_STATUS': 'properties',
    'XR_ANIM_KEY_LOC_X': 'transform_move',
    'XR_ANIM_KEY_LOC_Y': 'transform_move',
    'XR_ANIM_KEY_LOC_Z': 'transform_move',
    'XR_ANIM_KEY_ROT_X': 'transform_rotate',
    'XR_ANIM_KEY_ROT_Y': 'transform_rotate',
    'XR_ANIM_KEY_ROT_Z': 'transform_rotate',
    'XR_ANIM_KEY_SCALE_X': 'transform_scale',
    'XR_ANIM_KEY_SCALE_Y': 'transform_scale',
    'XR_ANIM_KEY_SCALE_Z': 'transform_scale',
    'XR_INTERP_SELECT_MENU': 'properties',
    'XR_INTERP_SHAPE_MENU': 'mesh_data',
    'XR_INTERP_CONSTANT': 'properties',
    'XR_INTERP_LINEAR': 'properties',
    'XR_INTERP_BEZIER': 'properties',
    'XR_KEY_DELETE_MENU': 'delete',
    'XR_KEY_DELETE_CONFIRM': 'delete',
    'XR_KEY_DELETE_CANCEL': 'cancel',
    'XR_ANIM_KEY_PREVIOUS': 'undo',
    'XR_ANIM_KEY_NEXT': 'redo',
    'XR_SHAPE_KEY_PREVIOUS': 'undo',
    'XR_SHAPE_KEY_NEXT': 'redo',
    'XR_INTERP_PICK_LOC_X': 'transform_move',
    'XR_INTERP_PICK_LOC_Y': 'transform_move',
    'XR_INTERP_PICK_LOC_Z': 'transform_move',
    'XR_INTERP_PICK_ROT_X': 'transform_rotate',
    'XR_INTERP_PICK_ROT_Y': 'transform_rotate',
    'XR_INTERP_PICK_ROT_Z': 'transform_rotate',
    'XR_INTERP_PICK_SCALE_X': 'transform_scale',
    'XR_INTERP_PICK_SCALE_Y': 'transform_scale',
    'XR_INTERP_PICK_SCALE_Z': 'transform_scale',
    'XR_TIME_MENU': 'properties',
    'XR_TIME_PREV': 'undo', 'XR_TIME_PREV_10': 'undo',
    'XR_TIME_NEXT': 'redo', 'XR_TIME_NEXT_10': 'redo',
    'XR_TIME_START': 'undo', 'XR_TIME_END': 'redo',
    'XR_TIME_FRAME_ZERO': 'properties', 'XR_TIME_FRAME_24': 'properties',
    'XR_MARKER_MENU': 'properties',
    'XR_MARKER_ADD': 'add', 'XR_MARKER_REMOVE': 'delete',
    'XR_MARKER_PREVIOUS': 'undo', 'XR_MARKER_NEXT': 'redo',
    'XR_TIME_PLAY_PAUSE': 'properties', 'XR_TIME_REVERSE': 'undo',
    'XR_TIME_RANGE_MENU': 'properties', 'XR_TIME_QUICK_MENU': 'properties',
    'XR_TIME_SET_START': 'undo', 'XR_TIME_SET_END': 'redo',
    'XR_TIME_START_MINUS_10': 'undo', 'XR_TIME_START_PLUS_10': 'redo',
    'XR_TIME_END_MINUS_10': 'undo', 'XR_TIME_END_PLUS_10': 'redo',
    'XR_TIME_START_MINUS_1': 'undo', 'XR_TIME_START_PLUS_1': 'redo',
    'XR_TIME_END_MINUS_1': 'undo', 'XR_TIME_END_PLUS_1': 'redo',
    'XR_MEASURE_X_POS': 'transform_move', 'XR_MEASURE_X_NEG': 'transform_move',
    'XR_MEASURE_Y_POS': 'transform_move', 'XR_MEASURE_Y_NEG': 'transform_move',
    'XR_MEASURE_Z_POS': 'transform_move', 'XR_MEASURE_Z_NEG': 'transform_move',
    'CREATOR_MENU': 'properties',
    'FOCUS_MENU': 'properties', 'FOCUS_ISOLATE': 'object_data',
    'FOCUS_RESTORE': 'undo', 'FOCUS_XRAY': 'mesh_data',
    'FOCUS_PICK': 'cursor', 'FOCUS_STATS': 'mesh_data',
    'FOCUS_INPUT': 'properties',
    'WEIGHT_GROUP_PREV': 'mod_vertex_weight', 'WEIGHT_GROUP_NEXT': 'mod_vertex_weight',
    'WEIGHT_STRENGTH_DOWN': 'mod_vertex_weight', 'WEIGHT_STRENGTH_UP': 'mod_vertex_weight',
    'WEIGHT_RADIUS_DOWN': 'transform_scale', 'WEIGHT_RADIUS_UP': 'transform_scale',
    'RIG_EXIT_PAINT': 'checkmark', 'RIG_EXIT_POSE': 'checkmark',
    # v0.7.6 armature selection / native Blender bone-edit categories.
    'RIG_SELECT_ARMATURE': 'armature_data',
    'RIG_EDIT_TOGGLE': 'object_datamode',
    'BONE_SELECT': 'cursor',
    'BONE_MOVE': 'transform_move',
    'BONE_MOVE_HEAD': 'transform_move',
    'BONE_MOVE_TAIL': 'transform_move',
    'BONE_SELECT_MENU': 'cursor',
    'BONE_EDIT_MENU': 'properties',
    'BONE_OPERATIONS_MORE_MENU': 'properties',
    'BONE_SETTINGS_MENU': 'properties',
    'BONE_SEL_ALL': 'cursor', 'BONE_SEL_NONE': 'cancel',
    'BONE_SEL_INVERT': 'cursor', 'BONE_SEL_PARENT': 'bone_data',
    'BONE_SEL_CHILD': 'bone_data', 'BONE_SEL_LINKED': 'bone_data',
    'BONE_SEL_MIRROR': 'mod_armature',
    'BONE_HIDE': 'cancel', 'BONE_HIDE_OTHER': 'cancel',
    'BONE_REVEAL': 'checkmark',
    'BONE_SUBDIVIDE': 'mesh_data', 'BONE_SYMMETRIZE': 'mod_armature',
    'BONE_FLIP_DIRECTION': 'transform_rotate',
    'BONE_DISSOLVE': 'delete', 'BONE_SPLIT': 'mesh_data',
    'BONE_SEPARATE': 'object_data', 'BONE_PARENT': 'bone_data',
    'BONE_CLEAR_PARENT': 'bone_data', 'BONE_RECALC_ROLL': 'transform_rotate',
    'BONE_FILL': 'add', 'BONE_AUTO_NAMES': 'properties',
    'BONE_FLIP_NAMES': 'properties',
    'BONE_DELETE': 'delete', 'BONE_DUPLICATE': 'duplicate',
    'BONE_EXTRUDE': 'extrude_region', 'BONE_CONNECT': 'bone_data',
    'BONE_DEFORM': 'mod_vertex_weight', 'BONE_LOCK': 'preferences',
    'BONE_ROLL_UP': 'transform_rotate', 'BONE_ROLL_DOWN': 'transform_rotate',

    # Armature and weights have dedicated Blender symbols, not a generic tool icon.
    'RIG_MENU': 'armature_data', 'RIG_CREATE': 'armature_data',
    'RIG_ADD_BONE': 'bone_data', 'RIG_BIND_EMPTY': 'mod_armature',
    'RIG_BIND': 'mod_armature', 'RIG_WEIGHT': 'mod_vertex_weight',
    'RIG_CLEAN': 'mod_vertex_weight', 'RIG_POSE': 'pose_hlt',
    # Materials, shader, image and texture operations.
    'MATERIAL_MENU': 'node_material', 'MATERIALS': 'node_material',
    'MAT_PROPS': 'properties', 'MAT_SLOTS': 'object_data',
    'MAT_TEXTURES': 'image_data', 'MAT_PREVIEW': 'image',
    'MAT_NEW': 'node_material', 'MAT_DUP': 'duplicate',
    'MAT_DELETE': 'delete', 'MAT_RENAME_AUTO': 'properties',
    'MAT_METAL_DOWN': 'node_material', 'MAT_METAL_UP': 'node_material',
    'MAT_ROUGH_DOWN': 'node_material', 'MAT_ROUGH_UP': 'node_material',
    'MAT_ALPHA_DOWN': 'node_material', 'MAT_ALPHA_UP': 'node_material',
    'MAT_EMIT_DOWN': 'node_material', 'MAT_EMIT_UP': 'node_material',
    'MAT_SYNC': 'node_material', 'SLOT_PREV': 'object_data',
    'SLOT_NEXT': 'object_data', 'SLOT_ADD': 'add',
    'SLOT_REMOVE': 'delete', 'SLOT_ASSIGN': 'object_data',
    'SLOT_SELECT_FACES': 'mesh_cube',
    'IMG_PREV': 'image_data', 'IMG_NEXT': 'image_data',
    'IMG_APPLY': 'checkmark', 'IMG_CLEAR': 'delete',
    'IMG_CHECKER': 'image', 'IMG_DIRECTION': 'image',
    'IMG_GRID': 'image', 'COLOR_MENU': 'node_material',
    'COLOR_ADJUST_MENU': 'brush_data', 'COLOR_PICK': 'brush_data',
    'COLOR_APPLY': 'checkmark', 'COLOR_PALETTE': 'brush_data',
    'COLOR_RED': 'brush_data', 'COLOR_ORANGE': 'brush_data',
    'COLOR_YELLOW': 'brush_data', 'COLOR_GREEN': 'brush_data',
    'COLOR_CYAN': 'brush_data', 'COLOR_BLUE': 'brush_data',
    'COLOR_PURPLE': 'brush_data', 'COLOR_PINK': 'brush_data',
    'COLOR_WHITE': 'brush_data', 'COLOR_BLACK': 'brush_data',
    'PANEL': None,
    # UV operations and transform controls.
    'UV_MENU': 'uv', 'UV_UNWRAP': 'uv', 'UV_SMART': 'uv',
    'UV_CUBE': 'uv', 'UV_PLANAR': 'uv', 'UV_MARK_SEAM': 'uv',
    'UV_CLEAR_SEAM': 'uv', 'UV_TRANSFORM_MENU': 'uv',
    'UV_PACK': 'uv', 'UV_RESET': 'uv', 'UV_PREVIEW': 'image',
    'UV_U_DOWN': 'transform_move', 'UV_U_UP': 'transform_move',
    'UV_V_DOWN': 'transform_move', 'UV_V_UP': 'transform_move',
    'UV_ROT_DOWN': 'transform_rotate', 'UV_ROT_UP': 'transform_rotate',
    'UV_SCALE_DOWN': 'transform_scale', 'UV_SCALE_UP': 'transform_scale',
    # View/travel and other utility actions.
    'NAV_MENU': 'view_camera', 'FLY_TOGGLE': 'view_camera',
    'TURBO': 'preferences', 'SLOWER': 'transform_scale',
    'FASTER': 'transform_scale', 'TURN_TOGGLE': 'transform_rotate',
    'RESET': 'view_camera',
    # Advanced object, geometry and modifier tools added in v0.7.1.
    'SCENE_MENU': 'object_data',
    'COLOR_STUDIO_MENU': 'node_material',
    'STUDIO_HSV': 'brush_data', 'STUDIO_READ': 'node_material',
    'STUDIO_PICK': 'brush_data', 'STUDIO_LOCAL': 'node_material',
    'STUDIO_SHARED': 'node_material', 'STUDIO_HEX_LOAD': 'brush_data',
    'STUDIO_SWATCHES': 'brush_data',
    'STUDIO_HUE_SLIDER': 'brush_data',
    'STUDIO_SAT_SLIDER': 'brush_data',
    'STUDIO_VAL_SLIDER': 'brush_data',
    'STUDIO_SAVE_0': 'checkmark', 'STUDIO_SAVE_1': 'checkmark',
    'STUDIO_SAVE_2': 'checkmark', 'STUDIO_SAVE_3': 'checkmark',
    'STUDIO_LOAD_0': 'brush_data', 'STUDIO_LOAD_1': 'brush_data',
    'STUDIO_LOAD_2': 'brush_data', 'STUDIO_LOAD_3': 'brush_data',
    'HIER_BACK': 'undo', 'HIER_UP': 'undo',
    'HIER_NEXT': 'redo', 'HIER_PREV': 'undo',
    'HIER_REFRESH': 'preferences',
    'HIER_SELECT': 'object_data', 'HIER_MULTI': 'object_data',
    'HIER_VISIBILITY': 'view_camera', 'HIER_LOCK': 'preferences',
    'HIER_ROW_0': 'object_data', 'HIER_ROW_1': 'object_data',
    'HIER_ROW_2': 'object_data', 'HIER_ROW_3': 'object_data',
    'HIER_ROW_4': 'object_data', 'HIER_ROW_5': 'object_data',
    'HIER_ROW_6': 'object_data',
    'OBJECT_ADVANCED': 'object_data', 'GEOMETRY_ADVANCED': 'mesh_data',
    'OBJ_DUPLICATE': 'duplicate', 'OBJ_SNAP': 'transform_move',
    'OBJ_RESET_ROT': 'transform_rotate',
    'LAYOUT_MENU': 'object_data',
    'LAYOUT_ALIGN_X': 'transform_move', 'LAYOUT_ALIGN_Y': 'transform_move',
    'LAYOUT_ALIGN_Z': 'transform_move',
    'LAYOUT_DISTRIBUTE_X': 'transform_scale', 'LAYOUT_DISTRIBUTE_Y': 'transform_scale',
    'LAYOUT_DISTRIBUTE_Z': 'transform_scale',
    'ROT_X_POS': 'transform_rotate', 'ROT_X_NEG': 'transform_rotate',
    'ROT_Y_POS': 'transform_rotate', 'ROT_Y_NEG': 'transform_rotate',
    'ROT_Z_POS': 'transform_rotate', 'ROT_Z_NEG': 'transform_rotate',
    'GEO_DISSOLVE_VERT': 'delete', 'GEO_DISSOLVE_EDGE': 'delete',
    'GEO_FILL': 'add', 'GEO_BRIDGE': 'mesh_data', 'GEO_RECALC': 'mesh_data',
    'XR_PAINT_MENU': 'brush_data',
    'XR_PAINT_NEW': 'add',
    'XR_PAINT_NEXT': 'redo',
    'XR_PAINT_BRUSH': 'brush_data',
    'XR_PAINT_ERASE': 'delete',
    'XR_PAINT_RADIUS_DOWN': 'transform_scale',
    'XR_PAINT_RADIUS_UP': 'transform_scale',
    'XR_PAINT_OPACITY_DOWN': 'transform_scale',
    'XR_PAINT_OPACITY_UP': 'transform_scale',
    'XR_PAINT_MIRROR_U': 'modifier',
    'XR_PAINT_FILL': 'brush_data',
    'XR_PAINT_RES_MENU': 'properties',
    'XR_PAINT_RES_256': 'image',
    'XR_PAINT_RES_512': 'image',
    'XR_PAINT_RES_1024': 'image',
    'XR_PAINT_CLEAR': 'delete',
    'XR_PAINT_SAVE': 'checkmark',
    'XR_JOIN_MENU': 'modifier',
    'XR_JOIN_JOIN': 'modifier',
    'XR_JOIN_COPY': 'add',
    'XR_JOIN_RESTORE': 'undo',
    'XR_JOIN_LOOSE': 'modifier',
    'XR_JOIN_MATERIAL': 'modifier',
    'XR_BOOL_MENU': 'modifier',
    'XR_BOOL_DIFFERENCE': 'modifier',
    'XR_BOOL_UNION': 'modifier',
    'XR_BOOL_INTERSECT': 'modifier',
    'XR_BOOL_TOGGLE': 'checkmark',
    'XR_BOOL_APPLY': 'checkmark',
    'XR_BOOL_REMOVE': 'delete',
    'XR_ASSEMBLY_MENU': 'object_data',
    'XR_ASSEMBLY_PARENT': 'modifier',
    'XR_ASSEMBLY_EMPTY': 'add',
    'XR_ASSEMBLY_EMPTY_ONLY': 'add',
    'XR_ASSEMBLY_CLEAR': 'delete',
    'XR_ASSEMBLY_PARENT_SELECT': 'object_data',
    'XR_ASSEMBLY_CHILDREN_SELECT': 'object_data',
    'MODIFIER_MENU': 'modifier',
    'XR_WORLD_MENU': 'properties', 'XR_WORLD_NEW': 'add',
    'XR_WORLD_NODES': 'node_material',
    'XR_WORLD_POWER_DOWN': 'transform_scale',
    'XR_WORLD_POWER_UP': 'transform_scale',
    'XR_WORLD_COLOR_MENU': 'brush_data',
    'XR_WORLD_FOG_MENU': 'modifier',
    'XR_WORLD_COLOR_PICK': 'brush_data',
    'XR_WORLD_COLOR_WARM': 'brush_data',
    'XR_WORLD_COLOR_COOL': 'brush_data',
    'XR_WORLD_COLOR_DUSK': 'brush_data',
    'XR_WORLD_COLOR_DARK': 'brush_data',
    'XR_WORLD_COLOR_WHITE': 'brush_data',
    'XR_FOG_ADD': 'add',
    'XR_FOG_DENSITY_DOWN': 'transform_scale',
    'XR_FOG_DENSITY_UP': 'transform_scale',
    'XR_FOG_TOGGLE': 'checkmark',
    'XR_FOG_COLOR_PICK': 'brush_data',
    'XR_FOG_SCATTER_DOWN': 'transform_scale',
    'XR_FOG_SCATTER_UP': 'transform_scale',
    'XR_FOG_REMOVE': 'delete',
    'XR_LIGHT_MENU': 'object_data',
    'XR_LIGHT_NEW_POINT': 'add', 'XR_LIGHT_NEW_SPOT': 'add',
    'XR_LIGHT_NEW_AREA': 'add', 'XR_LIGHT_NEW_SUN': 'add',
    'XR_LIGHT_OPEN_ACTIVE': 'object_data',
    'XR_LIGHT_MOVE': 'transform_move', 'XR_LIGHT_AIM': 'transform_rotate',
    'XR_LIGHT_POWER_DOWN': 'transform_scale', 'XR_LIGHT_POWER_UP': 'transform_scale',
    'XR_LIGHT_COLOR_MENU': 'brush_data', 'XR_LIGHT_SHAPE_MENU': 'modifier',
    'XR_LIGHT_PRESET_MENU': 'properties', 'XR_LIGHT_COLOR_PICKER': 'brush_data',
    'XR_LIGHT_COLOR_WHITE': 'brush_data', 'XR_LIGHT_COLOR_WARM': 'brush_data',
    'XR_LIGHT_COLOR_COOL': 'brush_data', 'XR_LIGHT_COLOR_RED': 'brush_data',
    'XR_LIGHT_COLOR_GREEN': 'brush_data', 'XR_LIGHT_COLOR_BLUE': 'brush_data',
    'XR_LIGHT_RADIUS_DOWN': 'transform_scale', 'XR_LIGHT_RADIUS_UP': 'transform_scale',
    'XR_LIGHT_CONE_DOWN': 'transform_scale', 'XR_LIGHT_CONE_UP': 'transform_scale',
    'XR_LIGHT_BLEND_DOWN': 'transform_scale', 'XR_LIGHT_BLEND_UP': 'transform_scale',
    'XR_LIGHT_WIDTH_DOWN': 'transform_scale', 'XR_LIGHT_WIDTH_UP': 'transform_scale',
    'XR_LIGHT_HEIGHT_DOWN': 'transform_scale', 'XR_LIGHT_HEIGHT_UP': 'transform_scale',
    'XR_LIGHT_SQUARE': 'modifier', 'XR_LIGHT_RECTANGLE': 'modifier',
    'XR_LIGHT_ANGLE_DOWN': 'transform_rotate', 'XR_LIGHT_ANGLE_UP': 'transform_rotate',
    'XR_LIGHT_PRESET_CANDLE': 'brush_data', 'XR_LIGHT_PRESET_TORCH': 'brush_data',
    'XR_LIGHT_PRESET_MOON': 'brush_data', 'XR_LIGHT_PRESET_NEON': 'brush_data',
    'XR_LIGHT_PRESET_HORROR': 'brush_data',

    'CURVE_MENU': 'object_data',
    'CURVE_NEW': 'add', 'CURVE_PREV': 'undo', 'CURVE_NEXT': 'redo',
    'CURVE_ADD_POINT': 'add', 'CURVE_MOVE_POINT': 'transform_move',
    'CURVE_DEL_POINT': 'delete', 'CURVE_CYCLIC': 'modifier',
    'CURVE_HANDLE_MENU': 'modifier', 'CURVE_DISPLAY_MENU': 'properties',
    'CURVE_HANDLE_TYPE_AUTO': 'modifier',
    'CURVE_HANDLE_TYPE_ALIGNED': 'modifier',
    'CURVE_HANDLE_TYPE_FREE': 'modifier',
    'CURVE_HANDLE_TYPE_VECTOR': 'modifier',
    'CURVE_HANDLE_LEFT': 'transform_move',
    'CURVE_HANDLE_RIGHT': 'transform_move',
    'CURVE_BEVEL_DOWN': 'transform_scale',
    'CURVE_BEVEL_UP': 'transform_scale',
    'CURVE_RES_DOWN': 'transform_scale',
    'CURVE_RES_UP': 'transform_scale',
    'CURVE_BEVEL_RES_DOWN': 'transform_scale',
    'CURVE_BEVEL_RES_UP': 'transform_scale',

    'MOD_MIRROR_EDIT_MENU': 'modifier', 'MOD_ARRAY_EDIT_MENU': 'modifier',
    'XR_MIRROR_NEW': 'add', 'XR_MIRROR_NEXT': 'redo',
    'XR_MIRROR_X': 'modifier', 'XR_MIRROR_Y': 'modifier',
    'XR_MIRROR_Z': 'modifier', 'XR_MIRROR_CLIP': 'checkmark',
    'XR_MIRROR_MERGE': 'modifier',
    'XR_MIRROR_THRESHOLD_DOWN': 'transform_scale',
    'XR_MIRROR_THRESHOLD_UP': 'transform_scale',
    'XR_MIRROR_TARGET': 'object_data',
    'XR_MIRROR_TARGET_CLEAR': 'delete',
    'XR_ARRAY_NEW': 'add', 'XR_ARRAY_NEXT': 'redo',
    'XR_ARRAY_COUNT_DOWN': 'transform_scale',
    'XR_ARRAY_COUNT_UP': 'transform_scale',
    'XR_ARRAY_X_DOWN': 'transform_move', 'XR_ARRAY_X_UP': 'transform_move',
    'XR_ARRAY_Y_DOWN': 'transform_move', 'XR_ARRAY_Y_UP': 'transform_move',
    'XR_ARRAY_Z_DOWN': 'transform_move', 'XR_ARRAY_Z_UP': 'transform_move',
    'XR_ARRAY_MODES_MENU': 'modifier',
    'XR_ARRAY_MODE_RELATIVE': 'modifier',
    'XR_ARRAY_MODE_CONSTANT': 'modifier',
    'XR_ARRAY_MODE_OBJECT': 'object_data',
    'XR_ARRAY_TARGET_CLEAR': 'delete',

    'MOD_MIRROR_X': 'modifier', 'MOD_MIRROR_Y': 'modifier',
    'MOD_MIRROR_Z': 'modifier', 'MOD_ARRAY': 'modifier',
    'MOD_SOLIDIFY': 'modifier', 'MOD_COUNT_UP': 'add',
    'MOD_COUNT_DOWN': 'delete', 'MOD_THICK_UP': 'transform_scale',
    'MOD_THICK_DOWN': 'transform_scale', 'MOD_TOGGLE': 'modifier',
    'MOD_REMOVE': 'delete',
    'FOCUS_COLLECTION': 'object_data',
    **{'XR_NUMERIC_MOVE_' + digit: 'properties' for digit in '0123456789'},
}
_IMAGE_SHADER = None


def _draw_icon_texture(texture, corners):
    """Draw one transparent icon texture on a world-space quad."""
    global _IMAGE_SHADER
    if _IMAGE_SHADER is None:
        _IMAGE_SHADER = gpu.shader.from_builtin('IMAGE')
    batch = batch_for_shader(
        _IMAGE_SHADER, 'TRI_FAN',
        {'pos': corners, 'texCoord': ((0, 0), (1, 0), (1, 1), (0, 1))},
    )
    _IMAGE_SHADER.bind()
    _IMAGE_SHADER.uniform_sampler('image', texture)
    batch.draw(_IMAGE_SHADER)

FONT = {
'A':['01110','10001','10001','11111','10001','10001','10001'],
'B':['11110','10001','10001','11110','10001','10001','11110'],
'C':['01111','10000','10000','10000','10000','10000','01111'],
'D':['11110','10001','10001','10001','10001','10001','11110'],
'E':['11111','10000','10000','11110','10000','10000','11111'],
'F':['11111','10000','10000','11110','10000','10000','10000'],
'G':['01111','10000','10000','10111','10001','10001','01111'],
'H':['10001','10001','10001','11111','10001','10001','10001'],
'I':['11111','00100','00100','00100','00100','00100','11111'],
'J':['00111','00010','00010','00010','10010','10010','01100'],
'K':['10001','10010','10100','11000','10100','10010','10001'],
'L':['10000','10000','10000','10000','10000','10000','11111'],
'M':['10001','11011','10101','10101','10001','10001','10001'],
'N':['10001','11001','10101','10011','10001','10001','10001'],
'O':['01110','10001','10001','10001','10001','10001','01110'],
'P':['11110','10001','10001','11110','10000','10000','10000'],
'Q':['01110','10001','10001','10001','10101','10010','01101'],
'R':['11110','10001','10001','11110','10100','10010','10001'],
'S':['01111','10000','10000','01110','00001','00001','11110'],
'T':['11111','00100','00100','00100','00100','00100','00100'],
'U':['10001','10001','10001','10001','10001','10001','01110'],
'V':['10001','10001','10001','10001','10001','01010','00100'],
'W':['10001','10001','10001','10101','10101','10101','01010'],
'X':['10001','10001','01010','00100','01010','10001','10001'],
'Y':['10001','10001','01010','00100','00100','00100','00100'],
'Z':['11111','00001','00010','00100','01000','10000','11111'],
'0':['01110','10001','10011','10101','11001','10001','01110'],
'1':['00100','01100','00100','00100','00100','00100','01110'],
'2':['01110','10001','00001','00010','00100','01000','11111'],
'3':['11110','00001','00001','01110','00001','00001','11110'],
'4':['00010','00110','01010','10010','11111','00010','00010'],
'5':['11111','10000','10000','11110','00001','00001','11110'],
'6':['01110','10000','10000','11110','10001','10001','01110'],
'7':['11111','00001','00010','00100','01000','01000','01000'],
'8':['01110','10001','10001','01110','10001','10001','01110'],
'9':['01110','10001','10001','01111','00001','00001','01110'],
'.':['00000','00000','00000','00000','00000','00100','00100'],
'-':['00000','00000','00000','11111','00000','00000','00000'],
':':['00000','00100','00100','00000','00100','00100','00000'],
'/':['00001','00001','00010','00100','01000','10000','10000'],
'+':['00000','00100','00100','11111','00100','00100','00000'],
' ':['00000']*7,
}


def rectangle_points(x, y, w, h):
    return [(x,y),(x+w,y),(x+w,y+h),(x,y),(x+w,y+h),(x,y+h)]


def button_rect(index):
    col, row = index % 2, index // 2
    return (-0.207 + col * 0.211, 0.117 - row * 0.052, 0.198, 0.045)


class Menu:
    def __init__(self):
        self.center = Vector()
        self.right = Vector((1, 0, 0))
        self.up = Vector((0, 0, 1))
        self.normal = Vector((0, -1, 0))
        self.scale = 1.0
        self.visible = True
        self.ready = False
        self.page = 'TOOLS'

    @property
    def page(self):
        return self._page

    @page.setter
    def page(self, value):
        if value != getattr(self, '_page', None):
            self.chunk = 0
        self._page = value

    @property
    def buttons(self):
        """Every button on the page; the radial menu paginates this itself."""
        return menus.buttons(self.page)

    @property
    def cells(self):
        """The buttons currently shown on the classic 12-cell wrist menu."""
        return menus.cells(self.page, self.chunk)

    def position(self, hand, viewer, scale):
        self.scale = max(scale, 1e-6)
        self.center = hand + Vector((0, 0, 0.25)) * self.scale
        normal = viewer - self.center
        if normal.length < 1e-6:
            self.ready = False
            return
        self.normal = normal.normalized()
        right = Vector((0, 0, 1)).cross(self.normal)
        if right.length < 1e-6:
            right = Vector((1, 0, 0))
        self.right = right.normalized()
        self.up = self.normal.cross(self.right).normalized()
        self.ready = True

    def world(self, x, y, depth=0):
        return self.center + (self.right*x + self.up*y + self.normal*depth)*self.scale

    def hit(self, origin, direction):
        if not self.visible or not self.ready:
            return None, None
        denom = direction.dot(self.normal)
        if abs(denom) < 1e-7:
            return None, None
        t = (self.center-origin).dot(self.normal)/denom
        if t <= 0:
            return None, None
        pos = origin + direction*t
        local = (pos-self.center)/self.scale
        x, y = local.dot(self.right), local.dot(self.up)
        if not (-0.222 <= x <= 0.222 and -0.34 <= y <= 0.23):
            return None, None
        for i, (_, action) in enumerate(self.cells):
            bx, by, w, h = button_rect(i)
            if bx <= x <= bx+w and by <= y <= by+h:
                return action, pos
        return 'PANEL', pos

    def draw(self, shader, tool, hover, step, status, settings=None, selection='', select_mode='FACE'):
        if not self.ready or not self.visible:
            return
        def rect(x,y,w,h,color,depth=0):
            draw_batch(shader, 'TRIS', [self.world(px,py,depth)
                       for px,py in rectangle_points(x,y,w,h)], color)
        def text(label,x,y,pixel=0.0030):
            points=[]
            for i,char in enumerate(label.upper()):
                for row,line in enumerate(FONT.get(char,FONT[' '])):
                    for col,value in enumerate(line):
                        if value == '1':
                            for px,py in rectangle_points(x+i*6*pixel+col*pixel,
                                                         y-row*pixel,pixel*0.86,pixel*0.86):
                                points.append(self.world(px,py,0.0015))
            if points:
                draw_batch(shader,'TRIS',points,(0.88,0.95,1,1))
        rect(-0.225,-0.34,0.45,0.57,(0.015,0.025,0.04,0.98))
        rect(-0.225,0.166,0.45,0.064,(0.025,0.13,0.17,1),0.0003)
        text('MESH XR / '+menus.title(self.page),-0.207,0.208,0.00275)
        if settings and self.page=='TRAVEL':
            summary=('FLY ' if settings.fly_mode else 'WALK ')+format(settings.move_speed,'.1f')+' / '+settings.turn_mode
        elif settings and self.page in {'MATERIALS','MATERIAL_ADJUST'}:
            color=tuple(float(v) for v in settings.object_color[:4])
            rect(-0.174,0.139,0.055,0.020,color,0.0005)
            summary=materials.color_summary(color)
        elif self.page in {'EDIT','EDIT_MORE'}:
            display_tool={'MOVE_FACE':'MOVE SELECTED','SCALE_FACE':'SCALE SELECTED'}.get(tool,tool.replace('_',' '))
            summary=select_mode+' / '+display_tool+' / '+format(step,'.3f')
        else:
            summary=tool.replace('_',' ')+' / STEP '+format(step,'.3f')
        text(summary,-0.108 if settings and self.page in {'MATERIALS','MATERIAL_ADJUST'} else -0.177,
             0.153,0.0024 if settings and self.page in {'MATERIALS','MATERIAL_ADJUST'} else 0.00265)
        mode_actions={'SELECT_VERT':'VERT','SELECT_EDGE':'EDGE','SELECT_FACE':'FACE'}
        tool_actions={'MOVE_FACE':'MOVE_EDIT','SCALE_FACE':'SCALE_EDIT'}
        for i,(label,action) in enumerate(self.cells):
            bx,by,w,h=button_rect(i)
            color=materials.PRESET_COLORS.get(action,(0.06,0.12,0.18,1))
            selected = (action==tool or action==tool_actions.get(tool) or
                        mode_actions.get(action)==select_mode or (settings and (
                (action=='TURBO' and settings.fast_flight) or
                (action=='FLY_TOGGLE' and settings.fly_mode))))
            if selected:
                color=(0.025,0.35,0.35,1)
            if action==hover:
                color=(0.12,0.42,0.55,1)
            rect(bx,by,w,h,color,0.0005)
            icon_name = _ICON_BY_ACTION.get(action)
            if icon_name is None and (action.startswith('HIER_CHILD_ROW_') or
                                      action.startswith('HIER_RENAME_KEY_')):
                icon_name = 'object_data' if action.startswith('HIER_CHILD_ROW_') else 'properties'
            # PANEL cells are reserved for the three H/S/L sliders, not buttons.
            # All actionable buttons get an icon even when PNG/GPU loading fails.
            has_icon = action != 'PANEL'
            icon_texture = icon_textures.texture_for(icon_name) if icon_name else None
            icon_drawn = False
            if has_icon and icon_texture is not None:
                ix, iy, iw, ih = bx + 0.006, by + 0.008, 0.029, 0.029
                corners = [self.world(ix, iy, 0.0015), self.world(ix+iw, iy, 0.0015),
                           self.world(ix+iw, iy+ih, 0.0015), self.world(ix, iy+ih, 0.0015)]
                try:
                    _draw_icon_texture(icon_texture, corners)
                    icon_drawn = True
                except (RuntimeError, ValueError, TypeError):
                    # An unsupported GPU/shader combination must not leave
                    # controller menu buttons visually empty.
                    pass
            if has_icon and not icon_drawn:
                from .v065 import _line_icon
                vertices = _line_icon(action, bx + 0.006, by + 0.008, 0.029, 0.029)
                draw_batch(shader, 'LINES',
                           [self.world(px, py, 0.0015) for px, py in vertices],
                           (0.9, 0.95, 1.0, 1.0))
            friendly = {
                'MODE_MENU':'MODE', 'MODE_OBJECT':'OBJECT', 'MODE_EDIT':'EDIT',
                'SELECT_VERT':'VERTEX', 'SELECT_EDGE':'EDGE', 'SELECT_FACE':'FACE',
                'MOVE_EDIT':'MOVE SEL', 'SCALE_EDIT':'SCALE SEL',
                'ADD_MENU':'SHAPES', 'MATERIAL_MENU':'MATERIALS', 'NAV_MENU':'TRAVEL',
                'RIG_MENU':'RIGGING', 'DELETE_OBJECT':'DELETE OBJ',
                'DELETE_GEOM':'DELETE GEO', 'LOOP_CUT_MENU':'LOOP CUT',
                'RIG_CREATE':'ARMATURE', 'RIG_ADD_BONE':'ADD BONE',
                'RIG_BIND_EMPTY':'EMPTY GROUPS', 'RIG_BIND':'AUTO WEIGHTS',
                'RIG_WEIGHT':'WEIGHT PAINT', 'RIG_CLEAN':'CLEAN WEIGHTS',
                'RIG_POSE':'POSE TEST', 'RIG_AUDIT':'AUDIT MESH',
            }
            display_label = label or friendly.get(action, action.replace('_',' '))
            label_x = bx + (0.041 if has_icon else 0.009)
            label_width = 0.151 if has_icon else 0.177
            text(display_label,label_x,by+0.031,
                 min(0.0032,label_width/(max(len(display_label),1)*6)))
        text(('MESH '+selection)[:24],-0.207,-0.222,0.0023)
        text(status[:25],-0.207,-0.252,0.00225)
        hint = 'LEFT MOVE / RIGHT TURN' if self.page=='TRAVEL' else 'POINT + TRIGGER TO USE'
        text(hint,-0.207,-0.292,0.0021)
        text(version.DISPLAY_VERSION,-0.207,-0.322,0.0021)


def draw_batch(shader, kind, points, color):
    if not points:
        return
    shader.bind()
    shader.uniform_float('color', color)
    batch_for_shader(shader,kind,{'pos':points}).draw(shader)


def draw(runtime):
    if not runtime.active or runtime.ray is None:
        return
    shader=gpu.shader.from_builtin('UNIFORM_COLOR')
    old_depth=gpu.state.depth_test_get()
    old_blend=gpu.state.blend_get()
    try:
        gpu.state.blend_set('ALPHA')
        gpu.state.depth_test_set('NONE')
        obj=runtime.context.view_layer.objects.active
        if (getattr(runtime.settings, 'menu_style', 'CLASSIC') == 'RADIAL'
                and getattr(runtime, 'radial_supported', True)
                and getattr(runtime, 'bridge', None) is None):
            from . import radial_draw_v080
            radial_draw_v080.draw(runtime, shader)
        else:
            runtime.menu.draw(shader,runtime.tool,runtime.hover,runtime.settings.step,runtime.status,
                              runtime.settings,obj.name if obj else 'NONE',runtime.select_mode)
        origin,direction=runtime.ray
        end=runtime.pointer if runtime.pointer is not None else origin+direction*2*runtime.menu.scale
        draw_batch(shader,'LINES',[origin,end],(0.3,1,0.6,1) if runtime.target else (0.12,0.85,1,1))
        if runtime.target:
            target=runtime.target
            corners=[target.matrix_world @ Vector(p) for p in target.bound_box]
            pairs=((0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),
                   (0,4),(1,5),(2,6),(3,7))
            draw_batch(shader,'LINES',[corners[k] for pair in pairs for k in pair],(0.3,1,0.6,1))
        if runtime.gizmo is not None:
            from . import gizmo
            handles=runtime.gizmo
            for name,axis in handles.axes:
                tip=handles.anchor+axis*handles.length
                color=gizmo.COLORS[name]
                if runtime.gizmo_hover and runtime.gizmo_hover[0]==name:
                    color=(1,1,1,1)
                sideways=axis.cross(Vector((0,0,1)))
                if sideways.length<.1:
                    sideways=axis.cross(Vector((0,1,0)))
                sideways.normalize()
                tail=tip-axis*handles.radius*2
                lines=[handles.anchor,tip,tip,tail+sideways*handles.radius,
                       tip,tail-sideways*handles.radius]
                draw_batch(shader,'LINES',lines,color)
                r=handles.radius*.80
                right=runtime.menu.right*r
                up=runtime.menu.up*r
                point=[tip-right-up,tip+right-up,tip+right+up,
                       tip-right-up,tip+right+up,tip-right+up]
                draw_batch(shader,'TRIS',point,color)
                points=[];pixel=handles.length*.012
                origin_label=tip+runtime.menu.up*handles.radius
                for i,char in enumerate(name):
                    for row,line in enumerate(FONT.get(char,FONT[' '])):
                        for col,value in enumerate(line):
                            if value=='1':
                                for x,y in rectangle_points(i*6*pixel+col*pixel,-row*pixel,pixel*.86,pixel*.86):
                                    points.append(origin_label+runtime.menu.right*x+runtime.menu.up*y)
                draw_batch(shader,'TRIS',points,color)
        if runtime.spawn_preview is not None:
            center, size = runtime.spawn_preview
            corners = [center + Vector((x,y,z))*size/2
                       for x in (-1,1) for y in (-1,1) for z in (-1,1)]
            pairs = [(i,j) for i in range(8) for j in range(i+1,8)
                     if (i ^ j) in (1,2,4)]
            draw_batch(shader,'LINES',[corners[k] for pair in pairs for k in pair],(0.3,1,0.55,1))
        obj=runtime.context.view_layer.objects.active
        if obj and obj.type=='MESH' and obj.mode=='EDIT':
            import bmesh
            bm=bmesh.from_edit_mesh(obj.data)
            points=[]
            if runtime.select_mode=='VERT':
                size=max(runtime.menu.scale*.012,0.005)
                for vert in bm.verts:
                    if vert.select and not vert.hide:
                        p=obj.matrix_world@vert.co
                        points.extend((p+Vector((-size,0,0)),p+Vector((size,0,0)),
                                       p+Vector((0,-size,0)),p+Vector((0,size,0)),
                                       p+Vector((0,0,-size)),p+Vector((0,0,size))))
            elif runtime.select_mode=='EDGE':
                for edge in bm.edges:
                    if edge.select and not edge.hide:
                        points.extend(obj.matrix_world@v.co for v in edge.verts)
            else:
                for face in bm.faces:
                    if face.select and not face.hide:
                        for edge in face.edges:
                            points.extend(obj.matrix_world@v.co for v in edge.verts)
            draw_batch(shader,'LINES',points,(1,0.6,0.08,1))
        try:
            from . import curve_stroke_v090
            curve_stroke_v090.draw_preview(runtime, shader, draw_batch)
        except (RuntimeError, ValueError, TypeError, AttributeError, ReferenceError):
            # Preview rendering is optional; a GPU failure must not stop XR UI.
            pass
        from . import hands_v080
        hands_v080.draw(runtime, shader)
    finally:
        gpu.state.depth_test_set(old_depth)
        gpu.state.blend_set(old_blend)
