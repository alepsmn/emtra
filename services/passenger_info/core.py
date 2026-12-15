"""Passenger wait intervals and segment confidence in event time."""

from bisect import bisect_left
from datetime import datetime

import numpy as np

from analytics.f4 import prediction_horizon
from contracts.passenger import (
    PassengerArrival,
    PassengerBoard,
    PassengerLine,
    PassengerNetwork,
    PassengerSegment,
    SegmentState,
)
from contracts.payloads import BandStatus, Calibration, CalibrationCell
from emtra_common.bands import band_group
from emtra_common.corridor import Corridor

WORST_FIRST: tuple[SegmentState, ...] = ("outside", "warning", "inside", "insufficient_data")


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

    def low_confidence(self, line: str, direction: int, segment: int | None) -> bool:
        status = self.status.get((line, direction, segment))
        return status is not None and status.status == "outside"

    def segment_status(self, segment: int) -> SegmentState | None:
        """Worst latest band status among the lines of a segment."""
        # copy(): the MQTT thread writes this dict while HTTP threads read it
        found = {s.status for (_, _, seg), s in self.status.copy().items() if seg == segment}
        return next((s for s in WORST_FIRST if s in found), None)

    def arrival(self, line: str, poll: datetime, tau: int, direction: int,
                segment: int | None) -> PassengerArrival:
        current = self.current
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
                                low_confidence=self.low_confidence(line, direction, segment))


def scheduled_reference(sched: list[datetime], as_of: datetime | None, hf_max_headway_s: int
                        ) -> tuple[bool, int | None, datetime | None]:
    """(hf, headway_s, next_scheduled) of one ordered stop timetable around as_of.

    The headway is the gap between the scheduled arrivals on either side of as_of, or the
    nearest gap before the first and after the last one. No bus is matched to a trip.
    """
    if as_of is None:
        return False, None, None
    i = bisect_left(sched, as_of)
    upcoming = sched[i] if i < len(sched) else None
    if len(sched) < 2:
        return False, None, upcoming
    k = min(max(i, 1), len(sched) - 1)
    headway = int((sched[k] - sched[k - 1]).total_seconds())
    return headway <= hf_max_headway_s, headway, upcoming


def board(state: PassengerState, corridor: Corridor, stop_id: str, as_of: datetime | None,
          lines: list[tuple]) -> PassengerBoard:
    """Board of a stop. lines: (line, direction, ordered schedule, estimate rows), with the rows
    in the order of /arrival (latest poll first, then shortest wait)."""
    segment = corridor.segment_of(stop_id)
    out = []
    for line, direction, sched, rows in lines:
        hf, headway, upcoming = scheduled_reference(sched, as_of, corridor.hf_max_headway_s)
        latest = [row for row in rows if row[0] == rows[0][0]][:2]
        out.append(PassengerLine(
            line_id=line, direction_id=direction, hf=hf, headway_s=headway,
            next_scheduled=upcoming, low_confidence=state.low_confidence(line, direction, segment),
            buses=[state.arrival(line, *row) for row in latest]))
    return PassengerBoard(as_of=as_of, stop_id=stop_id, segment_id=segment, lines=out)


def network(state: PassengerState, corridor: Corridor, as_of: datetime | None
            ) -> PassengerNetwork:
    return PassengerNetwork(as_of=as_of, segments=[
        PassengerSegment(segment_id=s.segment_id, stop_ids=s.stop_ids,
                         status=state.segment_status(s.segment_id))
        for s in corridor.segments])
