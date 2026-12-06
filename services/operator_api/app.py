"""OperatorAPI HTTP layer (FastAPI). The store, the publisher and the fog's event clock are
injected: FogStore, MQTT and the latest watermark in the service; memory in the tests.

GET  /alerts/{alert_id}/recommendation   latest recommendation of the alert
POST /decisions                          {alert_id, recommendation_id, choice, operator_id}
GET  /ui/alerts/{alert_id}               minimal page: candidates of the recommendation decided
                                         on, or of the latest if the alert has no decision
No authentication (declared limitation).
"""

import html
import threading
import uuid
from collections.abc import Callable
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from contracts.payloads import Candidate, Decision
from emtra_common.bands import _local  # Europe/Madrid, as the dashboard
from services.operator_api.core import (
    Conflict,
    DecisionBody,
    Invalid,
    NotFound,
    Store,
    StoredRecommendation,
    decide,
    latest,
    shown,
)


def create_app(store: Store, publish: Callable[[Decision], None],
               event_clock: Callable[[], datetime | None]) -> FastAPI:
    """`publish` must return once the decision is on its way (QoS 1 acknowledged).
    `event_clock` is the fog's current event time; None before the first watermark, and then
    the recommendation's own event time is used."""
    app = FastAPI(title="EMTRA OperatorAPI")
    lock = threading.Lock()            # check and publish of one decision at a time
    decided: dict[uuid.UUID, uuid.UUID] = {}    # alert -> recommendation, decided here

    def _latest(alert_id: uuid.UUID) -> StoredRecommendation:
        last = latest(store.recommendations(alert_id))
        if last is None:
            raise HTTPException(404, f"no recommendation for alert {alert_id}")
        return last

    @app.get("/alerts/{alert_id}/recommendation")
    def get_recommendation(alert_id: uuid.UUID) -> dict:
        return _latest(alert_id).recommendation.model_dump(mode="json")

    @app.post("/decisions", status_code=201)
    def post_decision(body: DecisionBody) -> dict:
        with lock:
            # event time of the decision: the fog's clock, never before the recommendation
            times = [s.event_time for s in store.recommendations(body.alert_id)]
            now = event_clock()
            decided_at = max([*times, *([now] if now is not None else [])], default=None)
            try:
                if decided_at is None:
                    raise NotFound(f"no recommendation for alert {body.alert_id}")
                d = decide(body, store, decided, decided_at)
            except NotFound as e:
                raise HTTPException(404, str(e)) from e
            except Conflict as e:
                raise HTTPException(409, str(e)) from e
            except Invalid as e:
                raise HTTPException(422, str(e)) from e
            publish(d)
            decided[d.alert_id] = d.recommendation_id
        return d.model_dump(mode="json")

    @app.get("/ui/alerts/{alert_id}", response_class=HTMLResponse)
    def ui(alert_id: uuid.UUID) -> str:
        on = decided.get(alert_id) or store.decided_recommendation(alert_id)
        rec = shown(store.recommendations(alert_id), on)
        if rec is None:
            raise HTTPException(404, f"no recommendation for alert {alert_id}")
        return _page(alert_id, rec, on is not None)

    return app


def _fmt(x: float | None, digits: int = 2) -> str:
    return "—" if x is None else f"{x:.{digits}f}"


def _ci(ci: tuple[float, float] | None, digits: int = 2) -> str:
    return "—" if ci is None else f"{ci[0]:.{digits}f} a {ci[1]:.{digits}f}"


def _row(c: Candidate, disabled: str) -> str:
    where = (f"{c.params.get('line_id', '')} en {c.params.get('stop_id', '')}"
             if c.action == "hold" else "")
    cells = [str(c.rank), c.action, where, _fmt(c.ewt_acc_mean_pax_min, 0),
             _ci(c.ewt_acc_ci95, 0), _fmt(c.damping_mean, 3), _ci(c.damping_ci95, 3),
             _fmt(None if c.recovery_time_mean_s is None else c.recovery_time_mean_s / 60, 0),
             _fmt(c.onboard_delay_pax_min, 0), "; ".join(c.pros), "; ".join(c.cons)]
    tds = "".join(f"<td>{html.escape(x)}</td>" for x in cells)
    return (f"<tr>{tds}<td><button {disabled} onclick=\"decide({c.rank})\">"
            f"Aplicar</button></td></tr>")


def _page(alert_id: uuid.UUID, last: StoredRecommendation, decided: bool) -> str:
    r = last.recommendation
    disabled = "disabled" if decided else ""
    rows = "".join(_row(c, disabled) for c in sorted(r.candidates, key=lambda c: c.rank))
    kind = ("RESPALDO (sin simular)" if r.fallback
            else f"simulada: {r.replications} réplicas en {r.runtime_s:.2f} s")
    state = ("Esta alerta ya tiene una decisión; se muestra la recomendación decidida."
             if decided else "")
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>EMTRA · alerta</title>
<style>
body {{ font-family: sans-serif; margin: 1.5rem; background: #fff; color: #111; }}
table {{ border-collapse: collapse; }} td, th {{ border: 1px solid #999; padding: .3rem .5rem; }}
.fallback {{ color: #b00; font-weight: bold; }}
</style></head><body>
<h1>Alerta {html.escape(str(alert_id))}</h1>
<p>Recomendación <code>{html.escape(str(r.recommendation_id))}</code>
 ({html.escape(_local(last.event_time).strftime("%d/%m/%Y %H:%M:%S"))}, hora de Madrid):
 <span class="{'fallback' if r.fallback else ''}">{html.escape(kind)}</span></p>
<p>{state}</p>
<table><tr><th>Rank</th><th>Acción</th><th>Dónde</th><th>A (pax·min)</th><th>IC 95 %</th>
<th>D</th><th>IC 95 % de D</th><th>Recuperación (min)</th><th>Retraso a bordo (pax·min)</th>
<th>Pros</th><th>Contras</th><th></th></tr>
{rows}</table>
<p>Operador: <input id="op" value="operator">
<button {disabled} onclick="decide('declined')">Rechazar</button></p>
<p id="out"></p>
<script>
async function decide(choice) {{
  const r = await fetch("/decisions", {{method: "POST",
    headers: {{"Content-Type": "application/json"}},
    body: JSON.stringify({{alert_id: "{alert_id}", recommendation_id: "{r.recommendation_id}",
                          choice: choice, operator_id: document.getElementById("op").value}})}});
  document.getElementById("out").textContent = r.status + " " + await r.text();
  if (r.ok) {{ document.querySelectorAll("button").forEach(b => b.disabled = true); }}
}}
</script></body></html>"""
