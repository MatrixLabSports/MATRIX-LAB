"""Regression: football's scheduled bridge cannot erase tennis and other lanes."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

from tools.matrix_shared_lane_inbox import append_preserving_lanes
from tools import matrix_42_lane_football_freeze_bridge as football


def sample(key, lane="MATCH_WINNER", sport="tennis"):
    return {
        "observation_key": key,
        "record_type": "PROSPECTIVE_PREMATCH_FREEZE",
        "market_lane": lane, "sport": sport, "real_money": "BLOCKED",
        "automatic_wagering": False, "odds_used_to_generate_probability": False,
        "prospective_admitted": True, "target_outcome": None, "settlement": None,
    }


def test_empty_football_must_not_destroy_tennis(tmp_path):
    inbox = tmp_path / "inbox.jsonl"
    ledger = tmp_path / "ledger.jsonl"
    inbox.write_text(json.dumps(sample("tennis:1")) + "\n", encoding="utf-8")
    original = inbox.read_bytes()
    result = append_preserving_lanes(inbox, ledger, [])
    assert inbox.read_bytes() == original
    assert result["new_rows_appended"] == 0


def test_non_destructive_and_idempotent(tmp_path):
    inbox = tmp_path / "inbox.jsonl"
    ledger = tmp_path / "ledger.jsonl"
    first = sample("tennis:1")
    other = sample("half:1", "FIRST_HALF_TOTAL_GOALS_OVER_UNDER", "football")
    inbox.write_text(json.dumps(first) + "\n" + json.dumps(other) + "\n", encoding="utf-8")
    original = inbox.read_bytes()
    added = sample("football:1", "MATCH_RESULT_1X2", "football")
    assert append_preserving_lanes(inbox, ledger, [added])["new_rows_appended"] == 1
    assert inbox.read_bytes().startswith(original)
    assert append_preserving_lanes(inbox, ledger, [added])["new_rows_appended"] == 0
    assert len(inbox.read_text().splitlines()) == 3


def test_invalid_existing_inbox_fails_closed(tmp_path):
    inbox = tmp_path / "inbox.jsonl"
    inbox.write_text("corrupted\n", encoding="utf-8")
    original = inbox.read_bytes()
    try:
        append_preserving_lanes(inbox, tmp_path / "ledger.jsonl", [sample("football:1")])
        assert False, "should fail closed"
    except ValueError:
        assert inbox.read_bytes() == original


def test_production_bridge_main_does_not_clear_tennis_in_empty_football_cycle(tmp_path, monkeypatch):
    source = {
        "schema": "MATRIX_FOOTBALL_PROSPECTIVE_MARKET_FREEZE_V1",
        "frozen_event_count": 0,
        "protections": {
            "future_only": True, "freeze_strictly_before_kickoff": True,
            "missing_feature_imputation": False, "outcomes_read_at_freeze": False,
            "odds_used_to_generate_probability": False,
            "automatic_wagering": False, "real_money": "BLOCKED",
        }, "rows": [],
    }
    path = tmp_path / "source.json"
    path.write_text(json.dumps(source), encoding="utf-8")
    inbox = tmp_path / "inbox.jsonl"
    inbox.write_text(json.dumps(sample("tennis:hard:1")) + "\n", encoding="utf-8")
    original = inbox.read_bytes()
    audit = tmp_path / "audit.json"
    monkeypatch.setattr(sys, "argv", ["bridge", "--source", str(path),
                       "--inbox", str(inbox), "--ledger", str(tmp_path / "ledger.jsonl"),
                       "--audit-out", str(audit)])
    football.main()
    assert inbox.read_bytes() == original
    report = json.loads(audit.read_text(encoding="utf-8"))
    assert report["shared_inbox_preservation"]["existing_inbox_rows_preserved"] == 1
    assert report["shared_inbox_preservation"]["new_rows_appended"] == 0


def test_football_bridge_preserves_tennis_and_writes_five_lanes(tmp_path, monkeypatch):
    source = {
        "schema":"MATRIX_FOOTBALL_PROSPECTIVE_MARKET_FREEZE_V1",
        "frozen_event_count": 1,
        "protections": {
            "future_only": True, "freeze_strictly_before_kickoff": True,
            "missing_feature_imputation": False, "outcomes_read_at_freeze": False,
            "odds_used_to_generate_probability": False,
            "automatic_wagering": False, "real_money": "BLOCKED",
        },
        "rows":[{
            "fixture_id":"PHYSICAL_TEST_ONLY",
            "kickoff_utc":(datetime.now(timezone.utc)+timedelta(hours=3)).isoformat(),
            "freeze_at_utc":(datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat(),
            "frozen_research_probabilities":{
                "1x2":{"H":0.5,"D":0.25,"A":0.25},"over_2_5":0.6
            },"outcome":None,"settlement_status":"PENDING_FINAL"
        }]
    }
    path = tmp_path / "source.json"
    path.write_text(json.dumps(source), encoding="utf-8")
    inbox = tmp_path / "inbox.jsonl"
    inbox.write_text(json.dumps(sample("tennis:clay:1")) + "\n", encoding="utf-8")
    audit = tmp_path / "audit.json"
    monkeypatch.setattr(sys, "argv", ["bridge", "--source", str(path),
                       "--inbox", str(inbox), "--ledger", str(tmp_path / "ledger.jsonl"),
                       "--audit-out", str(audit)])
    football.main()
    results = [json.loads(v) for v in inbox.read_text().splitlines()]
    assert results[0]["observation_key"] == "tennis:clay:1"
    assert len(results) == 6
    assert json.loads(audit.read_text())["shared_inbox_preservation"]["new_rows_appended"] == 5
