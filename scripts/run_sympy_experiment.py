"""Experimento reproduzível: validação simbólica e dados OBD-2."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import sympy as sp

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.optimizer import load_default_coefficients, optimize_speed


def main() -> None:
    coeffs = load_default_coefficients()
    v = sp.Symbol("v", positive=True)
    k1, k2, k3, k4 = (sp.Float(coeffs[key]) for key in ("k1", "k2", "k3", "k4"))

    F = k1 * v**2 + k2 * v + k3 + k4 / v
    d, alpha, beta = sp.symbols("d alpha beta", positive=True)
    J = alpha * F * d + beta * d / v
    dJ = sp.diff(J, v)
    d2J = sp.diff(dJ, v)

    print("F(v) =", sp.factor(F))
    print("J(v) =", sp.factor(J))
    print("J'(v) =", sp.factor(dJ))
    print("J''(v) =", sp.factor(d2J))

    scenario = optimize_speed(350.0, 5.89, 45.0, 40.0, 110.0)
    result = scenario["result"]
    print("\nCenário de demonstração:")
    print(f"  v* = {result['v_optimal_kmh']:.2f} km/h")
    print(f"  J(v*) = R$ {result['min_total_cost_brl']:.2f}")
    print(f"  Pontos críticos = {result['critical_points_kmh']}")
    print(f"  J''(v*) = {result['second_derivative_at_optimum']:.6f}")
    print(f"  Escolhido em = {result['chosen_at']}")

    sample = ROOT / "data" / "obd_sample_clean.csv"
    count = 0
    with sample.open("r", encoding="utf-8-sig", newline="") as handle:
        count = sum(1 for _ in csv.DictReader(handle))
    fitted = json.loads((ROOT / "data" / "fitted_coefficients.json").read_text(encoding="utf-8"))
    print(f"\nValidação no dataset: {count} linhas da amostra, {fitted['total_clean_rows']} linhas limpas.")
    print(f"R² por bins = {fitted['r2_binned']:.4f}")


if __name__ == "__main__":
    main()
