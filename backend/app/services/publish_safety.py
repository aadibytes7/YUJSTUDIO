"""Pure publication-state and routing invariants, shared by worker and tests."""
from __future__ import annotations

import hashlib


def stable_key(content_id: str, version: int, account_id: str) -> str:
    raw = f"{content_id}:{version}:{account_id}".encode()
    return "pub_v2_" + hashlib.sha256(raw).hexdigest()


def aggregate_status(statuses: list[str]) -> str:
    states = set(statuses)
    if not states:
        return "APPROVED"
    if states == {"PUBLISHED"}:
        return "PUBLISHED"
    if states & {"PUBLISHING", "PROCESSING"}:
        return "PUBLISHING"
    if "UNCERTAIN" in states:
        return "UNCERTAIN"
    if "SCHEDULED" in states:
        return "SCHEDULED"
    if "PUBLISHED" in states:
        return "PARTIALLY_PUBLISHED"
    if states == {"CANCELLED"}:
        return "CANCELLED"
    return "FAILED"


def brands_match(content_brand: str | None, account_brand: str | None) -> bool:
    return bool(content_brand and account_brand and content_brand == account_brand)
