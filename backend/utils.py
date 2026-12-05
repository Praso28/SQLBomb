"""Stage-completion rules.

A stage is complete when the player's query result contains the row that proves
they found the answer, with the columns needed to show it.
"""

from __future__ import annotations


def _num(value, default=0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _stage1(row: dict) -> bool:
    # The real bomb: Airport, signal > 95, battery > 90, constant frequency pattern,
    # signature starting with B9Z, maintained on 2025-03-08.
    return (
        "Airport" in str(row.get("location", ""))
        and _num(row.get("signal_strength")) > 95
        and _num(row.get("battery_level")) > 90
        and "3.7,3.7,3.7" in str(row.get("frequency_pattern", ""))
        and str(row.get("device_signature", "")).startswith("B9Z")
        and "2025-03-08" in str(row.get("last_maintained", ""))
    )


def _stage2(row: dict) -> bool:
    # The defusal code (221) on the Airport bomb's Titanium Detonator or Gold Circuit.
    return (
        row.get("bomb_id") == 2
        and str(row.get("activation_code", "")) == "221"
        and row.get("component_name") in ("Detonator", "Circuit")
        and row.get("material") in ("Titanium", "Gold")
    )


def _stage3(row: dict) -> bool:
    # The suspect who performed the Installation on the Airport bomb.
    return (
        row.get("name") == "Sarah Connor"
        and row.get("action_performed") == "Installation"
        and (row.get("bomb_id") == 2 or "Airport" in str(row.get("location", "")))
    )


_CHECKS = {1: _stage1, 2: _stage2, 3: _stage3}


def check_stage_completion(stage: int, results: list[dict]) -> bool:
    """Return True if ``results`` prove the player solved ``stage``."""
    check = _CHECKS.get(stage)
    if check is None or not results:
        return False
    return any(isinstance(row, dict) and check(row) for row in results)
