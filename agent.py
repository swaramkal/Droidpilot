"""The loop: screenshot -> model -> commands -> safety gate -> device."""
import time
from .device import execute, DeviceError
from .grammar import parse_plan
from .safety import Decision


def run_task(task, provider, device, gate, dry_run=True, max_steps=12, log=print, settle=0.8):
    history = []
    for step in range(1, max_steps + 1):
        png = device.screenshot()
        raw = provider.plan(task, png, device.size(), history)
        cmds, errors = parse_plan(raw)
        for e in errors:
            history.append(f"parse error: {e}")
            log(f"  ! ignored: {e}")
        if not cmds:
            history.append("no valid commands returned")
            continue
        log(f"step {step}:")
        for cmd in cmds:
            decision, reason = gate.check(cmd)
            if decision == Decision.BLOCK:
                msg = f"BLOCKED ({reason})"
                log(f"  x {cmd.raw}  -> {msg}")
                history.append(f"{cmd.raw} -> {msg}")
                return {"ok": False, "reason": msg, "steps": step}
            if decision == Decision.CONFIRM and not dry_run:
                if not gate.approve(cmd, reason):
                    msg = "denied by user"
                    log(f"  x {cmd.raw}  -> {msg}")
                    history.append(f"{cmd.raw} -> {msg}")
                    return {"ok": False, "reason": msg, "steps": step}
            try:
                result = execute(device, cmd, dry_run=dry_run)
            except DeviceError as e:
                log(f"  ! device error: {e}")
                return {"ok": False, "reason": str(e), "steps": step}
            log(f"  - {cmd.raw}  [{result}]")
            history.append(f"{cmd.raw} -> {result}")
            if cmd.name == "done":
                return {"ok": True, "summary": cmd.args[0], "steps": step}
        time.sleep(settle if not dry_run else 0)
    return {"ok": False, "reason": "max steps reached", "steps": max_steps}
