"""Contratti v1. Gli intervalli sono [inizio, fine) in millisecondi."""
from enum import StrEnum
from pathlib import PurePosixPath, PureWindowsPath
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from .errors import ErrorCode

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Millis = Annotated[int, Field(strict=True, ge=0)]
Dimension = Annotated[int, Field(strict=True, gt=0)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class Kind(StrEnum):
    FOLDER = "folder"
    VIDEO = "video"
    AUDIO = "audio"
    IMAGE = "image"
    LINK = "link"
    OTHER = "other"


class Task(StrEnum):
    PROMPT = "prompt"
    EDITORIAL = "editorial"
    THUMBNAILS = "thumbnails"


class State(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Asset(Contract):
    id: Text
    version: Text
    relative_path: str
    kind: Kind
    duration_ms: Millis | None = None
    width: Dimension | None = None
    height: Dimension | None = None

    @field_validator("relative_path")
    @classmethod
    def relative_only(cls, path: str) -> str:
        if (not path.strip() or path == "." or PurePosixPath(path).is_absolute()
                or PureWindowsPath(path).drive or ".." in path.split("/")
                or chr(92) in path or chr(0) in path):
            raise ValueError("Percorso relativo non valido.")
        return path


class Segment(Contract):
    id: Text
    start_ms: Millis
    end_ms: Millis
    text: Text

    @model_validator(mode="after")
    def check_duration(self) -> Self:
        if self.end_ms <= self.start_ms:
            raise ValueError("Intervallo vuoto o invertito.")
        return self


class Source(Contract):
    asset_id: Text
    version: Text


class Transcript(Source):
    language: Text
    model: Text
    segments: list[Segment]
    warnings: list[Text] = Field(default_factory=list)

    @field_validator("segments")
    @classmethod
    def ordered_unique(cls, items: list[Segment]) -> list[Segment]:
        if len({s.id for s in items}) != len(items):
            raise ValueError("Identificatori dei segmenti duplicati.")
        if any(a.end_ms > b.start_ms for a, b in zip(items, items[1:])):
            raise ValueError("Segmenti sovrapposti o fuori ordine.")
        return items


class Chapter(Contract):
    segment_id: Text
    start_ms: Millis
    label: Text


class Draft(Contract):
    titles: list[Text]
    summary: str
    chapters: list[Chapter]
    warnings: list[Text] = Field(default_factory=list)

    @field_validator("chapters")
    @classmethod
    def increasing(cls, items: list[Chapter]) -> list[Chapter]:
        if any(a.start_ms >= b.start_ms for a, b in zip(items, items[1:])):
            raise ValueError("Tempi dei capitoli non crescenti.")
        return items


class GraphicOptions(Contract):
    color: str | None = Field(default=None, pattern="^(yellow|white|cyan|orange|green|red)$")
    position: str | None = Field(default=None, pattern="^(left|right)$")
    emphasis: str | None = Field(default=None, pattern="^(normal|strong)$")


class JobRequest(Source):
    task: Task
    language: Text = "it"
    prompt: str | None = Field(default=None, max_length=1000)
    reference_ids: list[Text] = Field(default_factory=list, max_length=5)
    screenshots: bool = False
    person_ids: list[Text] = Field(default_factory=list, max_length=5)
    selected_title: Text | None = Field(default=None, max_length=100)
    graphic: GraphicOptions | None = None
    insert_reference: bool = False
    center: tuple[Annotated[float, Field(ge=0, le=1)], Annotated[float, Field(ge=0, le=1)]] = (.5, .5)
    refresh: bool = False
    part: Literal["titles", "description", "chapters"] | None = None

    @model_validator(mode="after")
    def editorial_part(self) -> Self:
        if (self.screenshots or self.person_ids) and self.task != Task.PROMPT:
            raise ValueError("Allegati disponibili solo per il prompt.")
        if not set(self.person_ids).issubset(self.reference_ids):
            raise ValueError("Ritratto assente dai riferimenti.")
        if self.part and self.task != Task.EDITORIAL:
            raise ValueError("Selezione disponibile solo per i testi.")
        return self


class Candidate(Source):
    id: Text
    job_id: Text
    frame_ms: Millis
    layout: Text
    headline: str
    preview_url: str = Field(pattern=r"^/api/v1/candidates/[A-Za-z0-9_-]+/preview$")
    warnings: list[Text] = Field(default_factory=list)


class EditorialResult(Contract):
    draft: Draft


class ThumbnailResult(Contract):
    candidates: list[Candidate] = Field(min_length=1)


class PromptResult(Contract):
    document_id: Text
    image_count: int = Field(ge=0, le=10)


Result = EditorialResult | ThumbnailResult | PromptResult


class Error(Contract):
    code: ErrorCode
    message: Text
    retryable: bool
    details: dict[str, str] | None = None


class Job(Source):
    id: Text
    task: Task
    state: State
    stage: Text
    progress: float | None = Field(default=None, ge=0, le=1, strict=True)
    result: Result | None = None
    error: Error | None = None

    @model_validator(mode="after")
    def consistent_state(self) -> Self:
        if (self.state == State.FAILED) != (self.error is not None):
            raise ValueError("L'errore è richiesto solo per lavori falliti.")
        if (self.state == State.SUCCEEDED) != (self.result is not None):
            raise ValueError("Il risultato è richiesto solo per lavori riusciti.")
        if self.result is not None:
            expected = {Task.EDITORIAL: EditorialResult, Task.THUMBNAILS: ThumbnailResult,
                        Task.PROMPT: PromptResult}[self.task]
            if not isinstance(self.result, expected):
                raise ValueError("Risultato incompatibile con il tipo di lavoro.")
            if isinstance(self.result, ThumbnailResult):
                for c in self.result.candidates:
                    if (c.job_id, c.asset_id, c.version) != (self.id, self.asset_id, self.version):
                        raise ValueError("Candidato associato a un altro lavoro o video.")
        return self
