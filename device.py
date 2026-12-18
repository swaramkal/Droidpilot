"""Devices: real phone over ADB, or a fake one for tests and demos."""
import shutil
import subprocess
import time
from .grammar import KEYS

# 1x1 transparent PNG
_TINY_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000d49444154789c6360000002000001e221bc330000000049454e44ae426082"
)


class DeviceError(RuntimeError):
    pass


class FakeDevice:
    """Records actions instead of touching a phone."""
    def __init__(self, size=(1080, 2400)):
        self.size_px = size
        self.actions = []

    def size(self):
        return self.size_px

    def screenshot(self):
        return _TINY_PNG

    def do(self, name, *args):
        self.actions.append((name,) + args)


class AdbDevice:
    def __init__(self, serial=None):
        if not shutil.which("adb"):
            raise DeviceError("adb not found. In Termux: pkg install android-tools")
        self.serial = serial
        self._size = None

    def _adb(self, *args, binary=False, timeout=20):
        cmd = ["adb"] + (["-s", self.serial] if self.serial else []) + list(args)
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise DeviceError("adb timed out")
        if r.returncode != 0:
            raise DeviceError(r.stderr.decode(errors="replace").strip() or "adb failed")
        return r.stdout if binary else r.stdout.decode(errors="replace")

    def size(self):
        if not self._size:
            out = self._adb("shell", "wm", "size")
            line = out.strip().splitlines()[-1]
            w, h = line.split(":")[-1].strip().split("x")
            self._size = (int(w), int(h))
        return self._size

    def screenshot(self):
        return self._adb("exec-out", "screencap", "-p", binary=True)

    def do(self, name, *args):
        if name == "tap":
            self._adb("shell", "input", "tap", str(args[0]), str(args[1]))
        elif name == "swipe":
            self._adb("shell", "input", "swipe", *[str(a) for a in args])
        elif name == "type":
            text = args[0].replace("%", "%25").replace(" ", "%s")
            for ch in "&|;<>()$`\\\"'*?[]{}~#":
                text = text.replace(ch, "\\" + ch)
            self._adb("shell", "input", "text", text)
        elif name == "key":
            self._adb("shell", "input", "keyevent", str(KEYS[args[0]]))
        elif name == "open":
            self._adb("shell", "monkey", "-p", args[0], "-c",
                      "android.intent.category.LAUNCHER", "1")
        elif name == "wait":
            time.sleep(args[0] / 1000)
        else:
            raise DeviceError(f"unsupported action {name}")


def execute(device, cmd, dry_run=True):
    """Run one command. Returns a short result string for the planner's history."""
    n, a = cmd.name, cmd.args
    if n in ("say", "done", "risky"):
        return f"{n}: {a[0]}"
    if n == "scroll":
        w, h = device.size()
        y1, y2 = (int(h * 0.7), int(h * 0.3)) if a[0] == "down" else (int(h * 0.3), int(h * 0.7))
        act = ("swipe", w // 2, y1, w // 2, y2, 350)
    else:
        act = (n,) + tuple(a)
    if dry_run:
        return f"DRY-RUN would do {act}"
    device.do(*act)
    return f"did {act}"
