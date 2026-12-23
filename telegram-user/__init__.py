"""Telegram user-account platform plugin. The adapter (and Telethon) is imported only when registered."""


def register(ctx):
    from .guard import register_guard
    register_guard(ctx)         # first: the protection must be on even if something below fails
    from . import journal
    ctx.register_hook("post_tool_call", journal.record)     # every step the agent takes, to a local journal (ADR-010)
    from .adapter import register as _register
    from .tools import register_tools
    _register(ctx)
    register_tools(ctx)
