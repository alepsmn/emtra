"""Passenger-facing HTTP response contracts (INTERFACES section 11)."""

from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

SegmentState = Literal["outside", "warning", "inside", "insufficient_data"]


class PassengerArrival(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tau_s: int
    polled_at: AwareDatetime
    interval_s: tuple[float, float] | None
    confidence: float | None
    low_confidence: bool
    calibration_version: int | None


class PassengerStop(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stop_id: str
    name: str
    lines: list[str]


class PassengerLine(BaseModel):
    """One line at a stop: timetable reference and at most two buses of its latest poll."""

    model_config = ConfigDict(extra="forbid")
    line_id: str
    direction_id: int
    hf: bool
    headway_s: int | None
    next_scheduled: AwareDatetime | None
    low_confidence: bool
    buses: list[PassengerArrival] = Field(max_length=2)


class PassengerBoard(BaseModel):
    model_config = ConfigDict(extra="forbid")
    as_of: AwareDatetime | None
    stop_id: str
    segment_id: int
    lines: list[PassengerLine]


class PassengerSegment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    segment_id: int
    stop_ids: list[str]
    status: SegmentState | None


class PassengerNetwork(BaseModel):
    model_config = ConfigDict(extra="forbid")
    as_of: AwareDatetime | None
    segments: list[PassengerSegment]
