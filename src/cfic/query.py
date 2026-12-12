"""Question screening and row assembly.

A question names one module, one grade, a floor on hits and a cap on rows.  Screening is
strict: exactly those four keys, the module shaped like the grammar, a known grade, a
floor inside ``0..12`` and a cap inside ``1..16`` (booleans are not integers here).  A
refused question is not a hunt and moves nothing.

Only lines of the named grade count.  The hits column is how many of them a target type
carries, the peak column is the largest weight among them, the share column is the same
count in permille of that module's lines of that grade, rows below the floor are dropped,
and the rest come out by hits, then peak, then name.  The grouped table already holds the
per-grade count and worst weight for every module/target cell, so a question touches only
that module's cells.
"""

from __future__ import annotations

import re

from . import Ledger, SLOT, GRADES

_SCOPE = re.compile(r"^mod-[a-z]{3,8}$")

_REQUIRED_KEYS = frozenset(("module", "state", "floor", "limit"))
_MIN_FLOOR = 0
_MAX_FLOOR = 12
_MIN_LIMIT = 1
_MAX_LIMIT = 16


def valid(spec):
    """Return ``(ok, reason)`` for a question."""
    if not isinstance(spec, dict):
        return False, "spec_shape"
    if set(spec.keys()) != _REQUIRED_KEYS:
        return False, "spec_keys"
    scope = spec["module"]
    if not isinstance(scope, str) or not _SCOPE.match(scope):
        return False, "spec_module"
    grade = spec["state"]
    if not isinstance(grade, str) or grade not in GRADES:
        return False, "spec_state"
    floor = spec["floor"]
    if isinstance(floor, bool) or not isinstance(floor, int):
        return False, "spec_floor"
    if not _MIN_FLOOR <= floor <= _MAX_FLOOR:
        return False, "spec_floor"
    limit = spec["limit"]
    if isinstance(limit, bool) or not isinstance(limit, int):
        return False, "spec_limit"
    if not _MIN_LIMIT <= limit <= _MAX_LIMIT:
        return False, "spec_limit"
    return True, ""


def run(index, shelf, spec, ledger=None):
    """Assemble the rows for an already screened question."""
    ledger = Ledger() if ledger is None else ledger
    scope = spec["module"]
    grade = spec["state"]
    floor = spec["floor"]
    limit = spec["limit"]
    key = (scope, grade, floor, limit)
    ready = shelf.fetch(key)
    if ready is not None:
        return ready

    position = SLOT[grade]
    grade_offset = len(GRADES) + position
    module_cells = index["cells"].get(scope)
    totals = index.get("totals", {})
    total = totals.get(scope, (0,) * len(GRADES))[position] if module_cells else 0

    rows = []
    if module_cells:
        for signal, cell in module_cells.items():
            # Each grouped cell the question looks at is one charged work unit.
            ledger.charge(1)
            hits = cell[position]
            if hits <= 0 or hits < floor:
                continue
            rows.append(
                {
                    "type": signal,
                    "hits": hits,
                    "peak": cell[grade_offset],
                    "share": 0 if total == 0 else hits * 1000 // total,
                }
            )
    rows.sort(key=lambda row: (-row["hits"], -row["peak"], row["type"]))
    rows = rows[:limit]
    shelf.keep(key, rows)
    return rows
