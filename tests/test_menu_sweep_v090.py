"""Press every wrist-menu button in many scenes, on the real runtime.

A button may work or refuse with a readable ValueError. Any other exception is
a broken tool. Whenever a press adds XR history, Undo and Redo must reproduce
the scene exactly. This is how whole features that "merged cleanly" but failed
on first use are caught.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xr_scenes as xr
from xr_scenes import C, SC, clear, diff, fp, menus, session

import blender_xr

# STOP/SAVE leave the scene; RESET needs a live OpenXR session.
SKIP = {'STOP', 'SAVE', 'PANEL', 'RESET'}
KEYBOARD = ('HIER_CHAR', 'HIER_RENAME_KEY', 'XR_SHAPE_RENAME_CHAR', 'STUDIO_HEX_CHAR')
BROKEN = (NameError, ReferenceError, AttributeError, TypeError, LookupError)
# Undoing an inserted key leaves Blender's empty F-Curve in place by design.
EMPTY_CURVE = 'XR_NATIVE_TRANSFORM_KEY_090'


def replay(scene, path):
    clear()
    page = SC[scene]()
    C.view_layer.update()
    runtime = session(page)
    for action in path:
        runtime.command(C, action)
    return runtime


def sweep(scene):
    problems, seen, queue, pressed = [], set(), [()], set()
    while queue:
        path = queue.pop(0)
        try:
            vr = replay(scene, path)
        except ValueError as exc:
            problems.append((path, 'route not repeatable: ' + str(exc)))
            continue
        key = (vr.menu.page, tuple(action for _label, action in vr.menu.buttons))
        if key in seen:
            continue
        seen.add(key)
        for action in key[1]:
            if action in SKIP or (action.startswith(KEYBOARD) and action[-1] not in 'A1'):
                continue
            vr = replay(scene, path)
            before, depth = fp(select=False), len(vr.history.undo)
            try:
                vr.command(C, action)
            except ValueError as exc:
                if isinstance(exc.__cause__, BROKEN):
                    problems.append((path + (action,), repr(exc.__cause__)))
                continue
            except Exception as exc:
                problems.append((path + (action,), repr(exc)))
                continue
            pressed.add(action)
            now = (vr.menu.page, tuple(item for _label, item in vr.menu.buttons))
            if action != 'BACK' and now != key and len(path) < 7:
                queue.append(path + (action,))
            if len(vr.history.undo) <= depth or vr.history.undo[-1][0] == EMPTY_CURVE:
                continue
            after = fp(select=False)
            for backwards, expected in ((True, before), (False, after)):
                try:
                    vr.history.step(backwards)
                    change = diff(expected, fp(select=False))
                except Exception as exc:
                    change = repr(exc)
                if change:
                    problems.append((path + (action,), 'undo' if backwards else 'redo', change))
                    break
            vr.history.clear()
    return problems, pressed


blender_xr.register()
failures, working = [], set()
for name in SC:
    found, pressed = sweep(name)
    failures += [(name, *problem) for problem in found]
    working |= pressed
for failure in failures:
    print('FAIL', failure)
assert not failures, len(failures)
assert len(working) > 700, len(working)
pages = [action for page in menus.PAGES.values() for _label, action in page]
print('PASS {} of {} menu actions worked in at least one scene; the rest were refused safely'.format(
    len(working), len(set(pages))))
clear()
