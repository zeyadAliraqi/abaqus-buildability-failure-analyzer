# Abaqus Buildability Failure Analyzer (MVP v1)

A PhD research web application for analyzing Abaqus simulation outputs for layer-by-layer 3D printed construction elements.

## Scope in this MVP

Supported file types for analysis:

- `.sta`
- `.msg`
- `.dat`
- `.inp`
- `.csv`
- `.json`

> Direct `.odb` parsing is intentionally excluded in this first version.

The dashboard reports:

- job status
- failure detected (yes/no)
- failure step
- failure increment
- failure layer
- failure height (mm, only if step-to-layer relation is confirmed)
- failure type
- probable engineering interpretation
- confidence score
- warnings detected
- final Abaqus error message
- evidence grouped by file
- recommendations

## Repository structure

```text
backend/
frontend/
extractor/
sample_data/
reports/
docs/
```

## Backend setup (Windows)

### 1) Create and activate virtual environment

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2) Install dependencies

```powershell
pip install -r requirements.txt
```

### 3) Run the FastAPI API

```powershell
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

API docs will be available at: `http://localhost:8000/docs`

## Frontend setup (Windows)

Open a second PowerShell window:

```powershell
cd frontend
npm install
npm run dev
```

Frontend URL: `http://localhost:5173`

## How to use

1. Start backend and frontend.
2. Open the frontend dashboard.
3. Upload Abaqus output files (`.sta/.msg/.dat/.inp/.csv/.json`) and click **Analyze uploaded files**.
4. Optional user inputs:
   - layer height in mm
   - total height in mm
   - number of layers
   - step-to-layer relation yes/no
5. Failure height is calculated only when step-to-layer relation is confirmed.
6. Or click **Run sample analysis** to test using `sample_data/sample.sta`, `sample_data/sample.msg`, and `sample_data/sample_results.csv`.

## Failure warning patterns included

- too many attempts
- cutbacks
- minimum time increment
- failed to converge
- severe discontinuity iterations
- excessive distortion
- negative eigenvalues
- numerical singularity
- zero pivot
- contact convergence problem
- analysis aborted
- completed successfully
- error in connection to analysis

## Failure classes in MVP

- Elastic buckling
- Plastic collapse
- Interlayer/interface failure
- Local compression failure
- Tensile failure
- Contact/convergence failure
- Mesh/numerical failure
- Stable build / no failure
