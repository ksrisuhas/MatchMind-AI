import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from config.settings import ROOT


def invoke(settings, role, goal, payload):
    planning = role == "Planner"
    instruction = (
        "Select only relevant roles from the supplied list."
        if planning
        else "Select supporting keys from facts. Give a short qualitative suggestion, without digits, citations, markdown, health claims or invented events. Answer the question only to the extent supported by the facts. If evidence is insufficient, state the limitation."
    )
    job = {
        "role": role,
        "goal": goal,
        "input": payload,
        "llm": {
            "model": "openai/" + settings.ollama_model.removeprefix("ollama/"),
            "api_key": "ollama",
            "base_url": str(settings.ollama_base_url).rstrip("/") + "/v1",
            "temperature": settings.llm_temperature,
            "timeout": settings.agent_timeout_seconds,
        },
        "instruction": instruction + " Return only a JSON object.",
        "schema": '{"roles":["Performance"]}'
        if planning
        else '{"references":["I1T"],"advice":"A qualitative suggestion."}',
    }
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "result.json"
        # Keep RapidAPI credentials out of the model worker. No shell interpolation.
        env = {k: v for k, v in os.environ.items() if k.upper() != "RAPIDAPI_KEY"}
        env["PYTHONPATH"] = str(ROOT)
        try:
            subprocess.run(
                [sys.executable, "-m", "agents.worker", str(output)],
                cwd=tmp,
                input=json.dumps(job).encode(),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=settings.agent_timeout_seconds,
                check=True,
                env=env,
            )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError from exc
        except subprocess.CalledProcessError as exc:
            raise RuntimeError("Check CrewAI and the Ollama model.") from exc
        raw = output.read_text(encoding="utf8").strip()
        return json.loads(raw.removeprefix("\x60\x60\x60json").removesuffix("\x60\x60\x60").strip())


def model_ready(settings):
    """Check the configured local model before starting multiple workers."""
    import requests

    name = settings.ollama_model.removeprefix("ollama/")
    try:
        response = requests.get(
            str(settings.ollama_base_url).rstrip("/") + "/api/tags",
            timeout=min(3, settings.api_timeout_seconds),
            allow_redirects=False,
        )
        if response.status_code != 200:
            return False
        return any(
            item.get("name") in {name, name + ":latest"} for item in response.json()["models"]
        )
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
        return False
