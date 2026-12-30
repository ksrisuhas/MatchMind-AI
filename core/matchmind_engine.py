from api.cricbuzz_client import CricbuzzClient
from config.settings import Settings
from core.analytics import evidence
from models.report import Report
from orchestrator.agent_manager import AgentManager
from services.demo_service import samples


class MatchMindEngine:
    def __init__(self, settings=None, manager=None):
        self.settings = settings or Settings.load()
        self.manager = manager or AgentManager(self.settings)

    def fetch(self, match_id):
        if self.settings.mode == "live":
            return CricbuzzClient(self.settings).match(match_id)
        try:
            return samples()[int(match_id)]
        except KeyError as error:
            raise ValueError("Select sample 101 or 102.") from error

    def analyze(self, match, objective="Full match", question="", progress=None):
        roles, note = self.manager.plan(objective, question)
        facts = evidence(match)
        payload = {
            "match_id": match.match_id,
            "teams": match.teams,
            "format": match.format,
            "status": match.status,
            "facts": facts,
            "question": question if objective == "Custom" else objective,
        }
        return Report(
            match=match,
            mode=self.settings.mode,
            objective=objective,
            question=question,
            facts=facts,
            plan_note=note,
            results=self.manager.execute(roles, payload, progress),
        )

    def process_match(self, match_id, execute_pipeline=True, **kwargs):
        match = self.fetch(match_id)
        return self.analyze(match, **kwargs) if execute_pipeline else match
