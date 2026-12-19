#!/usr/bin/env bash
# Determine which test files a repository's CI actually executes.
#
# Motivation: a PR that claims "all tests pass" is only meaningful if some
# workflow runs those tests. This script reports the gap between the test files
# present on a ref and the test paths CI references, so reviewers can flag
# unverified verification claims instead of trusting them.
#
# Usage:
#   audit_ci_test_coverage.sh [--repo <owner>/<repo>] [--ref <ref>] [--local] [path ...]
#
# Options:
#   --repo <owner>/<repo>  GitHub repo to inspect. Default: origin's owner/repo.
#   --ref <ref>            Ref to inspect. Default: origin/master (falls back to
#                          origin/main). Ignored with --local.
#   --local                Inspect the local working tree instead of a remote ref.
#                          Use for read-only reconnaissance only.
#   --self-test            Run built-in sanity check and exit.
#   -h, --help             Show this help and exit.
#
# Exit codes:
#   0  Coverage inspected successfully.
#   1  Bad usage, or the ref/repo could not be resolved.

set -euo pipefail

_SELF_TEST_TMP=""
cleanup_self_test() {
  if [[ -n "${_SELF_TEST_TMP}" && -d "${_SELF_TEST_TMP}" ]]; then
    rm -rf "${_SELF_TEST_TMP}"
  fi
}

run_self_test() {
  local script_path out cmd
  script_path="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
  if [[ -z "${BASH_VERSINFO[0]:-}" || "${BASH_VERSINFO[0]}" -lt 4 ]]; then
    echo "self-test : FAIL (bash >= 4 required)" >&2
    exit 1
  fi
  for cmd in git grep sed; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "self-test : FAIL (missing $cmd)" >&2; exit 1; }
  done
  _SELF_TEST_TMP="$(mktemp -d)"
  trap cleanup_self_test EXIT
  (
    cd "$_SELF_TEST_TMP"
    git init -q
    mkdir -p .github/workflows tests
    printf 'name: ci\njobs:\n  test:\n    steps:\n      - run: python3 tests/test_sample.py\n' > .github/workflows/ci.yml
    printf 'import unittest\n' > tests/test_sample.py
    git add .github/workflows/ci.yml tests/test_sample.py
    git -c user.name="Self Test" -c user.email="selftest@example.com" commit -q -m "init"
    out="$(bash "$script_path" --local)"
    [[ "$out" == *"tests/test_sample.py"* && "$out" == *".github/workflows/ci.yml"* ]] || {
      echo "self-test : FAIL (unexpected output)" >&2
      exit 1
    }
  )
  echo "self-test : PASS"
  exit 0
}

repo=""
ref=""
local_mode=0
paths=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo)  repo="${2:-}"; shift 2 ;;
    --ref)   ref="${2:-}"; shift 2 ;;
    --local) local_mode=1; shift ;;
    --self-test) run_self_test ;;
    -h|--help) sed -n '2,23p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    --)      shift; paths+=("$@"); break ;;
    -*)      echo "error: unknown option $1" >&2; exit 1 ;;
    *)       paths+=("$1"); shift ;;
  esac
done

if [[ -z "$repo" ]]; then
  # `|| true`: under `set -euo pipefail` a repo with no `origin` remote made the
  # failed `git remote get-url` abort the whole script with exit 2 and no
  # message, instead of the intended "pass --repo" diagnostic.
  repo="$(git remote get-url origin 2>/dev/null |
          sed -E 's#^(git@[^:]+:|https?://[^/]+/)##; s#\.git$##' || true)"
  if [[ -z "$repo" && $local_mode -eq 1 ]]; then
    repo="$(basename "$(pwd)")"
  fi
fi
[[ -n "$repo" ]] || { echo "error: could not determine repo; pass --repo" >&2; exit 1; }

if [[ $local_mode -eq 0 ]]; then
  if [[ -z "$ref" ]]; then
    for candidate in origin/master origin/main; do
      if git rev-parse --verify -q "$candidate" >/dev/null; then ref="$candidate"; break; fi
    done
  fi
  [[ -n "$ref" ]] || { echo "error: could not determine ref; pass --ref" >&2; exit 1; }
fi

# Fetch all files on the ref into an index we can grep uniformly.
list_files() {
  if [[ $local_mode -eq 1 ]]; then
    git ls-files
  else
    git ls-tree -r --name-only "$ref"
  fi
}

