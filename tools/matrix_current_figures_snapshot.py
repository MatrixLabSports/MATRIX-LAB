"""Fail-closed timestamped overview for all MATRIX lanes.

Read-only. Does not reclassify research as production, modify models,
manufacture observations, request wagers, or transmit Telegram signals.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

SOURCES = {
    "tennis_three_blocks": (
        "evidence/tennis/MATRIX_TENNIS_THREE_BLOCK_STAGNATION_AUDIT_LAST.json", 30),
    "live_tennis_cumulative": (
        "evidence/live_tennis_lab/MATRIX_LIVE_TENNIS_CUMULATIVE_GATE_V1.json", 30),
    "markets_42_registry": (
        "evidence/market_portfolio/MATRIX_42_LANE_PROSPECTIVE_REGISTRY_LAST.json", 30),
    "markets_42_supervisor": (
        "evidence/market_portfolio/MATRIX_MULTI_MARKET_SUPERVISOR_LAST.json", 120),
    "hybrid_four_model": (
        "evidence/matrix_hybrid_elite/MATRIX_HYBRID_FOUR_MODEL_OOS_LAST.json", 1440),
    "telegram_browser_intake": (
        "evidence/notifications/telegram/MATRIX_BROWSER_GOVERNED_INTAKE_LAST.json", 30),
}
BOGOTA = ZoneInfo("America/Bogota")


def _time(value: object) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("SOURCE_TIME_MISSING")
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None or t.utcoffset() is None:
        raise ValueError("SOURCE_TIME_NO_TIMEZONE")
    return t.astimezone(timezone.utc)


def _load_source(root: Path, name: str, rel: str, maximum_age: int,
                 now: datetime) -> tuple[dict, dict | None]:
    path = root / rel
    info = {"source": rel, "name": name, "maximum_age_minutes": maximum_age,
            "status": "MISSING", "source_timestamp_utc": None,
            "sha256": None, "age_minutes": None, "source_status": None}
    if not path.is_file():
        return info, None
    try:
        raw = path.read_bytes()
        obj = json.loads(raw)
        if not isinstance(obj, dict):
            raise ValueError("SOURCE_NOT_OBJECT")
        dt = _time(obj.get("generated_at_utc") or obj.get("checked_at_utc"))
        age = (now - dt).total_seconds() / 60.0
        info.update({"sha256": hashlib.sha256(raw).hexdigest(),
                     "source_timestamp_utc": dt.isoformat(),
                     "source_status": obj.get("status"),
                     "age_minutes": round(age, 3),
                     "status": ("INVALID_FUTURE_TIMESTAMP" if age < -1
                                else "STALE" if age > maximum_age else "FRESH")})
        return info, obj
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        info["status"] = "INVALID"
        info["error"] = type(exc).__name__
        return info, None


def build(root: Path, *, now_utc: datetime | None = None) -> dict:
    now = (now_utc or datetime.now(timezone.utc))
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("CHECK_TIME_MUST_BE_AWARE")
    now = now.astimezone(timezone.utc)
    observed: dict[str, dict | None] = {}
    sources: dict[str, dict] = {}
    for name, (rel, max_age) in SOURCES.items():
        sources[name], observed[name] = _load_source(root, name, rel, max_age, now)

    t = observed["tennis_three_blocks"] or {}
    blocks = t.get("blocks") or {}
    live = observed["live_tennis_cumulative"] or {}
    lane = (live.get("lanes") or {}).get("itf|women|hard") or {}
    market = observed["markets_42_registry"] or {}
    sup = observed["markets_42_supervisor"] or {}
    hybrid = observed["hybrid_four_model"] or {}
    telegram = observed["telegram_browser_intake"] or {}

    def block_count(name: str):
        x = blocks.get(name)
        return x.get("current_counter") if isinstance(x, dict) else None

    hard = block_count("hard")
    clay = block_count("clay")
    legacy_live = block_count("live")
    latest_live = lane.get("settled_quality_valid_unique_match_count")
    counts = market.get("counts") or {}
    total = market.get("total_lanes")
    observed_count = counts.get("lanes_with_any_valid_prospective")
    zero_count = total - observed_count if isinstance(total, int) and isinstance(observed_count, int) else None

    anomalies = []
    if isinstance(latest_live, int) and isinstance(legacy_live, int) and latest_live != legacy_live:
        anomalies.append({
            "code": "LIVE_TENNIS_SOURCE_COUNTER_MISMATCH",
            "three_blocks_value": legacy_live,
            "cumulative_value": latest_live,
            "higher_recency_source": (
                "live_tennis_cumulative"
                if (sources["live_tennis_cumulative"]["source_timestamp_utc"] or "") >
                   (sources["tennis_three_blocks"]["source_timestamp_utc"] or "")
                else "tennis_three_blocks")})
    if total is not None and total != 42:
        anomalies.append({"code": "MARKET_CATALOG_NOT_42", "observed": total})
    if sup and sup.get("total_required_lanes") != 42:
        anomalies.append({"code": "MARKET_SUPERVISOR_NOT_42"})

    fresh = all(v["status"] == "FRESH" for v in sources.values())
    stable_scope = total == 42 and sup.get("total_required_lanes") == 42
    integrity_ok = fresh and stable_scope and not anomalies
    return {
        "schema": "MATRIX_TIMESTAMPED_CURRENT_FIGURES_TRUTH_V1",
        "checked_at_utc": now.isoformat(),
        "checked_at_bogota": now.astimezone(BOGOTA).isoformat(),
        "status": "VERIFIED_CURRENT" if integrity_ok else "FAIL_CLOSED_NOT_ALL_CURRENT",
        "source_freshness": sources,
        "latest_recorded_not_necessarily_current": {
            "tennis_hard_prospective": hard,
            "tennis_clay_prospective": clay,
            "live_tennis_three_block_previous": legacy_live,
            "live_tennis_itf_women_hard_settled_quality_valid": latest_live,
            "live_tennis_global_unique": live.get("global_unique_match_count"),
            "markets_total": total,
            "markets_with_prospectives": observed_count,
            "markets_zero_prospectives": zero_count,
            "market_ledger_rows": counts.get("ledger_rows_total"),
            "market_supervisor_states": sup.get("state_counts"),
            "hybrid_four_model_settled_comparisons": hybrid.get("four_model_verified_settled_count"),
            "hybrid_four_model_future_freezes": hybrid.get("four_model_frozen_future_count"),
            "telegram_governed_candidate_count": telegram.get("candidate_count"),
            "telegram_governed_status": telegram.get("status"),
        },
        "counter_anomalies": anomalies,
        "verified_current_figures_authorized": integrity_ok,
        "source_order_required": ["SOFASCORE", "FLASHSCORE", "AUTHORIZED_FREE_APIS"],
        "no_counter_advance_inferred_from_capture": True,
        "research_model_promoted": False,
        "production_p_matrix_authorized_by_this_report": False,
        "telegram_signal_authorized_by_this_report": False,
        "automatic_wagering": False,
        "real_money": "BLOCKED",
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--output", type=Path,
                   default=Path("matrix-current-figures/MATRIX_TIMESTAMPED_CURRENT_FIGURES.json"))
    args = p.parse_args()
    report = build(args.root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(json.dumps({"status": report["status"], "freshness": {k: v["status"]
        for k, v in report["source_freshness"].items()},
        "figures": report["latest_recorded_not_necessarily_current"],
        "real_money": "BLOCKED"}, sort_keys=True))


if __name__ == "__main__":
    main()
