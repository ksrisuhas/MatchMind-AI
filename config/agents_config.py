ROLES = {
    "Performance": "Compare leading contributions and scoring tempo.",
    "Strategy": "Suggest a tactical adjustment grounded in the innings totals.",
    "Opponent": "Identify an opposing threat from the recorded figures.",
    "Selection": "Discuss roles worth reviewing before the next squad selection.",
    "Workload": "Describe observed overs only. Do not infer health, rest needs or fitness.",
}
OBJECTIVES = {
    "Full match": list(ROLES),
    "Batting": ["Performance", "Strategy"],
    "Opponent threats": ["Opponent", "Strategy"],
    "Team selection": ["Selection", "Performance"],
    "Bowling workload": ["Workload", "Performance"],
}
