#!/usr/bin/env python3
"""
validate_dag.py

Deterministic dependency-DAG validator for decomposed epics and tickets.
Runs Kahn's algorithm for cycle detection, checks sizing (--max-points warnings),
flags unknown dependency references as explicit gaps, detects sequencing breaches
(DONE or IN_PROGRESS tickets with incomplete upstream dependencies), excludes
BLOCKED tickets from the ready frontier, and computes status rollups,
topological order, ready frontier, in-progress/blocked nodes, and critical path.

Input JSON schema (file via --input or stdin):
  [
    {"id": "101", "title": "...", "status": "OPEN", "points": 1.0, "depends_on": []},
    {"id": "102", "title": "...", "status": "OPEN", "points": 2.0, "depends_on": ["101"]}
  ]
(Also accepts {"tickets": [...]} wrapper.)

Exit codes:
  0  DAG is acyclic with no gaps, Won't-Do blockers, or sequencing breaches
  1  Invalid arguments, unreadable file, duplicate ticket ID, or malformed input
  2  Cycle detected, unknown dependency gap, Won't-Do blocker, or sequencing breach

Usage:
  python3 <skill-dir>/scripts/validate_dag.py [--input tickets.json] [--max-points 3.0] [--json]
  python3 <skill-dir>/scripts/validate_dag.py --self-test
"""

import argparse
import json
import math
import sys
from collections import deque
from pathlib import Path

DONE_STATES = {"DONE", "CLOSED", "RESOLVED", "COMPLETE", "COMPLETED", "MERGED", "SHIPPED", "FIXED"}
WONT_DO_STATES = {"WONT_DO", "WON'T DO", "NOT_PLANNED", "CLOSED (NOT PLANNED)", "CANCELLED", "CANCELED"}
BLOCKED_STATES = {"BLOCKED", "WAITING", "PAUSED", "IMPEDED"}
IN_PROGRESS_STATES = {"IN_PROGRESS", "IN PROGRESS", "DOING", "STARTED", "IN REVIEW", "IN_REVIEW", "ACTIVE"}
OPEN_STATES = {"OPEN", "BACKLOG", "TODO", "TO DO", "PROPOSED", "READY"}
CANONICAL_ORDER = ("OPEN", "IN_PROGRESS", "BLOCKED", "DONE", "WONT_DO")


def _norm_id(raw: object, context: str) -> str:
    if isinstance(raw, bool) or not isinstance(raw, (str, int)):
        raise ValueError(f"{context} must be a non-empty string or integer: {raw!r}")
    if isinstance(raw, str):
        cleaned = raw.strip()
        if not cleaned:
            raise ValueError(f"{context} must be non-empty")
        return cleaned
    return str(raw)


def _classify_status(raw: object, tid: str, warnings: list[str]) -> tuple[str, str]:
    """Return (raw_upper_status, canonical_status) and record missing/unknown status warnings."""
    if raw is None:
        warnings.append(f"missing_status: {tid} omitted status (defaulted to OPEN)")
        return "OPEN", "OPEN"
    if not isinstance(raw, str):
        raise ValueError(f"ticket {tid} has invalid status: {raw!r}")
    cleaned = raw.strip().upper()
    if not cleaned:
        warnings.append(f"missing_status: {tid} has blank status (defaulted to OPEN)")
        return "OPEN", "OPEN"
    if cleaned in DONE_STATES:
        return cleaned, "DONE"
    if cleaned in WONT_DO_STATES:
        return cleaned, "WONT_DO"
    if cleaned in BLOCKED_STATES:
        return cleaned, "BLOCKED"
    if cleaned in IN_PROGRESS_STATES:
        return cleaned, "IN_PROGRESS"
    if cleaned in OPEN_STATES:
        return cleaned, "OPEN"
    warnings.append(f"unknown_status: {tid} has unrecognized status {raw!r} (treated as OPEN)")
    return cleaned, "OPEN"


