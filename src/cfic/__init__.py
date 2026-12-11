"""Control flow integrity ledger.

Stages exchange plain dicts; these shapes are the frozen contract:

    Record = {"id": int, "module": str, "type": str, "fanout": int,
              "state": str}
    Row    = {"type": str, "hits": int, "peak": int, "share": int}
    Spec   = {"module": str, "state": str, "floor": int, "limit": int}

One line is a call site the checker observed: which module owns it, which target
type the indirect call claimed, how many target types that site fans out to
(one to twelve), and whether the checker called it a miss, a guarded hit or a
clean match.

Every stage charges abstract work units for what it touches.  A caller may hand
in a :class:`Ledger`; without one the stage keeps a throw-away counter, so two
passes over one batch read the same.
"""

from __future__ import annotations

__all__ = ["Ledger", "SLOT", "GRADES", "__version__"]

__version__ = "1"

GRADES = (("miss", "guard", "clean"))

SLOT = {name: position for position, name in enumerate(GRADES)}


class Ledger:
    """Counts abstract work units charged by the stages that touch a line."""

    __slots__ = ("units",)

    def __init__(self):
        self.units = 0

    def charge(self, amount=1):
        amount = int(amount)
        if amount > 0:
            self.units += amount

    def reset(self):
        self.units = 0

    def __repr__(self):  # pragma: no cover - debugging aid
        return "Ledger(units=%d)" % self.units
