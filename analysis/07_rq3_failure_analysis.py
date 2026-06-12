"""
RQ3 — Failure Mode Analysis (Paper 2)
======================================
Compares LLM test failures on HUMAN code (Condition B) vs LLM code
(Condition C), categorizing each failing test into the F1-F3 taxonomy
from the prior RASE paper:
  F1 = authentication-dependent
  F2 = stateful operation sequence
  F3 = schema-implicit constraint

Works entirely from saved Newman JSON reports (no live servers needed).
"""
import json, re
from pathlib import Path

R1 = Path("/home/claude/experiment/data/results/reports")
R2 = Path("/home/claude/experiment/data/results/reports_v2")
APIS = ["taskmanager", "productstore", "uservault"]

# Keyword heuristics to map a test name to a failure category
F1_KEYS = ["login", "auth", "token", "credential", "register", "password", "unauthor"]
F2_KEYS = ["cart", "order", "checkout", "sequence", "create", "delete", "update", "patch"]
F3_KEYS = ["invalid", "missing", "empty", "boundary", "format", "type", "required",
           "must be", "validation", "enum", "duplicate", "409", "422"]

def categorize(test_name):
    n = test_name.lower()
    if any(k in n for k in F1_KEYS):
        return "F1"
    if any(k in n for k in F3_KEYS):
        return "F3"
    if any(k in n for k in F2_KEYS):
        return "F2"
    return "other"

def get_test_results(path):
    """Return list of (test_name, passed_bool) for each assertion."""
    with open(path) as f:
        data = json.load(f)
    results = []
    for ex in data.get("run", {}).get("executions", []):
        item_name = ex.get("item", {}).get("name", "")
        assertions = ex.get("assertions", [])
        for a in assertions:
            failed = a.get("error") is not None
            results.append((item_name, a.get("assertion", ""), not failed))
    return results

print("="*64)
print("RQ3 — FAILURE MODE ANALYSIS: LLM tests on human vs LLM code")
print("="*64)

summary = {"B": {"F1":0,"F2":0,"F3":0,"other":0},
           "C": {"F1":0,"F2":0,"F3":0,"other":0}}
changed_tests = []

for api in APIS:
    B = get_test_results(R1 / f"{api}_llm_report.json")  # LLM tests / human code
    C = get_test_results(R2 / f"{api}_C_report.json")     # LLM tests / LLM code

    # Build pass/fail maps keyed by (item_name, assertion)
    B_map = {(n, a): p for n, a, p in B}
    C_map = {(n, a): p for n, a, p in C}

    for key in B_map:
        b_pass = B_map[key]
        c_pass = C_map.get(key, b_pass)
        item_name = key[0]
        cat = categorize(item_name)
        if not b_pass:
            summary["B"][cat] += 1
        if not c_pass:
            summary["C"][cat] += 1
        # Track tests that CHANGED outcome between B and C
        if b_pass != c_pass:
            changed_tests.append((api, item_name, cat,
                                   "pass" if b_pass else "FAIL",
                                   "pass" if c_pass else "FAIL"))

print("\nFailure counts by category:")
print(f"  {'Category':<8} {'B (human code)':>16} {'C (LLM code)':>16}")
for cat in ["F1","F2","F3","other"]:
    print(f"  {cat:<8} {summary['B'][cat]:>16} {summary['C'][cat]:>16}")

print(f"\nTests that CHANGED outcome between conditions: {len(changed_tests)}")
for api, name, cat, b, c in changed_tests:
    print(f"  [{cat}] {api}: '{name[:50]}'  B={b} -> C={c}")

# Save
out = {"summary": summary, "changed_tests": [
    {"api": a, "test": n, "category": cat, "B": b, "C": c}
    for a, n, cat, b, c in changed_tests]}
with open("/home/claude/experiment/data/rq3_analysis.json","w") as f:
    json.dump(out, f, indent=2)
print("\nSaved to data/rq3_analysis.json")

print("\n" + "="*64)
print("INTERPRETATION")
print("="*64)
total_changed = len(changed_tests)
if total_changed == 0:
    print("  No tests changed outcome — authorship does not affect which")
    print("  test categories pass/fail. The LLM's implementation choices")
    print("  are consistent with developer choices at the test level.")
else:
    print(f"  {total_changed} test(s) changed outcome between human-coded and")
    print("  LLM-coded APIs. These are the concrete sites of the authorship")
    print("  effect — where the LLM's implementation choices diverge from")
    print("  the human's, causing LLM tests to behave differently.")
