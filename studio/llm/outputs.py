from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)]


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Evidence(Output):
    segment_id: Text
    text: Text

    @field_validator("segment_id")
    @classmethod
    def known(cls, value, info):
        if value not in (info.context or {}).get("ids", ()):
            raise ValueError("ID estraneo ai dati forniti")
        return value


class Summary(Output):
    points: list[Evidence] = Field(min_length=1, max_length=6)


class Selection(Output):
    chapters: list[Evidence] = Field(max_length=30)


class Titles(Output):
    titles: list[Evidence] = Field(max_length=5)


class Plan(Selection, Titles):
    summary: list[Evidence] = Field(min_length=1, max_length=5)


class Graphic(Output):
    color: Literal["auto", "yellow", "white", "cyan", "orange", "green", "red"]
    position: Literal["left", "right"]
    emphasis: Literal["normal", "strong"]
    headline: str = Field(max_length=100)
