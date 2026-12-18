import argparse
import shutil
import sys

from .agent import run_task
from .device import AdbDevice, FakeDevice, DeviceError
from .models import make_provider, ProviderError
from .safety import SafetyGate


def _ask(msg):
    try:
        return input(f"{msg} [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def cmd_doctor(_):
    ok = True
    for tool, hint in (("adb", "pkg install android-tools"),
                       ("termux-speech-to-text", "pkg install termux-api (+ Termux:API app)")):
        found = shutil.which(tool)
        print(f"{'OK ' if found else 'MISSING'} {tool}" + ("" if found else f"   -> {hint}"))
        ok = ok and (found or tool != "adb")
    if shutil.which("adb"):
        try:
            print("OK  phone size:", "x".join(map(str, AdbDevice().size())))
        except DeviceError as e:
            print("MISSING phone connection:", e)
            print("   -> Settings > Developer options > Wireless debugging, then adb pair / adb connect")
    return 0


def cmd_run(a):
    task = a.text
    if a.voice:
        from .voice import listen
        print("Listening...")
        task = listen()
        print("Heard:", task)
    if not task:
        print("Give a task with --text \"...\" or use --voice")
        return 2
    try:
        provider = make_provider(a.provider)
        device = FakeDevice() if a.fake else AdbDevice(a.serial)
    except (ProviderError, DeviceError, KeyError) as e:
        print("Error:", e)
        return 1
    dry = not a.live
    print(f"Mode: {'DRY-RUN (nothing is touched)' if dry else 'LIVE'}   Provider: {a.provider}")
    if not dry and not a.fake:
        if not _ask("LIVE mode will tap and type on your phone. Continue?"):
            return 1
    try:
        res = run_task(task, provider, device, SafetyGate(_ask), dry_run=dry, max_steps=a.max_steps)
    except KeyboardInterrupt:
        print("\nStopped.")
        return 130
    except (ProviderError, DeviceError) as e:
        print("Error:", e)
        return 1
    print("Result:", res)
    return 0 if res.get("ok") else 1


def main(argv=None):
    p = argparse.ArgumentParser(prog="droidpilot", description="Talk, it taps. Android voice + screen agent.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="check your setup").set_defaults(fn=cmd_doctor)
    r = sub.add_parser("run", help="run a task")
    r.add_argument("--text", help="what you want done")
    r.add_argument("--voice", action="store_true", help="speak the task (Termux:API)")
    r.add_argument("--provider", default="fake:demo", help="vendor:model, e.g. anthropic:<model>")
    r.add_argument("--live", action="store_true", help="really act (default is dry-run)")
    r.add_argument("--fake", action="store_true", help="simulated phone, for testing")
    r.add_argument("--serial", help="adb device serial, e.g. localhost:37123")
    r.add_argument("--max-steps", type=int, default=12)
    r.set_defaults(fn=cmd_run)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
