import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from config.agents_config import OBJECTIVES, ROLES
from models.report import Insight, Result
from orchestrator.execution import invoke
from services.demo_service import REFERENCES, simulate

log = logging.getLogger(__name__)


class AgentManager:
    def __init__(self, settings, runner=invoke):
        self.settings = settings
        self.runner = runner

    def plan(self, objective, question=""):
        if objective in OBJECTIVES:
            return OBJECTIVES[objective], "Preset routing"
        if objective != "Custom" or not question.strip() or len(question) > 400:
            raise ValueError("Provide a question of 1–400 characters.")
        if self.settings.mode == "demo":
            raise ValueError("Custom questions need Local AI or Live AI.")
        try:
            plan = self.runner(
                self.settings,
                "Planner",
                "Route a cricket question.",
                {"question": question, "roles": ROLES},
            )["roles"]
            if isinstance(plan, list) and plan and all(r in ROLES for r in plan):
                return list(dict.fromkeys(plan)), "CrewAI planner"
        except (ValueError, KeyError, TypeError, RuntimeError, OSError):
            log.warning("Planner unavailable")
        return OBJECTIVES["Full match"], "Planner fallback · all specialists"

    def run_one(self, role, payload):
        start = time.monotonic()

        def finish(status, insight=None, note=""):
            elapsed = round(time.monotonic() - start, 3)
            log.info("%s %s %.3fs", role, status, elapsed)
            return Result(agent=role, seconds=elapsed, status=status, insight=insight, note=note)

        facts = payload["facts"]
        if not any(REFERENCES.get(role, "") in key for key in facts):
            return finish("skipped", note="No relevant statistics available.")
        try:
            demo = self.settings.mode == "demo"
            goal = ROLES.get(
                role, "Synthesize the specialist advice into a practical recommendation."
            )
            raw = (
                simulate(
                    role, facts, payload.get("match_id"), payload.get("question", "Full match")
                )
                if demo
                else self.runner(self.settings, role, goal, payload)
            )
            insight = Insight.model_validate(raw)
            if not set(insight.references).issubset(facts):
                raise ValueError
            return finish("simulated" if demo else "success", insight)
        except TimeoutError:
            return finish("timeout", note="Time budget exhausted.")
        except ValueError:
            return finish("failed", note="Invalid response or unsupported evidence.")
        except (RuntimeError, OSError):
            return finish("failed", note="Check CrewAI, Ollama and the configured model.")

    def execute(self, roles, payload, progress=None):
        results = {}
        with ThreadPoolExecutor(max_workers=self.settings.max_workers) as pool:
            jobs = [pool.submit(self.run_one, r, payload) for r in roles]
            for future in as_completed(jobs):
                result = future.result()
                results[result.agent] = result
                if progress:
                    progress(result, len(results), len(roles) + 1)
        ordered = [results[r] for r in roles]
        usable = {r.agent: r.insight.model_dump() for r in ordered if r.insight}
        summary = (
            self.run_one("Report", {**payload, "specialists": usable})
            if usable
            else Result(agent="Report", status="skipped", note="No usable specialist responses.")
        )
        if progress:
            progress(summary, len(roles) + 1, len(roles) + 1)
        return [*ordered, summary]
