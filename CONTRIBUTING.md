# Contributing

Two people, one repository, one environment. The split is by package, not by file: each area in
`docs/guides/README.md` has an owner, and the other person reviews its critical step (labels, energy
accounting, distillation). `.github/CODEOWNERS` encodes this so reviews are requested automatically.

## Environment

```bash
powershell -ExecutionPolicy Bypass -File scripts/setup_env.ps1   # Windows
bash scripts/setup_env.sh cu128                                   # Linux (cpu for a laptop, Pi: scripts/deploy/setup_pi.sh)
pip install -e ".[all]"                                           # dpkt, xgboost, spikingjelly, onnx, wandb
```

## Before you push

```bash
ruff check .         # lint (line length 120)
pytest -q            # every test; unimplemented baselines are skipped by name, not failed
```

CI runs the same two commands on Ubuntu with CPU torch. A red CI on `main` blocks the other person.

## Branches and commits

* `a/<topic>` and `b/<topic>` branches, short-lived, merged by pull request into `main`.
* Commit as yourself. No bot or assistant trailers.
* One logical change per commit; the message says what and why, not how.
* Never commit data (`data/` is ignored), checkpoints, run outputs or notebooks with outputs.

## Where things go

| kind | place |
|---|---|
| library code | `spiky/<area>/` (see the package docstring for scope) |
| command-line entry points | `scripts/<area>/*.py`, each with a docstring showing the command |
| configs | `configs/<area>/*.yaml`, merged with `defaults:` and `key=value` overrides |
| tests | `tests/test_<area>.py`; pcap fixtures are generated in code, never checked in |
| decisions | `docs/decisions/NNNN-*.md` (ADR), one per non-obvious choice |
| contracts | `docs/contracts/`, frozen at H0; a change bumps `SCHEMA_VERSION` |
| reports | `docs/reports/`, see its README |

## Open work

`grep -rn "TODO(A)\|TODO(B)" spiky scripts` is the to-do list. Every skeleton raises
`NotImplementedError` with a pointer to its TODO, so nothing fails silently.
