#!/usr/bin/env python3
"""
validate_dag.py

Deterministic dependency-DAG validator for decomposed epics and tickets.
Runs Kahn's algorithm for cycle detection, checks sizing (>3.0 pt warnings),
flags unknown dependency references as explicit gaps, and computes topological
order, ready frontier, blocked nodes, and critical path.

Input JSON schema (file via --input or stdin):
  [
    {"id": "101", "title": "...", "status": "OPEN", "points": 1.0, "depends_on": []},
    {"id": "102", "title": "...", "status": "OPEN", "points": 2.0, "depends_on": ["101"]}
  ]
(Also accepts {"tickets": [...]} wrapper.)

Exit codes:
  0  DAG is acyclic and all dependency references are valid
  1  Invalid arguments, unreadable file, duplicate ticket ID, or malformed input
  2  Cycle detected, unknown dependency gap, or active node blocked on Won't-Do / Not-Planned dependency

Usage:
  python3 <skill-dir>/scripts/validate_dag.py --input tickets.json [--json]
  python3 <skill-dir>/scripts/validate_dag.py --self-test
"""

import argparse
import json
import math
import sys
from collections import deque
from pathlib import Path

DONE_STATES = {"DONE", "CLOSED", "RESOLVED", "COMPLETE", "MERGED", "SHIPPED", "FIXED"}
WONT_DO_STATES = {"WONT_DO", "WON'T DO", "NOT_PLANNED", "CLOSED (NOT PLANNED)", "CANCELLED", "CANCELED"}


def _norm_status(raw: object) -> str:
    if raw is None:
        return "OPEN"
    if not isinstance(raw, str):
        raise ValueError(f"invalid status: {raw!r}")
    return (raw.strip() or "OPEN").upper()