file_body() {
  local path="$1"
  if [[ $local_mode -eq 1 ]]; then
    [[ -f "$path" ]] && cat -- "$path" || echo "warning: missing working-tree file $path" >&2
  else
    git show "$ref:$path" || echo "warning: failed to read $ref:$path" >&2
  fi
}

echo "== repo: $repo"
echo "== ref : $([[ $local_mode -eq 1 ]] && echo '(working tree)' || echo "$ref")"
echo

# --- Test files present -------------------------------------------------------
mapfile -t all_tests < <(
  list_files | grep -E '(^|/)(tests?/.*|[^/]*_test\.[a-z]+|test_[^/]*\.[a-z]+)$' |
    grep -E '\.(py|js|ts|sh|zsh|rb|go)$' | sort
)
if [[ ${#all_tests[@]} -eq 0 ]]; then
  echo "No test files detected on this ref."
  exit 0
fi
printf 'Test files present: %d\n' "${#all_tests[@]}"

# --- What CI references -------------------------------------------------------
mapfile -t workflows < <(list_files | grep -E '^\.github/workflows/.*\.ya?ml$' | sort)
echo "Workflow files: ${#workflows[@]}"
echo

# Read each workflow body from git exactly ONCE and cache it. Every match below
# runs against this cache, so nothing re-shells out to git per candidate path.
declare -A wf_body=()
for wf in "${workflows[@]:-}"; do
  [[ -n "$wf" ]] || continue
  wf_body["$wf"]="$(file_body "$wf")"
done

if [[ ${#workflows[@]} -gt 0 ]]; then
  echo "-- test invocations found in workflows --"
  found_invocation=0
  for wf in "${workflows[@]}"; do
    # Only lines that plausibly execute a test runner.
    hits="$(printf '%s' "${wf_body[$wf]}" |
      grep -nE '(unittest|pytest|python3 +-m +[a-z_]+test|tox|nox|jest|vitest|go +test|cargo +test|bundle +exec|rspec|phpunit|ctest)' || true)"
    if [[ -n "$hits" ]]; then
      found_invocation=1
      printf '  %s:\n' "$wf"
      printf '%s\n' "$hits" | sed 's/^/    /'
    fi
  done
  [[ $found_invocation -eq 0 ]] && echo "  (none — no workflow invokes a test runner)"
  echo

  echo "-- path filters (a PR must match one to trigger the workflow) --"
  for wf in "${workflows[@]}"; do
    filters="$(printf '%s' "${wf_body[$wf]}" |
      grep -nE "^ +- +'?[^ ]*\.(py|js|ts|sh|zsh|rb|go)'?|^ +paths:" || true)"
    [[ -n "$filters" ]] || continue
    printf '  %s:\n' "$wf"
    printf '%s\n' "$filters" | sed 's/^/    /'
  done
  echo
fi

# --- Coverage gap -------------------------------------------------------------
# Bodies come from the wf_body cache populated above.
# One blob holding every workflow body, so the common case (a test file named
# nowhere in CI) costs a single fixed-string match instead of one per workflow.
wf_all=""
for wf in "${workflows[@]:-}"; do
  [[ -n "$wf" ]] || continue
  wf_all+="${wf_body[$wf]}"$'\n'
done

# referencing_workflow <needle> -> prints the first workflow naming it
referencing_workflow() {
  local needle="$1" wf
  # Cheap reject first; only a hit pays for the per-workflow attribution.
  printf '%s' "$wf_all" | grep -qF -- "$needle" || return 1
  for wf in "${workflows[@]:-}"; do
    [[ -n "$wf" ]] || continue
    if printf '%s' "${wf_body[$wf]}" | grep -qF -- "$needle"; then
      printf '%s' "$wf"
      return 0
    fi
  done
  return 1
}

echo "-- referenced-but-absent / never-referenced --"
referenced_any=0
for t in "${all_tests[@]}"; do
  if wf="$(referencing_workflow "$t")"; then
    echo "  REFERENCED  $t   ($wf)"
    referenced_any=1
  fi
done
if [[ $referenced_any -eq 0 && ${#workflows[@]} -gt 0 ]]; then
  echo "  NO test file is named in any workflow."
fi
if [[ ${#paths[@]} -gt 0 ]]; then
  echo
  echo "-- requested paths --"
  for p in "${paths[@]}"; do
    if printf '%s\n' "${all_tests[@]}" | grep -qxF "$p"; then
      hit=no
      if wf="$(referencing_workflow "$p")"; then hit="yes ($wf)"; fi
      printf '  %-60s referenced-by-ci: %s\n' "$p" "$hit"
    else
      printf '  %-60s not a detected test file\n' "$p"
    fi
  done
fi