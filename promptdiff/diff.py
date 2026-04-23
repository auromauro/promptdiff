"""Line level comparison for prompt revisions."""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field

CONSTRAINT_MARKERS = (
    "must",
    "never",
    "always",
    "do not",
    "don't",
    "required",
    "only",
    "at most",
    "at least",
    "cannot",
    "shall",
)

_BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
_SPACE = re.compile(r"\s+")


def normalize_line(text: str) -> str:
    """Fold a raw prompt line into the form used for matching."""
    line = _BULLET.sub("", text.strip())
    line = _SPACE.sub(" ", line)
    return line.rstrip(" .;:!?").lower()


def is_constraint(text: str) -> bool:
    """True when the line reads like a hard rule rather than a preference."""
    low = normalize_line(text)
    return any(marker in low for marker in CONSTRAINT_MARKERS)


@dataclass
class Entry:
    """One added or removed line."""

    op: str
    line_no: int
    text: str
    constraint: bool = False


@dataclass
class Report:
    """Result of comparing two revisions."""

    added: list[Entry] = field(default_factory=list)
    removed: list[Entry] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.added or self.removed)

    @property
    def dropped_constraints(self) -> list[Entry]:
        return [entry for entry in self.removed if entry.constraint]

    def to_dict(self) -> dict:
        """Plain structure for json output and storage."""
        return {
            "changed": self.changed,
            "added": [{"line": e.line_no, "text": e.text} for e in self.added],
            "removed": [{"line": e.line_no, "text": e.text} for e in self.removed],
            "dropped_constraints": [
                {"line": e.line_no, "text": e.text} for e in self.dropped_constraints
            ],
        }


def compare(old_text: str, new_text: str) -> Report:
    """Diff two prompt bodies after normalisation."""
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    old_keys = [normalize_line(line) for line in old_lines]
    new_keys = [normalize_line(line) for line in new_lines]
    matcher = difflib.SequenceMatcher(None, old_keys, new_keys, autojunk=False)
    report = Report()
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        for offset in range(i2 - i1):
            text = old_lines[i1 + offset]
            report.removed.append(
                Entry("removed", i1 + offset + 1, text, is_constraint(text))
            )
        for offset in range(j2 - j1):
            text = new_lines[j1 + offset]
            report.added.append(Entry("added", j1 + offset + 1, text))
    return report


def render(report: Report) -> str:
    """Compact unified style text for the terminal."""
    lines = []
    for entry in report.removed:
        lines.append(f"- {entry.line_no}: {entry.text.strip()}")
    for entry in report.added:
        lines.append(f"+ {entry.line_no}: {entry.text.strip()}")
    if not lines:
        lines.append("no changes")
    return "\n".join(lines)