def analyze_dag(tickets: list[dict]) -> dict:
    """Validate ticket DAG and compute topological order, ready frontier, and critical path."""
    nodes: dict[str, dict] = {}
    gaps: list[str] = []
    warnings: list[str] = []

    for idx, t in enumerate(tickets):
        if not isinstance(t, dict):
            raise ValueError(f"ticket at index {idx} must be an object")
        raw_id = t.get("id")
        if isinstance(raw_id, bool) or not isinstance(raw_id, (str, int)) or (isinstance(raw_id, str) and not raw_id.strip()):
            raise ValueError(f"ticket at index {idx} must be an object with non-empty 'id'")
        tid = str(raw_id)
        if tid in nodes:
            raise ValueError(f"duplicate_ticket_id: {tid}")
        pts = t.get("points")
        if pts is not None:
            if isinstance(pts, bool) or not isinstance(pts, (int, float)) or not math.isfinite(pts) or pts < 0:
                raise ValueError(f"ticket {tid} has invalid points: {pts!r}")
            if pts > 3.0:
                warnings.append(f"oversized_ticket: {tid} is {pts} pt (> 3.0 pt limit)")
        raw_deps = t.get("depends_on")
        if raw_deps is None:
            raw_deps = []
        if not isinstance(raw_deps, list):
            raise ValueError(f"ticket {tid} depends_on must be a list")
        deps = []
        for d in raw_deps:
            if isinstance(d, bool) or not isinstance(d, (str, int)) or (isinstance(d, str) and not d.strip()):
                raise ValueError(f"ticket {tid} has invalid dependency id: {d!r}")
            deps.append(str(d))
        nodes[tid] = {
            "id": tid,
            "title": t.get("title") or "",
            "status": _norm_status(t.get("status")),
            "points": float(pts) if pts is not None else 1.0,
            "depends_on": deps,
        }

    indegree: dict[str, int] = {tid: 0 for tid in nodes}
    dependents: dict[str, list[str]] = {tid: [] for tid in nodes}
    wont_do_blockers: list[dict] = []

    for tid, node in nodes.items():
        seen_deps = set()
        for dep in node["depends_on"]:
            if dep == tid:
                gaps.append(f"self_loop: {tid} depends on itself")
            if dep not in nodes:
                gaps.append(f"unknown_dependency: {tid} depends on missing id {dep!r}")
                continue
            if dep in seen_deps:
                continue
            seen_deps.add(dep)
            indegree[tid] += 1
            dependents[dep].append(tid)
            if node["status"] not in DONE_STATES | WONT_DO_STATES and nodes[dep]["status"] in WONT_DO_STATES:
                wont_do_blockers.append({"ticket": tid, "blocked_by": dep, "blocker_status": nodes[dep]["status"]})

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
    blocked: list[dict] = []
    for tid in sorted(nodes):
        node = nodes[tid]
        if node["status"] in DONE_STATES | WONT_DO_STATES:
            continue
        unmet = [
            dep
            for dep in node["depends_on"]
            if dep in nodes and nodes[dep]["status"] not in DONE_STATES
        ]
        unknown = [dep for dep in node["depends_on"] if dep not in nodes]
        if not unmet and not unknown and tid not in cycle_nodes:
            ready_frontier.append(tid)
        else:
            blocked.append({"id": tid, "waiting_on": unmet + unknown})

    # Critical path among incomplete nodes in DAG when acyclic
    critical_path: list[str] = []
    critical_points = 0.0
    if acyclic:
        best_weight: dict[str, float] = {}
        best_prev: dict[str, str | None] = {}
        for tid in topo_order:
            node = nodes[tid]
            if node["status"] in DONE_STATES | WONT_DO_STATES:
                continue
            valid_deps = [
                d for d in node["depends_on"]
                if d in best_weight
            ]
            if not valid_deps:
                best_weight[tid] = node["points"]
                best_prev[tid] = None
            else:
                parent = max(valid_deps, key=lambda d: best_weight[d])
                best_weight[tid] = best_weight[parent] + node["points"]
                best_prev[tid] = parent
        if best_weight:
            end_node = max(best_weight, key=lambda k: best_weight[k])
            critical_points = round(best_weight[end_node], 2)
            cur: str | None = end_node
            while cur is not None:
                critical_path.append(cur)
                cur = best_prev[cur]
            critical_path.reverse()

    ok = acyclic and len(wont_do_blockers) == 0 and len(gaps) == 0
    return {
        "ok": ok,
        "acyclic": acyclic,
        "ticket_count": len(nodes),
        "topological_order": topo_order if acyclic else [],
        "cycle_nodes": cycle_nodes,
        "ready_frontier": ready_frontier,
        "blocked": blocked,
        "critical_path": critical_path,
        "critical_path_points": critical_points,
        "wont_do_blockers": wont_do_blockers,
        "warnings": warnings,
        "gaps": gaps,
    }


def _self_test() -> int:
    sample = [
        {"id": "101", "title": "Schema", "status": "OPEN", "points": 1.0, "depends_on": []},
        {"id": "102", "title": "Auth", "status": "DONE", "points": 1.0, "depends_on": []},
        {"id": "103", "title": "API", "status": "OPEN", "points": 2.0, "depends_on": ["101", "102"]},
    ]
    res = analyze_dag(sample)
    assert res["ok"] is True
    assert res["ready_frontier"] == ["101"]
    assert res["critical_path"] == ["101", "103"]
    assert res["critical_path_points"] == 3.0

    cyc = [
        {"id": "A", "status": "OPEN", "depends_on": ["B"]},
        {"id": "B", "status": "OPEN", "depends_on": ["A"]},
    ]
    cyc_res = analyze_dag(cyc)
    assert cyc_res["ok"] is False and cyc_res["acyclic"] is False
    print("self-test : PASS")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, help="JSON file containing ticket DAG (reads stdin if omitted)")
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
        result = analyze_dag(tickets)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"DAG : {'PASS' if result['ok'] else 'FAIL'} (tickets={result['ticket_count']}, acyclic={result['acyclic']})")
        print(f"Ready frontier : {', '.join(result['ready_frontier']) or 'none'}")
        print(f"Critical path  : {' -> '.join(result['critical_path']) or 'none'} ({result['critical_path_points']} pt)")
        for w in result["warnings"]:
            print(f"WARN: {w}")
        for g in result["gaps"]:
            print(f"GAP: {g}")

    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