def analyze_dag(tickets: list[dict], max_points: float = 3.0) -> dict:
    """Validate ticket DAG and compute status rollup, topological order, frontier, and critical path."""
    if isinstance(max_points, bool) or not isinstance(max_points, (int, float)) or not math.isfinite(max_points) or max_points <= 0:
        raise ValueError(f"max_points must be a positive finite number: {max_points!r}")

    nodes: dict[str, dict] = {}
    gaps: list[str] = []
    warnings: list[str] = []
    unestimated_tickets: list[str] = []

    for idx, t in enumerate(tickets):
        if not isinstance(t, dict):
            raise ValueError(f"ticket at index {idx} must be an object")
        tid = _norm_id(t.get("id"), f"ticket at index {idx} 'id'")
        if tid in nodes:
            raise ValueError(f"duplicate_ticket_id: {tid}")

        pts = t.get("points")
        if pts is None:
            unestimated_tickets.append(tid)
            warnings.append(f"missing_points: {tid} omitted points estimate (counted as 0.0 pt)")
            pts_val = 0.0
        else:
            if isinstance(pts, bool) or not isinstance(pts, (int, float)) or not math.isfinite(pts) or pts < 0:
                raise ValueError(f"ticket {tid} has invalid points: {pts!r}")
            pts_val = float(pts)
            if pts_val > max_points:
                warnings.append(f"oversized_ticket: {tid} is {pts_val} pt (> {max_points} pt limit)")

        raw_deps = t.get("depends_on")
        if raw_deps is None:
            raw_deps = []
        if not isinstance(raw_deps, list):
            raise ValueError(f"ticket {tid} depends_on must be a list")
        deps: list[str] = []
        seen_in_ticket: set[str] = set()
        for d in raw_deps:
            dep_id = _norm_id(d, f"ticket {tid} dependency id")
            if dep_id not in seen_in_ticket:
                seen_in_ticket.add(dep_id)
                deps.append(dep_id)

        raw_status, canonical_status = _classify_status(t.get("status"), tid, warnings)
        nodes[tid] = {
            "id": tid,
            "title": t.get("title") or "",
            "status": raw_status,
            "canonical_status": canonical_status,
            "points": pts_val,
            "depends_on": deps,
        }

    status_summary: dict[str, object] = {
        st: {"count": 0, "points": 0.0} for st in CANONICAL_ORDER
    }
    for node in nodes.values():
        bucket = status_summary[node["canonical_status"]]
        bucket["count"] += 1
        bucket["points"] = round(bucket["points"] + node["points"], 2)
    status_summary["unestimated_tickets"] = sorted(unestimated_tickets)

    indegree: dict[str, int] = {tid: 0 for tid in nodes}
    dependents: dict[str, list[str]] = {tid: [] for tid in nodes}
    wont_do_blockers: list[dict] = []
    sequencing_breaches: list[dict] = []

    for tid in sorted(nodes):
        node = nodes[tid]
        for dep in node["depends_on"]:
            if dep == tid:
                gaps.append(f"self_loop: {tid} depends on itself")
            if dep not in nodes:
                gaps.append(f"unknown_dependency: {tid} depends on missing id {dep!r}")
                continue
            indegree[tid] += 1
            dependents[dep].append(tid)
            dep_node = nodes[dep]
            if node["canonical_status"] not in ("DONE", "WONT_DO") and dep_node["canonical_status"] == "WONT_DO":
                wont_do_blockers.append({
                    "ticket": tid,
                    "blocked_by": dep,
                    "blocker_status": dep_node["status"],
                })
            if node["canonical_status"] in ("DONE", "IN_PROGRESS") and dep_node["canonical_status"] != "DONE":
                sequencing_breaches.append({
                    "ticket": tid,
                    "ticket_status": node["status"],
                    "upstream": dep,
                    "upstream_status": dep_node["status"],
                })

    # Kahn's algorithm
    queue = deque(sorted(tid for tid, deg in indegree.items() if deg == 0))
    topo_order: list[str] = []
    while queue:
        curr = queue.popleft()
        topo_order.append(curr)
        for nxt in sorted(dependents[curr]):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)

    cycle_nodes = sorted(tid for tid in nodes if tid not in topo_order)
    acyclic = len(cycle_nodes) == 0 and not any(g.startswith("self_loop:") for g in gaps)

    ready_frontier: list[str] = []
    in_progress: list[str] = []
    blocked: list[dict] = []
    for tid in sorted(nodes):
        node = nodes[tid]
        cstatus = node["canonical_status"]
        if cstatus in ("DONE", "WONT_DO"):
            continue
        unmet = [
            dep
            for dep in node["depends_on"]
            if dep in nodes and nodes[dep]["canonical_status"] != "DONE"
        ]
        unknown = [dep for dep in node["depends_on"] if dep not in nodes]
        waiting_on = unmet + unknown
        if cstatus == "BLOCKED":
            blocked.append({
                "id": tid,
                "waiting_on": waiting_on,
                "reason": "upstream_dependencies" if waiting_on else "external_status_blocked",
            })
        elif waiting_on or tid in cycle_nodes:
            blocked.append({
                "id": tid,
                "waiting_on": waiting_on,
                "reason": "cycle" if (tid in cycle_nodes and not waiting_on) else "upstream_dependencies",
            })
        elif cstatus == "IN_PROGRESS":
            in_progress.append(tid)
        else:
            ready_frontier.append(tid)

    # Critical path among executable incomplete nodes when acyclic
    critical_path: list[str] = []
    critical_points = 0.0
    if acyclic:
        unexecutable: set[str] = set()
        for tid in topo_order:
            node = nodes[tid]
            if node["canonical_status"] == "WONT_DO":
                unexecutable.add(tid)
                continue
            if any(dep not in nodes or dep in unexecutable for dep in node["depends_on"]):
                unexecutable.add(tid)

        best_weight: dict[str, float] = {}
        best_prev: dict[str, str | None] = {}
        for tid in topo_order:
            node = nodes[tid]
            if node["canonical_status"] in ("DONE", "WONT_DO") or tid in unexecutable:
                continue
            valid_deps = [d for d in node["depends_on"] if d in best_weight]
            if not valid_deps:
                best_weight[tid] = node["points"]
                best_prev[tid] = None
            else:
                parent = max(valid_deps, key=lambda d: (best_weight[d], d))
                best_weight[tid] = best_weight[parent] + node["points"]
                best_prev[tid] = parent
        if best_weight:
            end_node = max(best_weight, key=lambda k: (best_weight[k], k))
            critical_points = round(best_weight[end_node], 2)
            cur: str | None = end_node
            while cur is not None:
                critical_path.append(cur)
                cur = best_prev[cur]
            critical_path.reverse()

    ok = (
        acyclic
        and len(wont_do_blockers) == 0
        and len(sequencing_breaches) == 0
        and len(gaps) == 0
    )
    return {
        "ok": ok,
        "acyclic": acyclic,
        "ticket_count": len(nodes),
        "max_points": float(max_points),
        "status_summary": status_summary,
        "topological_order": topo_order if acyclic else [],
        "cycle_nodes": cycle_nodes,
        "ready_frontier": ready_frontier,
        "in_progress": in_progress,
        "blocked": blocked,
        "critical_path": critical_path,
        "critical_path_points": critical_points,
        "wont_do_blockers": wont_do_blockers,
        "sequencing_breaches": sequencing_breaches,
        "warnings": warnings,
        "gaps": gaps,
    }


