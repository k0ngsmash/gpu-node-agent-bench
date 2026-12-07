#!/usr/bin/env python3
"""Print the node check table from the RESULT lines of the bench Job's log."""
import json
import sys

rows = [json.loads(line) for line in open(sys.argv[1]) if line.strip()]
if not rows:
    sys.exit("no results in " + sys.argv[1])
print("| at once | output tokens/s | first token, median s | first token, 99% s | done | failed |")
print("|---|---|---|---|---|---|")
for r in sorted(rows, key=lambda r: r["concurrency"]):
    print("| %d | %.0f | %.1f | %.1f | %d | %d |" % (
        r["concurrency"], r["output_throughput"] or 0, (r["median_ttft_ms"] or 0) / 1000,
        (r["p99_ttft_ms"] or 0) / 1000, r["completed"] or 0, r["failed"] or 0))
if any(r["failed"] for r in rows):
    print("\nSome requests failed: the figures above are not valid until that is fixed.")
