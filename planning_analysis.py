"""Evidence-grounded option review and change propagation for Challenge C.

This module consumes normalized observations from authoritative sources. It never
creates supplier quotes, approvals, venue facts, or attendee counts on its own.
"""
from datetime import date

BUSINESS_DATE = date(2026, 8, 26)
from decimal import Decimal, InvalidOperation

DEPENDENCIES = {
    "attendee-signals": ["planning-headcount", "vendor-comparison.csv", "event-plan.md", "draft-communications.md"],
    "vendor-record": ["vendor-comparison.csv", "event-plan.md", "draft-communications.md"],
    "budget": ["vendor-comparison.csv", "event-plan.md", "draft-communications.md"],
    "venue-page": ["event-plan.md", "event-calendar.ics", "draft-communications.md"],
    "floor-plan-or-image": ["event-plan.md", "draft-communications.md"],
    "calendar": ["event-calendar.ics", "event-plan.md", "draft-communications.md"],
    "event-brief": ["event-plan.md", "event-calendar.ics", "draft-communications.md"],
    "other": ["event-plan.md", "draft-communications.md"],
    "video": ["event-plan.md", "draft-communications.md"],
}
ALLOWED_STATES = {"confirmed", "pending", "cancelled", "declined"}


def planning_headcount(rows):
    """Return a traceable headcount; fail closed on missing or ambiguous records."""
    if not rows:
        return {"people": None, "status": "unverified", "evidence_ids": [], "unresolved": ["No attendee records supplied"]}
    seen = set()
    total, evidence, unresolved = 0, [], []
    for row in rows:
        ref = row.get("attendee_id") or row.get("group_id")
        ev = row.get("evidence_id")
        state = row.get("status")
        qty = row.get("count")
        if not ref or ref in seen or not ev or state not in ALLOWED_STATES or type(qty) is not int or qty < 0:
            unresolved.append("Invalid, duplicate, or untraceable attendee record")
            continue
        seen.add(ref)
        evidence.append(ev)
        if state in ("confirmed", "pending"):
            total += qty
    if unresolved:
        return {"people": None, "status": "unverified", "evidence_ids": sorted(set(evidence)), "unresolved": unresolved}
    return {"people": total, "status": "supported", "rule": "confirmed+pending", "evidence_ids": sorted(set(evidence)), "unresolved": []}


def _money(value):
    try:
        number = Decimal(str(value))
        if not number.is_finite() or number < 0:
            return None
        return number
    except (InvalidOperation, ValueError, TypeError):
        return None


def evaluate_quotes(quotes, people, budget_twd=520000, as_of=None):
    """Assess submitted quoted packages without presuming unverified terms are true.

    Each quote needs a source evidence ID. Missing cost, headcount, scope,
    accessibility, or availability results in conditional/unverified, never feasible.
    """
    as_of = date.fromisoformat(as_of) if as_of else BUSINESS_DATE
    ceiling = _money(budget_twd)
    results = []
    for q in quotes:
        quote_id = q.get("quote_id")
        option_id = q.get("option_id")
        evidence_id = q.get("evidence_id")
        if not option_id or not quote_id or not evidence_id:
            raise ValueError("Every quote must have option_id, quote_id and evidence_id")
        reasons, hard = [], []
        price = _money(q.get("base_cost_twd"))
        extra = _money(q.get("additional_fees_twd"))
        total = price + extra if price is not None and extra is not None else None
        if total is not None and total != total.to_integral_value():
            reasons.append("TWD quote total must be an integer amount")
        if total is None:
            reasons.append("Full cost, including additional fees, is unverified")
        if ceiling is None:
            reasons.append("Budget ceiling is unverified")
        if total is not None and ceiling is not None and total > ceiling:
            hard.append("Quoted total exceeds supplied budget ceiling")
        capacity = q.get("capacity")
        if type(capacity) is not int or capacity < 0 or people is None:
            reasons.append("Capacity or planning headcount is unverified")
        elif capacity < people:
            hard.append("Capacity below planning headcount")
        availability = q.get("availability")
        if availability not in ("confirmed", "unavailable", "unverified"):
            availability = "unverified"
        if availability == "unavailable":
            hard.append("Supplier unavailable")
        if availability != "confirmed":
            reasons.append("Supplier availability is unconfirmed")
        accessible = q.get("accessibility_verified")
        if accessible is False:
            hard.append("Accessibility requirement not met")
        elif accessible is not True:
            reasons.append("Accessibility is unverified")
        valid_until = q.get("valid_until")
        if valid_until:
            try:
                if date.fromisoformat(valid_until) < as_of:
                    hard.append("Quote expired")
            except (TypeError, ValueError):
                reasons.append("Quote validity date is invalid")
        else:
            reasons.append("Quote expiry date is missing")
        if not q.get("scope_verified"):
            reasons.append("Package scope, AV, overtime or setup/teardown coverage unverified")
        verdict = "infeasible" if hard else "conditional" if reasons else "feasible"
        results.append({
            "option_id": option_id, "quote_ids": [quote_id],
            "planning_people": people, "cost_twd": int(total) if total is not None and total == total.to_integral_value() else None,
            "currency": "TWD", "feasibility": verdict,
            "availability_status": availability, "evidence_ids": [evidence_id],
            "tradeoffs": hard, "unresolved": reasons, "approval_status": "pending"
        })
    return results


def affected_outputs(changed_source_roles):
    """Conservative downstream invalidation: identify drafts to recompute."""
    known = set()
    for role in changed_source_roles:
        if role not in DEPENDENCIES:
            raise ValueError(f"Unrecognized source role: {role}")
        known.update(DEPENDENCIES[role])
    return sorted(known)


def review_actions(source_records):
    """Human queue for missing evidence; never silently imply an approval."""
    actions = []
    for s in source_records:
        if s.get("retrieval_status") != "retrieved":
            actions.append({
                "id": "action-" + str(s["id"]),
                "summary": "Obtain/verify " + str(s.get("source_role", "source")) + " from its authorized owner",
                "evidence_ids": [str(s["id"])], "owner": s.get("owner"),
                "rationale": "Source cannot support a recommendation until authoritative evidence is available"
            })
    return actions
