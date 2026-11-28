from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import sympy as sp

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_COEFFS_PATH = ROOT_DIR / "data" / "fitted_coefficients.json"

FALLBACK_COEFFICIENTS = {
    "k1": 1.0e-5,
    "k2": -1.78568633e-3,
    "k3": 0.154683335,
    "k4": 0.1,
}


def load_default_coefficients() -> dict[str, float]:
    if DEFAULT_COEFFS_PATH.exists():
        data = json.loads(DEFAULT_COEFFS_PATH.read_text(encoding="utf-8"))
        coeffs = data.get("coefficients")
        if coeffs and all(k in coeffs for k in ("k1", "k2", "k3", "k4")):
            return {k: float(coeffs[k]) for k in ("k1", "k2", "k3", "k4")}
    return dict(FALLBACK_COEFFICIENTS)


def _solve_positive_critical_points(
    dJ_expr: sp.Expr,
    v_sym: sp.Symbol,
    v_min: float,
    v_max: float,
) -> list[float]:
    numer, _ = sp.fraction(sp.together(dJ_expr))
    poly = sp.Poly(sp.expand(numer), v_sym)
    roots = sp.real_roots(poly)
    interior: list[float] = []
    for r in roots:
        val = float(r.evalf())
        if v_min < val < v_max:
            interior.append(val)
    return sorted(interior)


def _evaluate_single(
    d: float,
    alpha: float,
    beta: float,
    v_min: float,
    v_max: float,
    coeffs: dict[str, float],
) -> dict[str, Any]:
    v = sp.Symbol("v", positive=True, real=True)
    k1 = sp.Float(coeffs["k1"])
    k2 = sp.Float(coeffs["k2"])
    k3 = sp.Float(coeffs["k3"])
    k4 = sp.Float(coeffs["k4"])
    d_sym = sp.Float(d)
    a_sym = sp.Float(alpha)
    b_sym = sp.Float(beta)

    F_expr = k1 * v**2 + k2 * v + k3 + k4 / v
    J_expr = a_sym * F_expr * d_sym + b_sym * (d_sym / v)
    dJ_expr = sp.diff(J_expr, v)
    d2J_expr = sp.diff(dJ_expr, v)

    J_fn = sp.lambdify(v, J_expr, "math")
    d2J_fn = sp.lambdify(v, d2J_expr, "math")
    F_fn = sp.lambdify(v, F_expr, "math")

    critical_points = _solve_positive_critical_points(dJ_expr, v, v_min, v_max)

    candidates: list[tuple[float, str]] = [(v_min, "v_min_boundary"), (v_max, "v_max_boundary")]
    for cp in critical_points:
        candidates.append((cp, "interior_critical_point"))

    evaluated = []
    for vc, label in candidates:
        cost = float(J_fn(vc))
        evaluated.append((vc, cost, label))

    v_opt, min_cost, chosen_at = min(evaluated, key=lambda item: item[1])
    d2_val = float(d2J_fn(v_opt))
    is_local_min = d2_val > 0

    f_opt = float(F_fn(v_opt))
    fuel_liters = f_opt * d
    fuel_cost = alpha * fuel_liters
    time_hours = d / v_opt
    time_cost = beta * time_hours
    avg_kml = 1.0 / f_opt if f_opt > 0 else 0.0

    return {
        "v_opt": v_opt,
        "min_cost": min_cost,
        "fuel_cost": fuel_cost,
        "time_cost": time_cost,
        "fuel_liters": fuel_liters,
        "avg_kml": avg_kml,
        "time_hours": time_hours,
        "chosen_at": chosen_at,
        "critical_points": critical_points,
        "d2_at_opt": d2_val,
        "is_local_min": is_local_min,
        "J_expr": J_expr,
        "dJ_expr": dJ_expr,
        "d2J_expr": d2J_expr,
        "J_fn": J_fn,
        "F_fn": F_fn,
        "evaluated": evaluated,
    }

