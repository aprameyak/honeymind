# Generated experimental datasets and evaluation reports land here.

This directory holds the artifacts the lab produces while honeymind runs:

- **Raw session datasets** — simulated actor traffic (scripted scanners, recon bots, and human-simulated sessions) is persisted by the backend. Inspect them through the API rather than files: `GET /sessions` lists sessions, and the analysis endpoints below summarize them.
- **`datasets/evaluation_report.json`** — written by `scripts/run_evaluation.py`, using metrics from `backend/experiments/evaluation.py`, after comparing static vs adaptive engagement and scoring the classifier. The fixture score uses the hand-written sessions only. The generated score uses a larger labeled set and reports the test split.

## How the data gets here

The actors generator replays fixed command lists with different pacing against the decoy services:

```bash
docker compose --profile actors run --rm actors
```

That generates labeled traffic. To refresh the clusters, anomaly scores, and labels afterwards:

```bash
curl -X POST http://localhost:8000/analysis/recompute
```

## Querying the data locally

With the stack up (`docker compose up -d --build`), the same endpoints the dashboard uses are available on the API (default port `8000`):

```bash
curl -s http://localhost:8000/sessions               # raw session list
curl -s http://localhost:8000/analytics/clusters     # DBSCAN cluster assignments
curl -s http://localhost:8000/analytics/anomalies    # IsolationForest anomaly scores
```

To inspect one recorded session, take an `id` from the list and request its detail and events:

```bash
curl -s http://localhost:8000/sessions/<id>
curl -s http://localhost:8000/sessions/<id>/events
curl -s http://localhost:8000/sessions/<id>/analysis
```

The dashboard session explorer at http://localhost:3000/sessions shows the same rows, including the service name, event count, and experimental classification.

Sessions come from the three decoy services in `honeypots/` (SSH emulator on `2222`, HTTP portal on `8080`, fake internal REST API on `8081`). The analysis itself lives in `backend/ml/`, matching the repository README. Offline metrics live in `backend/experiments/evaluation.py`.
