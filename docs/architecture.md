# Architecture and trade-offs

```mermaid
flowchart TD
    U["Streamlit / CLI"] --> M["MatchMind engine"]
    M --> A["Cricbuzz client"]
    M --> S["Synthetic fixtures"]
    A --> V["Parser + validated scorecard"]
    S --> V
    V --> C["Python statistics and evidence IDs"]
    C --> P["Preset router / custom AI planner"]
    P --> O["Bounded specialist execution"]
    O --> D["Demo responses"]
    O --> W["CrewAI worker per role → Ollama"]
    D --> R["Validate responses and references"]
    W --> R
    R --> F["Report from usable results"]
    F --> X["Dashboard / Markdown / JSON"]
```

## Evidence boundary

The raw match listing and scorecard have different field conventions. The API layer normalizes them before charting or generating recommendations. A missing innings, a zero and an unavailable figure have different meanings. For six-ball overs, 19.4 represents 118 legal balls. The analytics code works from the full scorecard and retains ties for batting and wicket leaders. Charts show up to six rows per metric. Wicket and run charts omit zeros.

Evidence keys are local to a match. I2T is the second innings total, I2B1 a batting leader, I2W1 a wicket leader and I2L one bowler who delivered the most overs. The displayed and exported numbers come from these computed records. A model must return an advice string and a nonempty list of known keys. Unknown keys and digits in advice fail validation. This deliberately limits answers to qualitative interpretation. The evidence set covers a subset of the scorecard and does not support ball-by-ball attribution.

## Routing and execution

Preset routes avoid an extra generation. Only custom questions trigger an AI planner. Invalid or missing role selections fall back to all five specialists. The manager calls each selected role with its own goal using a common worker implementation. The Workload role replaces the original Fitness prompt to avoid unsupported clinical conclusions. A successful specialist result contains its role, duration, status, recommendation and evidence references.

One worker runs by default. MAX_WORKERS caps concurrent specialists per analysis at five. Higher values can increase memory pressure, especially when multiple users run concurrent analyses. Planner and report generation run separately. Each real call starts a Python subprocess, including CrewAI initialization. On timeout, the parent terminates and waits for that worker. The model server manages any inference already queued on its side. HTTP requests to the scorecard provider retry a limited set of transient failures. A quota error is shown immediately.

The manager maintains deterministic output order, irrespective of completion order. Failed specialists are excluded from synthesis. Empty evidence skips model work. Summary failure preserves usable individual results. Streamlit stores the latest report against its match snapshot, mode and objective in session state. The CLI returns 0 for complete, 1 for partial or unavailable, and 2 for invalid input or configuration.

## Source map

| Path | Responsibility |
| --- | --- |
| api/ and models/ | HTTP boundaries, scorecard normalization and response contracts |
| core/ | Deterministic cricket calculations and pipeline coordination |
| config/ | Environment validation, agent goals and preset routes |
| agents/worker.py | CrewAI Agent, Task and Crew construction using Ollama’s local OpenAI-compatible API |
| orchestrator/ | Planner, bounded execution, timeouts and validation |
| services/ | Sample input, simulated advice and Markdown output |
| ui/ | Streamlit session, Plotly charts, tables and downloads |

The Python interface changed in v2. The engine returns a typed Report or Match instead of a dictionary. The original one-off prompt rewrite utility and import-time API scripts have been retired.
