"""F11 verification (spec 9.3): after a decision, follow the alerted tern's band status until it
is back inside the range or the horizon ends. Pure core, event time only (no Kafka here).

- Bands considered: those of the alert's tern starting at or after `decided_at` and ending no
  later than `decided_at + horizon_s`.
- Recovered: `close_after` consecutive bands with status `inside` (the Monitor's own rule to
  close an alert). `recovered_at` = start of the first of them, as the evaluator measures the
  simulated recovery time (sim/evaluator.py), so the two are comparable.
- Not recovered: a band of the tern ending after the horizon arrives first; the event time is
  the end of the horizon.
- `peak_deviation`: largest distance to the range (positive = outside) of the bands considered;
  0 if none had a value.
- `damping_sim_*`: D of the chosen candidate of the recommendation decided on; of its
  `no_action` candidate if the decision was `declined`; None if the recommendation was the
  fallback (not simulated, and never seen by the cloud).

Kafka gives no order between topics, so band statuses are kept per tern and replayed when the
decision arrives after them.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from contracts.payloads import BandStatus, Decision, Recommendation, RecommendationRequest, Recovery
from emtra_common.bands import range_limit

type Tern = tuple[str, int, int]


@dataclass(frozen=True)
class RecoveryEvent:
    event_time: datetime
    recovery: Recovery


@dataclass
class _Watch:
    decision: Decision
    tern: Tern
    deadline: datetime
    damping: tuple[float | None, tuple[float, float] | None]
    bands: dict[datetime, BandStatus] = field(default_factory=dict)


def distance_to_range(s: BandStatus) -> float | None:
    if s.value is None:
        return None
    return s.value - range_limit("cvh") if s.indicator == "cvh" else range_limit("otp") - s.value


class RecoveryTracker:
    def __init__(self, horizon_s: float, close_after: int, band_minutes: int = 15) -> None:
        self.horizon = timedelta(seconds=horizon_s)
        self.close_after = close_after
        self.band = timedelta(minutes=band_minutes)
        self._terns: dict[uuid.UUID, Tern] = {}                      # alert -> tern
        self._recs: dict[uuid.UUID, Recommendation] = {}             # simulated ones
        self._status: dict[Tern, dict[datetime, BandStatus]] = {}    # every band seen
        self._watch: dict[uuid.UUID, _Watch] = {}                    # decision -> watch
        self._done: set[uuid.UUID] = set()                           # decisions verified

    def on_request(self, req: RecommendationRequest) -> None:
        self._terns[req.alert_id] = (req.line_id, req.direction_id, req.segment_id)

    def on_recommendation(self, rec: Recommendation) -> None:
        if not rec.fallback:
            self._recs[rec.recommendation_id] = rec

    def on_decision(self, d: Decision) -> list[RecoveryEvent]:
        if d.decision_id in self._done or d.decision_id in self._watch:
            return []
        tern = self._terns.get(d.alert_id)
        if tern is None:           # no request seen for the alert: nothing to follow
            return []
        w = _Watch(d, tern, d.decided_at + self.horizon, self._damping(d))
        self._watch[d.decision_id] = w
        out: list[RecoveryEvent] = []
        for s in sorted(self._status.get(tern, {}).values(), key=lambda s: s.band_start):
            out += self._step(w, s)
        return out

    def on_status(self, s: BandStatus) -> list[RecoveryEvent]:
        tern = (s.line_id, s.direction_id, s.segment_id)
        self._status.setdefault(tern, {})[s.band_start] = s
        out: list[RecoveryEvent] = []
        for w in [w for w in self._watch.values() if w.tern == tern]:
            out += self._step(w, s)
        return out

    def _damping(self, d: Decision) -> tuple[float | None, tuple[float, float] | None]:
        rec = self._recs.get(d.recommendation_id)
        if rec is None:
            return None, None
        if d.choice == "declined":
            cand = next((c for c in rec.candidates if c.action == "no_action"), None)
        else:
            cand = next((c for c in rec.candidates if c.rank == d.choice), None)
        return (None, None) if cand is None else (cand.damping_mean, cand.damping_ci95)

    def _step(self, w: _Watch, s: BandStatus) -> list[RecoveryEvent]:
        if s.band_start < w.decision.decided_at or w.decision.decision_id in self._done:
            return []
        if s.band_start + self.band > w.deadline:
            return [self._emit(w, None)]
        w.bands[s.band_start] = s
        streak, prev = 0, None                 # consecutive inside bands, in band order
        for b in sorted(w.bands):
            if w.bands[b].status != "inside":
                streak = 0
            else:
                streak = streak + 1 if prev is not None and b == prev + self.band else 1
            if streak == self.close_after:
                return [self._emit(w, b - self.band * (self.close_after - 1))]
            prev = b
        return []

    def _emit(self, w: _Watch, recovered_at: datetime | None) -> RecoveryEvent:
        d = w.decision
        self._done.add(d.decision_id)
        del self._watch[d.decision_id]
        dists = [x for x in (distance_to_range(s) for s in w.bands.values()
                             if recovered_at is None or s.band_start < recovered_at
                             + self.band * self.close_after) if x is not None]
        r = Recovery(
            alert_id=d.alert_id, decision_id=d.decision_id,
            status="recovered" if recovered_at else "not_recovered_within_horizon",
            recovered_at=recovered_at,
            recovery_time_s=None if recovered_at is None
            else (recovered_at - d.decided_at).total_seconds(),
            peak_deviation=max(dists, default=0.0),
            damping_sim_mean=w.damping[0], damping_sim_ci95=w.damping[1])
        return RecoveryEvent(recovered_at or w.deadline, r)


def tracker_from_config() -> RecoveryTracker:
    from emtra_common.bands import BandsConfig
    from emtra_common.config import CONFIG_DIR, load_model
    from services.reliability_monitor.config import load_monitor_config
    from sim.evaluator import load_planner_config

    return RecoveryTracker(load_planner_config().recovery_horizon_s,
                           load_monitor_config().close_after_bands,
                           load_model(CONFIG_DIR / "bands.yaml", BandsConfig).band_minutes)
