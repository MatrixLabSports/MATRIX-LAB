"""Contract: old sources never become 'current' merely by printing a dashboard."""
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
from tools.matrix_current_figures_snapshot import build, SOURCES


NOW = datetime(2026, 11, 30, 7, 15, tzinfo=timezone.utc)


def fixture(tmp_path: Path, minutes=5):
    when = (NOW - timedelta(minutes=minutes)).isoformat()
    payloads = {
        "tennis_three_blocks": {"blocks": {"hard": {"current_counter": 405},
              "clay": {"current_counter": 3}, "live": {"current_counter": 240}}},
        "live_tennis_cumulative": {"lanes": {"itf|women|hard": {
              "settled_quality_valid_unique_match_count": 241}},
              "global_unique_match_count": 2777},
        "markets_42_registry": {"total_lanes": 42, "counts": {
              "lanes_with_any_valid_prospective": 17, "ledger_rows_total": 8806}},
        "markets_42_supervisor": {"total_required_lanes": 42,
              "state_counts": {"ACTIVE": 2, "LAB": 40}},
        "hybrid_four_model": {"four_model_verified_settled_count": 37,
              "four_model_frozen_future_count": 0},
        "telegram_browser_intake": {"candidate_count": 0,
              "status": "NO_GOVERNED_CANONICAL_ROWS"},
    }
    for key, (rel, _) in SOURCES.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"generated_at_utc": when, **payloads[key]}),
                     encoding="utf-8")
    return payloads


def test_different_tennis_counters_remain_visible_without_fake_reconciliation(tmp_path):
    fixture(tmp_path)
    r = build(tmp_path, now_utc=NOW)
    x = r["latest_recorded_not_necessarily_current"]
    assert x["tennis_hard_prospective"] == 405
    assert x["tennis_clay_prospective"] == 3
    assert x["live_tennis_three_block_previous"] == 240
    assert x["live_tennis_itf_women_hard_settled_quality_valid"] == 241
    assert r["counter_anomalies"][0]["code"] == "LIVE_TENNIS_SOURCE_COUNTER_MISMATCH"
    assert r["status"] == "FAIL_CLOSED_NOT_ALL_CURRENT"


def test_fresh_reconciled_sources_can_be_verified_as_current(tmp_path):
    fixture(tmp_path)
    p = tmp_path / SOURCES["tennis_three_blocks"][0]
    j = json.loads(p.read_text())
    j["blocks"]["live"]["current_counter"] = 241
    p.write_text(json.dumps(j), encoding="utf-8")
    r = build(tmp_path, now_utc=NOW)
    assert r["status"] == "VERIFIED_CURRENT"
    assert r["latest_recorded_not_necessarily_current"]["markets_zero_prospectives"] == 25
    assert r["latest_recorded_not_necessarily_current"]["market_ledger_rows"] == 8806
    assert r["production_p_matrix_authorized_by_this_report"] is False


def test_stale_but_plausible_counters_are_not_current(tmp_path):
    fixture(tmp_path)
    p = tmp_path / SOURCES["tennis_three_blocks"][0]
    data = json.loads(p.read_text())
    data["generated_at_utc"] = (NOW - timedelta(hours=5)).isoformat()
    p.write_text(json.dumps(data))
    r = build(tmp_path, now_utc=NOW)
    assert r["source_freshness"]["tennis_three_blocks"]["status"] == "STALE"
    assert r["verified_current_figures_authorized"] is False


def test_missing_source_blocks_current_label(tmp_path):
    fixture(tmp_path)
    (tmp_path / SOURCES["markets_42_registry"][0]).unlink()
    r = build(tmp_path, now_utc=NOW)
    assert r["source_freshness"]["markets_42_registry"]["status"] == "MISSING"
    assert r["verified_current_figures_authorized"] is False


def test_future_source_does_not_get_treated_as_fresh(tmp_path):
    fixture(tmp_path)
    p = tmp_path / SOURCES["telegram_browser_intake"][0]
    data = json.loads(p.read_text())
    data["generated_at_utc"] = (NOW + timedelta(hours=2)).isoformat()
    p.write_text(json.dumps(data))
    r = build(tmp_path, now_utc=NOW)
    assert r["source_freshness"]["telegram_browser_intake"]["status"] == "INVALID_FUTURE_TIMESTAMP"
    assert r["status"] == "FAIL_CLOSED_NOT_ALL_CURRENT"


def test_42_market_scope_fail_closed(tmp_path):
    fixture(tmp_path)
    p = tmp_path / SOURCES["markets_42_registry"][0]
    data = json.loads(p.read_text())
    data["total_lanes"] = 41
    p.write_text(json.dumps(data))
    r = build(tmp_path, now_utc=NOW)
    assert any(x["code"] == "MARKET_CATALOG_NOT_42" for x in r["counter_anomalies"])
    assert r["verified_current_figures_authorized"] is False


def test_wagering_and_promotion_protections_always_disabled(tmp_path):
    fixture(tmp_path)
    r = build(tmp_path, now_utc=NOW)
    assert r["automatic_wagering"] is False
    assert r["real_money"] == "BLOCKED"
    assert r["research_model_promoted"] is False
    assert r["telegram_signal_authorized_by_this_report"] is False
