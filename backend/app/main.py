"""Aplicação FastAPI principal (otimização SymPy, SQLite, histórico e import/export)."""

from __future__ import annotations

import csv
import io
import json
import logging
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import ValidationError

from . import database
from .optimizer import load_default_coefficients, optimize_speed
from .schemas import (
    CoefficientsInput,
    ImportErrorItem,
    ImportResponse,
    OptimizeRequest,
    OptimizeResponse,
    SimulationListResponse,
    SimulationSummary,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("speed_optimizer_api")


@asynccontextmanager
async def lifespan(_: FastAPI):
    database.init_db()
    logger.info("Banco SQLite inicializado em %s", database.DB_PATH)
    yield


app = FastAPI(
    title="API de Otimização de Velocidade Média",
    version="0.2.0",
    description="Cálculo simbólico (SymPy), persistência SQLite e import/export CSV/JSON.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _run_and_optionally_save(payload: OptimizeRequest) -> OptimizeResponse:
    coeffs_dict = (
        payload.coefficients.model_dump()
        if payload.coefficients is not None
        else load_default_coefficients()
    )
    output = optimize_speed(
        distance_km=payload.distance_km,
        fuel_price_brl=payload.fuel_price_brl,
        driver_cost_per_hour_brl=payload.driver_cost_per_hour_brl,
        v_min_kmh=payload.v_min_kmh,
        v_max_kmh=payload.v_max_kmh,
        coefficients=coeffs_dict,
    )
    enriched_input = payload.model_copy(
        update={"coefficients": CoefficientsInput(**output["coefficients_used"])}
    )
    response_obj = OptimizeResponse(
        simulation_id=None,
        created_at=output["created_at"],
        input=enriched_input,
        result=output["result"],
        sympy_analysis=output["sympy_analysis"],
        sensitivity=output["sensitivity"],
        curve_points=output["curve_points"],
    )
    if payload.save_to_history:
        database.init_db()
        sim_id = database.save_simulation(response_obj.model_dump())
        response_obj = response_obj.model_copy(update={"simulation_id": sim_id})
    return response_obj


@app.get("/health")
def health_check() -> dict[str, str]:
    try:
        database.init_db()
        database.check_db_health()
        return {"status": "ok", "database": "ok"}
    except Exception as exc:
        logger.exception("Falha na verificação de saúde.")
        raise HTTPException(status_code=503, detail="Banco de dados indisponível.") from exc


@app.post("/optimize", response_model=OptimizeResponse)
def optimize_endpoint(payload: OptimizeRequest) -> OptimizeResponse:
    try:
        response_obj = _run_and_optionally_save(payload)
        logger.info(
            "Otimização concluída (id=%s): d=%.1fkm v*=%.2fkm/h J*=R$%.2f (%s)",
            response_obj.simulation_id,
            payload.distance_km,
            response_obj.result.v_optimal_kmh,
            response_obj.result.min_total_cost_brl,
            response_obj.result.chosen_at,
        )
        return response_obj
    except ValueError as exc:
        logger.warning("Erro de validação na otimização: %s", exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Erro inesperado ao otimizar velocidade.")
        raise HTTPException(status_code=500, detail="Erro interno ao processar otimização.") from exc


@app.get("/simulations", response_model=SimulationListResponse)
def list_simulations_endpoint(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> SimulationListResponse:
    database.init_db()
    total, rows = database.list_simulations(limit=limit, offset=offset)
    return SimulationListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[SimulationSummary(**row) for row in rows],
    )


@app.get("/simulations/export")
def export_simulations_endpoint(
    format: Literal["csv", "json"] = Query(default="csv"),
) -> Response:
    database.init_db()
    rows = database.export_all_simulations()
    if format == "json":
        content = json.dumps(rows, indent=2, ensure_ascii=False)
        return Response(
            content=content,
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="simulations_export.json"'},
        )

    buffer = io.StringIO()
    fieldnames = [
        "id",
        "created_at",
        "label",
        "distance_km",
        "fuel_price_brl",
        "driver_cost_per_hour_brl",
        "v_min_kmh",
        "v_max_kmh",
        "k1",
        "k2",
        "k3",
        "k4",
        "v_optimal_kmh",
        "min_total_cost_brl",
        "fuel_cost_brl",
        "time_cost_brl",
        "fuel_consumed_liters",
        "avg_consumption_kml",
        "trip_duration_hours",
        "chosen_at",
    ]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="simulations_export.csv"'},
    )


@app.post("/simulations/import", response_model=ImportResponse)
async def import_simulations_endpoint(request: Request) -> ImportResponse:
    """Importa cenários em lote via JSON (lista ou {"scenarios": [...]}) ou CSV (text/csv)."""
    database.init_db()
    content_type = request.headers.get("content-type", "").lower()
    raw_body = (await request.body()).decode("utf-8-sig").strip()
    if not raw_body:
        raise HTTPException(status_code=422, detail="Corpo da requisição vazio.")

    raw_items: list[dict] = []
    if "text/csv" in content_type or (not raw_body.startswith("{") and not raw_body.startswith("[")):
        sample_line = raw_body.splitlines()[0]
        delimiter = ";" if sample_line.count(";") > sample_line.count(",") else ","
        reader = csv.DictReader(io.StringIO(raw_body), delimiter=delimiter)
        for row in reader:
            cleaned = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in row.items() if k}
            if cleaned.get("label") == "":
                cleaned["label"] = None
            raw_items.append(cleaned)
    else:
        try:
            parsed = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=422, detail=f"JSON inválido: {exc}") from exc

        if isinstance(parsed, dict) and "scenarios" in parsed:
            raw_items = parsed["scenarios"]
        elif isinstance(parsed, list):
            raw_items = parsed
        else:
            raise HTTPException(
                status_code=422,
                detail="Formato JSON esperado: lista de cenários ou objeto {'scenarios': [...]}.",
            )

    if not raw_items:
        raise HTTPException(status_code=422, detail="Nenhum cenário encontrado para importar.")

    imported: list[SimulationSummary] = []
    errors: list[ImportErrorItem] = []

    for idx, item in enumerate(raw_items, start=1):
        try:
            req = OptimizeRequest.model_validate({**item, "save_to_history": True})
            res = _run_and_optionally_save(req)
            imported.append(
                SimulationSummary(
                    id=res.simulation_id or 0,
                    created_at=res.created_at,
                    label=res.input.label,
                    distance_km=res.input.distance_km,
                    fuel_price_brl=res.input.fuel_price_brl,
                    driver_cost_per_hour_brl=res.input.driver_cost_per_hour_brl,
                    v_min_kmh=res.input.v_min_kmh,
                    v_max_kmh=res.input.v_max_kmh,
                    v_optimal_kmh=res.result.v_optimal_kmh,
                    min_total_cost_brl=res.result.min_total_cost_brl,
                    fuel_cost_brl=res.result.fuel_cost_brl,
                    time_cost_brl=res.result.time_cost_brl,
                    fuel_consumed_liters=res.result.fuel_consumed_liters,
                    avg_consumption_kml=res.result.avg_consumption_kml,
                    trip_duration_hours=res.result.trip_duration_hours,
                    chosen_at=res.result.chosen_at,
                )
            )
        except (ValidationError, ValueError, TypeError) as exc:
            errors.append(ImportErrorItem(row_index=idx, detail=str(exc)))

    logger.info("Importação concluída: %d importados, %d erros.", len(imported), len(errors))
    return ImportResponse(
        imported_count=len(imported),
        error_count=len(errors),
        items=imported,
        errors=errors,
    )


@app.get("/simulations/{simulation_id}", response_model=OptimizeResponse)
def get_simulation_endpoint(simulation_id: int) -> OptimizeResponse:
    database.init_db()
    record = database.get_simulation(simulation_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Simulação {simulation_id} não encontrada.")
    return OptimizeResponse(**record)


@app.delete("/simulations/{simulation_id}")
def delete_simulation_endpoint(simulation_id: int) -> dict[str, int | str]:
    database.init_db()
    deleted = database.delete_simulation(simulation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Simulação {simulation_id} não encontrada.")
    logger.info("Simulação removida: id=%d", simulation_id)
    return {"status": "deleted", "id": simulation_id}
