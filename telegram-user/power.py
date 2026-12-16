"""Keep Windows from idling into sleep while the account is connected. The screen may still turn off and be locked."""

import ctypes
import sys

_handle = None


def keep_awake() -> bool:
    global _handle
    if sys.platform != "win32" or _handle:
        return bool(_handle)

    class Reason(ctypes.Structure):
        _fields_ = [("Version", ctypes.c_ulong), ("Flags", ctypes.c_ulong), ("Text", ctypes.c_wchar_p), ("_pad", ctypes.c_void_p * 3)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.PowerCreateRequest.restype = ctypes.c_void_p
    k.PowerSetRequest.argtypes = [ctypes.c_void_p, ctypes.c_int]
    h = k.PowerCreateRequest(ctypes.byref(Reason(0, 1, "Hermes answers Telegram messages and calls")))
    if not h or h == ctypes.c_void_p(-1).value:
        return False
    ok = [bool(k.PowerSetRequest(h, kind)) for kind in (1, 3)]          # system required, execution required (modern standby)
    _handle = h if any(ok) else None
    return bool(_handle)


def allow_sleep() -> None:
    global _handle
    if _handle:
        ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(_handle))
        _handle = None


def full_speed() -> str:
    """Windows starts scheduled programs with low CPU, disk and memory priority and may slow them down behind a locked screen;
    a call then rings out before it is picked up. Returns what could not be set."""
    if sys.platform != "win32":
        return ""
    k, nt = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("ntdll")
    k.GetCurrentProcess.restype = ctypes.c_void_p
    me = ctypes.c_void_p(k.GetCurrentProcess())

    class Throttle(ctypes.Structure):
        _fields_ = [("Version", ctypes.c_ulong), ("ControlMask", ctypes.c_ulong), ("StateMask", ctypes.c_ulong)]
    memory, disk, power = ctypes.c_ulong(5), ctypes.c_ulong(2), Throttle(1, 5, 0)      # 1 = slow clock, 4 = coarse timers: both off
    done = {"cpu": k.SetPriorityClass(me, 0x8000),                                      # above normal
            "memory": k.SetProcessInformation(me, 0, ctypes.byref(memory), ctypes.sizeof(memory)),
            "power": k.SetProcessInformation(me, 4, ctypes.byref(power), ctypes.sizeof(power)),
            "disk": nt.NtSetInformationProcess(me, 33, ctypes.byref(disk), ctypes.sizeof(disk)) == 0}
    return ", ".join(n for n, ok in done.items() if not ok)
