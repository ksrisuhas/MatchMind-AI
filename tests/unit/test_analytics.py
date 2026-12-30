import pytest
from pydantic import ValidationError

from core.analytics import balls, batting, bowling, evidence, leaders, rate, score
from models.match import Batter, Innings
from services.demo_service import samples
from ui.charts import comparison


@pytest.mark.parametrize(
    "source,expected", [(None, None), ("0", 0), ("1.0", 6), ("0.5", 5), ("19.4", 118), (20, 120)]
)
def test_over_notation(source, expected):
    assert balls(source) == expected


@pytest.mark.parametrize("value", ["1.6", "1.7", "4.23", "-1", "xx"])
def test_invalid_delivery(value):
    with pytest.raises(ValueError):
        balls(value)
    with pytest.raises(ValidationError):
        Innings(overs=value)


@pytest.mark.parametrize(
    "v,d,want", [(0, 10, 0), (12, None, None), (None, 10, None), (5, 0, None), (2, 3, 0.67)]
)
def test_rate(v, d, want):
    assert rate(v, d) == want


def test_batter_measures():
    row = batting(samples()[101].innings[0])[0]
    assert (row["SR"], row["Boundary runs"], row["Team %"]) == (148.84, 42, 35.16)


def test_bowler_measures():
    row = bowling(Innings(bowler=[dict(overs="3.2", runs=25, wickets=2)]))[0]
    assert row["Economy"] == 7.5 and row["Average"] == 12.5


def test_undefined_bowling_average():
    assert bowling(Innings(bowler=[dict(wickets=0, runs=21)]))[0]["Average"] is None


def test_unavailable_inputs():
    inn = Innings(batsman=[{}], bowler=None)
    assert score(inn) == "—/—" and batting(inn)[0]["Boundary runs"] is None
    assert bowling(inn) == []


def test_late_order_leader():
    m = samples()[102]
    assert m.innings[1].batting[5].name == "Alia Jain"
    assert "Alia Jain" in evidence(m)["I2B1"]


def test_all_ties():
    rows = [Batter(name="a", runs=8), Batter(name="b", runs=8), Batter(runs=20)]
    assert leaders(rows, "runs") == rows[:2]


@pytest.mark.parametrize("mid", [101, 102])
def test_synthetic_scorecard_balances(mid):
    for inn in samples()[mid].innings:
        assert (
            sum(x.runs for x in inn.batting) + inn.extras["total"]
            == inn.runs
            == sum(x.runs for x in inn.bowling)
        )
        assert (
            sum(x.balls for x in inn.batting)
            == balls(inn.overs)
            == sum(balls(x.overs) for x in inn.bowling)
        )
        assert sum(x.wickets for x in inn.bowling) == inn.wickets


@pytest.mark.parametrize("metric", ["Runs", "Team %", "Wickets", "Economy"])
def test_chart_order(metric):
    values = list(comparison(samples()[101], metric).data[0].x)
    assert len(values) == 6
    assert sorted(values, reverse=metric == "Economy") == values
