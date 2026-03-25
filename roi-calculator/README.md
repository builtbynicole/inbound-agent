# ROI Calculator

This folder contains two versions of the inbound triage ROI calculator:

- `calculator.py`
  - CLI script that loads `defaults.json` and optional override files.
- `index.html`
  - Static browser version with editable fields and live outputs.

## What the model does

The calculator is intentionally simplified to prove the point quickly.

It estimates:

- labor savings from reduced manual triage time
- incremental pipeline from faster hot-lead routing
- incremental revenue from faster hot-lead routing
- first-year ROI and payback

To keep the model understandable, most benchmark assumptions are fixed in `defaults.json` under `internal_assumptions`.
- The user edits only a small set of business inputs.
- The agent side only exposes two placeholders:
  - triage time
  - hot-lead SLA hit rate

## Run the Python calculator

```bash
python3 roi-calculator/calculator.py
python3 roi-calculator/calculator.py --overrides roi-calculator/overrides.sample.json
python3 roi-calculator/calculator.py --json
```

## Use the HTML calculator

Open `roi-calculator/index.html` in a browser.

## Input philosophy

- User-editable business inputs start from benchmark or benchmark-informed defaults.
- Most funnel assumptions are fixed behind the scenes.
- Agent-side inputs are placeholder telemetry values for now.
- Replace inferred defaults with real production data as soon as it exists.
