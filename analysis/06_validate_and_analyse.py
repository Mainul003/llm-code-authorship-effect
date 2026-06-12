"""
Validation + Authorship-Effect Analysis (Paper 2)
==================================================
1. VALIDATION: how many developer tests pass against the LLM-coded API?
   (>= threshold => functionally equivalent => valid for comparison)
2. ANALYSIS: compare Condition B (LLM tests / human code) from Paper 1
   against Condition C (LLM tests / LLM code) — the authorship effect.
"""
import json, re
from pathlib import Path

R1 = Path("/home/claude/experiment/data/results/reports")     # paper 1 (human-coded)
R2 = Path("/home/claude/experiment/data/results/reports_v2")  # paper 2 (LLM-coded)

APIS = {"taskmanager": 8, "productstore": 5, "uservault": 6}

def parse(path):
    with open(path) as f:
        data = json.load(f)
    run = data.get("run", {})
    stats = run.get("stats", {})
    total_a = stats.get("assertions", {}).get("total", 0)
    failed_a = stats.get("assertions", {}).get("failed", 0)
    passed_a = total_a - failed_a
    execs = run.get("executions", [])
    endpoints = set()
    for ex in execs:
        req = ex.get("request", {})
        url = req.get("url", "")
        if isinstance(url, dict):
            path_parts = url.get("path", [])
            url = "/" + "/".join(str(p) for p in path_parts) if isinstance(path_parts, list) else str(path_parts)
        norm = re.sub(r'/\d+', '/{id}', str(url))
        endpoints.add(f"{req.get('method','GET')} {norm}")
    return {
        "tests": len(execs),
        "total_assert": total_a,
        "passed_assert": passed_a,
        "failed_assert": failed_a,
        "pass_rate": round(passed_a/total_a*100, 1) if total_a else 0,
        "endpoints": endpoints,
        "ad": round(total_a/len(execs), 2) if execs else 0,
    }

print("="*64)
print("STEP 1 — VALIDATION: Developer tests vs LLM-coded APIs (Cond. D)")
print("="*64)
print("(High pass rate => LLM implementation is functionally equivalent)\n")
valid = True
for api in APIS:
    d = parse(R2 / f"{api}_D_report.json")
    status = "PASS" if d["pass_rate"] >= 70 else "LOW"
    if d["pass_rate"] < 70:
        valid = False
    print(f"  {api:14s}  {d['passed_assert']:3d}/{d['total_assert']:3d} assertions  "
          f"= {d['pass_rate']:5.1f}%  [{status}]")
print(f"\n  Overall: LLM implementations are "
      f"{'functionally equivalent (valid for study)' if valid else 'NOT all equivalent'}")

print("\n" + "="*64)
print("STEP 2 — AUTHORSHIP EFFECT: Condition B vs Condition C")
print("="*64)
print("B = LLM tests / HUMAN code   |   C = LLM tests / LLM code\n")

rows = []
for api, total_ep in APIS.items():
    B = parse(R1 / f"{api}_llm_report.json")   # paper 1: LLM tests vs human code
    C = parse(R2 / f"{api}_C_report.json")     # paper 2: LLM tests vs LLM code
    B_ec = round(len(B["endpoints"])/total_ep*100, 1)
    C_ec = round(len(C["endpoints"])/total_ep*100, 1)
    rows.append((api, B_ec, C_ec, B["ad"], C["ad"], B["pass_rate"], C["pass_rate"]))
    print(f"[{api}]")
    print(f"   EC:        B={B_ec:5.1f}%   C={C_ec:5.1f}%   Δ={C_ec-B_ec:+.1f}pp")
    print(f"   AD:        B={B['ad']:5.2f}    C={C['ad']:5.2f}    Δ={C['ad']-B['ad']:+.2f}")
    print(f"   PassRate:  B={B['pass_rate']:5.1f}%   C={C['pass_rate']:5.1f}%   Δ={C['pass_rate']-B['pass_rate']:+.1f}pp")
    print()

# Aggregate
mB_ec = round(sum(r[1] for r in rows)/len(rows), 1)
mC_ec = round(sum(r[2] for r in rows)/len(rows), 1)
mB_ad = round(sum(r[3] for r in rows)/len(rows), 2)
mC_ad = round(sum(r[4] for r in rows)/len(rows), 2)
mB_pr = round(sum(r[5] for r in rows)/len(rows), 1)
mC_pr = round(sum(r[6] for r in rows)/len(rows), 1)

print("="*64)
print("AGGREGATE AUTHORSHIP EFFECT (B -> C)")
print("="*64)
print(f"  Mean EC:        {mB_ec}%  ->  {mC_ec}%   (Δ {mC_ec-mB_ec:+.1f}pp)")
print(f"  Mean AD:        {mB_ad}   ->  {mC_ad}    (Δ {mC_ad-mB_ad:+.2f})")
print(f"  Mean PassRate:  {mB_pr}%  ->  {mC_pr}%   (Δ {mC_pr-mB_pr:+.1f}pp)")

print(f"\nINTERPRETATION:")
if mC_pr > mB_pr + 2:
    print("  LLM tests pass MORE often on LLM-coded APIs — evidence of")
    print("  AUTHORSHIP CONSISTENCY: the LLM's test expectations align with")
    print("  its own implementation choices (the 'self-oracle' effect).")
elif mC_pr < mB_pr - 2:
    print("  LLM tests pass LESS often on LLM-coded APIs — the LLM's")
    print("  implementation diverges from its own test expectations.")
else:
    print("  Pass rates are similar — authorship has limited effect on")
    print("  test-implementation alignment at the endpoint level.")

# Save
out = {
    "validation": {api: parse(R2 / f"{api}_D_report.json")["pass_rate"] for api in APIS},
    "aggregate": {"B_ec": mB_ec, "C_ec": mC_ec, "B_ad": mB_ad, "C_ad": mC_ad,
                  "B_pass": mB_pr, "C_pass": mC_pr},
    "per_project": [{"api": r[0], "B_ec": r[1], "C_ec": r[2], "B_ad": r[3],
                     "C_ad": r[4], "B_pass": r[5], "C_pass": r[6]} for r in rows],
}
with open("/home/claude/experiment/data/paper2_results.json", "w") as f:
    json.dump(out, f, indent=2, default=str)
print(f"\nResults saved to data/paper2_results.json")
