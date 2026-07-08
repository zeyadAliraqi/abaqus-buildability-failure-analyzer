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

### Frontend API base URL configuration

The frontend reads the backend URL from `VITE_API_BASE_URL`.

For local development, create `frontend/.env`:

```env
VITE_API_BASE_URL=http://localhost:8000
```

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

## Public deployment

### Deploy backend to Render (FastAPI)

1. Create a new **Web Service** in Render and connect this repository.
2. Configure:
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn api:app --host 0.0.0.0 --port $PORT`
3. Add environment variable:
   - `CORS_ALLOW_ORIGINS=https://<your-vercel-app>.vercel.app`
   - If needed, add multiple origins as a comma-separated list.
4. Deploy and copy the backend URL (for example `https://your-backend.onrender.com`).
5. Verify health check:
   - `GET /health`
   - Expected response: `{"status":"ok"}`

### Deploy frontend to Vercel (React/Vite)

1. Create a new Vercel project and import this repository.
2. Configure:
   - **Root Directory**: `frontend`
   - **Framework Preset**: `Vite`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
3. Add environment variable in Vercel project settings:
   - `VITE_API_BASE_URL=https://<your-render-service>.onrender.com`
4. Redeploy the frontend after setting environment variables.
5. Open the Vercel URL and confirm API calls are routed to the Render backend.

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
