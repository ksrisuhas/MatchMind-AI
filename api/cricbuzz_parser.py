from datetime import datetime, timezone

from models.match import Innings, Match


def date_label(value):
    try:
        return datetime.fromtimestamp(int(value) / 1000, timezone.utc).strftime("%d %b %Y")
    except (ValueError, OverflowError, OSError, TypeError):
        return "Date unavailable"


def listings(payload):
    result = {}
    for group in payload.get("typeMatches") or []:
        for section in group.get("seriesMatches") or []:
            series = section.get("seriesAdWrapper") or {}
            for item in series.get("matches") or []:
                info = item.get("matchInfo") or {}
                key = str(info.get("matchId", ""))
                if key.isdecimal() and int(key) > 0:
                    teams = [
                        (info.get(t) or {}).get("teamName") or "TBC" for t in ("team1", "team2")
                    ]
                    result[int(key)] = (
                        f"{teams[0]} vs {teams[1]} · {info.get('matchDesc', '')} · #{key}"
                    )
    return result


def parse_match(info, card, match_id):
    def name(key):
        return (info.get(key) or {}).get("teamname") or "TBC"

    try:
        for response in (info, card):
            supplied = response.get("matchid", response.get("matchId"))
            if supplied is not None and int(supplied) != int(match_id):
                raise ValueError("Match identifier mismatch")
        return Match(
            match_id=match_id,
            teams=(name("team1"), name("team2")),
            date=date_label(info.get("startdate")),
            format=info.get("matchformat") or "Cricket",
            venue=(info.get("venueinfo") or {}).get("ground") or "Venue unavailable",
            series=info.get("seriesname") or "Series unavailable",
            status=info.get("status") or "Status unavailable",
            innings=[Innings.model_validate(x) for x in card["scorecard"] or []],
        )
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        raise ValueError("The provider returned incomplete or invalid match data.") from error
