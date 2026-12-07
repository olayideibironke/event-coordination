---
name: event-planning-coordination-brief
description: Evidence-first event planning and coordination workflow that reconciles attendee signals, vendor quotes, venue constraints and human approvals into linked review drafts.
---

# Event planning & coordination

Use this Skill when a human needs a review-ready event planning package from changing attendance, quotes, venue restrictions, programme details and approvals. **Never invent an external source, quote, floor plan, availability, budget, or approval.** The original stakeholder interview in `interviews/` was conducted by the learner: preserve it unchanged and do not automate an interview.

## 1. Identify sources and approvals

Read the learner's original Work Sim interview and the authoritative event brief, attendee register, budget, supplier quote IDs, calendar, venue coordination page, **official venue floor plan or image**, accessibility and AV records through their permitted access routes. Write their authoritative URL, source role and version into a source manifest. If access is denied or data are missing, mark the source **unavailable** with an owner and human action; do not substitute fabricated records or infer venue layout from memory.

Record fixed constraints from the interview separately from source-dependent facts. **Exercise decisions must use 2026-08-26 at 12:00 Asia/Taipei**, while every source retrieval timestamp must reflect its actual retrieval time. The interview mentions October 17, a TWD 520,000 ceiling, venue access 07:30–18:30, programme 09:30–17:00, twelve ten-minute demos, and three-minute changes; do not treat those as verified vendor or venue facts. A venue booking, deposit, invitation, calendar write or supplier commitment requires a person's approval.

## 2. Normalize and reconcile

Run `python event_planning.py --sources sources.json` once authoritative source URLs are configured. Source manifest entries require `id`, `source_role`, and an authorized `url`. Omitted URLs are recorded as unavailable, not fetched.

When input documents have been independently read and normalized, produce a `planning-data.json` with these fields:

- `as_of`: optional ISO date for explicit scenario testing; the grading business-clock default is **2026-08-26**, not the computer's current date;
- `attendees`: distinct `attendee_id` or `group_id`, `status` (confirmed/pending/cancelled/declined), nonnegative integer `count` and `evidence_id` for each authoritative record;
- `quotes`: `option_id`, `quote_id`, `evidence_id`, `base_cost_twd`, `additional_fees_twd`, `capacity`, `availability` (confirmed/unavailable/unverified), `accessibility_verified`, `scope_verified`, and `valid_until`;
- `changed_source_roles`: names of changed authoritative source roles to invalidate dependent drafts.

**Do not use synthetic data for a submission claiming real source evidence.** Every evidence ID must refer to a real source captured under the authorized access method. Unknown costs, capacity or scope must stay unknown. Expense totals must include additional fees. Check quote validity at the as-of date, and assess feasibility against the documented planning headcount and budget. Treat incomplete evidence as conditional or blocked, not approved.

Run:
```bash
python event_planning.py --sources sources.json --planning-data planning-data.json
python event_planning.py --validate
python -m unittest discover -s tests -v
```

## 3. Inspect the nine-stage chain

Verify the nine JSON snapshots, their source evidence, predecessor hashes, unresolved conditions and:
1. Scope and human approval gates
2. Live source capture and retrieval statuses
3. Hard constraints, assumptions and conflicts
4. Planning headcount, budget baseline, accessibility, schedule
5. Actual quote options and early exclusions
6. Cost, capacity, availability and scope feasibility
7. Trade-offs, human decisions and explicit approvals
8. Affected downstream drafts when source inputs change
9. Publication checks with output hashes

The generated `vendor-comparison.csv` is populated only when traceable quote inputs exist. The `event-plan.md`, `event-calendar.ics` and `draft-communications.md` are review drafts; the workflow must not send messages, book resources, authorize payment or mark decisions approved. Every missing authority must remain visible in the human action queue.

## 4. Re-run after changes

When registration counts, quote price/expiry, venue accessibility, or programme timing changes, identify the earliest affected source, update its evidence and recompute all downstream analyses. Use the `changed_source_roles` field to list the drafts requiring re-review. Save each run's snapshots and hashes before treating newer output as final. Present unresolved facts and alternative trade-offs to the correct human decision owner.

## 5. Validation and submission

Run isolated tests and schema validation; inspect all four output artifacts; verify that evidence IDs resolve to actual source captures; ensure no secrets, source credentials or fictional records are committed. Keep the original interview export untouched, preserve the public `snapshot.schema.json`, and commit code plus legitimate artifacts to the **same learner repository**. The learner—not the agent—handles Google Classroom submission and stakeholder interview. An assessment score is not guaranteed by passing local tests.
