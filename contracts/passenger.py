"""Passenger-facing HTTP response contracts (INTERFACES section 11)."""

from pydantic import AwareDatetime, BaseModel, ConfigDict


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
