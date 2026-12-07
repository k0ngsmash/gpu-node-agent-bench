#!/usr/bin/env python3
"""Print the node check table from a results folder. Standard library only."""
import glob
import json
import re
import sys

out = sys.argv[1] if len(sys.argv) > 1 else "results"
rows = []
for p in glob.glob(out + "/agent-c*.json"):
    c = int(re.search(r"agent-c(\d+)\.json", p).group(1))
    d = json.load(open(p))
    rows.append((c, d.get("output_throughput", 0), d.get("median_ttft_ms", 0),
                 d.get("p99_ttft_ms", 0), d.get("completed", 0), d.get("failed", 0)))
if not rows:
    sys.exit("no agent-c*.json files in " + out)
print()
print("| at once | output tokens/s | first token, median s | first token, 99% s | done | failed |")
print("|---|---|---|---|---|---|")
for c, tps, t50, t99, ok, bad in sorted(rows):
    print("| %d | %.0f | %.1f | %.1f | %d | %d |" % (c, tps, t50 / 1000, t99 / 1000, ok, bad))
if any(r[5] for r in rows):
    print("\nSome requests failed: the figures above are not valid until that is fixed.")
