from typing import Annotated

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

Count = Annotated[int, Field(ge=0)]


class Row(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    @field_validator("*", mode="before")
    @classmethod
    def blanks(cls, value):
        return None if isinstance(value, str) and value.strip() in {"", "-", "N/A"} else value


class Batter(Row):
    name: str | None = None
    runs: Count | None = None
    balls: Count | None = None
    fours: Count | None = None
    sixes: Count | None = None
    out: str | None = Field(None, alias="outdesc")


class Bowler(Row):
    name: str | None = None
    overs: str | None = Field(None, coerce_numbers_to_str=True, pattern=r"^\d+(\.[0-5])?$")
    wickets: Count | None = None
    runs: Count | None = None
    maidens: Count | None = None


class Innings(Row):
    team: str | None = Field(
        None, validation_alias=AliasChoices("batteamname", "batTeamName", "team")
    )
    runs: Count | None = Field(None, alias="score")
    wickets: Count | None = None
    overs: str | None = Field(None, coerce_numbers_to_str=True, pattern=r"^\d+(\.[0-5])?$")
    batting: list[Batter] = Field(default_factory=list, alias="batsman")
    bowling: list[Bowler] = Field(default_factory=list, alias="bowler")
    extras: dict = Field(default_factory=dict)

    @field_validator("batting", "bowling", "extras", mode="before")
    @classmethod
    def nullable_sections(cls, value, info):
        if value is None:
            return {} if info.field_name == "extras" else []
        return value


class Match(BaseModel):
    match_id: int = Field(gt=0)
    teams: tuple[str, str]
    venue: str
    date: str
    format: str
    series: str
    status: str
    innings: list[Innings]
