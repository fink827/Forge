"""Shared building blocks for the offline (rule-based) request parser.

Templates use these to parse their own vocabulary through `Template.parse_text`, so a new part
family never needs to edit `ai.py`. `ai.py` imports the same names, so both stay consistent."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable

NUM = r"(?<![a-wyz\d.])(\d+(?:\.\d+)?)"  # "80x60x30" allowed, "m3" not
UNIT = r"\s*(mm|millimet(?:er|re)s?|cm|centimet(?:er|re)s?|in(?:ch(?:es)?)?\b|\"|m\b)?"
METRIC_CLEARANCE = {"m2": 2.4, "m2.5": 2.9, "m3": 3.4, "m4": 4.5, "m5": 5.5, "m6": 6.6, "m8": 9.0}
METRIC_TAP = {"m2": 1.6, "m2.5": 2.05, "m3": 2.5, "m4": 3.3, "m5": 4.2, "m6": 5.0, "m8": 6.8}


def to_mm(v: float, unit: str | None) -> float:
    """A length with an optional unit word (mm default; cm, in/inch/", m) in millimetres."""
    u = (unit or "mm").lower()
    if u.startswith("cm") or u.startswith("centi"):
        return v * 10
    if u.startswith("in") or u == '"':
        return v * 25.4
    if u == "m":
        return v * 1000
    return v


@dataclass
class ParseContext:
    """What a template's `parse_text` hook can see and change.

    - `text`: the normalised, lower-cased request (numbers like "1/4" already decimal). Remove
      the phrases you consumed (replace them with a space) so generic dimension matching later
      doesn't read them twice, and return the new text from `parse_text`.
    - `set(name, value, note=None)`: set one of this template's parameters (ignored if the
      template has no such parameter); `note` is an assumption shown to the user.
    - `updates`: parameters set so far for this request; `current`: the design being edited
      (None when creating); `action`: "create" or "modify"; `fastener`: "m3", "m4", … if the
      request mentions a metric size."""
    text: str
    set: Callable[..., None]
    updates: dict[str, Any]
    assumptions: list[str]
    current: dict | None
    action: str
    fastener: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def find(self, pattern: str) -> re.Match | None:
        return re.search(pattern, self.text)

    def consume(self, m: re.Match, replacement: str = " ") -> None:
        self.text = self.text.replace(m.group(0), replacement, 1)
