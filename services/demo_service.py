"""Synthetic examples deliberately use the same parser as live data."""

import json

from api.cricbuzz_parser import parse_match
from config.settings import ROOT


def samples():
    records = json.loads((ROOT / "data/samples/matches.json").read_text(encoding="utf8"))
    return {x["matchid"]: parse_match(x, x, x["matchid"]) for x in records}


SUGGESTIONS = {
    "Performance": "Compare the leading batters’ strike rates with their share of team runs before judging the value of each innings.",
    "Strategy": "Review dot balls in the chase against the required rate. The scorecard alone cannot identify the turning point.",
    "Opponent": "Review footage of the leading wicket taker to plan a response to the most effective deliveries.",
    "Selection": "Compare the batting leaders across several matches before changing the order.",
    "Workload": "Compare these bowling totals with recent match logs. Spell timing and player availability are unknown.",
    "Report": "Start with the leading contributions and review the supporting scorecard before drawing tactical conclusions.",
}
REFERENCES = {
    "Performance": "B",
    "Strategy": "T",
    "Opponent": "W",
    "Selection": "B",
    "Workload": "L",
}


SUMMARIES = {
    101: "The Hawks set the higher total and defended it with a strong wicket return from Ishan Rao. Review how the Kings could have supported Kabir Shah during the chase.",
    102: "Alia Jain led the successful chase from lower in the batting order. Review whether a similar matchup would justify an earlier promotion.",
}


def simulate(role, facts, match_id=None, objective="Full match"):
    refs = [key for key in facts if REFERENCES.get(role, "") in key]
    advice = SUGGESTIONS[role]
    if role == "Report" and objective != "Full match":
        from config.agents_config import OBJECTIVES

        lead = OBJECTIVES[objective][0]
        refs = [key for key in facts if REFERENCES[lead] in key]
        advice = SUGGESTIONS[lead]
        if not refs:
            refs = list(facts)
            advice = SUGGESTIONS["Report"]
    elif role == "Report" and match_id in SUMMARIES and len(refs) >= 8:
        advice = SUMMARIES[match_id]
        refs = ["I1T", "I2T", "I2B1", "I2W1"]
    return {"references": refs[:20], "advice": advice}