def _self_test() -> int:
    sample = [
        {"id": "101", "title": "Schema", "status": "OPEN", "points": 1.0, "depends_on": []},
        {"id": "102", "title": "Auth", "status": "DONE", "points": 1.0, "depends_on": []},
        {"id": "103", "title": "API", "status": "OPEN", "points": 2.0, "depends_on": ["101", "102"]},
        {"id": "104", "title": "Paused", "status": "BLOCKED", "points": 1.0, "depends_on": []},
    ]
    res = analyze_dag(sample)
    assert res["ok"] is True
    assert res["ready_frontier"] == ["101"]
    assert res["critical_path"] == ["101", "103"]
    assert res["critical_path_points"] == 3.0
    assert any(b["id"] == "104" and b["reason"] == "external_status_blocked" for b in res["blocked"])

    breach = [
        {"id": "201", "status": "OPEN", "points": 1.0, "depends_on": []},
        {"id": "202", "status": "DONE", "points": 1.0, "depends_on": ["201"]},
    ]
    breach_res = analyze_dag(breach)
    assert breach_res["ok"] is False and len(breach_res["sequencing_breaches"]) == 1

    cyc = [
        {"id": "A", "status": "OPEN", "points": 1.0, "depends_on": ["B"]},
        {"id": "B", "status": "OPEN", "points": 1.0, "depends_on": ["A"]},
    ]
    cyc_res = analyze_dag(cyc)
    assert cyc_res["ok"] is False and cyc_res["acyclic"] is False
    print("self-test : PASS")
    return 0


