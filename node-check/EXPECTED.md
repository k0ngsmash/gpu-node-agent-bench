# Expected figures

Reference: Devstral Small 2 (24B) on one RTX PRO 6000 Blackwell 96 GB card at a 450 W power cap,
vLLM 0.32.0, the settings in `serve.sh`, the load in `bench.sh`. One run, December 2026.

| at once | output tokens/s | first token, median s |
|---|---|---|
| 1 | 45 | 1.5 |
| 2 | 77 | 2.3 |
| 4 | 121 | 3.1 |
| 8 | 166 | 3.2 |
| 16 | 203 | 3.3 |
| 32 | 215 | 20 |

How to read your result:

- Within about 10% of these on the same card: the node is healthy.
- The shape matters more than the exact numbers: throughput should rise to about 16 at once and
  then flatten, and the wait for a first token should jump at 32. That is the card saturating.
- Much lower at every level: check the power cap, the driver version, and that nothing else is
  using the GPU.
- Failed requests: not a valid run. Read the server log first.

A different card will give different figures. Record the card model and power cap with your result.
