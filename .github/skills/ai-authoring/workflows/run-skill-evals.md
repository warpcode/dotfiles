# Running Skill Evals

Standard workflow for verifying skill schema compliance, metadata-only trigger routing reliability, and paired task benchmark performance using `<skill-dir>/scripts/run_evals.py`.

---

## 1. Required `evals/evals.json` Contract

Every skill package maintains `<skill-dir>/evals/evals.json` with:

- **`skill_name`**: Exact match to the skill folder and frontmatter `name`.
- **`triggers`**: `>= 5` positive queries (`should_trigger: true`) and `>= 5` near-miss negative queries (`should_trigger: false`). Every `workflows/*.md` file MUST appear in at least one positive trigger's `expected_workflow`.
- **`evals`**: `>= 3` realistic task cases, each with `id`, `name`, `prompt`, `expected_output`, non-empty `assertions` list, and (when `workflows/` exists) `workflow` covering every `workflows/*.md` file.

```json
{
  "skill_name": "example-skill",
  "triggers": [
    {
      "query": "Realistic user prompt that should load this skill",
      "should_trigger": true,
      "expected_workflow": "workflows/check.md"
    },
    {
      "query": "Near-miss query sharing keywords that belongs to another skill",
      "should_trigger": false,
      "expected_skill": "other-skill"
    }
  ],
  "evals": [
    {
      "id": 1,
      "name": "descriptive-case-name",
      "workflow": "workflows/check.md",
      "prompt": "Realistic task prompt with concrete inputs",
      "expected_output": "Description of expected output",
      "files": [],
      "assertions": [
        "Objectively verifiable assertion 1"
      ]
    }
  ]
}
```

---

## 2. Step-by-Step Evaluation Workflow

1. **Schema & Workflow Coverage Gate**:
   Run both static validators before testing models:
   - `python3 <skill-dir>/scripts/validate.py --strict-evals <target-skill>`
   - `python3 <skill-dir>/scripts/run_evals.py --mode schema <target-skill>`

2. **Metadata-Only Trigger Routing Benchmark**:
   Simulate Tier-1 skill selection using only `name` + `description` from all sibling skills under `--skills-root`:
   - Generate prompt bundle (dry-run): `python3 <skill-dir>/scripts/run_evals.py --mode triggers <target-skill> --runner dry-run --out <workspace>/trigger-prompts.json` (or `--json`)
   - Run automated CLI judge (when `agy` or `claude` is available): `python3 <skill-dir>/scripts/run_evals.py --mode triggers <target-skill> --runner agy --min-recall 0.9 --max-fpr 0.1`
   - Or dispatch isolated metadata-only judge subagents with each generated prompt from `--runner dry-run` and score recall (`>= 90%`) and false-positive rate (`<= 10%`).
   - Tune frontmatter `description` from missed positives and false-positive near-misses until thresholds pass.

3. **Paired Task Runs (`with_skill` vs. Baseline)**:
   - Generate paired manifests: `python3 <skill-dir>/scripts/run_evals.py --mode tasks <target-skill> --out <workspace>/manifests.json`
   - Spawn `with_skill` and baseline (`without_skill` for new skills; `old_skill` snapshot for edits) in the same turn so conditions match.
   - Store graded outputs under `<workspace>/iteration-N/<eval_dir>/<with_skill|without_skill|old_skill>/` (matching each run's `eval_dir` from `manifests.json`):
     - `grading.json`: `{"run_id": "...", "expectations": [{"text": "...", "passed": true, "evidence": "..."}]}`
     - `timing.json` (when token/duration metrics are reported): `{"total_tokens": <int>, "duration_ms": <int>}` (or `"total_duration_seconds": <float>`)
   - Aggregate benchmark: `python3 <skill-dir>/scripts/run_evals.py --mode tasks <target-skill> --grade-dir <workspace>/iteration-N --out <workspace>/iteration-N/benchmark.json`

4. **Review & Iterate**:
   - Inspect per-case failures, non-discriminating assertions (passing identically without the skill), and token/time regressions.
   - Generalize fixes into `SKILL.md`, `workflows/`, `references/`, or `scripts/` (never patch only for a specific test phrase), then re-run Steps 1–3.
