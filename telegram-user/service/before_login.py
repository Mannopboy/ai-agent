"""Run Hermes while nobody is signed in to Windows. Started by the 'Hermes Before Login' task (at boot and every 5 minutes).

As soon as the owner signs in, this copy stops and the normal one starts in the owner's own session, where it can also use
desktop programs. Only one copy ever runs: two at once would break the Telegram login.
While the owner is signed in it only looks after the normal copy: if that one was killed, it is started again."""

import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

HOME = Path(__file__).resolve().parents[3]
LOG = HOME / "logs" / "before_login.log"
NO_WINDOW = 0x08000000
AFTER = "Hermes After Login"


def log(text: str) -> None:
    if LOG.exists() and LOG.stat().st_size > 500_000:
        LOG.unlink()
    with LOG.open("a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")


def me() -> str:
    buf, n = ctypes.create_unicode_buffer(257), wintypes.DWORD(257)
    ctypes.WinDLL("advapi32").GetUserNameW(buf, ctypes.byref(n))
    return buf.value.lower()


def hermes_python() -> str:
    """Hermes' own Python; its folder changes with updates, so it is read from Hermes' start script."""
    import re
    found = re.findall(r'^"([^"]+python\.exe)" -m hermes_cli', (HOME / "gateway-service" / "Hermes_Gateway.cmd").read_text(encoding="utf-8", errors="replace"), re.M)
    return found[-1] if found else ""


def owner_signed_in() -> bool:
    """Is there a desktop session of this Windows user (active, locked or disconnected)?"""
    try:                                                                # rehearsal: "nobody is signed in" until the time in this file
        until = float((HOME / "telegram-user" / "rehearse").read_text())
        if time.time() < until < time.time() + 600:
            return False
    except (OSError, ValueError):
        pass
    class Info(ctypes.Structure):
        _fields_ = [("id", wintypes.DWORD), ("name", wintypes.LPWSTR), ("state", ctypes.c_int)]
    w = ctypes.WinDLL("wtsapi32")
    w.WTSFreeMemory.argtypes = [ctypes.c_void_p]
    p, n = ctypes.POINTER(Info)(), wintypes.DWORD()
    if not w.WTSEnumerateSessionsW(None, 0, 1, ctypes.byref(p), ctypes.byref(n)):
        return True                                                     # unknown: do not risk a second copy
    try:
        for i in range(n.value):
            buf, size = wintypes.LPWSTR(), wintypes.DWORD()
            if p[i].id and w.WTSQuerySessionInformationW(None, p[i].id, 5, ctypes.byref(buf), ctypes.byref(size)):
                name = buf.value or ""
                w.WTSFreeMemory(buf)
                if name and name.lower() == me():
                    return True
        return False
    finally:
        w.WTSFreeMemory(p)


def gateway_alive() -> bool:
    import json
    try:
        pid = int(json.loads((HOME / "gateway.pid").read_text(encoding="utf-8"))["pid"])
    except Exception:
        return False
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"], capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW)
    return f'"{pid}"' in out.stdout and "python" in out.stdout.lower()


