"""Camada de persistência SQLite para simulações de otimização."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_DB_PATH = Path(os.getenv("SPEED_OPT_DB_PATH", str(ROOT_DIR / "data" / "simulations.db")))
DB_PATH = DEFAULT_DB_PATH


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path | None = None) -> None:
    """Cria a tabela simulations caso ainda não exista."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS simulations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                label TEXT,
                distance_km REAL NOT NULL,
                fuel_price_brl REAL NOT NULL,
                driver_cost_per_hour_brl REAL NOT NULL,
                v_min_kmh REAL NOT NULL,
                v_max_kmh REAL NOT NULL,
                k1 REAL NOT NULL,
                k2 REAL NOT NULL,
                k3 REAL NOT NULL,
                k4 REAL NOT NULL,
                v_optimal_kmh REAL NOT NULL,
                min_total_cost_brl REAL NOT NULL,
                fuel_cost_brl REAL NOT NULL,
                time_cost_brl REAL NOT NULL,
                fuel_consumed_liters REAL NOT NULL,
                avg_consumption_kml REAL NOT NULL,
                trip_duration_hours REAL NOT NULL,
                chosen_at TEXT NOT NULL,
                response_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def check_db_health(db_path: Path | None = None) -> bool:
    """Verifica se o banco SQLite responde corretamente."""
    with get_connection(db_path) as conn:
        conn.execute("SELECT 1").fetchone()
    return True


def save_simulation(response_payload: dict[str, Any], db_path: Path | None = None) -> int:
    """Persiste uma simulação completa e retorna o ID gerado."""
    inp = response_payload["input"]
    coeffs = inp["coefficients"]
    res = response_payload["result"]

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO simulations (
                created_at, label, distance_km, fuel_price_brl, driver_cost_per_hour_brl,
                v_min_kmh, v_max_kmh, k1, k2, k3, k4,
                v_optimal_kmh, min_total_cost_brl, fuel_cost_brl, time_cost_brl,
                fuel_consumed_liters, avg_consumption_kml, trip_duration_hours,
                chosen_at, response_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                response_payload["created_at"],
                inp.get("label"),
                inp["distance_km"],
                inp["fuel_price_brl"],
                inp["driver_cost_per_hour_brl"],
                inp["v_min_kmh"],
                inp["v_max_kmh"],
                coeffs["k1"],
                coeffs["k2"],
                coeffs["k3"],
                coeffs["k4"],
                res["v_optimal_kmh"],
                res["min_total_cost_brl"],
                res["fuel_cost_brl"],
                res["time_cost_brl"],
                res["fuel_consumed_liters"],
                res["avg_consumption_kml"],
                res["trip_duration_hours"],
                res["chosen_at"],
                json.dumps(response_payload, ensure_ascii=False),
            ),
        )
        sim_id = int(cursor.lastrowid)
        # Atualiza simulation_id dentro do JSON salvo para manter consistência
        response_payload["simulation_id"] = sim_id
        conn.execute(
            "UPDATE simulations SET response_json = ? WHERE id = ?",
            (json.dumps(response_payload, ensure_ascii=False), sim_id),
        )
        conn.commit()
        return sim_id


def list_simulations(
    limit: int = 50,
    offset: int = 0,
    db_path: Path | None = None,
) -> tuple[int, list[dict[str, Any]]]:
    """Lista simulações salvas em ordem decrescente de ID."""
    with get_connection(db_path) as conn:
        total_row = conn.execute("SELECT COUNT(*) AS cnt FROM simulations").fetchone()
        total = int(total_row["cnt"]) if total_row else 0
        rows = conn.execute(
            """
            SELECT
                id, created_at, label, distance_km, fuel_price_brl,
                driver_cost_per_hour_brl, v_min_kmh, v_max_kmh,
                v_optimal_kmh, min_total_cost_brl, fuel_cost_brl, time_cost_brl,
                fuel_consumed_liters, avg_consumption_kml, trip_duration_hours, chosen_at
            FROM simulations
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()
        return total, [dict(row) for row in rows]


def get_simulation(simulation_id: int, db_path: Path | None = None) -> dict[str, Any] | None:
    """Recupera o JSON completo de uma simulação pelo ID."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT response_json FROM simulations WHERE id = ?",
            (simulation_id,),
        ).fetchone()
        if row is None:
            return None
        return json.loads(row["response_json"])


def delete_simulation(simulation_id: int, db_path: Path | None = None) -> bool:
    """Remove uma simulação pelo ID. Retorna True se existia."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM simulations WHERE id = ?", (simulation_id,))
        conn.commit()
        return cursor.rowcount > 0


def export_all_simulations(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Retorna todas as simulações (campos tabulares) para exportação CSV/JSON."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                id, created_at, label, distance_km, fuel_price_brl,
                driver_cost_per_hour_brl, v_min_kmh, v_max_kmh,
                k1, k2, k3, k4, v_optimal_kmh, min_total_cost_brl,
                fuel_cost_brl, time_cost_brl, fuel_consumed_liters,
                avg_consumption_kml, trip_duration_hours, chosen_at
            FROM simulations
            ORDER BY id ASC
            """
        ).fetchall()
        return [dict(row) for row in rows]
