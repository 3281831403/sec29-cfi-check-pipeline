"""Intake for the control flow integrity checks export.

One line is four ``|`` separated facts: which module it belongs to, which target type raised it,
its weight and its grade.  A line is taken whole or refused under the first rule it
broke, and a refused line never reaches the ledger.

The five refusal codes are stable and exhaustive:

``bad_shape``    the line does not split into exactly four fields
``bad_module``   the module name is outside ``mod-`` + 3..8 lowercase letters
``bad_signal``   the target type is outside the CamelCase grammar
``bad_fanout``   the weight is not an integer in the inclusive range 1..12
``bad_state``    the grade is not one of :data:`GRADES`
"""

from __future__ import annotations

import re

from . import Ledger, GRADES

_SCOPE = re.compile(r"^mod-[a-z]{3,8}$")
_SIGNAL = re.compile(r"^[A-Z][A-Za-z0-9]{3,14}$")

REFUSAL_CODES = ("bad_shape", "bad_module", "bad_signal", "bad_fanout", "bad_state")


def read(lines, ledger=None):
    """Split raw lines into records; returns ``(records, refused)``.

    ``refused`` always carries all five refusal codes, starting at zero, so the
    caller can report the five reasons as a fixed ledger.
    """
    ledger = Ledger() if ledger is None else ledger
    records = []
    refused = {code: 0 for code in REFUSAL_CODES}

    def refuse(code):
        refused[code] += 1

    for line in lines:
        ledger.charge(1)
        parts = line.strip().split("|")
        if len(parts) != 4:
            refuse("bad_shape")
            continue
        scope, signal, weight_text, grade = parts
        if not _SCOPE.match(scope):
            refuse("bad_module")
            continue
        if not _SIGNAL.match(signal):
            refuse("bad_signal")
            continue
        if not weight_text.isdigit():
            refuse("bad_fanout")
            continue
        weight = int(weight_text)
        if not 1 <= weight <= 12:
            refuse("bad_fanout")
            continue
        if grade not in GRADES:
            refuse("bad_state")
            continue
        ledger.charge(2)
        records.append(
            {
                "id": len(records),
                "module": scope,
                "type": signal,
                "fanout": weight,
                "state": grade,
            }
        )
    return records, refused