def died() -> bool:
    """The gateway is gone although nobody stopped it: its last note still says it was running. After a normal stop it says "stopped"."""
    import json
    try:
        s = json.loads((HOME / "gateway_state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return s.get("gateway_state") in ("running", "starting", "degraded") and not gateway_alive()


def run_without_admin(args: list[str]) -> int:
    """Windows gives this task administrator rights although it asks for none. Start again with an ordinary user's rights and wait."""
    class Startup(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("a", wintypes.LPWSTR * 3), ("b", wintypes.DWORD * 8), ("c", wintypes.WORD * 2), ("d", ctypes.c_void_p),
                    ("e", wintypes.HANDLE * 3)]

    class Started(ctypes.Structure):
        _fields_ = [("process", wintypes.HANDLE), ("thread", wintypes.HANDLE), ("pid", wintypes.DWORD), ("tid", wintypes.DWORD)]

    class Sid(ctypes.Structure):
        _fields_ = [("sid", ctypes.c_void_p), ("attributes", wintypes.DWORD)]
    adv, k = ctypes.WinDLL("advapi32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
    H, P = wintypes.HANDLE, ctypes.c_void_p
    adv.SaferCreateLevel.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, P, P]
    adv.SaferComputeTokenFromLevel.argtypes = [H, H, P, wintypes.DWORD, P]
    adv.ConvertStringSidToSidW.argtypes = [wintypes.LPCWSTR, P]
    adv.SetTokenInformation.argtypes = [H, ctypes.c_int, P, wintypes.DWORD]
    adv.CreateProcessAsUserW.argtypes = [H, wintypes.LPCWSTR, wintypes.LPWSTR, P, P, wintypes.BOOL, wintypes.DWORD, P, wintypes.LPCWSTR, P, P]
    k.WaitForSingleObject.argtypes, k.GetExitCodeProcess.argtypes = [H, wintypes.DWORD], [H, P]

    def ok(x) -> None:
        if not x:
            raise ctypes.WinError(ctypes.get_last_error())
    level, token, medium, si, pi = H(), H(), P(), Startup(), Started()
    ok(adv.SaferCreateLevel(2, 0x20000, 1, ctypes.byref(level), None))
    ok(adv.SaferComputeTokenFromLevel(level, None, ctypes.byref(token), 0, None))
    ok(adv.ConvertStringSidToSidW("S-1-16-8192", ctypes.byref(medium)))
    label = Sid(medium, 0x20)
    ok(adv.SetTokenInformation(token, 25, ctypes.byref(label), ctypes.sizeof(label)))
    si.cb = ctypes.sizeof(si)
    line = ctypes.create_unicode_buffer(subprocess.list2cmdline([sys.executable, str(Path(__file__).resolve()), *args]))
    ok(adv.CreateProcessAsUserW(token, None, line, None, None, False, NO_WINDOW, None, str(HOME), ctypes.byref(si), ctypes.byref(pi)))
    k.WaitForSingleObject(pi.process, 0xFFFFFFFF)
    code = wintypes.DWORD()
    k.GetExitCodeProcess(pi.process, ctypes.byref(code))
    return code.value


def main() -> None:
    if ctypes.windll.shell32.IsUserAnAdmin():
        if "--ordinary" in sys.argv:
            log("still has administrator rights, not starting")
            return
        if code := run_without_admin(["--ordinary", *sys.argv[1:]]):
            log(f"restart without administrator rights ended with code {code}")
        return
    env = {**os.environ, "HERMES_HOME": str(HOME), "PYTHONIOENCODING": "utf-8", "HERMES_GATEWAY_DETACHED": "1", "HERMES_SUPERVISED_CHILD": "1",
           "VIRTUAL_ENV": str(HOME / "tools"), "PYTHONPATH": str(HOME / "hermes-agent")}
    exe = hermes_python()
    hermes = [exe, "-m", "hermes_cli.main", "gateway"]
    probe = HOME / "telegram-user" / "probe"                             # only report, start nothing
    test = "--test" in sys.argv or probe.exists()
    if test:
        who = subprocess.run(["whoami", "/groups", "/fo", "csv", "/nh"], capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW).stdout
        sid = wintypes.DWORD()
        ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid))
        level = next((n for n, s in (("high", "S-1-16-12288"), ("medium", "S-1-16-8192"), ("medium+", "S-1-16-8448")) if s in who), "?")
        probe.unlink(missing_ok=True)
        import socket
        try:
            socket.create_connection(("149.154.167.51", 443), 8).close()
            net = True
        except OSError:
            net = False
        files = all(os.access(f, os.R_OK) for f in (HOME / ".env", HOME / "telegram-user" / "account.session"))
        ver = subprocess.run([exe, "-m", "hermes_cli.main", "--version"], cwd=HOME, env=env, capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW)
        log(f"TEST telegram={net} files={files} hermes={ver.returncode} {ver.stdout.splitlines()[:1]}")
        log(f"TEST user={me()} session={sid.value} level={level} signed_in={owner_signed_in()} gateway={gateway_alive()} exe={Path(exe).exists()}")
        return
    if owner_signed_in():
        if died():
            time.sleep(25)                                              # not while it is being restarted on purpose
            if died() and owner_signed_in():
                r = subprocess.run(["schtasks", "/Run", "/TN", AFTER], capture_output=True, creationflags=NO_WINDOW)
                log(f"Hermes had ended unexpectedly, started again, code {r.returncode}")
        return
    if gateway_alive():
        return
    log("nobody is signed in, starting Hermes")
    child, started = subprocess.Popen(hermes + ["run"], cwd=HOME, env=env, creationflags=NO_WINDOW), time.time()
    while not owner_signed_in():
        if child.poll() is not None:
            log(f"Hermes ended with code {child.returncode}")
            if time.time() - started < 60:
                return                                                  # broken start: the task tries again in 5 minutes
            child, started = subprocess.Popen(hermes + ["run"], cwd=HOME, env=env, creationflags=NO_WINDOW), time.time()
        time.sleep(2)
    log("the owner signed in, moving Hermes to the desktop session")
    subprocess.run(hermes + ["stop"], cwd=HOME, env=env, creationflags=NO_WINDOW, capture_output=True, timeout=90)
    try:
        child.wait(45)
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"], capture_output=True, creationflags=NO_WINDOW)
    r = subprocess.run(["schtasks", "/Run", "/TN", AFTER], capture_output=True, creationflags=NO_WINDOW)
    log(f"handed over, code {r.returncode}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log(f"error {type(e).__name__}: {e}")
