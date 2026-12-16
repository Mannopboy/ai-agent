"""Telegram user-account platform plugin. The adapter (and Telethon) is imported only when registered."""


def register(ctx):
    from .adapter import register as _register
    from .tools import register_tools
    _register(ctx)
    register_tools(ctx)
