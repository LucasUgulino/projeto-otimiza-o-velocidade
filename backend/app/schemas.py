"""Modelos Pydantic para a API de otimização de velocidade."""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class CoefficientsInput(BaseModel):
    k1: float = Field(..., description="Coeficiente quadrático de arrasto (L/km/(km/h)^2)")
    k2: float = Field(..., description="Coeficiente linear (L/km/(km/h))")
    k3: float = Field(..., description="Coeficiente constante (L/km)")
    k4: float = Field(..., description="Coeficiente inverso de marcha lenta (L/h)")


class OptimizeRequest(BaseModel):
    distance_km: float = Field(..., gt=0, le=50000, description="Distância da viagem em km")
    fuel_price_brl: float = Field(..., gt=0, le=100, description="Preço do combustível (R$/L)")
    driver_cost_per_hour_brl: float = Field(..., ge=0, le=5000, description="Custo/hora de operação (R$/h)")
    v_min_kmh: float = Field(..., gt=0, le=200, description="Velocidade mínima legal/operacional (km/h)")
    v_max_kmh: float = Field(..., gt=0, le=250, description="Velocidade máxima legal/operacional (km/h)")
    coefficients: CoefficientsInput | None = Field(
        default=None,
        description="Coeficientes F(v); se omitido, usa o ajuste padrão do dataset OBD-2.",
    )
    save_to_history: bool = Field(default=True)
    label: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def validate_speed_bounds(self) -> "OptimizeRequest":
        if self.v_min_kmh >= self.v_max_kmh:
            raise ValueError("v_min_kmh deve ser estritamente menor que v_max_kmh.")
        return self


class BoundaryPoint(BaseModel):
    v_kmh: float
    cost_brl: float
    is_optimal: bool


class SympyAnalysis(BaseModel):
    objective_expr: str
    first_derivative_expr: str
    second_derivative_expr: str
    boundary_evaluation: list[BoundaryPoint]
    justification_steps: list[str]


class SensitivityItem(BaseModel):
    delta_pct: int
    param_value: float
    v_optimal_kmh: float
    min_total_cost_brl: float


class SensitivityAnalysis(BaseModel):
    fuel_price_variation: list[SensitivityItem]
    driver_cost_variation: list[SensitivityItem]


class CurvePoint(BaseModel):
    v_kmh: float
    total_cost_brl: float
    fuel_cost_brl: float
    time_cost_brl: float
    consumption_l_per_km: float


class OptimizationResult(BaseModel):
    v_optimal_kmh: float
    min_total_cost_brl: float
    fuel_cost_brl: float
    time_cost_brl: float
    fuel_consumed_liters: float
    avg_consumption_kml: float
    trip_duration_hours: float
    chosen_at: str
    critical_points_kmh: list[float]
    second_derivative_at_optimum: float
    is_local_minimum: bool


class OptimizeResponse(BaseModel):
    simulation_id: int | None = None
    created_at: str
    input: OptimizeRequest
    result: OptimizationResult
    sympy_analysis: SympyAnalysis
    sensitivity: SensitivityAnalysis
    curve_points: list[CurvePoint]


class SimulationSummary(BaseModel):
    id: int
    created_at: str
    label: str | None = None
    distance_km: float
    fuel_price_brl: float
    driver_cost_per_hour_brl: float
    v_min_kmh: float
    v_max_kmh: float
    v_optimal_kmh: float
    min_total_cost_brl: float
    fuel_cost_brl: float
    time_cost_brl: float
    fuel_consumed_liters: float
    avg_consumption_kml: float
    trip_duration_hours: float
    chosen_at: str


class SimulationListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[SimulationSummary]


class ImportErrorItem(BaseModel):
    row_index: int
    detail: str


class ImportResponse(BaseModel):
    imported_count: int
    error_count: int
    items: list[SimulationSummary]
    errors: list[ImportErrorItem]
