"""Passenger wait intervals and segment confidence in event time."""

from datetime import datetime

import numpy as np

from analytics.f4 import prediction_horizon
from contracts.passenger import PassengerArrival
from contracts.payloads import BandStatus, Calibration, CalibrationCell
from emtra_common.bands import band_group


def interval(tau_s, q_lo_s: float, q_hi_s: float):
    """Apply the same clipping to a single prediction or a column of evaluation rows."""
    return np.maximum(0, tau_s + q_lo_s), np.maximum(0, tau_s + q_hi_s)


class CellIndex:
    def __init__(self, cells: list[CalibrationCell]):
        self.cells = {(c.line_id, c.horizon_band, c.band_group): c for c in cells}

    def lookup(self, line: str, horizon: str | None, group: str | None) -> CalibrationCell | None:
        return (self.cells.get((line, horizon, group)) or self.cells.get((line, horizon, None))
                or self.cells.get((None, horizon, None)))


class PassengerState:
    def __init__(self):
        self.current: tuple[Calibration, CellIndex] | None = None
        self.status: dict[tuple[str, int, int], BandStatus] = {}

    def set_calibration(self, cal: Calibration) -> None:
        if self.current is None or cal.version > self.current[0].version:
            self.current = (cal, CellIndex(cal.cells))

    def set_status(self, event: BandStatus) -> None:
        key = (event.line_id, event.direction_id, event.segment_id)
        previous = self.status.get(key)
        if previous is None or event.band_start > previous.band_start:
            self.status[key] = event

    def arrival(self, line: str, poll: datetime, tau: int, direction: int,
                segment: int | None) -> PassengerArrival:
        current = self.current
        status = self.status.get((line, direction, segment))
        bounds = confidence = version = None
        if current is not None:
            cal, index = current
            confidence, version = 1 - cal.alpha, cal.version
            horizon = prediction_horizon(tau)
            if horizon is not None:
                try:
                    group = band_group(poll)
                except ValueError:  # no configured Madrid service group for this poll
                    group = None
                cell = index.lookup(line, horizon, group)
                if cell is not None:
                    bounds = interval(tau, cell.q_lo_s, cell.q_hi_s)
        return PassengerArrival(tau_s=tau, polled_at=poll, interval_s=bounds, confidence=confidence,
                                calibration_version=version,
                                low_confidence=status is not None and status.status == "outside")
