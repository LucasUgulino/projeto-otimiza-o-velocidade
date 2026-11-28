"""Gera um PDF conciso de alinhamento para a dupla com o progresso atual do projeto."""

from pathlib import Path
from fpdf import FPDF

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_PDF = ROOT_DIR / "docs" / "Resumo_Progresso_Projeto.pdf"


def _latin(text: str) -> str:
    return text.encode("latin-1", "replace").decode("latin-1")


class SummaryPDF(FPDF):
    def header(self) -> None:
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(24, 58, 99)
        self.cell(0, 8, _latin("Projeto 2o Bimestre - Resumo do Que Ja Foi Feito"), ln=True)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(90, 90, 90)
        self.cell(
            0,
            5,
            _latin("Otimizacao de Velocidade Media | FastAPI + SymPy + SQLite + Dataset OBD-2"),
            ln=True,
        )
        self.ln(2)
        self.set_draw_color(200, 210, 225)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def section(self, title: str) -> None:
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(24, 58, 99)
        self.cell(0, 7, _latin(title), ln=True)
        self.set_text_color(30, 30, 30)
        self.set_font("Helvetica", "", 10)

    def bullet(self, text: str) -> None:
        self.set_x(12)
        self.multi_cell(0, 5.5, _latin(f"- {text}"))
        self.ln(0.5)


def main() -> None:
    pdf = SummaryPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.section("1. Estrutura de Pastas e Contrato JSON")
    pdf.bullet(
        "Pastas criadas: backend/ (API FastAPI, SymPy, SQLite e testes), scripts/ (ajuste de dados), "
        "data/ (amostra limpa e coeficientes), docs/ (documentacao) e frontend/ (reservada para o React)."
    )
    pdf.bullet(
        "docs/api_contract.md: define o formato exato do JSON entre Front-end e Back-end "
        "(POST /optimize, GET/DELETE /simulations, import/export e /health)."
    )
    pdf.ln(2)

    pdf.section("2. Dados Reais (Kaggle OBD-2) e Ajuste de F(v)")
    pdf.bullet(
        "Recorte usado em scripts/fit_consumption.py: Vehicle == 2 e Scenary == 7 (trecho rodoviario, "
        "alinhado a persona de entregas rodoviarias), velocidades de 25 a 108 km/h (30.526 linhas validas)."
    )
    pdf.bullet(
        "Ajuste da curva F(v) = k1*v^2 + k2*v + k3 + k4/v com restricoes fisicas de convexidade "
        "(k1 >= 1e-5, k4 >= 0.1), garantindo ponto de minimo global e menor consumo perto de 90 km/h (~13,3 km/L)."
    )
    pdf.bullet(
        "Saidas geradas: data/fitted_coefficients.json e data/obd_sample_clean.csv (amostra leve de 5 mil linhas)."
    )
    pdf.ln(2)

    pdf.section("3. Back-end: Nucleo SymPy, SQLite e Import/Export")
    pdf.bullet(
        "backend/app/optimizer.py: monta J(v) = alpha*F(v)*d + beta*(d/v) no SymPy, calcula J'(v) e J''(v), "
        "pontos criticos reais, avaliacao de fronteira [v_min, v_max], teste de concavidade, sensibilidade (+-20%) "
        "e a justificativa passo a passo para o card 'Como a solucao foi escolhida'."
    )
    pdf.bullet(
        "backend/app/database.py: banco SQLite (data/simulations.db) salvando parametros, resultados e JSON completo."
    )
    pdf.bullet(
        "backend/app/main.py: API FastAPI com logs, validacao Pydantic (schemas.py) e rotas: "
        "GET /health, POST /optimize, GET /simulations, GET /simulations/{id}, DELETE /simulations/{id}, "
        "GET /simulations/export?format=csv|json e POST /simulations/import (CSV ou JSON)."
    )
    pdf.ln(2)

    pdf.section("4. Testes Automatizados")
    pdf.bullet(
        "Suite pytest em backend/tests/ (test_optimizer.py e test_database_and_io.py) validando "
        "minimo interior, otimo na fronteira, endpoints FastAPI, persistencia SQLite e import/export."
    )
    pdf.ln(2)

    pdf.section("5. O Que Falta Fazer")
    pdf.bullet("Front-end em React + Vite + Tailwind + Recharts na pasta frontend/.")
    pdf.bullet("Script reproduzivel dedicado de experimentos SymPy + validacao no dataset.")
    pdf.bullet("README.md completo, inicializacao do Git (.gitignore para Dataset.csv), Relatorio PDF e Slides.")

    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(OUT_PDF))
    print(f"PDF gerado em: {OUT_PDF}")


if __name__ == "__main__":
    main()
