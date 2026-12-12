"""Batch summary.

Thirteen fixed keys and nothing else: what was taken, what was refused and why, how
many modules and target types the batch covers, the two request counters, the two
store counters, the grade split, the busiest modules and a version.  The document is
a pure function of the batch and the questions asked of it -- no clock, no wall-clock
milliseconds -- so two passes over one batch render byte-identical text.
"""

from __future__ import annotations

import json

from . import GRADES

REPORT_FIELDS = (
    "accepted",
    "rejected",
    "reject_reasons",
    "records",
    "modules",
    "types",
    "requests",
    "served",
    "memo_hits",
    "memo_misses",
    "grade_split",
    "top_modules",
    "version",
)


def _busiest(index):
    counts = {}
    for record in index["records"]:
        if record["state"] != "miss":
            continue
        key = record["module"]
        counts[key] = counts.get(key, 0) + 1
    return sorted(counts, key=lambda key: (-counts[key], key))[:3]


def build(state):
    """Collect the counters for a batch."""
    stats = state["stats"]
    store = state["shelf"].stats()
    index = state["index"]
    split = {grade: 0 for grade in GRADES}
    for record in index["records"]:
        split[record["state"]] += 1
    return {
        "accepted": int(stats.get("accepted", 0)),
        "rejected": int(stats.get("rejected", 0)),
        "reject_reasons": dict(sorted(stats.get("reject_reasons", {}).items())),
        "records": int(stats.get("accepted", 0)),
        "modules": len(index["keys"]),
        "types": len({signal for slot in index["cells"].values() for signal in slot}),
        "requests": int(stats.get("requests", 0)),
        "served": int(stats.get("served", 0)),
        "memo_hits": int(store["hits"]),
        "memo_misses": int(store["misses"]),
        "grade_split": split,
        "top_modules": _busiest(index),
        "version": "1",
    }


def render(report):
    """Render a summary as deterministic text."""
    return json.dumps(report, indent=1, sort_keys=True)
