# Evaluation guide

## Local verification

On 30 December 2026, under Python 3.12 on Linux with the development and AI dependencies installed, 88 tests passed and the external integration test was skipped. Combined line and branch coverage was 98.28% over api, config, core, models, orchestrator and services. This measurement excludes UI, the CLI and the CrewAI worker module. Ruff lint and formatting checks passed.

```sh
python -m pip install -r requirements-dev.txt -r requirements-ai.txt
python -m pytest -q --cov --cov-report=term-missing --cov-fail-under=80
ruff check .
ruff format --check .
```

- Synthetic scorecards test innings arithmetic, missing inputs, ties and a late-order batting leader. Mocked HTTP responses cover invalid payloads, timeouts and quota errors.
- Injected model failures exercise planner fallback, unknown evidence, concurrent ordering, unavailable results and partial reports. The worker transport test launches a real CrewAI subprocess against a loopback server returning a scripted response. It checks the request route, model name and parsing.
- The Streamlit app test changes objectives and matches and checks that stale exports disappear. A separate local Chromium walkthrough exercised chart controls, both report downloads and a 390-pixel viewport.
- The default demo and development install do not need CrewAI. Without the optional package the worker transport test is skipped too.
- Live model quality, the external provider, Docker runtime and hosted CI have not been verified in this local run.

## Optional live integration

Configure APP_MODE=live and RAPIDAPI_KEY, start Ollama and install the AI dependencies. Set MATCHMIND_LIVE_TEST=yes and MATCHMIND_MATCH_ID to a valid completed match ID in the shell. Run `python -m pytest -m live`. This consumes API quota and local compute.

## Future model evaluation

Use a separate set of permitted scorecards, including interrupted matches and incomplete innings. Compare all factual claims with the input, record unsupported interpretations and have a cricket reviewer score the usefulness of recommendations. Compare preset routing with a single-agent baseline using the same evidence and model. Record the complete configuration, latency, timeouts and peak memory. No live accuracy or speedup is claimed.
