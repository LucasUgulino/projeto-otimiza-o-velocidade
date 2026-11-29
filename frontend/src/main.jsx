import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import "./style.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function App() {
  const [form, setForm] = useState({
    label: "Entrega rodoviária",
    distance_km: 350,
    fuel_price_brl: 5.89,
    driver_cost_per_hour_brl: 45,
    v_min_kmh: 40,
    v_max_kmh: 110,
  });
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function refreshHistory() {
    try {
      const response = await fetch(`${API}/simulations`);
      if (!response.ok) throw new Error("Não foi possível carregar o histórico.");
      setHistory((await response.json()).items);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    refreshHistory();
  }, []);

  function update(field, value) {
    setForm((old) => ({ ...old, [field]: value }));
  }

  async function optimize(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const payload = {
        ...form,
        distance_km: Number(form.distance_km),
        fuel_price_brl: Number(form.fuel_price_brl),
        driver_cost_per_hour_brl: Number(form.driver_cost_per_hour_brl),
        v_min_kmh: Number(form.v_min_kmh),
        v_max_kmh: Number(form.v_max_kmh),
        save_to_history: true,
      };
      const response = await fetch(`${API}/optimize`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!response.ok) throw new Error((await response.json()).detail || "Erro na otimização.");
      setResult(await response.json());
      await refreshHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function remove(id) {
    await fetch(`${API}/simulations/${id}`, { method: "DELETE" });
    await refreshHistory();
  }

  async function importFile(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    const response = await fetch(`${API}/simulations/import`, {
      method: "POST",
      headers: { "Content-Type": file.name.endsWith(".csv") ? "text/csv" : "application/json" },
      body: await file.text(),
    });
    if (!response.ok) setError("Falha na importação.");
    else await refreshHistory();
  }

  return (
    <main className="app">
      <header>
        <div>
          <p className="eyebrow">Projeto 2º Bimestre</p>
          <h1>Otimizador de velocidade média</h1>
        </div>
        <div className="header-actions">
          <label className="button secondary">Importar<input type="file" accept=".csv,.json" onChange={importFile} /></label>
          <a className="button secondary" href={`${API}/simulations/export?format=csv`}>Exportar CSV</a>
        </div>
      </header>

      {error && <div className="alert">{error}</div>}

      <section className="grid">
        <form className="card" onSubmit={optimize}>
          <h2>Dados da viagem</h2>
          {[
            ["label", "Identificação", "text"],
            ["distance_km", "Distância (km)", "number"],
            ["fuel_price_brl", "Preço do combustível (R$/L)", "number"],
            ["driver_cost_per_hour_brl", "Custo por hora (R$/h)", "number"],
            ["v_min_kmh", "Velocidade mínima (km/h)", "number"],
            ["v_max_kmh", "Velocidade máxima (km/h)", "number"],
          ].map(([field, label, type]) => (
            <label key={field}>
              <span>{label}</span>
              <input type={type} value={form[field]} onChange={(e) => update(field, e.target.value)} required />
            </label>
          ))}
          <button className="button primary" disabled={loading}>{loading ? "Calculando..." : "Calcular velocidade ótima"}</button>
        </form>

        <section className="card chart-card">
          <h2>Custo total da viagem</h2>
          {result ? (
            <>
              <div className="metrics">
                <div><span>Velocidade ótima</span><strong>{result.result.v_optimal_kmh} km/h</strong></div>
                <div><span>Custo mínimo</span><strong>R$ {result.result.min_total_cost_brl}</strong></div>
                <div><span>Combustível</span><strong>{result.result.fuel_consumed_liters} L</strong></div>
              </div>
              <div className="chart">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={result.curve_points}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="v_kmh" unit=" km/h" />
                    <YAxis />
                    <Tooltip />
                    <ReferenceLine x={result.result.v_optimal_kmh} stroke="#e4572e" strokeDasharray="5 5" />
                    <Line type="monotone" dataKey="total_cost_brl" name="Custo total" stroke="#1f5b78" strokeWidth={3} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </>
          ) : <p className="empty">Informe os dados e calcule a primeira simulação.</p>}
        </section>
      </section>

      {result && (
        <section className="card explanation">
          <h2>Como a solução foi escolhida</h2>
          <p><strong>J'(v):</strong> {result.sympy_analysis.first_derivative_expr}</p>
          <p><strong>J''(v):</strong> {result.sympy_analysis.second_derivative_expr}</p>
          <ol>{result.sympy_analysis.justification_steps.map((step) => <li key={step}>{step}</li>)}</ol>
        </section>
      )}

      <section className="card">
        <h2>Histórico de simulações</h2>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Descrição</th><th>Distância</th><th>v*</th><th>Custo</th><th></th></tr></thead>
            <tbody>
              {history.map((item) => (
                <tr key={item.id}>
                  <td>{item.label || `Simulação ${item.id}`}</td>
                  <td>{item.distance_km} km</td>
                  <td>{item.v_optimal_kmh} km/h</td>
                  <td>R$ {item.min_total_cost_brl}</td>
                  <td><button className="link" onClick={() => remove(item.id)}>Excluir</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
