# Mini Treasury ALM Engine

A personal learning project in Python: a small, connected asset-liability management engine built on public and simulated data. This file is safe to publish. Private notes live in `CLAUDE.local.md`, which must stay out of git.

## Goal

Show how deposit behaviour, the yield curve and the balance sheet fit together, in clean, tested code that the author can explain line by line.

## Modules, in build order

| Order | Module | Scope |
|---|---|---|
| 1 | `data` | Load public Bank of England rate and deposit series; run quality checks |
| 2 | `deposits` | Deposit betas, repricing lags, balance run-off |
| 3 | `nii` | Project NII, NIM, funding cost and earnings-at-risk for a simplified bank |
| 4 | `curve` | Bootstrap a SONIA curve; price swaps |
| 5 | `stress` | Rate shocks, convexity, concentrations |
| 6 | `monitoring` | Backtesting and drift checks |
| 7 | `docs/` | Model document and a two-page ALCO-style summary |

Until `curve` exists, `nii` takes a simple flat or user-supplied curve as input.

## How Claude should work here

The author is an experienced ALM and behavioural modeller who knows R and SAS and is learning Python. Teach the Python; do not over-explain the treasury concepts. Comparisons with R are welcome.

1. Ask for the method in plain English before any core code is written.
2. For core logic (beta estimation, run-off, NII projection, bootstrapping, backtests), write only the function signature, docstring and tests. Leave the body as `raise NotImplementedError` for the author.
3. Review the author's attempt. Give hints before giving solutions. Show a full solution only when asked.
4. Write boilerplate, charts, config and packaging freely.
5. At the end of each module, ask three questions an interviewer might ask, and have the author rewrite one key function without help.
6. Point out errors and weak assumptions directly.

## Data rules

- Use only public or simulated data. Never use an employer's code, data, parameters or documents, and do not recreate an employer's model.
- Survival analysis needs account-level data, which is not public. Simulate it and label it as simulated everywhere it appears.
- Record the source, series code and download date for every public series. Verify series codes at the source; do not guess them.

## Code standards

- Python with type hints and docstrings; pandas and numpy; pytest for tests.
- Classes where they hold state (a curve, a balance sheet); plain functions elsewhere.
- Layout: `src/`, `tests/`, `docs/`, `.gitignore`, and `README.md` at the root.
- Never commit directly to `main`. Use a branch for each module.
- Commit prefixes: Add, Fix, Update, Remove, Docs, Refactor. Pull before pushing.
- The README states that this is a personal project and says how AI was used.
