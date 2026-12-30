"""Exercise CrewAI's real transport against a local Ollama-compatible test double."""

import importlib.util
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from config.settings import Settings
from core.matchmind_engine import MatchMindEngine
from orchestrator.execution import invoke


@pytest.mark.skipif(importlib.util.find_spec("crewai") is None, reason="Optional AI dependencies")
def test_crew_transport():
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append((self.path, body["model"]))
            answer = 'Final Answer: {"references":["I1T"],"advice":"Review the chase."}'
            response = {
                "id": "test",
                "object": "chat.completion",
                "created": 100,
                "model": "llama3.2",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": answer},
                    }
                ],
                "usage": {"completion_tokens": 10, "prompt_tokens": 10, "total_tokens": 20},
            }
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            settings = Settings(
                ollama_base_url=f"http://127.0.0.1:{server.server_port}", agent_timeout_seconds=60
            )
            result = invoke(
                settings, "Performance", "Review scoring.", {"facts": {"I1T": "Chase ended early."}}
            )
            assert result["references"] == ["I1T"]
            assert seen[0] == ("/v1/chat/completions", "llama3.2")
        finally:
            server.shutdown()
            thread.join()


@pytest.mark.live
@pytest.mark.skipif(os.getenv("MATCHMIND_LIVE_TEST") != "yes", reason="Requires explicit opt-in")
def test_real_match_and_model():
    settings = Settings.load()
    assert settings.mode == "live"
    report = MatchMindEngine(settings).process_match(
        int(os.environ["MATCHMIND_MATCH_ID"]), objective="Batting"
    )
    assert report.status == "complete"
