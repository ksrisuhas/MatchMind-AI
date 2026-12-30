from unittest.mock import Mock

import pytest
import requests

from api.cricbuzz_client import CricbuzzClient, DataError
from api.cricbuzz_parser import date_label, listings, parse_match
from config.settings import Settings


@pytest.fixture
def client():
    session = Mock()
    session.get.return_value.status_code = 200
    return CricbuzzClient(Settings(rapidapi_key="test-only"), session)


@pytest.mark.parametrize("code", [301, 400, 401, 403, 404, 429, 503])
def test_http_failures(client, code):
    client.session.get.return_value.status_code = code
    with pytest.raises(DataError) as exc:
        client.matches("recent")
    assert "test-only" not in str(exc.value)


@pytest.mark.parametrize("problem", [requests.Timeout(), requests.ConnectionError(), ValueError()])
def test_connection_failure(client, problem):
    client.session.get.side_effect = problem
    with pytest.raises(DataError):
        client.matches("live")


def test_valid_categories(client):
    client.session.get.return_value.json.return_value = {}
    assert client.matches("upcoming") == {}
    assert client.session.get.call_args.kwargs["timeout"] == 15
    assert client.session.get.call_args.kwargs["allow_redirects"] is False


def test_missing_key():
    with pytest.raises(DataError):
        CricbuzzClient(Settings())


def test_unknown_category(client):
    with pytest.raises(ValueError):
        client.matches("all")
    client.session.get.assert_not_called()


def test_invalid_id(client):
    with pytest.raises(ValueError):
        client.match(-1)
    client.session.get.assert_not_called()


def test_real_schema_adapter(client):
    client.session.get.return_value.json.side_effect = [
        {"team1": {"teamname": "Hawks"}},
        {"scorecard": [{"score": 143, "batsman": None}]},
    ]
    match = client.match(9)
    assert match.teams == ("Hawks", "TBC")
    assert match.innings[0].runs == 143 and match.innings[0].batting == []


def test_list_matches_filters_ads():
    entries = [{}, {"matchInfo": {"matchId": 2, "team1": {"teamName": "Stars"}}}]
    actual = listings(
        {"typeMatches": [{"seriesMatches": [{}, {"seriesAdWrapper": {"matches": entries}}]}]}
    )
    assert list(actual) == [2] and "Stars" in actual[2]


@pytest.mark.parametrize(
    "card",
    [
        {},
        {"scorecard": [{"overs": "4.9"}]},
        {"scorecard": [{"score": -1}]},
        {"matchid": 6, "scorecard": []},
    ],
)
def test_malformed_scorecards(card):
    with pytest.raises(ValueError):
        parse_match({}, card, 5)


@pytest.mark.parametrize(
    "raw,expected",
    [(0, "01 Jan 1970"), ("not-date", "Date unavailable"), (None, "Date unavailable")],
)
def test_dates(raw, expected):
    assert date_label(raw) == expected


def test_env_override(monkeypatch):
    monkeypatch.setenv("MAX_WORKERS", "3")
    assert Settings.load().max_workers == 3


def test_reject_unbounded_concurrency():
    with pytest.raises(ValueError):
        Settings(max_workers=999)


def test_reject_non_object_json(client):
    client.session.get.return_value.json.return_value = []
    with pytest.raises(DataError):
        client.matches("recent")


def test_reject_malformed_matches(client):
    client.session.get.return_value.json.return_value = {"typeMatches": [1]}
    with pytest.raises(DataError):
        client.matches("live")
