import unittest
from droidpilot.grammar import parse_line, parse_plan, ParseError
from droidpilot.safety import SafetyGate, Decision
from droidpilot.device import FakeDevice, execute
from droidpilot.models import FakeProvider
from droidpilot.agent import run_task


class Grammar(unittest.TestCase):
    def test_tap(self):
        self.assertEqual(parse_line("tap 10 20").args, (10, 20))

    def test_type_quotes(self):
        self.assertEqual(parse_line('type "hello world"').args, ("hello world",))

    def test_bad_lines_collected(self):
        cmds, errs = parse_plan("tap 1 2\nfly away\nkey nope\nscroll down")
        self.assertEqual(len(cmds), 2)
        self.assertEqual(len(errs), 2)

    def test_code_fence_ignored(self):
        cmds, errs = parse_plan("```\ntap 1 1\n```")
        self.assertEqual(len(cmds), 1)
        self.assertFalse(errs)

    def test_unknown(self):
        with self.assertRaises(ParseError):
            parse_line("hack 1 2")


class Safety(unittest.TestCase):
    def test_card_blocked(self):
        d, _ = SafetyGate().check(parse_line('type "4111 1111 1111 1111"'))
        self.assertEqual(d, Decision.BLOCK)

    def test_password_blocked(self):
        d, _ = SafetyGate().check(parse_line('type "my password is x"'))
        self.assertEqual(d, Decision.BLOCK)

    def test_payment_app_confirms(self):
        d, _ = SafetyGate().check(parse_line("open com.phonepe.app"))
        self.assertEqual(d, Decision.CONFIRM)

    def test_risky_marks_next_step(self):
        g = SafetyGate()
        g.check(parse_line('risky "sends a message"'))
        d, reason = g.check(parse_line("tap 5 5"))
        self.assertEqual(d, Decision.CONFIRM)
        self.assertIn("message", reason)
        d2, _ = g.check(parse_line("tap 6 6"))
        self.assertEqual(d2, Decision.ALLOW)

    def test_default_deny(self):
        g = SafetyGate()
        self.assertFalse(g.approve(parse_line("tap 1 1"), "x"))


class Agent(unittest.TestCase):
    def test_dry_run_touches_nothing(self):
        dev = FakeDevice()
        res = run_task("test", FakeProvider(), dev, SafetyGate(), dry_run=True, log=lambda *_: None)
        self.assertTrue(res["ok"])
        self.assertEqual(dev.actions, [])

    def test_live_records_actions(self):
        dev = FakeDevice()
        res = run_task("test", FakeProvider(), dev, SafetyGate(), dry_run=False,
                       log=lambda *_: None, settle=0)
        self.assertTrue(res["ok"])
        self.assertEqual(dev.actions[0][0], "swipe")  # scroll down -> swipe

    def test_blocked_stops_run(self):
        class Bad:
            def plan(self, *a):
                return 'type "cvv 123"'
        res = run_task("x", Bad(), FakeDevice(), SafetyGate(), dry_run=False, log=lambda *_: None, settle=0)
        self.assertFalse(res["ok"])

    def test_denied_confirmation_stops(self):
        class Pay:
            def plan(self, *a):
                return "open com.google.android.apps.nbu.paisa.user"
        dev = FakeDevice()
        res = run_task("x", Pay(), dev, SafetyGate(lambda m: False), dry_run=False,
                       log=lambda *_: None, settle=0)
        self.assertFalse(res["ok"])
        self.assertEqual(dev.actions, [])


if __name__ == "__main__":
    unittest.main()
