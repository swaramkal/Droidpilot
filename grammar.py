"""Command grammar: the planner writes one command per line."""
import shlex
from dataclasses import dataclass
from typing import List, Tuple

KEYS = {
    "home": 3, "back": 4, "enter": 66, "recents": 187, "delete": 67,
    "volume_up": 24, "volume_down": 25, "tab": 61, "search": 84,
}


class ParseError(ValueError):
    pass


@dataclass(frozen=True)
class Command:
    name: str
    args: tuple
    raw: str


def _ints(tokens, count, name):
    if len(tokens) < count:
        raise ParseError(f"{name} needs {count} numbers")
    try:
        return tuple(int(float(t)) for t in tokens[:count])
    except ValueError:
        raise ParseError(f"{name} needs numbers, got {tokens[:count]}")


def parse_line(line: str):
    line = line.strip()
    if not line or line.startswith("#") or line.startswith("```"):
        return None
    try:
        tokens = shlex.split(line)
    except ValueError as e:
        raise ParseError(f"bad quoting: {e}")
    if not tokens:
        return None
    name, rest = tokens[0].lower(), tokens[1:]

    if name == "tap":
        return Command(name, _ints(rest, 2, name), line)
    if name == "swipe":
        a = _ints(rest, 4, name)
        ms = int(rest[4]) if len(rest) > 4 and rest[4].isdigit() else 300
        return Command(name, a + (max(50, min(ms, 3000)),), line)
    if name == "type":
        if not rest:
            raise ParseError('type needs text, e.g. type "hello"')
        return Command(name, (" ".join(rest),), line)
    if name == "key":
        if not rest or rest[0].lower() not in KEYS:
            raise ParseError(f"key must be one of {sorted(KEYS)}")
        return Command(name, (rest[0].lower(),), line)
    if name == "scroll":
        if not rest or rest[0].lower() not in ("up", "down"):
            raise ParseError("scroll needs up or down")
        return Command(name, (rest[0].lower(),), line)
    if name == "wait":
        (ms,) = _ints(rest, 1, name)
        return Command(name, (max(0, min(ms, 10000)),), line)
    if name == "open":
        if not rest:
            raise ParseError("open needs a package name")
        return Command(name, (rest[0],), line)
    if name in ("say", "done", "risky"):
        return Command(name, (" ".join(rest),), line)
    raise ParseError(f"unknown command: {name}")


def parse_plan(text: str) -> Tuple[List[Command], List[str]]:
    cmds, errors = [], []
    for line in text.splitlines():
        try:
            c = parse_line(line)
        except ParseError as e:
            errors.append(f"{line.strip()!r}: {e}")
            continue
        if c:
            cmds.append(c)
    return cmds, errors