def optimize_speed(
    distance_km: float,
    fuel_price_brl: float,
    driver_cost_per_hour_brl: float,
    v_min_kmh: float,
    v_max_kmh: float,
    coefficients: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Calcula v*, J(v*), derivadas SymPy, análise de fronteira, sensibilidade e curva."""
    coeffs = coefficients or load_default_coefficients()
    core = _evaluate_single(
        d=distance_km,
        alpha=fuel_price_brl,
        beta=driver_cost_per_hour_brl,
        v_min=v_min_kmh,
        v_max=v_max_kmh,
        coeffs=coeffs,
    )

    v_opt = core["v_opt"]
    boundary_evaluation = [
        {
            "v_kmh": round(vc, 2),
            "cost_brl": round(cost, 2),
            "is_optimal": abs(vc - v_opt) < 1e-6,
        }
        for vc, cost, _ in sorted(core["evaluated"], key=lambda x: x[0])
    ]

    # Justificativa passo a passo para o card obrigatório "Como a solução foi escolhida"
    cps_str = (
        ", ".join(f"{cp:.2f} km/h" for cp in core["critical_points"])
        if core["critical_points"]
        else "nenhum ponto crítico no interior"
    )
    concavity_msg = (
        f"J''({v_opt:.2f}) = {core['d2_at_opt']:.4f} > 0 (concavidade para cima: mínimo local)"
        if core["is_local_min"]
        else f"J''({v_opt:.2f}) = {core['d2_at_opt']:.4f} <= 0"
    )
    origin_map = {
        "interior_critical_point": "ponto crítico interior",
        "v_min_boundary": "fronteira inferior (v_min)",
        "v_max_boundary": "fronteira superior (v_max)",
    }
    justification_steps = [
        (
            f"1. Função objetivo montada com SymPy para d = {distance_km:.1f} km, "
            f"α = R$ {fuel_price_brl:.2f}/L e β = R$ {driver_cost_per_hour_brl:.2f}/h."
        ),
        f"2. Primeira derivada J'(v) igualada a zero no domínio [{v_min_kmh:.1f}, {v_max_kmh:.1f}] km/h: {cps_str}.",
        f"3. Critério da segunda derivada: {concavity_msg}.",
        (
            f"4. Análise de fronteira comparou v_min ({v_min_kmh:.1f} km/h), v_max ({v_max_kmh:.1f} km/h) "
            f"e pontos críticos, elegendo v* = {v_opt:.2f} km/h ({origin_map[core['chosen_at']]}) "
            f"com custo mínimo J(v*) = R$ {core['min_cost']:.2f}."
        ),
    ]

    # Análise de sensibilidade (-20%, 0%, +20%) para α e β
    deltas = [-20, 0, 20]
    fuel_sens = []
    for delta in deltas:
        alpha_var = fuel_price_brl * (1.0 + delta / 100.0)
        res = _evaluate_single(
            distance_km, alpha_var, driver_cost_per_hour_brl, v_min_kmh, v_max_kmh, coeffs
        )
        fuel_sens.append(
            {
                "delta_pct": delta,
                "param_value": round(alpha_var, 2),
                "v_optimal_kmh": round(res["v_opt"], 2),
                "min_total_cost_brl": round(res["min_cost"], 2),
            }
        )

    driver_sens = []
    for delta in deltas:
        beta_var = driver_cost_per_hour_brl * (1.0 + delta / 100.0)
        res = _evaluate_single(
            distance_km, fuel_price_brl, beta_var, v_min_kmh, v_max_kmh, coeffs
        )
        driver_sens.append(
            {
                "delta_pct": delta,
                "param_value": round(beta_var, 2),
                "v_optimal_kmh": round(res["v_opt"], 2),
                "min_total_cost_brl": round(res["min_cost"], 2),
            }
        )

    # Pontos da curva J(v) para o gráfico no front-end (40 pontos uniformes no domínio)
    steps = 40
    curve_points = []
    F_fn = core["F_fn"]
    for i in range(steps + 1):
        vi = v_min_kmh + (v_max_kmh - v_min_kmh) * (i / steps)
        fv = float(F_fn(vi))
        f_cost = fuel_price_brl * fv * distance_km
        t_cost = driver_cost_per_hour_brl * (distance_km / vi)
        curve_points.append(
            {
                "v_kmh": round(vi, 2),
                "total_cost_brl": round(f_cost + t_cost, 2),
                "fuel_cost_brl": round(f_cost, 2),
                "time_cost_brl": round(t_cost, 2),
                "consumption_l_per_km": round(fv, 5),
            }
        )

    return {
        "created_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "coefficients_used": coeffs,
        "result": {
            "v_optimal_kmh": round(v_opt, 2),
            "min_total_cost_brl": round(core["min_cost"], 2),
            "fuel_cost_brl": round(core["fuel_cost"], 2),
            "time_cost_brl": round(core["time_cost"], 2),
            "fuel_consumed_liters": round(core["fuel_liters"], 2),
            "avg_consumption_kml": round(core["avg_kml"], 2),
            "trip_duration_hours": round(core["time_hours"], 2),
            "chosen_at": core["chosen_at"],
            "critical_points_kmh": [round(cp, 2) for cp in core["critical_points"]],
            "second_derivative_at_optimum": round(core["d2_at_opt"], 6),
            "is_local_minimum": core["is_local_min"],
        },
        "sympy_analysis": {
            "objective_expr": str(sp.simplify(core["J_expr"])),
            "first_derivative_expr": str(sp.simplify(core["dJ_expr"])),
            "second_derivative_expr": str(sp.simplify(core["d2J_expr"])),
            "boundary_evaluation": boundary_evaluation,
            "justification_steps": justification_steps,
        },
        "sensitivity": {
            "fuel_price_variation": fuel_sens,
            "driver_cost_variation": driver_sens,
        },
        "curve_points": curve_points,
    }
