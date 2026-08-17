"""
Linkability scorer.

Purely local, purely arithmetic on strings YOU provide -- no network calls.
Estimates how easily an outside observer could link two identities of yours
(e.g. a "real name" account and a throwaway) based on surface similarity:
shared usernames, near-identical handles, shared email local-parts, etc.

This does not access any account content. It just compares the identifier
strings themselves.
"""

from __future__ import annotations
from dataclasses import dataclass
from difflib import SequenceMatcher


@dataclass
class LinkabilityFinding:
    identity_a: str
    identity_b: str
    score: float  # 0.0 (unlinkable-looking) to 1.0 (near identical)
    reasons: list


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _email_local_part(email: str) -> str:
    return email.split("@")[0] if "@" in email else email


def compare_identities(identities: list[str]) -> list[LinkabilityFinding]:
    """
    identities: list of raw strings (usernames, email local-parts, display
    names) that you use across different, supposedly-separate accounts.
    Returns pairwise linkability findings, worst offenders first.
    """
    findings = []
    normed = [(_email_local_part(i), i) for i in identities]

    for idx_a in range(len(normed)):
        for idx_b in range(idx_a + 1, len(normed)):
            a_norm, a_raw = normed[idx_a]
            b_norm, b_raw = normed[idx_b]

            sim = _similarity(a_norm, b_norm)
            reasons = []

            if a_norm.lower() == b_norm.lower():
                sim = 1.0
                reasons.append("Identical core string")
            elif a_norm.lower() in b_norm.lower() or b_norm.lower() in a_norm.lower():
                sim = max(sim, 0.75)
                reasons.append("One identifier is a substring of the other")

            if sim >= 0.5 and not reasons:
                reasons.append(f"High textual similarity ({sim:.0%})")

            if sim > 0.15:  # skip near-zero noise
                findings.append(LinkabilityFinding(a_raw, b_raw, round(sim, 2), reasons))

    findings.sort(key=lambda f: f.score, reverse=True)
    return findings


def risk_label(score: float) -> str:
    if score >= 0.85:
        return "HIGH - very likely linkable at a glance"
    if score >= 0.5:
        return "MEDIUM - linkable with light effort"
    if score >= 0.25:
        return "LOW - linkable only with deliberate cross-referencing"
    return "MINIMAL"
