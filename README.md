# MatchMind AI

**Cricket scorecards, specialist analysis and evidence-linked match reports.**

Explore a T20 chase, compare individual contributions and trace a recommendation back to the match figures. Python calculates the statistics. In AI modes, CrewAI specialists send selected evidence to a local Ollama model for interpretation.

[42-second walkthrough](docs/MatchMind-Walkthrough.mp4) · [Sample report](docs/examples/report.md) · [Structured output](docs/examples/report.json) · [Architecture](docs/architecture.md) · [Setup](docs/installation.md) · [Testing](docs/evaluation.md)

![Synthetic Harbour Hawks and Deccan Kings fixture with batting and bowling comparisons](docs/screenshots/dashboard.png)

## Try the demo

Use Python 3.12. From the project root, create a virtual environment and activate it as shown in [setup](docs/installation.md). Then run

```sh
python -m pip install -r requirements.txt
python -m streamlit run ui/app.py
```

The demo needs no keys or model downloads. Select **Hawks vs Kings** and switch the bowling chart to **Economy**. Choose **Analyze match → Match report** to inspect each specialist and download JSON or Markdown. On phones, open the sidebar for match controls.

Switch to **Foxes vs Strikers**. The sixth batter leads the chase with 65 runs. This fixture exercises a regression test for an earlier version that sent only the first five batters to the model.

| Workspace | Match source | Interpretation |
| --- | --- | --- |
| Demo | Two synthetic fixtures | Clearly labelled, prewritten examples |
| Local AI | Same fixtures | CrewAI and Ollama |
| Live AI | Cricbuzz via RapidAPI | CrewAI and Ollama |

The sample matches are fictional. All modes calculate the charts from scorecard rows. The live workspace supports recent and in-progress scorecards, with upcoming matches available for browsing. Use **Refresh matches** to fetch a new snapshot.

## How analysis works

1. The client retrieves match details and innings. Pydantic validates inputs, keeping missing values separate from zero.
2. The analytics module converts over notation into legal deliveries and computes strike rates, economy, boundary runs, team shares and leaders.
3. Preset objectives select a known set of roles. For custom questions, an Ollama-backed planner chooses from Performance, Strategy, Opponent, Selection and Workload.
4. The manager validates references, records failures and sends usable specialist results to the report agent. A failed summary leaves the individual analyses available.
5. Streamlit displays the underlying figures alongside suggestions. Downloads include the source mode and limitations.

![Example report for a simulated match with explicit evidence references](docs/screenshots/report.png)

## Command line

```sh
python main.py 101 --mode demo
python main.py 102 --mode demo --objective "Batting" --json
```

For local inference install [the optional AI dependencies](docs/installation.md) and start Ollama with the configured model. No paid LLM key is required.

```sh
python main.py 101 --mode local --question "What should the chasing team review?"
```

## Verify the project

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -m "not live" --cov --cov-fail-under=80
ruff check .
ruff format --check .
```

[GitHub Actions](.github/workflows/ci.yml) defines checks for these commands, Docker packaging and a local model transport test. The [evaluation guide](docs/evaluation.md) distinguishes mock, demo and live checks.

## Limitations

- Scorecards do not establish injuries, fitness, availability or long-term form. Workload reports describe observed bowling volume only.
- References must exist in the evidence set. That check cannot prove every qualitative inference. Compare the suggestion with its cited figures.
- The application is intended for individual use in a trusted environment. Keep the credentialed workspace private.
- The [academic project report](docs/MatchMind_AI_Academic_Documentation.pdf) describes the original implementation. Current design decisions are documented separately.

Maintained by [Kotha Sri Suhas](https://github.com/ksrisuhas).
