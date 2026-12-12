"""Grouped ledger over admitted lines.

A question starts at one module, so the ledger keeps that module's target types and, under each
target type, a six slot tally: one count and one worst weight per grade.  Every admitted line
counts -- a low fanout still carries a call site -- and the peak keeps the largest weight seen
for that grade.  Totals per module come out of the same pass.

The packed form is a canonical compact row stream: module and target names are interned to
integer slots and each call site is one four integer row.  Its bytes are a pure function of the
batch (no clock, no map iteration order), so writing the same index twice -- or writing the
index rebuilt from restored bytes -- yields one identical byte string.
"""

from __future__ import annotations

import json

from . import Ledger, SLOT, GRADES

_MAGIC = "CFI1"
_PAYLOAD_VERSION = 2


def build(records, ledger=None):
    """Fold admitted lines into per module, per target type tallies."""
    ledger = Ledger() if ledger is None else ledger
    cells = {}
    for record in records:
        ledger.charge(1)
        scope = record["module"]
        slot = cells.get(scope)
        if slot is None:
            slot = {}
            cells[scope] = slot
        signal = record["type"]
        cell = slot.get(signal)
        if cell is None:
            ledger.charge(1)
            cell = [0] * (2 * len(GRADES))
            slot[signal] = cell
        position = SLOT[record["state"]]
        cell[position] += 1
        if record["fanout"] > cell[len(GRADES) + position]:
            cell[len(GRADES) + position] = record["fanout"]
    totals = {}
    for scope, slot in cells.items():
        ledger.charge(1)
        line = [0] * len(GRADES)
        for cell in slot.values():
            ledger.charge(1)
            for position in range(len(GRADES)):
                line[position] += cell[position]
        totals[scope] = line
    return {
        "records": list(records),
        "by_id": {record["id"]: record for record in records},
        "cells": cells,
        "totals": totals,
        "keys": sorted(cells),
    }


def serialize(index, ledger=None):
    """Write the ledger out as deterministic compact bytes."""
    ledger = Ledger() if ledger is None else ledger
    scopes = list(index["keys"])
    scope_slot = {name: position for position, name in enumerate(scopes)}
    signals = sorted({signal for slot in index["cells"].values() for signal in slot})
    signal_slot = {name: position for position, name in enumerate(signals)}
    rows = []
    for record in index["records"]:
        ledger.charge(1)
        rows.append(
            [
                scope_slot[record["module"]],
                signal_slot[record["type"]],
                record["fanout"],
                SLOT[record["state"]],
            ]
        )
    payload = {
        "m": _MAGIC,
        "v": _PAYLOAD_VERSION,
        "s": scopes,
        "n": signals,
        "r": rows,
    }
    return json.dumps(
        payload, separators=(",", ":"), sort_keys=True, ensure_ascii=False
    ).encode("utf-8")


def deserialize(data):
    """Rebuild a ledger from :func:`serialize` output."""
    payload = json.loads(data.decode("utf-8"))
    if payload.get("m") != _MAGIC:
        raise ValueError("unknown ledger payload")
    scopes = list(payload["s"])
    signals = list(payload["n"])
    records = []
    for row in payload["r"]:
        # Current rows are [scope, signal, fanout, grade]; the first packed
        # revision also carried the record id as a leading field.
        if len(row) == 5:
            _rid, scope_index, signal_index, weight, grade_slot = row
            rid = len(records)
        else:
            scope_index, signal_index, weight, grade_slot = row
            rid = len(records)
        records.append(
            {
                "id": rid,
                "module": scopes[int(scope_index)],
                "type": signals[int(signal_index)],
                "fanout": int(weight),
                "state": GRADES[int(grade_slot)],
            }
        )
    return build(records)
