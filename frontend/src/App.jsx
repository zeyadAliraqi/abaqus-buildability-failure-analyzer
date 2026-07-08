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
  ["Failure height (mm)", "failure_height_mm"],
  ["Failure type", "failure_type"],
  ["Confidence score", "confidence_score"],
];

export default function App() {
  const [result, setResult] = useState(null);
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [layerHeightMm, setLayerHeightMm] = useState("");
  const [totalHeightMm, setTotalHeightMm] = useState("");
  const [numberOfLayers, setNumberOfLayers] = useState("");
  const [stepToLayerRelation, setStepToLayerRelation] = useState(false);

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
      const params = new URLSearchParams();
      if (layerHeightMm) params.append("layer_height_mm", layerHeightMm);
      if (totalHeightMm) params.append("total_height_mm", totalHeightMm);
      if (numberOfLayers) params.append("number_of_layers", numberOfLayers);
      params.append("step_to_layer_relation", String(stepToLayerRelation));

      const response = await fetch(`${API_BASE}/analyze/sample?${params.toString()}`, { method: "POST" });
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
      if (layerHeightMm) formData.append("layer_height_mm", layerHeightMm);
      if (totalHeightMm) formData.append("total_height_mm", totalHeightMm);
      if (numberOfLayers) formData.append("number_of_layers", numberOfLayers);
      formData.append("step_to_layer_relation", String(stepToLayerRelation));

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

          <div className="input-grid">
            <label>
              Layer height (mm)
              <input
                type="number"
                min="0"
                step="any"
                value={layerHeightMm}
                onChange={(event) => setLayerHeightMm(event.target.value)}
              />
            </label>
            <label>
              Total height (mm)
              <input
                type="number"
                min="0"
                step="any"
                value={totalHeightMm}
                onChange={(event) => setTotalHeightMm(event.target.value)}
              />
            </label>
            <label>
              Number of layers
              <input
                type="number"
                min="1"
                step="1"
                value={numberOfLayers}
                onChange={(event) => setNumberOfLayers(event.target.value)}
              />
            </label>
            <label className="checkbox">
              <input
                type="checkbox"
                checked={stepToLayerRelation}
                onChange={(event) => setStepToLayerRelation(event.target.checked)}
              />
              Step-to-layer relation confirmed
            </label>
          </div>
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

          <h3>Warnings detected</h3>
          <ul>
            {(result.warnings_detected || []).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>

          <h3>Final Abaqus termination message</h3>
          <p>{result.final_abaqus_termination_message || "None detected in final .msg lines."}</p>

          <h3>Root Abaqus error before termination</h3>
          <p>{result.root_abaqus_error_before_termination || "No root error block detected above final termination."}</p>

          <h3>Probable engineering interpretation</h3>
          <p>{result.probable_engineering_interpretation}</p>

          <h3>Uploaded files</h3>
          <ul>
            {(result.uploaded_files || []).map((name) => (
              <li key={name}>{name}</li>
            ))}
          </ul>

          <h3>Evidence grouped by file</h3>
          <div className="evidence-grid">
            {Object.entries(result.evidence_by_file || {}).map(([fileName, evidence]) => (
              <article key={fileName} className="metric-card">
                <h4>{fileName}</h4>
                <p><strong>Status evidence:</strong> {evidence.status_evidence || "N/A"}</p>
                <p><strong>Final termination:</strong> {evidence.final_termination_message || "N/A"}</p>
                <p><strong>Root error:</strong> {evidence.root_error_before_termination || "N/A"}</p>
                <p><strong>Warnings:</strong></p>
                <ul>
                  {(evidence.warnings || []).map((warning) => (
                    <li key={`${fileName}-${warning}`}>{warning}</li>
                  ))}
                </ul>
              </article>
            ))}
          </div>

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
