# Agent instructions

Read this before changing anything in this repo.

## Documentation

Applies to `README.md`, `data/anomalies.md`, `context/`, code docstrings and
comments, and text that notebooks print into reports.

- Write only facts about what exists now:
  - what each file, column, and value is, with units and sources;
  - what the data represent;
  - how to run the notebooks and `just` commands;
  - known data anomalies, with their evidence.
- Don't write:
  - interpretation, speculation, or opinion, such as which source is more
    accurate, what a result implies, or what probably caused something;
  - comparisons with earlier versions or other methods, or how much a change
    moved the results;
  - process or history: how files were built, fetched, fixed, converted, or
    checked.
- Keep it short. Don't explain more than a reader needs to use the data.
- Analysis findings, interpretations, and comparisons go in your reply to the
  user, not in the repo.

## Figures

- Every plot follows `style/FIGURE_STYLE.md`. Call `utils.style.apply_style()`
  before plotting, and take sizes, colors, and helpers from `utils/style.py`.
- After changing a figure, render it and look at it for overlapping text,
  clipped labels, and legends covering data.

## Data

- CSVs in `data/` hold source information only. Derived values are computed at
  analysis time by functions in `utils/`.
- Never write participant names, private house keys, addresses, room names, or
  folder names from `dev/` into tracked files or requests to outside services.
  Use house, thermostat, and sensor numbers.

## Git

- Commit and push only when asked.
