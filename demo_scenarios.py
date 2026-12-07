"""Isolated Challenge C simulation. NEVER counts as real Quillhaven evidence.

Run with: python demo_scenarios.py
Does not call the main nine-stage pipeline or modify submitted deliverables.
Only consumes examples/SYNTHETIC_SCENARIOS.json and writes examples/output/.
"""
import csv
import json
from pathlib import Path

from planning_analysis import affected_outputs, evaluate_quotes, planning_headcount

BASE = Path(__file__).resolve().parent
FIXTURE = BASE / "examples" / "SYNTHETIC_SCENARIOS.json"
OUT = BASE / "examples" / "output"
HEADERS = [
    "scenario", "option_id", "quote_ids", "planning_people", "cost_twd",
    "currency", "feasibility", "availability_status", "evidence_ids",
    "tradeoffs", "unresolved", "approval_status"
]
BANNER = "SYNTHETIC TEST DATA ONLY — NOT REAL QUILLHAVEN SOURCES OR A SUBMISSION EVIDENCE PACKAGE"


def build_demo(fixture=FIXTURE, output_dir=OUT):
    """Generate transparent comparisons that can never be treated as verified evidence."""
    data = json.loads(Path(fixture).read_text(encoding="utf-8"))
    if data.get("_classification") != "SYNTHETIC TEST FIXTURE — NOT QUILLHAVEN BUSINESS DATA OR OFFICIAL EVIDENCE":
        raise ValueError("Only the explicitly synthetic fixture may be used by this demo")
    if not data.get("scenarios") or not data.get("quotes"):
        raise ValueError("The demo requires scenarios and quotes")
    result = []
    for scenario in data["scenarios"]:
        count = planning_headcount(scenario["attendees"])
        if count["status"] != "supported":
            raise ValueError("Invalid synthetic attendance rows")
        reviews = evaluate_quotes(
            data["quotes"], count["people"], as_of=data["business_date"]
        )
        result.append({
            "scenario": scenario["name"],
            "planning_people": count["people"],
            "options": reviews,
            "affected_outputs": affected_outputs(scenario["changed_source_roles"])
        })
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "SIMULATION_ONLY_comparisons.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=HEADERS)
        writer.writeheader()
        for scenario in result:
            for option in scenario["options"]:
                row = {
                    **option, "scenario": scenario["scenario"]
                }
                writer.writerow({
                    key: json.dumps(row.get(key)) if isinstance(row.get(key), list)
                    else ("" if row.get(key) is None else row.get(key))
                    for key in HEADERS
                })
    lines = [
        "# Challenge C — synthetic scenario demonstration",
        "", "**" + BANNER + "**", "",
        "Evaluation business date: **" + data["business_date"] + "** (Asia/Taipei).",
        "",
        "The IDs and monetary amounts in this document are invented **exclusively**",
        "for testing. They must not be used as authoritative event evidence,",
        "a claimed official venue image, the event plan, or a Classroom deliverable.",
    ]
    for scenario in result:
        lines.extend([
            "",
            "## Scenario: " + scenario["scenario"],
            "",
            "- Simulated planning headcount: " + str(scenario["planning_people"]),
            "- Recompute after changes: " + ", ".join(scenario["affected_outputs"]),
            "",
            "| Option | Simulated cost (TWD) | Result | Reason |",
            "| --- | ---: | --- | --- |",
        ])
        for option in scenario["options"]:
            why = "; ".join(option["tradeoffs"] + option["unresolved"]) or "None"
            lines.append(
                "| " + option["option_id"] + " | " + str(option["cost_twd"])
                + " | " + option["feasibility"] + " | " + why + " |"
            )
        lines.append("")
        lines.append("Human approval status: **pending** for all simulated options.")
    lines.extend([
        "",
        "## What this tests",
        "",
        "1. Increased attendance can invalidate a supplier capacity.",
        "2. A supplier with unverified scope stays conditional, even below budget.",
        "3. An over-budget and expired quote stays infeasible.",
        "4. A changed source triggers a reproducible dependency-impact list.",
        "5. The real project must remain blocked until actual authoritative",
        "   sources, including the required official venue floor plan, are retrieved.",
        ""
    ])
    (output_dir / "SIMULATION_ONLY_report.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )
    return result


if __name__ == "__main__":
    print(json.dumps({
        "classification": BANNER, "results": build_demo()
    }, indent=2))
