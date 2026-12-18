"""Safety gate: asks before anything that cannot be undone. No answer means no."""
import re
from typing import Callable, Optional

PAY_HINTS = ("pay", "paisa", "bank", "wallet", "upi", "phonepe", "paytm", "gpay", "finance", "card", "bhim")
CARD_RE = re.compile(r"(?:\d[ -]?){13,19}")
SECRET_RE = re.compile(r"(password|passcode|\botp\b|\bpin\b|cvv)", re.I)


class Decision:
    ALLOW = "allow"
    CONFIRM = "confirm"
    BLOCK = "block"


class SafetyGate:
    def __init__(self, ask: Optional[Callable[[str], bool]] = None):
        self.ask = ask or (lambda msg: False)  # default: deny
        self.pending_risk: Optional[str] = None

    def check(self, cmd):
        if cmd.name == "risky":
            self.pending_risk = cmd.args[0] or "the planner marked the next step as risky"
            return Decision.ALLOW, ""
        reason = None
        if cmd.name == "type":
            text = cmd.args[0]
            if CARD_RE.search(text):
                return Decision.BLOCK, "typing something that looks like a card number"
            if SECRET_RE.search(text):
                return Decision.BLOCK, "typing something that looks like a secret"
        if cmd.name == "open" and any(h in cmd.args[0].lower() for h in PAY_HINTS):
            reason = f"opening a payment or banking app ({cmd.args[0]})"
        if self.pending_risk and cmd.name in ("tap", "type", "key", "open", "swipe"):
            reason = self.pending_risk
            self.pending_risk = None
        if reason:
            return Decision.CONFIRM, reason
        return Decision.ALLOW, ""

    def approve(self, cmd, reason: str) -> bool:
        return bool(self.ask(f"Allow `{cmd.raw}`? Reason: {reason}"))
