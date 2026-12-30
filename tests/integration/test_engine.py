import json
import subprocess
from threading import Barrier
from unittest.mock import Mock

import pytest

from config.agents_config import OBJECTIVES
from config.settings import Settings
from core.matchmind_engine import MatchMindEngine
from orchestrator.agent_manager import AgentManager
from orchestrator.execution import invoke, model_ready
from services.demo_service import samples
from services.report_service import markdown

VALID = {"references": ["I1T"], "advice": "Compare the required run rate with the chase."}


def engine(runner, workers=1):
    settings = Settings(mode="local", max_workers=workers)
    return MatchMindEngine(settings, AgentManager(settings, runner))


@pytest.mark.parametrize("objective", OBJECTIVES)
def test_demo_routing(objective, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Demo must not call external services")

    monkeypatch.setattr("requests.Session.request", forbidden)
    monkeypatch.setattr("subprocess.run", forbidden)
    report = MatchMindEngine(Settings()).process_match(101, objective=objective)
    assert [r.agent for r in report.results] == OBJECTIVES[objective] + ["Report"]
    assert all(
        r.status == "simulated" and set(r.insight.references) <= set(report.facts)
        for r in report.results
    )
    assert json.loads(report.model_dump_json())["status"] == "complete"
    assert "simulated" in markdown(report)


def test_fixture_specific_summary():
    report = MatchMindEngine(Settings()).process_match(102)
    assert "Alia Jain" in report.results[-1].insight.advice


def test_missing_sample():
    with pytest.raises(ValueError):
        MatchMindEngine(Settings()).fetch(404)


def test_no_model_in_preview():
    runner = Mock()
    assert engine(runner).process_match(101, False).match_id == 101
    runner.assert_not_called()


def test_planner_deduplicates():
    runner = Mock(side_effect=[{"roles": ["Strategy", "Strategy"]}, VALID, VALID])
    report = engine(runner).process_match(101, objective="Custom", question="Plan the chase")
    assert [r.agent for r in report.results] == ["Strategy", "Report"]
    assert report.status == "complete"


@pytest.mark.parametrize("bad", [None, {"roles": []}, {"roles": ["Unknown"]}, TimeoutError()])
def test_planner_fallback(bad):
    runner = Mock(side_effect=[bad] + [VALID] * 6)
    report = engine(runner).process_match(101, objective="Custom", question="Compare these teams")
    assert "fallback" in report.plan_note and report.status == "partial"


def test_reject_demo_question():
    with pytest.raises(ValueError):
        MatchMindEngine(Settings()).process_match(101, objective="Custom", question="How?")


@pytest.mark.parametrize(
    "bad,status",
    [
        (TimeoutError(), "timeout"),
        (RuntimeError(), "failed"),
        ({"references": ["imaginary"], "advice": "Unsupported result."}, "failed"),
        ({**VALID, "advice": "Made 90 runs."}, "failed"),
        ({}, "failed"),
    ],
)
def test_partial_analysis(bad, status):
    run = Mock(side_effect=[bad, VALID, VALID])
    report = engine(run).process_match(101, objective="Batting")
    assert report.status == "partial" and report.results[0].status == status
    assert list(run.call_args.args[-1]["specialists"]) == ["Strategy"]


def test_summary_failure_preserves_useful_outputs():
    report = engine(Mock(side_effect=[VALID, VALID, TimeoutError()])).process_match(
        101, objective="Batting"
    )
    assert report.status == "partial" and "Time budget" in markdown(report)
    assert VALID["advice"] in markdown(report)


def test_no_facts():
    match = samples()[101]
    match.innings = []
    runner = Mock()
    report = engine(runner).analyze(match)
    runner.assert_not_called()
    assert report.status == "unavailable"


def test_parallel_results_preserve_order():
    barrier = Barrier(2, timeout=4)

    def runner(s, role, goal, payload):
        if role != "Report":
            barrier.wait()
        return VALID

    on_progress = Mock()
    report = engine(runner, 2).process_match(101, objective="Batting", progress=on_progress)
    assert on_progress.call_count == 3
    assert [r.agent for r in report.results] == ["Performance", "Strategy", "Report"]


def test_timeout_worker(monkeypatch):
    call = Mock(side_effect=subprocess.TimeoutExpired("worker", 1))
    monkeypatch.setattr(subprocess, "run", call)
    with pytest.raises(TimeoutError):
        invoke(Settings(agent_timeout_seconds=1), "Strategy", "Goal", {})
    assert call.call_args.kwargs["timeout"] == 1
    assert "RAPIDAPI_KEY" not in call.call_args.kwargs["env"]


@pytest.mark.parametrize("name,ready", [("llama3.2:latest", True), ("other", False)])
def test_local_readiness(name, ready, monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = {"models": [{"name": name}]}
    monkeypatch.setattr("requests.get", Mock(return_value=response))
    assert model_ready(Settings()) == ready


def test_workload_demo_references_spells():
    report = MatchMindEngine(Settings()).process_match(101, objective="Bowling workload")
    assert report.results[-1].insight.references == ["I1L", "I2L"]
    assert "availability" in report.results[-1].insight.advice


def test_unavailable_model(monkeypatch):
    monkeypatch.setattr("requests.get", Mock(return_value=Mock(status_code=404)))
    assert not model_ready(Settings())


def test_missing_model_list(monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = {}
    monkeypatch.setattr("requests.get", Mock(return_value=response))
    assert not model_ready(Settings())


def test_worker_process_failure(monkeypatch):
    call = Mock(side_effect=subprocess.CalledProcessError(1, "worker"))
    monkeypatch.setattr(subprocess, "run", call)
    with pytest.raises(RuntimeError, match="Ollama"):
        invoke(Settings(), "Report", "Summarize", {})


def test_question_length_limit():
    with pytest.raises(ValueError):
        engine(Mock()).process_match(101, objective="Custom", question="x" * 401)


def test_live_mode_uses_provider(monkeypatch):
    stub = Mock()
    stub.return_value.match.return_value = samples()[102]
    monkeypatch.setattr("core.matchmind_engine.CricbuzzClient", stub)
    assert MatchMindEngine(Settings(mode="live")).fetch(102).match_id == 102
    stub.return_value.match.assert_called_once_with(102)
