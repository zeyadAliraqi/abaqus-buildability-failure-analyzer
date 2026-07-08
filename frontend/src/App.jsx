import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

const SUMMARY_FIELDS = [
  ["Job status", "job_status"],
  ["Failure detected", "failure_detected"],
  ["Failure step", "failure_step"],
  ["Failure increment", "failure_increment"],
  ["Failure layer", "failure_layer"],
  ["Failure height", "failure_height"],
  ["Failure type", "failure_type"],
  ["Confidence score", "confidence_score"],
];

export default function App() {
  const [result, setResult] = useState(null);
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const chartData = useMemo(() => {
    if (!result) return [];

    return [
      {
        metric: "Confidence",
        value: Number(result.confidence_score ?? 0),
      },
      {
        metric: "Step",
        value: Number(result.failure_step ?? 0),
      },
      {
        metric: "Layer",
        value: Number(result.failure_layer ?? 0),
      },
    ];
  }, [result]);

  async function runSample() {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_BASE}/analyze/sample`, { method: "POST" });
      if (!response.ok) {
        throw new Error(`Sample analysis failed (${response.status})`);
      }
      setResult(await response.json());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function uploadAndAnalyze(event) {
    event.preventDefault();
    if (!files.length) {
      setError("Choose at least one supported file.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const formData = new FormData();
      files.forEach((file) => formData.append("files", file));

      const response = await fetch(`${API_BASE}/analyze`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const payload = await response.json();
        throw new Error(payload.detail || `Analysis failed (${response.status})`);
      }

      setResult(await response.json());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="app-shell">
      <header>
        <h1>Abaqus Buildability Failure Analyzer (MVP)</h1>
        <p>
          Upload .sta, .msg, .dat, .inp, .csv, or .json files to detect probable
          buildability failure modes for layer-by-layer 3D printed construction.
        </p>
      </header>

      <section className="panel">
        <form onSubmit={uploadAndAnalyze}>
          <label htmlFor="file-upload">Select simulation outputs</label>
          <input
            id="file-upload"
            type="file"
            multiple
            accept=".sta,.msg,.dat,.inp,.csv,.json"
            onChange={(event) => setFiles(Array.from(event.target.files || []))}
          />
          <div className="actions">
            <button type="submit" disabled={loading}>
              Analyze uploaded files
            </button>
            <button type="button" onClick={runSample} disabled={loading}>
              Run sample analysis
            </button>
          </div>
        </form>
        {error ? <p className="error">{error}</p> : null}
      </section>

      {result ? (
        <section className="panel">
          <h2>Analysis Summary</h2>
          <div className="summary-grid">
            {SUMMARY_FIELDS.map(([label, key]) => (
              <article key={key} className="metric-card">
                <h3>{label}</h3>
                <p>{String(result[key])}</p>
              </article>
            ))}
          </div>

          <h3>Evidence</h3>
          <ul>
            {(result.evidence || []).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>

          <h3>Recommendations</h3>
          <ul>
            {(result.recommendations || []).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>

          <h3>Quick Metrics</h3>
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="metric" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#2563eb" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      ) : null}
    </main>
  );
}
