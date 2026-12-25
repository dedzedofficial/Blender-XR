# SPDX-License-Identifier: GPL-3.0-or-later
"""Hover ticks and the first-run guide shown inside the headset."""
from . import commands, menus, mesh, selection

GUIDE_PAGE = 'XR_GUIDE'
_OPEN, _PREV, _NEXT = 'XR_GUIDE_MENU', 'XR_GUIDE_PREV', 'XR_GUIDE_NEXT'
# Picking under the ray for a tick is skipped on meshes denser than this.
_TICK_VERTEX_LIMIT = 20000
_ELEMENT_TOOLS = {'SELECT', 'MOVE_FACE', 'SCALE_FACE', 'ROTATE_EDIT'}


def guide_pages(menu_style):
    menu = (('OPEN THE MENU', 'HOLD THE OTHER TRIGGER',
             'TILT THAT THUMBSTICK', 'RELEASE TO CHOOSE')
            if menu_style == 'RADIAL' else
            ('THE MENU', 'IT FLOATS ON YOUR OTHER HAND',
             'POINT AT A BUTTON AND PULL', 'OTHER TRIGGER HIDES IT'))
    return (
        ('WELCOME TO MESH XR', 'PULL THE TRIGGER', 'FOR THE NEXT TIP'),
        ('SELECT', 'POINT AT SOMETHING', 'AND PULL THE TRIGGER'),
        ('GRAB', 'HOLD GRIP TO CARRY IT', 'ADD THE OTHER GRIP', 'TO SCALE IT'),
        menu,
        ('UNDO', 'UNDO, REDO AND SAVE', 'ARE IN THE MENU'),
        ('MOVE AROUND', 'LEFT STICK MOVES', 'RIGHT STICK TURNS',
         'GUIDE: CREATOR / TRAVEL'),
    )


def open_guide(session):
    session._xr_guide_step = 0
    session.menu.page = GUIDE_PAGE
    session.status = 'GUIDE / PULL TRIGGER FOR NEXT TIP'


def close_guide(session):
    session.menu.page = 'TOOLS'
    session.settings.guide_seen = True
    session.status = 'GUIDE CLOSED'


def advance(session, step=1):
    pages = len(guide_pages(session.settings.menu_style))
    position = getattr(session, '_xr_guide_step', 0) + step
    if position >= pages:
        close_guide(session)
    else:
        session._xr_guide_step = max(0, position)


def draw(session, shader):
    """A text panel beside the wrist menu, readable with either menu style."""
    menu = session.menu
    if menu.page != GUIDE_PAGE or not menu.ready:
        return
    from . import drawing
    pages = guide_pages(session.settings.menu_style)
    step = min(getattr(session, '_xr_guide_step', 0), len(pages) - 1)
    corners = [menu.world(x, y, 0.001)
               for x, y in drawing.rectangle_points(0.24, -0.02, 0.46, 0.25)]
    drawing.draw_batch(shader, 'TRIS', corners, (0.015, 0.025, 0.04, 0.98))
    title, *lines = pages[step]
    heading = '{}  {}/{}'.format(title, step + 1, len(pages))
    drawing.draw_text(menu, shader, heading, 0.255, 0.21,
                      drawing.fitted(heading, 0.43, 0.0027), color=(0.3, 1, 0.8, 1))
    for row, line in enumerate(lines):
        drawing.draw_text(menu, shader, line, 0.255, 0.155 - row * 0.042,
                          drawing.fitted(line, 0.43, 0.0024))


def _hover_key(session, context):
    """Whatever the user is pointing at that is worth feeling."""
    radial = getattr(session, 'radial', None)
    if radial is not None and radial.active:
        return ('radial', radial.selected) if radial.selected is not None else None
    if session.hover:
        return ('button', session.menu.page, session.hover)
    obj = context.view_layer.objects.active
    if (session.ray is None or session.tool not in _ELEMENT_TOOLS or obj is None
            or obj.type != 'MESH' or obj.mode != 'EDIT' or session.transaction
            or len(obj.data.vertices) > _TICK_VERTEX_LIMIT):
        return None
    from . import interaction_v076
    hit = interaction_v076.ray_element(obj, *session.ray, selection.mode(context))
    return ('element', obj.name, hit[0]) if hit else None


def _tick_hover(session, context):
    from . import runtime
    if not getattr(getattr(session, 'settings', None), 'haptic_feedback', False):
        return
    try:
        key = _hover_key(session, context)
    except (ValueError, RuntimeError, AttributeError, ReferenceError, mesh.MeshRollbackFailure):
        return
    if key != getattr(session, '_xr_hover_key', None):
        session._xr_hover_key = key
        if key:
            hand = session.off if key[0] == 'radial' else session.dom
            runtime.haptic_pulse(context, session.settings, hand, 0.08)


def install_pages():
    menus.PAGES[GUIDE_PAGE] = (('', _PREV), ('', _NEXT), ('', 'BACK'))
    menus.TITLES[GUIDE_PAGE] = 'GUIDE'
    menus.add_entry('TRAVEL', '', _OPEN)


def patch_runtime(Runtime):
    if getattr(Runtime, '_xr_comfort_085_patched', False):
        return
    install_pages()
    previous_tick, previous_select, previous_begin, previous_configure = (
        Runtime.tick, Runtime.select, Runtime.begin_tool, Runtime.configure)

    def configure(self):
        previous_configure(self)
        if not self.settings.guide_seen:
            open_guide(self)

    def tick(self, context):
        previous_tick(self, context)
        _tick_hover(self, context)

    def select(self, context, *args, **kwargs):
        if getattr(getattr(self, 'menu', None), 'page', None) == GUIDE_PAGE:
            advance(self)
            return None
        return previous_select(self, context, *args, **kwargs)

    def begin_tool(self, context, origin, rotation):
        if getattr(getattr(self, 'menu', None), 'page', None) == GUIDE_PAGE:
            advance(self)
            return None
        return previous_begin(self, context, origin, rotation)

    def command(self, context, action):
        if action == _OPEN:
            open_guide(self)
        elif getattr(getattr(self, 'menu', None), 'page', None) == GUIDE_PAGE and action in {_PREV, _NEXT}:
            advance(self, -1 if action == _PREV else 1)
        elif getattr(getattr(self, 'menu', None), 'page', None) == GUIDE_PAGE and action == 'BACK':
            close_guide(self)
        else:
            if getattr(getattr(self, 'menu', None), 'page', None) == GUIDE_PAGE:
                self.settings.guide_seen = True
            return commands.PASS

    commands.layer(Runtime, command)
    Runtime.configure, Runtime.tick = configure, tick
    Runtime.select, Runtime.begin_tool = select, begin_tool
    Runtime._xr_comfort_085_patched = True
