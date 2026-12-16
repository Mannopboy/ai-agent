"""Logins of desktop programs: kept in Hermes' encrypted vault, typed into the program by this code, never shown to the model."""

from __future__ import annotations

import re

BROWSERS = {"chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "brave.exe", "browser.exe", "yandex.exe", "vivaldi.exe"}
# one .exe behind many programs: the window title is needed to tell them apart
SHARED = {"applicationframehost.exe", "java.exe", "javaw.exe", "python.exe", "pythonw.exe", "powershell.exe", "pwsh.exe", "cmd.exe", "wscript.exe",
          "explorer.exe", "mmc.exe", "rundll32.exe"}


def _slug(s: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9._-]", "-", s.lower())).strip("-.")[:60]


def key(exe: str, title: str = "") -> str:
    """The address a program's login is bound to, like a site's origin. '' when it must not be used."""
    exe = exe.replace("/", "\\").rsplit("\\", 1)[-1].lower()
    if not exe or exe in BROWSERS:
        return ""
    if exe in SHARED:
        return f"app://{_slug(exe)}--{_slug(title)}" if _slug(title) else ""
    return f"app://{_slug(exe)}"


def window(pid: int, window_id) -> tuple[str, str]:
    """(exe name, title) of a window as Windows itself reports them."""
    import ctypes
    import psutil
    buf = ctypes.create_unicode_buffer(300)
    if window_id:
        ctypes.windll.user32.GetWindowTextW(ctypes.c_void_p(int(window_id)), buf, 300)
    return psutil.Process(int(pid)).name(), buf.value


def saved(store) -> list:
    return [i for i in store.list_items() if i.kind == "login" and str(i.origin or "").startswith("app://")]


def save(store, origin: str, who: str, password: str, title: str):
    secret = {"identifier_type": "email" if "@" in who else "username", "identifier": who, "password": password}
    old = next((i for i in saved(store) if i.origin == origin and i.identifier == who), None)
    return store.update_item(old.id, secret=secret) if old else store.add_item("login", title or origin[6:], secret, origin=origin)


def current(session_id: str, task_id=None):
    """(exe, title) of the window the agent looked at last with computer_use in this session; None when there is none."""
    from tools.computer_use import tool as cu
    from tools.user_device.binding import device_task_for
    b = cu._backends.get(cu._scoped_sid(str(session_id or ""), device_task_for(task_id)))
    pid = getattr(b, "_active_pid", None)
    return window(pid, getattr(b, "_active_window_id", None)) if pid else None


def type_in(session_id: str, task_id, steps: list[tuple[int, str]]) -> str:
    """Put each text into its field. '' when all went in, otherwise what failed (never the text itself)."""
    from bots.desktop import lease
    from tools.computer_use import tool as cu
    from tools.user_device.binding import device_task_for
    device = device_task_for(task_id)
    if not device:
        lease.assert_agent_may_act()
    for action, args in (("set_value", {"element": steps[0][0]}), ("click", {"element": steps[0][0]}), ("type", {"text": "(saved login)"})):
        if (no := cu._request_approval(action, args)) is not None:
            return no
    with cu._backend_for_call(str(session_id or ""), device) as b:
        for n, (element, text) in enumerate(steps, 1):
            # set_value replaces what is in the field; select-all by keyboard left a stray "a" in background windows
            if b.set_value(text, element=element).ok:
                continue
            for name, act in (("click", lambda: b.click(element=element)), ("type", lambda: b.type_text(text))):
                r = act()
                if not r.ok:
                    return f"field {n}: {name} failed: {str(getattr(r, 'message', ''))[:150]}".replace(text, "***")
    return ""
