"""OperatorAPI core (F11): which recommendation an operator may decide on, and the decision.

No HTTP, MQTT or database here. The store is read through a small protocol; FogStore in the
adapter, memory in the tests.

Rules (spec 9.1 and 9.5, point 1):
- the decision refers to the latest recommendation of its alert: greatest event time; at the same
  event time (same request) the simulated recommendation supersedes the fallback, which can only
  have arrived before it;
- one decision per alert: once an alert has a decision, every further one is a conflict;
- the page shows the recommendation decided on if the alert has a decision, else the latest
  (9.5, point 6: a request already in flight when the operator decided may still bring a newer
  recommendation).
"""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict

from contracts.payloads import Decision, Recommendation

DECISION_NAMESPACE = uuid.UUID("b1f0a3c2-9e0d-5c4b-8a7e-0d9f1e2c3b40")


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


class Invalid(Exception):
    pass


class DecisionBody(BaseModel):
    """Body of POST /decisions."""

    model_config = ConfigDict(extra="forbid")
    alert_id: uuid.UUID
    recommendation_id: uuid.UUID
    choice: int | Literal["declined"]
    operator_id: str


@dataclass(frozen=True)
class StoredRecommendation:
    event_time: datetime       # the request's
    recommendation: Recommendation


class Store(Protocol):
    def recommendations(self, alert_id: uuid.UUID) -> list[StoredRecommendation]: ...
    def decided_recommendation(self, alert_id: uuid.UUID) -> uuid.UUID | None:
        """The recommendation the alert's decision was taken on; None if not decided."""
        ...


def latest(recs: list[StoredRecommendation]) -> StoredRecommendation | None:
    return max(recs, key=lambda s: (s.event_time, not s.recommendation.fallback), default=None)


def shown(recs: list[StoredRecommendation],
          decided: uuid.UUID | None) -> StoredRecommendation | None:
    """The recommendation to show: the one decided on, if any (and stored), else the latest."""
    if decided is not None:
        hit = next((s for s in recs if s.recommendation.recommendation_id == decided), None)
        if hit is not None:
            return hit
    return latest(recs)


def make_decision(rec: Recommendation, choice: int | Literal["declined"], operator_id: str,
                  decided_at: datetime) -> Decision:
    """The decision on `rec`: action and params copied from the chosen candidate (no_action and
    no params if declined). Its id is a function of the recommendation (one decision each)."""
    if choice == "declined":
        action, params = "no_action", {}
    else:
        cand = next((c for c in rec.candidates if c.rank == choice), None)
        if cand is None:
            raise Invalid(f"no candidate with rank {choice}")
        action, params = cand.action, dict(cand.params)
    return Decision(decision_id=uuid.uuid5(DECISION_NAMESPACE, str(rec.recommendation_id)),
                    alert_id=rec.alert_id, recommendation_id=rec.recommendation_id,
                    choice=choice, action=action, params=params,  # type: ignore[arg-type]
                    operator_id=operator_id, decided_at=decided_at)


def decide(body: DecisionBody, store: Store, decided: Mapping[uuid.UUID, uuid.UUID],
           decided_at: datetime) -> Decision:
    """Check the body against the store and the alerts already decided by this process (the
    store learns of a decision only when the Monitor persists it). NotFound: no such
    recommendation for the alert; Conflict: the alert has a decision, or the recommendation is
    not its latest; Invalid: unknown rank."""
    recs = store.recommendations(body.alert_id)
    rec = next((s for s in recs if s.recommendation.recommendation_id == body.recommendation_id),
               None)
    if rec is None:
        raise NotFound(f"recommendation {body.recommendation_id} of alert {body.alert_id}")
    if body.alert_id in decided or store.decided_recommendation(body.alert_id) is not None:
        raise Conflict(f"alert {body.alert_id} already has a decision")
    last = latest(recs)
    assert last is not None
    if last.recommendation.recommendation_id != body.recommendation_id:
        raise Conflict(f"recommendation {body.recommendation_id} is not the latest of the alert "
                       f"({last.recommendation.recommendation_id})")
    return make_decision(rec.recommendation, body.choice, body.operator_id, decided_at)


class InMemoryStore:
    """Store in memory (tests)."""

    def __init__(self) -> None:
        self._recs: list[StoredRecommendation] = []
        self._decided: dict[uuid.UUID, uuid.UUID] = {}     # alert -> recommendation

    def add_recommendation(self, event_time: datetime, rec: Recommendation) -> None:
        self._recs.append(StoredRecommendation(event_time, rec))

    def add_decision(self, d: Decision) -> None:
        self._decided[d.alert_id] = d.recommendation_id

    def recommendations(self, alert_id: uuid.UUID) -> list[StoredRecommendation]:
        return [s for s in self._recs if s.recommendation.alert_id == alert_id]

    def decided_recommendation(self, alert_id: uuid.UUID) -> uuid.UUID | None:
        return self._decided.get(alert_id)
