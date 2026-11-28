# Contributing

## Setup

Requires Docker with Compose, and Python 3.12 and Node 20 or newer for running things outside containers.

```sh
cp .env.example .env
docker compose up --build
```

Tests:

```sh
pip install -r backend/requirements.txt pyyaml aiosqlite pytest pytest-asyncio httpx
PYTHONPATH=backend:tests:. pytest tests/ -q
```

Frontend:

```sh
cd frontend
npm ci
npm run build
```

## Finding work

- Start with issues labeled [`good first issue`](https://github.com/aprameyak/honeymind/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).
- Broader help: [`help wanted`](https://github.com/aprameyak/honeymind/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22).
- Prefer one open issue per pull request. Comment on the issue before starting if it is already assigned or has an open PR.

## Where things live

- Decoy services: `honeypots/`
- Session features, clustering, anomaly scoring, actor rules: `backend/ml/`
- Deception policy and response engine: `backend/deception/`
- Simulated traffic: `actors/`
- Dashboard: `frontend/src/app/`

## Principles

- Lab use only. Nothing here should be deployable on a public network without the containment checks in `docker-compose.yml` still passing.
- Synthetic data only. No real credentials, hosts, or captured traffic in fixtures.
- Simulated actors must stay behind the allowlist in `actors/allowlist.py`.
- Actor labels are rule-based and experimental. Do not describe them as detection of real AI-driven hosts.

## Pull requests

- One logical change per pull request, with tests.
- `pytest` must pass and the frontend must build.
- Keep commits small and messages short, for example "fix cluster label ordering".
- Avoid code comments that restate the code.
- Do not add `Co-authored-by` trailers.
