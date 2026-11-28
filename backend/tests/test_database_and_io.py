"""Testes de persistência SQLite, histórico e importação/exportação (CSV/JSON)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app


@pytest.fixture(autouse=True)
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "test_simulations.db"
    monkeypatch.setattr(database, "DB_PATH", db_file)
    database.init_db(db_file)
    return db_file


client = TestClient(app)


def test_health_with_db() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "database": "ok"}


def test_optimize_persists_and_retrieves_simulation() -> None:
    create_res = client.post(
        "/optimize",
        json={
            "distance_km": 300.0,
            "fuel_price_brl": 5.89,
            "driver_cost_per_hour_brl": 20.0,
            "v_min_kmh": 40.0,
            "v_max_kmh": 110.0,
            "label": "Rota Itabira -> BH",
        },
    )
    assert create_res.status_code == 200
    created = create_res.json()
    sim_id = created["simulation_id"]
    assert sim_id == 1

    list_res = client.get("/simulations")
    assert list_res.status_code == 200
    listed = list_res.json()
    assert listed["total"] == 1
    assert listed["items"][0]["label"] == "Rota Itabira -> BH"

    detail_res = client.get(f"/simulations/{sim_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["simulation_id"] == sim_id

    del_res = client.delete(f"/simulations/{sim_id}")
    assert del_res.status_code == 200
    assert client.get(f"/simulations/{sim_id}").status_code == 404


def test_import_and_export_csv_and_json() -> None:
    csv_payload = (
        "label,distance_km,fuel_price_brl,driver_cost_per_hour_brl,v_min_kmh,v_max_kmh\n"
        "Cenario CSV 1,150,5.89,25,40,100\n"
        "Cenario Invalido,150,5.89,25,110,40\n"
    )
    imp_csv = client.post(
        "/simulations/import",
        content=csv_payload,
        headers={"Content-Type": "text/csv"},
    )
    assert imp_csv.status_code == 200
    body_csv = imp_csv.json()
    assert body_csv["imported_count"] == 1
    assert body_csv["error_count"] == 1

    imp_json = client.post(
        "/simulations/import",
        json=[
            {
                "label": "Cenario JSON 1",
                "distance_km": 420.0,
                "fuel_price_brl": 6.10,
                "driver_cost_per_hour_brl": 30.0,
                "v_min_kmh": 50.0,
                "v_max_kmh": 110.0,
            }
        ],
    )
    assert imp_json.status_code == 200
    assert imp_json.json()["imported_count"] == 1

    exp_csv = client.get("/simulations/export?format=csv")
    assert exp_csv.status_code == 200
    assert "text/csv" in exp_csv.headers["content-type"]
    assert "Cenario CSV 1" in exp_csv.text
    assert "Cenario JSON 1" in exp_csv.text

    exp_json = client.get("/simulations/export?format=json")
    assert exp_json.status_code == 200
    assert len(exp_json.json()) == 2
