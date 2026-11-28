"""Testes unitários e de API para o núcleo matemático SymPy."""

from fastapi.testclient import TestClient

from app.main import app
from app.optimizer import optimize_speed

client = TestClient(app)


def test_optimize_interior_minimum() -> None:
    res = optimize_speed(
        distance_km=350.0,
        fuel_price_brl=5.89,
        driver_cost_per_hour_brl=20.0,
        v_min_kmh=40.0,
        v_max_kmh=110.0,
    )
    result = res["result"]
    assert 40.0 < result["v_optimal_kmh"] < 110.0
    assert result["chosen_at"] == "interior_critical_point"
    assert result["is_local_minimum"] is True
    assert result["second_derivative_at_optimum"] > 0
    assert len(res["curve_points"]) == 41


def test_optimize_hits_upper_boundary_when_time_cost_high() -> None:
    res = optimize_speed(
        distance_km=350.0,
        fuel_price_brl=5.89,
        driver_cost_per_hour_brl=45.0,
        v_min_kmh=40.0,
        v_max_kmh=110.0,
    )
    result = res["result"]
    assert result["v_optimal_kmh"] == 110.0
    assert result["chosen_at"] == "v_max_boundary"


def test_optimize_boundary_when_driver_cost_is_zero() -> None:
    # Sem custo de tempo (beta=0), v* tende ao mínimo de consumo F(v) ou fronteira
    res = optimize_speed(
        distance_km=100.0,
        fuel_price_brl=6.0,
        driver_cost_per_hour_brl=0.0,
        v_min_kmh=40.0,
        v_max_kmh=70.0,
    )
    # Com v_max=70 abaixo do mínimo de F(v) (~89 km/h), ótimo deve ocorrer em v_max
    assert res["result"]["v_optimal_kmh"] == 70.0
    assert res["result"]["chosen_at"] == "v_max_boundary"


def test_api_optimize_endpoint() -> None:
    response = client.post(
        "/optimize",
        json={
            "distance_km": 200.0,
            "fuel_price_brl": 5.89,
            "driver_cost_per_hour_brl": 50.0,
            "v_min_kmh": 40.0,
            "v_max_kmh": 110.0,
            "label": "Teste API",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["result"]["v_optimal_kmh"] > 40.0
    assert len(body["sympy_analysis"]["justification_steps"]) == 4
    assert len(body["sensitivity"]["fuel_price_variation"]) == 3


def test_api_rejects_invalid_bounds() -> None:
    response = client.post(
        "/optimize",
        json={
            "distance_km": 200.0,
            "fuel_price_brl": 5.89,
            "driver_cost_per_hour_brl": 50.0,
            "v_min_kmh": 110.0,
            "v_max_kmh": 40.0,
        },
    )
    assert response.status_code == 422
