#!/usr/bin/env python3
"""
run_evals.py

Deterministic skill evaluation harness supporting schema verification,
metadata-only trigger routing evaluation, and paired task benchmark aggregation.

Modes:
  schema    Strict validation of evals/evals.json schema, files[], and 100%
            workflows/*.md coverage (exit 0 on pass, 1 on fail).
  triggers  Build metadata-only skill catalog from all sibling skills and
            either output ready-to-run routing judge prompts (--runner dry-run)
            or score live CLI routing (--runner agy|claude) against recall and
            false-positive-rate thresholds.
  tasks     Emit paired with_skill/baseline task manifests, or aggregate
            grading.json + timing.json files under --grade-dir into a
            benchmark summary.

            Expected --grade-dir layout:
              <workspace>/iteration-N/<eval_dir>/<variant>/
                grading.json  {"run_id": "...", "expectations": [{"text": "...", "passed": true, "evidence": "..."}]}
                timing.json   {"total_tokens": <int>, "duration_ms": <int>}  # or "total_duration_seconds": <float>
            where <eval_dir> matches manifests.json (e.g. eval-1-case-name) and
            <variant> is one of with_skill, without_skill, or old_skill.

Usage:
  python3 <skill-dir>/scripts/run_evals.py --mode schema <skill-dir> [...]
  python3 <skill-dir>/scripts/run_evals.py --mode triggers <skill-dir> [--runner dry-run|agy|claude] [--out <file>]
  python3 <skill-dir>/scripts/run_evals.py --mode tasks <skill-dir> [--grade-dir <dir>] [--out <path>]
  python3 <skill-dir>/scripts/run_evals.py --self-test
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import validate  # noqa: E402


def load_skill_catalog(skills_root: Path) -> list[dict]:
    """Load metadata-only (name, description) catalog for all skills under skills_root."""
    catalog = []
    if not skills_root.is_dir():
        return catalog
    for entry in sorted(skills_root.iterdir()):
        md = entry / "SKILL.md"
        if not entry.is_dir() or not md.is_file():
            continue
        try:
            meta, _ = validate.split_skill_md(md)
        except ValueError as exc:
            catalog.append({
                "name": entry.name,
                "description": "",
                "error": str(exc),
            })
            continue
        catalog.append({
            "name": str(meta.get("name") or entry.name),
            "description": str(meta.get("description") or "").strip(),
        })
    return catalog


def validate_eval_schema(skill_dir: Path) -> dict:
    """Strictly validate evals/evals.json and referenced eval files for skill_dir."""
    skill_dir = skill_dir.resolve()
    errors = []
    md = skill_dir / "SKILL.md"
    skill_name = skill_dir.name
    if md.is_file():
        try:
            meta, _ = validate.split_skill_md(md)
            skill_name = str(meta.get("name") or skill_dir.name)
        except ValueError as exc:
            errors.append(f"SKILL.md frontmatter error: {exc}")
    else:
        errors.append("SKILL.md not found")

    check, status, detail = validate._check_evals(skill_dir, skill_name, strict_evals=True)
    if status != "PASS":
        errors.append(f"{check}: {detail}")

    evals_path = skill_dir / "evals" / "evals.json"
    eval_count = 0
    trigger_pos = 0
    trigger_neg = 0
    if evals_path.is_file():
        try:
            data = json.loads(evals_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        evals = data.get("evals") or []
        if isinstance(evals, list):
            eval_count = len(evals)
            for idx, item in enumerate(evals):
                if not isinstance(item, dict):
                    continue
                files = item.get("files")
                if files is not None:
                    if not isinstance(files, list):
                        errors.append(f"evals[{idx}].files must be a list")
                    else:
                        for f in files:
                            if not isinstance(f, str) or not f.strip() or f.strip() in (".", "./") or Path(f).is_absolute():
                                errors.append(f"evals[{idx}].files invalid or missing path: {f!r}")
                                continue
                            resolved = (skill_dir / f).resolve()
                            if not resolved.is_relative_to(skill_dir) or resolved == skill_dir or not resolved.exists():
                                errors.append(f"evals[{idx}].files invalid or missing path: {f!r}")
        triggers = data.get("triggers") or []
        if isinstance(triggers, list):
            for idx, trig in enumerate(triggers):
                if not isinstance(trig, dict):
                    continue
                st = trig.get("should_trigger")
                if st is True:
                    trigger_pos += 1
                elif st is False:
                    trigger_neg += 1
                    exp_skill = trig.get("expected_skill")
                    if exp_skill == skill_name:
                        errors.append(f"triggers[{idx}] negative query sets expected_skill to {skill_name!r}")

    return {
        "skill": skill_dir.name,
        "path": str(skill_dir),
        "ok": len(errors) == 0,
        "evals_count": eval_count,
        "positive_triggers": trigger_pos,
        "negative_triggers": trigger_neg,
        "errors": errors,
    }


def build_trigger_prompt(catalog: list[dict], query: str) -> str:
    """Render a metadata-only skill routing evaluation prompt."""
    lines = ["A user query arrived. Available skills (metadata only):"]
    for item in catalog:
        lines.append(f"- {item['name']}: {item['description']}")
    lines.append("")
    lines.append(f"Query: {query}")
    lines.append('Which skill(s) would you load for this query? Reply with names only, comma-separated, or "none".')
    return "\n".join(lines)


def parse_selected_skills(raw_reply: str, valid_names: set[str]) -> list[str]:
    """Extract matched skill names from a judge reply."""
    text = raw_reply.strip().lower()
    if not text or text == "none":
        return []
    tokens = re.split(r"[,\n;]+", text)
    found = []
    for tok in tokens:
        cleaned = re.sub(r"^[-\s*`'\"]+|[`\s.'\"]+$", "", tok)
        if cleaned in valid_names:
            if cleaned not in found:
                found.append(cleaned)
        else:
            for name in sorted(valid_names):
                if re.search(rf"(?:^|[^a-z0-9-]){re.escape(name)}(?:$|[^a-z0-9-])", tok) and name not in found:
                    found.append(name)
    return found


def score_trigger_predictions(cases: list[dict], predictions: list[list[str]], target_skill: str) -> dict:
    """Compute TP, FN, FP, TN, recall, and false-positive rate."""
    tp = fn = fp = tn = 0
    failures = []
    for case, selected in zip(cases, predictions):
        triggered = target_skill in selected
        should = bool(case["should_trigger"])
        if should and triggered:
            tp += 1
        elif should and not triggered:
            fn += 1
            failures.append({"query": case["query"], "should_trigger": True, "selected": selected})
        elif not should and triggered:
            fp += 1
            failures.append({"query": case["query"], "should_trigger": False, "selected": selected})
        else:
            tn += 1
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    return {
        "tp": tp,
        "fn": fn,
        "fp": fp,
        "tn": tn,
        "recall": round(recall, 4),
        "false_positive_rate": round(fpr, 4),
        "failures": failures,
    }


def _run_cli_judge(runner: str, prompt: str) -> str:
    """Run metadata-only routing judge via agy or claude CLI."""
    exe = shutil.which(runner)
    if not exe:
        raise RuntimeError(f"runner CLI not found on PATH: {runner}")
    if runner == "agy":
        cmd = [exe, "-p", prompt]
    elif runner == "claude":
        cmd = [exe, "-p", prompt]
    else:
        raise ValueError(f"unsupported runner: {runner}")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"{runner} exited {proc.returncode}: {(proc.stderr or proc.stdout).strip()}")
    return proc.stdout.strip()


def run_trigger_eval(
    skill_dir: Path,
    skills_root: Path,
    runner: str = "dry-run",
    min_recall: float = 0.9,
    max_fpr: float = 0.1,
) -> dict:
    """Prepare or execute metadata-only trigger routing evaluation for skill_dir."""
    skill_dir = skill_dir.resolve()
    schema = validate_eval_schema(skill_dir)
    if not schema["ok"]:
        return {
            "skill": skill_dir.name,
            "mode": "triggers",
            "runner": runner,
            "ok": False,
            "errors": schema["errors"],
        }

    data = json.loads((skill_dir / "evals" / "evals.json").read_text(encoding="utf-8"))
    target_skill = data["skill_name"]
    cases = data["triggers"]
    catalog = load_skill_catalog(skills_root)
    valid_names = {c["name"] for c in catalog}
    if target_skill not in valid_names:
        return {
            "skill": target_skill,
            "mode": "triggers",
            "runner": runner,
            "ok": False,
            "errors": [f"target skill {target_skill!r} not found in catalog under {skills_root}"],
        }

    prompts = [
        {
            "index": idx,
            "query": c["query"],
            "should_trigger": c["should_trigger"],
            "expected_workflow": c.get("expected_workflow"),
            "expected_skill": c.get("expected_skill"),
            "prompt": build_trigger_prompt(catalog, c["query"]),
        }
        for idx, c in enumerate(cases)
    ]

    if runner == "dry-run":
        return {
            "skill": target_skill,
            "mode": "triggers",
            "runner": "dry-run",
            "ok": True,
            "catalog_size": len(catalog),
            "total_queries": len(prompts),
            "positive_queries": sum(1 for c in cases if c["should_trigger"]),
            "negative_queries": sum(1 for c in cases if not c["should_trigger"]),
            "prompts": prompts,
        }

    predictions = []
    errors = []
    for item in prompts:
        try:
            reply = _run_cli_judge(runner, item["prompt"])
            selected = parse_selected_skills(reply, valid_names)
            item["reply"] = reply
            item["selected"] = selected
            predictions.append(selected)
        except Exception as exc:
            errors.append(f"query[{item['index']}]: {exc}")
            predictions.append([])

    metrics = score_trigger_predictions(cases, predictions, target_skill)
    threshold_ok = (
        not errors
        and metrics["recall"] >= min_recall
        and metrics["false_positive_rate"] <= max_fpr
    )
    return {
        "skill": target_skill,
        "mode": "triggers",
        "runner": runner,
        "ok": threshold_ok,
        "min_recall": min_recall,
        "max_fpr": max_fpr,
        "catalog_size": len(catalog),
        "metrics": metrics,
        "errors": errors,
        "results": prompts,
    }


def aggregate_grade_dir(grade_dir: Path, skill_name: str, iteration: int = 1) -> dict:
    """Aggregate grading.json and timing.json across eval-* directories."""
    grade_dir = grade_dir.resolve()
    configs: dict[str, dict] = {}
    gaps = []

    eval_dirs = sorted(p for p in grade_dir.glob("eval-*") if p.is_dir())
    if not eval_dirs:
        return {
            "skill_name": skill_name,
            "iteration": iteration,
            "ok": False,
            "configurations": [],
            "delta_pass_rate": None,
            "gaps": [f"no eval-* directories found under {grade_dir}"],
        }

    for eval_dir in eval_dirs:
        for variant_dir in sorted(p for p in eval_dir.iterdir() if p.is_dir()):
            variant = variant_dir.name
            grading_file = variant_dir / "grading.json"
            if not grading_file.is_file():
                gaps.append(f"missing {grading_file.relative_to(grade_dir)}")
                continue
            try:
                grading = json.loads(grading_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                gaps.append(f"invalid {grading_file.relative_to(grade_dir)}: {exc}")
                continue
            if not isinstance(grading, dict):
                gaps.append(f"invalid {grading_file.relative_to(grade_dir)}: root must be a JSON object")
                continue
            exps = grading.get("expectations")
            if not isinstance(exps, list) or len(exps) == 0:
                gaps.append(f"invalid or empty expectations in {grading_file.relative_to(grade_dir)}")
                continue

            entry = configs.setdefault(variant, {"passed": 0, "total": 0, "tokens": [], "seconds": []})
            for exp_idx, exp in enumerate(exps):
                if not isinstance(exp, dict) or not isinstance(exp.get("passed"), bool):
                    gaps.append(f"invalid expectation[{exp_idx}] in {grading_file.relative_to(grade_dir)}")
                    continue
                entry["total"] += 1
                if exp["passed"]:
                    entry["passed"] += 1

            timing_file = variant_dir / "timing.json"
            if timing_file.is_file():
                try:
                    timing = json.loads(timing_file.read_text(encoding="utf-8"))
                    if not isinstance(timing, dict):
                        gaps.append(f"invalid {timing_file.relative_to(grade_dir)}: root must be a JSON object")
                    else:
                        tok_val = timing.get("total_tokens")
                        if tok_val is not None:
                            if isinstance(tok_val, (int, float)) and not isinstance(tok_val, bool):
                                entry["tokens"].append(float(tok_val))
                            else:
                                gaps.append(f"invalid timing field 'total_tokens' in {timing_file.relative_to(grade_dir)}")
                        dur_sec = timing.get("total_duration_seconds")
                        dur_ms = timing.get("duration_ms")
                        if dur_sec is not None:
                            if isinstance(dur_sec, (int, float)) and not isinstance(dur_sec, bool):
                                entry["seconds"].append(float(dur_sec))
                            else:
                                gaps.append(f"invalid timing field 'total_duration_seconds' in {timing_file.relative_to(grade_dir)}")
                        elif dur_ms is not None:
                            if isinstance(dur_ms, (int, float)) and not isinstance(dur_ms, bool):
                                entry["seconds"].append(float(dur_ms) / 1000.0)
                            else:
                                gaps.append(f"invalid timing field 'duration_ms' in {timing_file.relative_to(grade_dir)}")
                except (OSError, json.JSONDecodeError) as exc:
                    gaps.append(f"invalid {timing_file.relative_to(grade_dir)}: {exc}")

    if not configs and not gaps:
        gaps.append(f"no variant directories found under {grade_dir}")

    summarized = []
    for name, stats in configs.items():
        pass_rate = stats["passed"] / stats["total"] if stats["total"] else 0.0
        row = {
            "name": name,
            "passed": stats["passed"],
            "total": stats["total"],
            "pass_rate": round(pass_rate, 4),
        }
        if stats["tokens"]:
            mean_tok = sum(stats["tokens"]) / len(stats["tokens"])
            var_tok = sum((x - mean_tok) ** 2 for x in stats["tokens"]) / len(stats["tokens"])
            row["mean_tokens"] = round(mean_tok, 1)
            row["stddev_tokens"] = round(math.sqrt(var_tok), 1)
        if stats["seconds"]:
            row["mean_seconds"] = round(sum(stats["seconds"]) / len(stats["seconds"]), 2)
        summarized.append(row)

    by_name = {c["name"]: c for c in summarized}
    baseline = by_name.get("without_skill") or by_name.get("old_skill")
    with_skill = by_name.get("with_skill")
    delta = None
    if with_skill and baseline:
        delta = round(with_skill["pass_rate"] - baseline["pass_rate"], 4)

    return {
        "skill_name": skill_name,
        "iteration": iteration,
        "ok": len(gaps) == 0 and len(summarized) > 0,
        "configurations": summarized,
        "delta_pass_rate": delta,
        "gaps": gaps,
    }


def build_task_manifests(skill_dir: Path) -> dict:
    """Build paired with_skill and without_skill task run manifests from evals/evals.json."""
    skill_dir = skill_dir.resolve()
    schema = validate_eval_schema(skill_dir)
    if not schema["ok"]:
        return {"skill": skill_dir.name, "mode": "tasks", "ok": False, "errors": schema["errors"]}

    data = json.loads((skill_dir / "evals" / "evals.json").read_text(encoding="utf-8"))
    runs = []
    for item in data["evals"]:
        slug = re.sub(r"[^a-z0-9-]+", "-", item["name"].lower()).strip("-") or str(item["id"])
        eval_slug = f"eval-{item['id']}-{slug}"
        runs.append({
            "eval_dir": eval_slug,
            "metadata": {
                "eval_id": item["id"],
                "eval_name": item["name"],
                "workflow": item.get("workflow"),
                "prompt": item["prompt"],
                "assertions": item.get("assertions", []),
            },
            "with_skill_prompt": (
                f"Execute this task:\n"
                f"- Skill path: {skill_dir}\n"
                f"- First read {skill_dir / 'SKILL.md'} and follow its instructions for the task.\n"
                f"- Task: {item['prompt']}\n"
                f"- Input files: {', '.join(item.get('files') or []) or 'none'}\n"
                f"Work independently. Do not search for other instructions."
            ),
            "without_skill_prompt": (
                f"Execute this task:\n"
                f"- Task: {item['prompt']}\n"
                f"- Input files: {', '.join(item.get('files') or []) or 'none'}\n"
                f"Work independently."
            ),
        })
    return {
        "skill": data["skill_name"],
        "mode": "tasks",
        "ok": True,
        "eval_count": len(runs),
        "runs": runs,
    }


def _self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        s1 = root / "alpha-skill"
        (s1 / "workflows").mkdir(parents=True)
        (s1 / "evals").mkdir(parents=True)
        (s1 / "SKILL.md").write_text(
            "---\nname: alpha-skill\ndescription: Alpha skill. Use when running alpha checks.\n---\n"
            "# Alpha\nSee `@workflows/check.md`.\n"
        )
        (s1 / "workflows" / "check.md").write_text("# Check\nRun check.\n")
        triggers = [{"query": f"alpha check {i}", "should_trigger": True, "expected_workflow": "workflows/check.md"} for i in range(5)]
        triggers += [{"query": f"beta task {i}", "should_trigger": False, "expected_skill": "beta-skill"} for i in range(5)]
        evals = [
            {
                "id": i,
                "name": f"alpha-case-{i}",
                "workflow": "workflows/check.md",
                "prompt": f"Run alpha check {i}",
                "expected_output": "Alpha report",
                "assertions": ["Reports pass/fail"],
            }
            for i in range(3)
        ]
        (s1 / "evals" / "evals.json").write_text(json.dumps({"skill_name": "alpha-skill", "triggers": triggers, "evals": evals}))

        s2 = root / "beta-skill"
        s2.mkdir()
        (s2 / "SKILL.md").write_text("---\nname: beta-skill\ndescription: Beta skill. Use when doing beta tasks.\n---\n# Beta\n")

        schema_res = validate_eval_schema(s1)
        assert schema_res["ok"], schema_res

        trig_res = run_trigger_eval(s1, root, runner="dry-run")
        assert trig_res["ok"] and trig_res["catalog_size"] == 2 and trig_res["total_queries"] == 10, trig_res

        scored = score_trigger_predictions(
            triggers,
            [["alpha-skill"]] * 5 + [["beta-skill"]] * 5,
            "alpha-skill",
        )
        assert scored["recall"] == 1.0 and scored["false_positive_rate"] == 0.0, scored

        task_res = build_task_manifests(s1)
        assert task_res["ok"] and task_res["eval_count"] == 3, task_res

        grade_dir = root / "iter-1"
        for variant, passed in (("with_skill", True), ("without_skill", False)):
            d = grade_dir / "eval-0-alpha-case-0" / variant
            d.mkdir(parents=True)
            (d / "grading.json").write_text(json.dumps({
                "run_id": f"eval-0-{variant}",
                "expectations": [{"text": "Reports pass/fail", "passed": passed, "evidence": "ok"}],
            }))
            (d / "timing.json").write_text(json.dumps({"total_tokens": 1000, "duration_ms": 2000}))

        bench = aggregate_grade_dir(grade_dir, "alpha-skill")
        assert bench["ok"] and bench["delta_pass_rate"] == 1.0, bench

    print("self-test : PASS")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("skills", nargs="*", help="skill directory paths")
    ap.add_argument(
        "--mode",
        choices=("schema", "triggers", "tasks"),
        default="schema",
        help="evaluation mode (default: schema)",
    )
    ap.add_argument(
        "--skills-root",
        type=Path,
        default=None,
        help="directory containing sibling skills for metadata-only catalog (default: parent of target skill)",
    )
    ap.add_argument(
        "--runner",
        choices=("dry-run", "agy", "claude"),
        default="dry-run",
        help="trigger evaluation execution mode (default: dry-run)",
    )
    ap.add_argument("--min-recall", type=float, default=0.9, help="minimum trigger recall (default: 0.9)")
    ap.add_argument("--max-fpr", type=float, default=0.1, help="maximum false-positive rate (default: 0.1)")
    ap.add_argument("--grade-dir", type=Path, default=None, help="directory of eval-* results to aggregate in tasks mode")
    ap.add_argument("--out", type=Path, default=None, help="optional file path to write JSON output")
    ap.add_argument("--json", action="store_true", help="emit JSON output")
    ap.add_argument("--self-test", action="store_true", help="run built-in assertions and exit")
    args = ap.parse_args(argv)

    if args.self_test:
        return _self_test()

    if args.mode == "tasks" and args.grade_dir is not None:
        skill_name = Path(args.skills[0]).resolve().name if args.skills else args.grade_dir.resolve().name
        payload = aggregate_grade_dir(args.grade_dir, skill_name)
        ok = payload["ok"]
    else:
        if not args.skills:
            ap.error("no skill directories given")
        results = []
        ok = True
        for raw_skill in args.skills:
            sdir = Path(raw_skill).resolve()
            if args.mode == "schema":
                res = validate_eval_schema(sdir)
            elif args.mode == "triggers":
                sroot = args.skills_root.resolve() if args.skills_root else sdir.parent
                res = run_trigger_eval(
                    sdir,
                    sroot,
                    runner=args.runner,
                    min_recall=args.min_recall,
                    max_fpr=args.max_fpr,
                )
            else:
                res = build_task_manifests(sdir)
            ok = ok and bool(res.get("ok"))
            results.append(res)
        payload = {"mode": args.mode, "ok": ok, "results": results}

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.json or args.out is None:
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            for item in payload.get("results", [payload]):
                name = item.get("skill") or item.get("skill_name") or "eval"
                status = "PASS" if item.get("ok") else "FAIL"
                print(f"{name} ({args.mode}) : {status}")
                for err in item.get("errors", []):
                    print(f"  error: {err}")
                for gap in item.get("gaps", []):
                    print(f"  gap: {gap}")
                if "metrics" in item:
                    m = item["metrics"]
                    print(f"  recall={m['recall']} fpr={m['false_positive_rate']} (tp={m['tp']} fn={m['fn']} fp={m['fp']} tn={m['tn']})")
                elif "total_queries" in item:
                    print(f"  catalog={item['catalog_size']} queries={item['total_queries']} ({item['positive_queries']}+/{item['negative_queries']}-)")
                elif "eval_count" in item:
                    print(f"  eval_cases={item['eval_count']}")
                elif "delta_pass_rate" in item:
                    print(f"  delta_pass_rate={item['delta_pass_rate']}")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
