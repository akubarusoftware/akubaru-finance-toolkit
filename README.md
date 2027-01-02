# Akubaru Finance Research Toolkit

A small, dependency-free Python toolkit for reproducible **paper-only** financial research. It provides deterministic bid/ask replay, block-bootstrap simulation, monetary risk checks and multiclass Brier scoring. This is a development release, not a validated forecasting system.

## Quick start

Requires Python 3.10 or newer. No API key, broker connection, or account is needed.

```sh
python -m unittest -v
python -c "from akubaru_toolkit import outcome; print(outcome([(0,100,101),(1000,105,106)],'buy',98,105,0.5,0.25))"
```

The example uses **synthetic** quotes and returns a target outcome with 3.0 net price units. It is not a market forecast.

## API

| Function | Purpose |
|---|---|
| `quotes(rows)` | Validate chronological (timestamp, bid, ask) triples. |
| `outcome(rows, side, stop, target, cost, slippage)` | One hypothetical trade through an observed quote path. |
| `simulate(blocks, start, side, stop, target, cost, slippage, draws, steps, seed)` | Seeded equal-grid block bootstrap. Development only. |
| `risk(q)` | Paper-only cash risk and input checks; never authorizes execution. |
| `brier(p, label)` | Multiclass Brier score for target, stop or close; lower is better. |

See [METHODS.md](METHODS.md) for assumptions, input schema, limitations and testing protocol.

## Status and contributions

Initial research release, intended for reproducibility and collaboration. No calibration claims and no live trading, orders, credentials, private strategies, or real market datasets. Contributions should include deterministic tests and describe data rights and assumptions. Do not submit private information.

License: MIT, applying only to this standalone toolkit. 


## Contact & collaboration

**AKUBARU SOFTWARE** — Business inquiries, partnerships, sponsorships and collaboration: [akubarusoftware@gmail.com](mailto:akubarusoftware@gmail.com).

For bug reports and feature requests, use the repository’s Issues tab. Please do not post passwords, private data or security-sensitive information in public discussions.
