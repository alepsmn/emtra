"""Read-only public HTTP endpoints for F12."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from contracts.passenger import (
    PassengerArrival,
    PassengerBoard,
    PassengerNetwork,
    PassengerStop,
)
from emtra_common.corridor import load_corridor
from services.passenger_info import core
from services.passenger_info.core import PassengerState

PAGE = Path(__file__).with_name("index.html")
STATIC = Path(__file__).with_name("static")


def create_app(store, state: PassengerState) -> FastAPI:
    app = FastAPI(title="EMTRA PassengerInfo")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])
    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    corridor = load_corridor()

    @app.get("/arrival")
    def arrival(stop_id: str, line_id: str) -> PassengerArrival:
        row = store.estimate(stop_id, line_id)
        if row is None:
            raise HTTPException(404, "No hay estimación para esta parada y línea")
        return state.arrival(line_id, *row)

    @app.get("/stops")
    def stops() -> list[PassengerStop]:
        return store.stops()

    @app.get("/board")
    def board(stop_id: str) -> PassengerBoard:
        if stop_id not in corridor.stop_ids():
            raise HTTPException(404, "No existe esta parada")
        return core.board(state, corridor, stop_id, *store.board(stop_id))

    @app.get("/network")
    def network() -> PassengerNetwork:
        return core.network(state, corridor, store.as_of())

    @app.get("/", response_class=HTMLResponse)
    def page() -> str:
        return PAGE.read_text(encoding="utf-8")

    return app
