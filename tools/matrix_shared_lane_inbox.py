"""Safe, non-destructive appends to the shared 42-market prospective inbox.

The original producer certifies fixture identity and time. This writer cannot
promote research observations or real-money actions.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _read(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        value = json.loads(line)
        if not isinstance(value, dict) or not str(value.get("observation_key") or "").strip():
            raise ValueError(f"INVALID_EXISTING_PROSPECTIVE_ROW:{path}:{n}")
        rows.append(value)
    return rows


def append_preserving_lanes(inbox: Path, ledger: Path, rows: list[dict[str, Any]]) -> dict[str, int]:
    """Keep prior sports/market observations; append only safe previously unseen keys."""
    pending = _read(inbox)
    settled = _read(ledger)
    existing = {str(r["observation_key"]) for r in pending + settled}
    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("NEW_PROSPECTIVE_ROW_NOT_OBJECT")
        key = str(row.get("observation_key") or "").strip()
        if not key:
            raise ValueError("NEW_PROSPECTIVE_KEY_MISSING")
        if (row.get("record_type") != "PROSPECTIVE_PREMATCH_FREEZE"
            or row.get("real_money") != "BLOCKED"
            or row.get("automatic_wagering") is not False
            or row.get("odds_used_to_generate_probability") is not False
            or row.get("prospective_admitted") is not True
            or row.get("target_outcome") is not None
            or row.get("settlement") is not None):
            raise ValueError("UNSAFE_NEW_PROSPECTIVE_ROW")
        if key not in existing and key not in seen:
            selected.append(row)
            seen.add(key)
    if selected:
        inbox.parent.mkdir(parents=True, exist_ok=True)
        with inbox.open("a", encoding="utf-8") as stream:
            for row in selected:
                stream.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    return {
        "existing_inbox_rows_preserved": len(pending),
        "existing_ledger_rows_observed": len(settled),
        "new_rows_appended": len(selected),
        "already_present_or_repeated_rows": len(rows) - len(selected),
    }
