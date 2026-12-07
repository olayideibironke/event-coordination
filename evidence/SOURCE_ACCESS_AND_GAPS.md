# Challenge C — Evidence acquisition and review gates

**Purpose:** This is a request-for-evidence checklist, not a replacement for the authoritative source documents. It preserves the correct blocked status until real sources can be obtained. It does not assert that any venue, supplier or programme has been booked or approved.

## Existing verified learner artifacts

- Original, unedited stakeholder interview: `interviews/project-c-event-coordination-20261125-1704.md`
- Public stage contract: `snapshot.schema.json` (unchanged)
- Nine linked JSON stage snapshots and four draft outputs under `deliverables/`
- Reusable Agent Skill: `skill/event-planning-coordination-brief/SKILL.md`
- Source-aware comparison and dependency checks: `planning_analysis.py`

## Interview-supported planning constraints — NOT source confirmation

| Topic | Interview statement | Separate confirmation needed |
| --- | --- | --- |
| Event date | October 17, 2026, as described in stakeholder conversation | Current official event brief |
| Budget ceiling | TWD 520,000 | Approved budget allocations and contingency |
| Access | 07:30–18:30 | Authoritative venue coordination instructions |
| Programme | 09:30–17:00 | Programme owners and keynote commitments |
| Demos | 12 demos, 10 minutes each with 3-minute changeovers | Final team roster, order and rehearsal access |
| Venue | Plenary Hall mentioned | Official venue page, room capacity, restrictions |
| Accessibility | Step-free access, wheelchair seating, staffed quiet room, AV and captions to verify | Official accessibility documentation, walkthrough and floor plan |

**Note:** Even a true statement in the interview is not evidence of a quoted supplier's current price, actual attendee count, venue booking, confirmed capacity, accessibility or approval. The code must not silently promote it to source authority.

## Authoritative source requests

| Source role | Who should supply/access it | Required details |
| --- | --- | --- |
| event-brief | Event owner | Current purpose, date, scope, programme and approval gates |
| attendee-signals | Programme leads / registration owner | Versioned confirmed and pending counts, unique record references |
| vendor-record | Category owners | Multiple real quote IDs, scope, unit/total cost, add-on fees, capacity, expiration, availability |
| budget | Finance | Categories, ceilings, contingency and approval ownership |
| calendar | Programme leads | Keynote, pitch roster, breaks, rehearsal, accessibility walk-through |
| venue-page | Venue / Operations | Venue capacity, access/curfew, freight restrictions, room use |
| floor-plan-or-image | Venue / Operations | **Actual official** floor plan/image and evidence for seating/flow/accessibility |
| other | Operations / AV | Step-free routes, wheelchair positions, quiet room, captioning, AV and vendor logistics |

For each source, capture the authentic location or authorized retrieval URL, record the version/time and a content hash, and keep the origin of every planning decision traceable. If a source is access-protected, obtain access through the programme—do not insert a fake URL into the manifest.

## Remaining reviewer-visible gaps

1. `vendor-comparison.csv` has only a header without actual quotes; this is expected when supplier evidence is missing, but is not a complete side-by-side vendor comparison.
2. The `event-calendar.ics` and event plan remain uncommitted drafts pending programme/venue evidence; they must not imply a confirmed invitation or reservation.
3. Headcount cannot be supported without attendee records.
4. A recommendation needs complete constraints, alternatives, trade-offs and human approval.
5. When new quotes, roster or venue information arrive, rerun all affected stages and verify that calendar, vendor comparison, plan and communications remain consistent.
6. The formal learner assignment should be checked for any additional evaluation-specific requirements before resubmitting.

## Suggested questions for the facilitator

- Are the source documents and official venue page/floor plan supplied inside the original assignment, Work Sim, or another authorized workspace?
- Which access method should we use for attendee records, supplier quotes, budget, and calendar?
- Is a blocked evidence-based submission acceptable when these sources are inaccessible, or is there an official source bundle we should retrieve?
- Is historical agent session capture expected to update after a code-only resubmission?

## Human action boundary

The learner must conduct any further stakeholder interview personally. Never alter the original exported interview; never fabricate quotes, external documents, approvals, login attempts or session-capture records. The evaluation score can change only after the course platform reprocesses the resubmission.
