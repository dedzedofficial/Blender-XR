# SPDX-License-Identifier: GPL-3.0-or-later
"""v0.5.3 compatibility routing.

Existing runtime/mesh call sites keep their public API, while the actual shared
selection and transform implementations live in purpose-based modules.
"""
from . import drawing, menus, selection


def patch(runtime_module, mesh_module):
    if getattr(runtime_module, '_v053_patched', False):
        return
    mesh_module.selection_mode = selection.mode
    mesh_module.set_selection_mode = selection.set_mode
    # Keep the old drawing constants available for tests and third-party calls
    # while the source of truth now lives in menus.py.
    drawing.BUTTONS = menus.PAGES['TOOLS']
    drawing.EDIT_BUTTONS = menus.PAGES['EDIT']
    drawing.EDIT_MORE_BUTTONS = menus.PAGES['EDIT_MORE']
    drawing.MATERIAL_BUTTONS = menus.PAGES['MATERIALS']
    drawing.MATERIAL_ADJUST_BUTTONS = menus.PAGES['MATERIAL_ADJUST']
    drawing.PRIMITIVE_BUTTONS = menus.PAGES['PRIMITIVES']
    drawing.TRAVEL_BUTTONS = menus.PAGES['TRAVEL']
    runtime_module._v053_patched = True
