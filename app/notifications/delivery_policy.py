from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_POLICY_PATH = Path("config/MATRIX_DELIVERY_CHANNEL_POLICY.json")


def load_delivery_policy(path: str | Path = DEFAULT_POLICY_PATH) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema") != "MATRIX_DELIVERY_CHANNEL_POLICY_V1":
        raise ValueError("MATRIX_DELIVERY_POLICY_SCHEMA_INVALID")
    if payload.get("primary_channel") != "CHATGPT_CONVERSATION":
        raise ValueError("MATRIX_PRIMARY_CHANNEL_NOT_CHATGPT")
    telegram = payload.get("telegram") or {}
    if telegram.get("mode") != "SHADOW_ONLY" or telegram.get("signal_delivery_enabled") is not False:
        raise ValueError("MATRIX_TELEGRAM_MUST_REMAIN_SHADOW_ONLY")
    governance = payload.get("signal_governance") or {}
    required = {
        "real_money": "BLOCKED",
        "automatic_wagering": False,
        "p_matrix_must_preexist_before_odds": True,
        "expected_value_must_be_positive": True,
        "prematch_freeze_required": True,
        "no_backfill_after_kickoff": True,
        "missing_values_are_not_zero": True,
        "uncertified_candidates_must_not_be_presented_as_signals": True,
    }
    for key, expected in required.items():
        if governance.get(key) != expected:
            raise ValueError(f"MATRIX_DELIVERY_GOVERNANCE_MISMATCH:{key}")
    return payload


def telegram_signal_delivery_enabled(path: str | Path = DEFAULT_POLICY_PATH) -> bool:
    policy = load_delivery_policy(path)
    return bool((policy.get("telegram") or {}).get("signal_delivery_enabled"))


def build_telegram_shadow_evidence(generated_at_utc: str) -> dict[str, Any]:
    policy = load_delivery_policy()
    return {
        "schema": "MATRIX_TELEGRAM_CHANNEL_SHADOW_EVIDENCE_V1",
        "generated_at_utc": generated_at_utc,
        "status": "PASS_TELEGRAM_SIGNAL_DISPATCH_DISABLED",
        "primary_channel": policy["primary_channel"],
        "telegram_mode": "SHADOW_ONLY",
        "telegram_signal_delivery_enabled": False,
        "telegram_dispatch_skipped_before_credentials_or_network": True,
        "telegram_code_and_history_retained": True,
        "telegram_monitoring_and_audit_allowed": True,
        "messages_sent": 0,
        "real_money": "BLOCKED",
        "automatic_wagering": False,
        "signal_certification_changed": False,
        "chatgpt_proactive_push_from_chat_alone": False,
        "full_signal_pipeline_certified": False,
    }
