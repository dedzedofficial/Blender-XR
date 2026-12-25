# SPDX-License-Identifier: GPL-3.0-or-later
"""One flat, inspectable list of XR command handlers.

A tool registers ``handler(session, context, action)``. The newest handler is
asked first and returns PASS to leave the action to older ones; anything else
means it was handled. ``Runtime.command`` as it existed before the first tool
is the last resort.
"""

PASS = object()


def _run(layers, base, count, session, context, action):
    for index in range(count - 1, -1, -1):
        result = layers[index](session, context, action)
        if result is not PASS:
            return result
    return base(session, context, action)


def layer(cls, handler):
    """Add a handler; return a function that runs everything older than it."""
    stored = cls.__dict__.get('_xr_commands')
    if stored is None:
        base, layers = cls.command, []

        def command(session, context, action):
            return _run(layers, base, len(layers), session, context, action)

        cls.command = command
        stored = cls._xr_commands = (layers, base)
    layers, base = stored
    position = len(layers)
    layers.append(handler)

    def below(session, context, action):
        return _run(layers, base, position, session, context, action)

    return below
