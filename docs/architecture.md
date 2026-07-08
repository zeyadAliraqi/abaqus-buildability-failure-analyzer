# MVP Architecture

## Components

- `backend/` FastAPI service for file ingestion, warning detection, failure classification, and report generation.
- `frontend/` React + Recharts dashboard for file upload and visualization.
- `extractor/` placeholder script for future ODB-to-CSV/JSON extraction.
- `sample_data/` small representative `.sta` and `.csv` files to test the pipeline.
- `reports/` output/report storage reserved for future versions.

## Current constraints

- ODB direct parsing is intentionally not implemented in MVP v1.
- Failure detection is heuristic and based on warning pattern matching and lightweight feature extraction.
