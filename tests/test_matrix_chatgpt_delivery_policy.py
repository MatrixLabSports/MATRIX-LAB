from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.notifications.delivery_policy import (
    load_delivery_policy,
    telegram_signal_delivery_enabled,
    build_telegram_shadow_evidence,
)


def test_chatgpt_is_primary_and_telegram_is_shadow_only():
    policy = load_delivery_policy()
    assert policy["primary_channel"] == "CHATGPT_CONVERSATION"
    assert policy["telegram"]["mode"] == "SHADOW_ONLY"
    assert policy["telegram"]["signal_delivery_enabled"] is False
    assert telegram_signal_delivery_enabled() is False


def test_all_original_certification_gates_remain_closed_or_required():
    p = load_delivery_policy()["signal_governance"]
    assert p["real_money"] == "BLOCKED"
    assert p["automatic_wagering"] is False
    assert p["p_matrix_must_preexist_before_odds"] is True
    assert p["odds_must_be_strictly_greater_than"] == 1.5
    assert p["expected_value_must_be_positive"] is True
    assert p["prematch_freeze_required"] is True
    assert p["no_backfill_after_kickoff"] is True
    assert p["missing_values_are_not_zero"] is True


def test_shadow_evidence_never_claims_signal_pipeline_certification():
    evidence = build_telegram_shadow_evidence("2026-12-09T00:00:00Z")
    assert evidence["status"] == "PASS_TELEGRAM_SIGNAL_DISPATCH_DISABLED"
    assert evidence["messages_sent"] == 0
    assert evidence["telegram_signal_delivery_enabled"] is False
    assert evidence["signal_certification_changed"] is False
    assert evidence["full_signal_pipeline_certified"] is False


def test_policy_fails_closed_if_telegram_delivery_is_reenabled(tmp_path: Path):
    source = Path("config/MATRIX_DELIVERY_CHANNEL_POLICY.json")
    policy = json.loads(source.read_text(encoding="utf-8"))
    policy["telegram"]["signal_delivery_enabled"] = True
    target = tmp_path / "policy.json"
    target.write_text(json.dumps(policy), encoding="utf-8")
    with pytest.raises(ValueError, match="MATRIX_TELEGRAM_MUST_REMAIN_SHADOW_ONLY"):
        load_delivery_policy(target)
