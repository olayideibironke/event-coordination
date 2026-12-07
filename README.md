# Event Planning & Coordination — starter

Build a reusable Skill that compares event options and produces consistent planning drafts.

## Start

1. Read the [formal assignment](https://private-pecorino-70e.notion.site/Project-C-Event-Planning-Coordination-Brief-Learner-assignment-3da0b700541e813a8a91d0741d6ac96a?source=copy_link) for the work and acceptance requirements.
2. Create your own repository from [this starter](https://github.com/GitRollTraining/event-coordination) using **Fork**, then clone your copy and work there.

## Supplied files

| File | Purpose |
|---|---|
| `README.md` | Starting instructions and links. |
| `snapshot.schema.json` | Public snapshot contract; keep it unchanged. |

Create the Skill, implementation and outputs described in the formal assignment. This starter supplies no business workflow implementation.

## Challenge C reproduction

Use Python 3.12. Install the pinned project dependency in the Challenge C environment with `\.venv\Scripts\python.exe -m pip install -r requirements.txt`. Run `\.venv\Scripts\python.exe event_planning.py` for a source-configured run, or pass `--sources path\to\sources.json` where each entry contains an `id`, `source_role`, and optional authorized `url`. An entry without `url` is recorded as `unavailable` without a retrieval attempt. Validate the nine snapshots with `\.venv\Scripts\python.exe event_planning.py --validate`. Run isolated tests with `\.venv\Scripts\python.exe -m unittest discover -s tests -v`.

## Before you work

**Interview rule.** You conduct the stakeholder interview yourself, and the questions are yours. Do not connect a coding agent or any other AI to the interview to run, script, or automate it. The interview transcript is assessed together with the code; a project whose interview was run by an agent is not scored.

- Export your interview as the original Work Sim Markdown, save one final complete file per session under `interviews/`, and commit and push it with your code. Do not rewrite the export. If the export is unavailable, contact the facilitator.

- Use an Agent Skills-capable coding environment. Choose and document your implementation runtime and dependencies; no runtime or install command is supplied here.
- Follow the [shared course guide for session capture](https://classroom.google.com/c/ODcyMjA4NTkwNDk2/m/ODc0NzI2NzQzMzQ2/details) and verify capture is active before implementation. Keep credentials out of the repository.
- Meet the [stakeholder](https://work-sim.catalyte.ai/s/project-c-event-coordination) to understand the work and relevant business sources. Read those online sources through their intended access route; an unavailable source is not permission to substitute repository data.


## Challenge C revision — evidence-aware planning (December 2026)

This revision builds on the original stakeholder interview and the nine-stage snapshot
contract without editing either the original interview or `snapshot.schema.json`.

The planning engine can now normalize a supported attendee count, evaluate quote
feasibility (TWD ceiling, headcount, capacity, fees, scope, accessibility, expiry,
availability), generate a human evidence-gap queue, and identify which draft artifacts
must be reconsidered when source data change.

**No actual source data have been invented.** The existing submitted run remains
blocked wherever authoritative event, vendor, attendee, floor-plan or venue
materials cannot be accessed. A nonempty comparison requires genuine quote records.

### Re-run and verify

From the existing repository directory in PowerShell (with Python 3.12 and the
requirements installed):

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python event_planning.py
python event_planning.py --validate
```

Optional evidence-based run (only after retrieving authorized business sources):

```powershell
python event_planning.py --sources sources.json --planning-data planning-data.json
python event_planning.py --validate
```

The **source manifest** is a JSON array with each `id`, `source_role`,
and authorized `url` for retrieval. Missing URLs remain unavailable rather than
being substituted. The optional planning data JSON accepts:

```json
{
  "as_of": "2026-08-26",
  "attendees": [],
  "quotes": [],
  "changed_source_roles": []
}
```

Add real rows only after reading the underlying sources. Every attendance row
requires a unique `attendee_id` or `group_id`, `status`, `count`, and
`evidence_id`. Every quote requires `option_id`, `quote_id`, `evidence_id`,
`base_cost_twd`, `additional_fees_twd`, `capacity`, `availability`,
`accessibility_verified`, `scope_verified`, and `valid_until`.

For the full procedure, see
[`skill/event-planning-coordination-brief/SKILL.md`](skill/event-planning-coordination-brief/SKILL.md).
The repository includes tests for permitted inputs, missing evidence, infeasible
options, and downstream invalidation.

**Resubmission is a separate action:** Review the changes and test output first.
Then, following the course staff's instructions, unsubmit and resubmit the same
repository URL through Google Classroom. A higher Tacitt score is not guaranteed
by repository changes or local tests alone. Session-recording evidence may be
assessed separately.

## Transparent demonstration (synthetic test data, NOT assignment evidence)

To demonstrate the automation without inventing official Quillhaven sources, use:

```powershell
& .\.venv\Scripts\python.exe demo_scenarios.py
```

This reads `examples/SYNTHETIC_SCENARIOS.json` and creates only:

- `examples/output/SIMULATION_ONLY_comparisons.csv`
- `examples/output/SIMULATION_ONLY_report.md`

These files are clearly labeled fictional test cases. They are **not** actual
vendor quotes, attendee records, approvals, event-source evidence, or an
official floor plan. Do **not** put them in `deliverables/snapshots/evidence/`
or submit them as real business records. They are optional proof of the skill's
behaviour in controlled what-if tests, not a substitute for the task's
mandatory remote-source retrieval.

The demo intentionally includes a baseline headcount of 80 people, a changed
headcount of 120, and three fictional quotes. It demonstrates how increasing
attendance affects capacity feasibility, why an incomplete supplier package
remains conditional, why an expired/over-budget quote is rejected, and which
drafts must be updated. Every simulated approval remains pending.

The normal nine-stage command is still `python event_planning.py`. Its
source status remains **blocked** unless actual permitted external sources,
including an official venue image/floor plan, have been retrieved.
The exercise decision clock is **2026-08-26 12:00 Asia/Taipei**, whereas the
recorded retrieval timestamps must reflect actual retrieval time.

The official interview export remains unchanged. All demonstration data live
in `examples/`, separate from `deliverables/`. Passing CI alone cannot
establish that the assignment's source-evidence requirement has been met.
