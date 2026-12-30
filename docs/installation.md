# Setup and troubleshooting

Use Python 3.12 and run commands from the repository root. If using an archive, extract it and open its MatchMind-AI directory. With a Git checkout, switch to the feature branch if the changes are still under review.

```sh
git clone https://github.com/ksrisuhas/MatchMind-AI.git
cd MatchMind-AI
```

## Windows PowerShell

Activation is optional. These commands use the environment's interpreter directly.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run ui/app.py
```

## Linux and macOS

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run ui/app.py
```

Open http://localhost:8501. For the commands below use the same environment's Python executable. The demo has no service dependencies after installation.

## Optional model and live feed

1. Install Ollama and start it. If the desktop app is already running, skip the `ollama serve` command. In a separate terminal run `ollama pull llama3.2`.
2. Run `python -m pip install -r requirements-ai.txt`. CrewAI runs outside the dashboard process. Its OpenAI-compatible client points to Ollama's local /v1 endpoint. It uses a literal local placeholder, never a personal OpenAI key.
3. Copy .env.example to .env if it does not already exist. Set APP_MODE to local. Set OLLAMA_BASE_URL to the server root without /v1. Keep OLLAMA_MODEL in the form ollama/llama3.2. Choose a model installed on the same server.
4. To use Live AI, set RAPIDAPI_KEY for the cricbuzz-cricket API subscription and choose Live AI. Live requests can consume quota. The project does not bundle a key. Keep .env out of version control.
5. Restart Streamlit. Environment variables override .env. Start with one worker. Adjust the timeout for slow local inference. A timeout includes model startup.

## Containers

For the demo, run `docker compose up --build dashboard`. The service binds to 127.0.0.1:8501. For optional inference use

```sh
docker compose --profile ai up -d --build ollama analysis
docker compose exec ollama ollama pull llama3.2
```

Open http://localhost:8502 and select Recheck model if necessary. Compose persists downloaded models in a named volume. Stop services with `docker compose --profile ai down`. The AI image is larger and the model needs sufficient RAM and disk space.

## Troubleshooting

- If the Python packages cannot be imported, verify the current directory and run `python -m pip check` using the same interpreter that starts Streamlit.
- For rejected responses, inspect the relevant agent status. Try a model that follows JSON instructions more reliably. A partial report retains successful outputs.
- For a blank live list, check category, provider access and quota. Upcoming fixtures do not have a scorecard to analyze.
- For a public preview, isolate the demo in a container with no model, credentials or network access to private services. The local dashboard does not implement multi-user access control.
