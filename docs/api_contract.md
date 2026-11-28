# Contrato JSON — API de Otimização de Velocidade

Este documento define o contrato de comunicação entre o **Back-end (FastAPI + SymPy + SQLite)** e o **Front-end (React + Vite + Tailwind + Recharts)**, conforme o planejamento da dupla.

---

## 1. `POST /optimize`
Calcula a velocidade ótima $v^* \in [v_{\min}, v_{\max}]$ que minimiza o custo total da viagem:
$$J(v) = \alpha \cdot F(v) \cdot d + \beta \cdot \frac{d}{v}, \quad F(v) = k_1 v^2 + k_2 v + k_3 + \frac{k_4}{v}$$

### Request (`application/json`)
```json
{
  "distance_km": 350.0,
  "fuel_price_brl": 5.89,
  "driver_cost_per_hour_brl": 45.0,
  "v_min_kmh": 40.0,
  "v_max_kmh": 110.0,
  "coefficients": {
    "k1": 0.000012,
    "k2": -0.0011,
    "k3": 0.095,
    "k4": 0.85
  },
  "save_to_history": true,
  "label": "Entrega BH -> Itabira"
}
```
> **Nota:** `coefficients`, `save_to_history` (default `true`) e `label` são opcionais. Se `coefficients` for omitido, o back-end usa os coeficientes padrão ajustados a partir do dataset real OBD-2.

### Response `200 OK`
```json
{
  "simulation_id": 1,
  "created_at": "2026-11-27T17:30:00-03:00",
  "input": {
    "distance_km": 350.0,
    "fuel_price_brl": 5.89,
    "driver_cost_per_hour_brl": 45.0,
    "v_min_kmh": 40.0,
    "v_max_kmh": 110.0,
    "coefficients": { "k1": 0.000012, "k2": -0.0011, "k3": 0.095, "k4": 0.85 },
    "label": "Entrega BH -> Itabira"
  },
  "result": {
    "v_optimal_kmh": 78.42,
    "min_total_cost_brl": 412.65,
    "fuel_cost_brl": 211.83,
    "time_cost_brl": 200.82,
    "fuel_consumed_liters": 35.96,
    "avg_consumption_kml": 9.73,
    "trip_duration_hours": 4.46,
    "chosen_at": "interior_critical_point",
    "critical_points_kmh": [78.42],
    "second_derivative_at_optimum": 0.1425,
    "is_local_minimum": true
  },
  "sympy_analysis": {
    "objective_expr": "...",
    "first_derivative_expr": "...",
    "second_derivative_expr": "...",
    "boundary_evaluation": [
      { "v_kmh": 40.0, "cost_brl": 540.12, "is_optimal": false },
      { "v_kmh": 78.42, "cost_brl": 412.65, "is_optimal": true },
      { "v_kmh": 110.0, "cost_brl": 458.90, "is_optimal": false }
    ],
    "justification_steps": [
      "1. Função objetivo montada com SymPy para d = 350.0 km, α = R$ 5.89/L e β = R$ 45.00/h.",
      "2. Primeira derivada J'(v) igualada a zero no domínio [40.0, 110.0] km/h.",
      "3. Ponto crítico interior encontrado em v = 78.42 km/h com J''(78.42) = 0.1425 > 0 (mínimo local).",
      "4. Comparação com as fronteiras v_min = 40.0 km/h e v_max = 110.0 km/h confirma mínimo global em v* = 78.42 km/h."
    ]
  },
  "sensitivity": {
    "fuel_price_variation": [
      { "delta_pct": -20, "fuel_price_brl": 4.71, "v_optimal_kmh": 82.10, "min_total_cost_brl": 369.40 },
      { "delta_pct": 0, "fuel_price_brl": 5.89, "v_optimal_kmh": 78.42, "min_total_cost_brl": 412.65 },
      { "delta_pct": 20, "fuel_price_brl": 7.07, "v_optimal_kmh": 75.31, "min_total_cost_brl": 453.18 }
    ],
    "driver_cost_variation": [
      { "delta_pct": -20, "driver_cost_per_hour_brl": 36.0, "v_optimal_kmh": 74.15, "min_total_cost_brl": 371.20 },
      { "delta_pct": 0, "driver_cost_per_hour_brl": 45.0, "v_optimal_kmh": 78.42, "min_total_cost_brl": 412.65 },
      { "delta_pct": 20, "driver_cost_per_hour_brl": 54.0, "v_optimal_kmh": 82.05, "min_total_cost_brl": 451.88 }
    ]
  },
  "curve_points": [
    {
      "v_kmh": 40.0,
      "total_cost_brl": 540.12,
      "fuel_cost_brl": 146.37,
      "time_cost_brl": 393.75,
      "consumption_l_per_km": 0.071
    }
  ]
}
```

---

## 2. Endpoints de Histórico e Import/Export (Integrante 2)
- `GET /simulations?limit=50&offset=0`: Lista simulações salvas no SQLite.
- `GET /simulations/{id}`: Detalha uma simulação específica.
- `DELETE /simulations/{id}`: Remove uma simulação do histórico.
- `GET /simulations/export?format=csv|json`: Exporta o histórico completo em CSV ou JSON.
- `POST /simulations/import`: Importa cenários em lote (JSON ou CSV) e executa/salva no SQLite.
- `GET /health`: Verifica saúde da API e do banco SQLite.
