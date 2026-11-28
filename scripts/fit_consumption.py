"""Limpeza do dataset OBD-2 real (Kaggle) e ajuste dos coeficientes F(v).

Modelo de consumo (L/km):
    F(v) = k1 * v^2 + k2 * v + k3 + k4 / v

Recorte recomendado:
    - Vehicle == 2 (75% das amostras, único veículo/motor)
    - Scenary == 7 (trecho rodoviário, alinhado à persona de entregas rodoviárias)
    - 25 <= speed_kmh <= 108 km/h (faixa com alta densidade amostral)
    - 1 < l_per_100km <= 30 (remove cortes de injeção e picos extremos)
    - Regressão restrita (k1 >= 1e-5, k4 >= 0.1) garantindo convexidade física

Uso:
    python3 scripts/fit_consumption.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import lsq_linear

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT_DIR / "Dataset.csv"
CLEAN_SAMPLE_CSV = ROOT_DIR / "data" / "obd_sample_clean.csv"
COEFFS_JSON = ROOT_DIR / "data" / "fitted_coefficients.json"


def _to_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.astype(str).str.replace(",", ".", regex=False), errors="coerce")


def fit_curve_convex(speeds: np.ndarray, l_per_km: np.ndarray) -> tuple[np.ndarray, float]:
    """Ajusta F(v) = k1*v^2 + k2*v + k3 + k4/v com restrições físicas de convexidade."""
    design = np.column_stack([speeds**2, speeds, np.ones_like(speeds), 1.0 / speeds])
    res = lsq_linear(
        design,
        l_per_km,
        bounds=([1e-5, -np.inf, 0.0, 0.1], [np.inf, np.inf, np.inf, np.inf]),
    )
    coeffs = res.x
    preds = design @ coeffs
    ss_res = np.sum((l_per_km - preds) ** 2)
    ss_tot = np.sum((l_per_km - np.mean(l_per_km)) ** 2)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    return coeffs, float(r2)


def main() -> None:
    cols = [
        "Id",
        "Speed(OBD)(KM/h)",
        "LitresPer100Kilometer(Instant)(l/100km)",
        "Vehicle",
        "Scenary",
    ]
    df = pd.read_csv(RAW_CSV, sep=";", usecols=cols, low_memory=False)

    df["speed_kmh"] = _to_numeric(df["Speed(OBD)(KM/h)"])
    df["l_per_100km"] = _to_numeric(df["LitresPer100Kilometer(Instant)(l/100km)"])
    df["vehicle"] = pd.to_numeric(df["Vehicle"], errors="coerce")
    df["scenary"] = pd.to_numeric(df["Scenary"], errors="coerce")

    clean = df[
        (df["vehicle"] == 2)
        & (df["scenary"] == 7)
        & (df["speed_kmh"] >= 25.0)
        & (df["speed_kmh"] <= 108.0)
        & (df["l_per_100km"] > 1.0)
        & (df["l_per_100km"] <= 30.0)
    ].copy()
    clean["consumption_l_per_km"] = clean["l_per_100km"] / 100.0

    clean["speed_bin"] = (clean["speed_kmh"] // 5) * 5 + 2.5
    binned = (
        clean.groupby("speed_bin", as_index=False)
        .agg(
            n_points=("consumption_l_per_km", "count"),
            speed_kmh=("speed_kmh", "median"),
            consumption_l_per_km=("consumption_l_per_km", "median"),
        )
        .query("n_points >= 50")
        .sort_values("speed_kmh")
    )

    coeffs, r2 = fit_curve_convex(
        binned["speed_kmh"].to_numpy(),
        binned["consumption_l_per_km"].to_numpy(),
    )
    k1, k2, k3, k4 = [float(c) for c in coeffs]

    CLEAN_SAMPLE_CSV.parent.mkdir(parents=True, exist_ok=True)
    sample = clean[
        ["Id", "vehicle", "scenary", "speed_kmh", "l_per_100km", "consumption_l_per_km"]
    ].sample(n=min(5000, len(clean)), random_state=42)
    sample.to_csv(CLEAN_SAMPLE_CSV, index=False)

    payload = {
        "dataset_source": "OBD-2 Vehicular Dataset Trace (Itabira-MG)",
        "filter_description": "Vehicle == 2, Scenary == 7 (rodoviário), 25 <= speed_kmh <= 108, 1 < l_per_100km <= 30, mediana em bins de 5 km/h (n >= 50)",
        "total_clean_rows": int(len(clean)),
        "bins_used": int(len(binned)),
        "r2_binned": round(r2, 4),
        "coefficients": {
            "k1": k1,
            "k2": k2,
            "k3": k3,
            "k4": k4,
        },
        "binned_points": binned[["speed_kmh", "consumption_l_per_km", "n_points"]].to_dict(
            orient="records"
        ),
    }
    COEFFS_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"Linhas limpas (Vehicle 2, Scenary 7): {len(clean)}")
    print(f"Bins usados: {len(binned)} | R2 (bins): {r2:.4f}")
    print(f"k1={k1:.8e}, k2={k2:.8e}, k3={k3:.8e}, k4={k4:.8e}")
    for v in [30, 50, 70, 80, 90, 100, 110, 120]:
        fv = k1 * v**2 + k2 * v + k3 + k4 / v
        print(f"  v={v:3d} km/h -> F(v)={fv:.5f} L/km ({1/fv:.2f} km/L)")


if __name__ == "__main__":
    main()