def _format_text(result: dict) -> str:
    lines = [
        f"DAG : {'PASS' if result['ok'] else 'FAIL'} (tickets={result['ticket_count']}, acyclic={result['acyclic']})",
    ]
    summary = result["status_summary"]
    counts = ", ".join(f"{st}={summary[st]['count']}" for st in CANONICAL_ORDER)
    lines.append(f"Status summary : {counts}")
    lines.append(f"Ready frontier : {', '.join(result['ready_frontier']) or 'none'}")
    if result["in_progress"]:
        lines.append(f"In progress    : {', '.join(result['in_progress'])}")
    if result["blocked"]:
        blocked_desc = [
            f"{b['id']} ({', '.join(b['waiting_on']) if b['waiting_on'] else b['reason']})"
            for b in result["blocked"]
        ]
        lines.append(f"Blocked        : {'; '.join(blocked_desc)}")
    lines.append(f"Critical path  : {' -> '.join(result['critical_path']) or 'none'} ({result['critical_path_points']} pt)")
    if result["cycle_nodes"]:
        lines.append(f"CYCLE: {', '.join(result['cycle_nodes'])}")
    for wb in result["wont_do_blockers"]:
        lines.append(f"WONT_DO_BLOCKER: {wb['ticket']} blocked by {wb['blocked_by']} ({wb['blocker_status']})")
    for sb in result["sequencing_breaches"]:
        lines.append(
            f"SEQUENCING_BREACH: {sb['ticket']} ({sb['ticket_status']}) precedes incomplete upstream "
            f"{sb['upstream']} ({sb['upstream_status']})"
        )
    for w in result["warnings"]:
        lines.append(f"WARN: {w}")
    for g in result["gaps"]:
        lines.append(f"GAP: {g}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, help="JSON file containing ticket DAG (reads stdin if omitted)")
    ap.add_argument("--max-points", type=float, default=3.0, help="Single-ticket point threshold before oversized warning (default: 3.0)")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--self-test", action="store_true", help="Run built-in assertions and exit")
    args = ap.parse_args(argv)

    if args.self_test:
        return _self_test()

    try:
        raw_text = args.input.read_text(encoding="utf-8") if args.input else sys.stdin.read()
        data = json.loads(raw_text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"error: failed to read input JSON: {exc}", file=sys.stderr)
        return 1

    tickets = data.get("tickets") if isinstance(data, dict) else data
    if not isinstance(tickets, list):
        print("error: input JSON must be a list of ticket objects or {'tickets': [...]}", file=sys.stderr)
        return 1

    try:
        result = analyze_dag(tickets, max_points=args.max_points)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(_format_text(result))

    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
