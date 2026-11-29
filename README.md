# Otimizador de Velocidade Média

Aplicação full stack para recomendar a velocidade que minimiza o custo total de uma viagem rodoviária. O projeto usa dados reais de consumo OBD-2, cálculo simbólico com SymPy, API FastAPI, banco SQLite e interface React.

## Funcionalidades mínimas

- Modelo `J(v) = α·F(v)·d + β·d/v`.
- Ajuste físico de `F(v) = k1·v² + k2·v + k3 + k4/v`.
- Derivadas, pontos críticos, fronteiras, concavidade e sensibilidade a ±20%.
- Histórico persistido em SQLite.
- Importação e exportação em CSV e JSON.
- Gráfico de custo por velocidade e justificativa matemática.

## Estrutura

```text
backend/app/       API, modelos Pydantic, SQLite e SymPy
backend/tests/     testes do cálculo e da API
frontend/          React, Vite, Tailwind CSS e Recharts
scripts/           ajuste do dataset e experimentos SymPy
data/              amostra limpa e coeficientes ajustados
docs/              relatório e apresentação
```

## Instalação

### 1. Back-end

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

A API fica em `http://127.0.0.1:8000`; a documentação interativa em `http://127.0.0.1:8000/docs`.

### 2. Front-end

Em outro terminal:

```powershell
cd frontend
npm install
npm run dev
```

O front-end usa `http://127.0.0.1:8000` por padrão. Para outro endereço:

```powershell
$env:VITE_API_URL="http://127.0.0.1:8000"
npm run dev
```

## Testes

Na raiz:

```powershell
python -m pytest backend/tests -q
```

## Reproduzir o experimento SymPy

```powershell
python scripts/run_sympy_experiment.py
```

O ajuste completo do dataset bruto pode ser repetido com `python scripts/fit_consumption.py`. O arquivo bruto `Dataset.csv` não é versionado por seu tamanho. Os arquivos entregues `data/obd_sample_clean.csv` e `data/fitted_coefficients.json` permitem executar o projeto sem o dataset completo.

## Banco SQLite

Por padrão, `data/simulations.db` é criado automaticamente. Cada registro contém parâmetros, resultados e o JSON completo da resposta. Para testes, a aplicação recebe um banco temporário isolado.

## Importação e exportação

- `GET /simulations/export?format=csv`
- `GET /simulations/export?format=json`
- `POST /simulations/import` com JSON ou CSV

Exemplo JSON:

```json
[
  {
    "label": "Entrega Itabira-Belo Horizonte",
    "distance_km": 220,
    "fuel_price_brl": 5.89,
    "driver_cost_per_hour_brl": 45,
    "v_min_kmh": 40,
    "v_max_kmh": 110
  }
]
```

## Fonte dos dados

OBD-2 Vehicular Dataset Trace, Itabira-MG, Kaggle. No recorte usado: veículo 2, cenário 7, velocidade entre 25 e 108 km/h e consumo entre 1 e 30 L/100 km. Foram usadas medianas em bins de 5 km/h para ajustar a curva.

## Licença

Uso acadêmico. Consulte os termos originais do dataset antes de uso comercial.
