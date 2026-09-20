"""
FastAPI app: a thin transport layer over GenerationView. No new access
rules are introduced here -- the API exposes exactly the read surface
GenerationView already provides (the same tier Population uses for its own
cross-generation bookkeeping).

    uvicorn evoploy.api.app:app

Backend selection is via environment variables (see api.dependencies), or
pass a pre-built MetaRecorder to create_app() -- handy for tests.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException

from evoploy.api.dependencies import build_backend_from_env, get_generation_view
from evoploy.api.models import PlayerRecordResponse, RealisationLogResponse
from evoploy.records.recorder import MetaRecorder


def create_app(recorder: MetaRecorder | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.recorder = recorder or MetaRecorder(backend=build_backend_from_env())
        yield

    app = FastAPI(title="evoploy API", lifespan=lifespan)
    # Also set eagerly so TestClient usage without the lifespan still works.
    app.state.recorder = recorder

    @app.get("/players/{player_id}/records", response_model=list[PlayerRecordResponse])
    def get_player_records(
        player_id: str,
        generation: int | None = None,
        view=Depends(get_generation_view),
    ):
        records = view.player_records(player_id, generation=generation)
        if not records:
            raise HTTPException(status_code=404, detail="No records found for this player")
        return records

    @app.get("/generations/{generation}/records", response_model=list[PlayerRecordResponse])
    def get_generation_records(generation: int, view=Depends(get_generation_view)):
        records = view.generation_records(generation)
        if not records:
            raise HTTPException(status_code=404, detail="No records found for this generation")
        return records

    @app.get("/records", response_model=list[PlayerRecordResponse])
    def get_all_player_records(view=Depends(get_generation_view)):
        return view.all_player_records()

    @app.get("/realisations", response_model=list[RealisationLogResponse])
    def get_all_realisation_logs(view=Depends(get_generation_view)):
        return view.all_realisation_logs()

    return app


app = create_app()
