# honeymind

A self-contained lab for defensive security research: decoy SSH, HTTP, and API services log every session, and a FastAPI backend groups, scores, and labels those sessions for review in a Next.js dashboard. Use it to study how different kinds of clients (human, scripted, agent-like) behave against honeypots, inside an isolated Docker network.

Actor-class labels are experimental and rule-based. They are not evidence that any real host is AI-driven, and the lab is not meant to be exposed to the internet.

## Quick start

Requires Docker with Compose.

```bash
git clone https://github.com/aprameyak/honeymind.git
cd honeymind
cp .env.example .env
docker compose up --build
```

The dashboard is at http://localhost:3001 and the API docs at http://localhost:8000/docs.

## Example

Send a command to the SSH emulator. The backend logs it as a session event and returns a deterministic response from the fictional environment:

```console
$ curl -s -X POST http://localhost:2222/exec -H 'Content-Type: application/json' \
    -d '{"session_id": "8f1c2a4e-0d3b-4f7a-9c11-2b6e5d7a9f00", "command": "uname"}'
{"output":"Linux web-01 5.15.0-synth #1 SMP x86_64 GNU/Linux","strategy":"deterministic","artifacts":[]}
```

Generate labeled traffic from the simulated actors, then rebuild clusters, anomaly scores, and labels:

```bash
docker compose --profile actors run --rm actors
curl -X POST http://localhost:8000/analysis/recompute
```

Results appear on the dashboard and through `GET /sessions`, `GET /analytics/clusters`, and `GET /analytics/anomalies`.

The same emulator also speaks real SSH. Any password is accepted and nothing is executed:

```bash
ssh -p 2223 deploy@localhost
```

## Features

- Decoy services in `honeypots/`: an HTTP-emulated SSH shell, an HTTP portal, a fake internal REST API, and a synthetic database service, all serving a fictional company ("Nectar Analytics") with synthetic credentials and hosts.
- Optional Kafka publishing stays off unless `KAFKA_ENABLED` is true. Local runs keep the HTTP ingest path. Cluster manifests live in `infrastructure/k8s/honeymind.yaml`.
- The decoys report each client's address, so what it did on one service shapes how another responds (`GET /analytics/sources`). This state is held in memory, and behind Docker port publishing external clients can share one address.
- Session analysis in `backend/ml/`: 12 behavioral features per session, a hybrid vector (hash embedding plus normalized features), scikit-learn DBSCAN clustering with a PCA 2D projection, and scikit-learn IsolationForest anomaly scores with per-feature contributions.
- Actor classification (HUMAN, SCRIPTED_AUTOMATION, SIMULATED_LLM_AGENT, UNKNOWN) using hand-written timing and behavior rules, with the triggered signals stored as evidence.
- A deception policy and deterministic response engine that decide which synthetic artifacts (fake configs, trap notes, inventory files) a session is shown. Rule-based by default; set `DECEPTION_POLICY_MODE=qlearning` for an epsilon-greedy learner over the same strategies, persisted to the file named by `QTABLE_PATH` (a JSON table created at runtime, on the `qlearning_data` volume in compose). The rule-based policy stays in place as the fallback and as a baseline to compare the learned one against.
- Simulated actors in `actors/` that generate labeled traffic and refuse to contact any host outside a lab allowlist.
- An offline evaluation script that compares static vs adaptive engagement, scores the classifier with precision/recall/F1, and compares behavioral, embedding, and hybrid representations.

## Using a local model

With [Ollama](https://ollama.com) on the host, set these in `.env` (use `localhost` instead of `host.docker.internal` outside Docker):

```bash
LLM_PROVIDER=ollama
LLM_BASE_URL=http://host.docker.internal:11434/v1
LLM_MODEL=qwen3.5:9b
LLM_REASONING_EFFORT=none
EMBEDDING_MODEL=nomic-embed-text
```

Neural embeddings are optional and did not improve class separation on the generated sessions (silhouette-style score 0.762 with `nomic-embed-text`, 0.766 with hashing; see `scripts/compare_embeddings.py`). The session summaries are templated, which leaves a model little to add.

## Model-driven attacker

`actors/llm/llm_agent.py` lets a model explore the SSH decoy, choosing each command from the output so far. It only sends text to allowlisted lab hosts and runs nothing locally.

```bash
docker compose --profile actors run actors python -m actors.llm.llm_agent
```

`actors/llm/research_agent.py` remains the scripted, repeatable baseline.

## Adversarial evaluation

```bash
python scripts/run_adversarial.py
```

Means over 10 seeds (macro F1 unless stated); full output in `datasets/adversarial_report.json`.

| Condition | Result |
|---|---|
| Handwritten rules, clean / attacker paced like a human | 0.953 / 0.223 |
| Random forest, clean / evasive | 1.000 / 1.000 (it also reads the mix of command types) |
| Adversarially trained forest, evasive | 1.000 |
| Forest with 60% of agent training labels flipped | 0.760 |
| Anomaly detector flag rate on agents, clean / flooded training data | 0.80 / 0.22 |
| Same flood with quarantine (`GET /analysis/quarantine`) | 0.90 |
| Flood padded with junk commands to dodge quarantine | 1.00 (the padding stops it resembling the targets, so it no longer poisons) |
| Q-learner vs untrained, decoy hits per session in a simulated environment | 6.2 vs 1.9 |
| 100 hostile sessions from one address, without / with the per-source cap | 2.7 / 6.0 |
| The same from 100 addresses (the cap does not help) | 2.7 |
| Tampered vectors caught by the integrity check (offline) | 20 of 20, no false positives |

`GET /analysis/embedding-integrity` runs the same check on stored embeddings. The traffic is generated by this project, so a 1.000 score shows the classes are easy to separate, not that the model would work on real attackers. The integrity check catches vectors changed after storage; it does not detect poisoned input traffic.

## Trained classifier

Set `ACTOR_CLASSIFIER=learned` to use a random forest in place of the rules. `python scripts/run_live_validation.py` checks it against sessions from models it was not trained on (8 from `qwen3.5:9b`, 16 from `llama3.2:3b`).

| Agent sessions detected | Test on qwen | Test on llama |
|---|---|---|
| Handwritten rules | 0% | 0% |
| Forest, generated traffic only | 6% | 0% |
| Forest, plus the other model's sessions | 73% | 84% |

No generated human session was mistaken for an agent. There is no real human data here, so the false positive rate on people is unknown.

## Live trials

```bash
python scripts/run_live_trials.py adaptive 8   # start the lab first, with DECEPTION_MODE set to match
```

Keep `LLM_TIMEOUT` below the SSH decoy's 10 second wait. A local `qwen3.5:9b` attacker ran 8 sessions against each mode (`datasets/live_trials_*.json`).

| Mean per session | Static | Adaptive |
|---|---|---|
| Commands | 10.1 | 9.1 |
| Seconds | 45 | 30 |
| Decoy secret files requested | 0 | 0 |

- Adaptive deception showed no engagement benefit. The sample is small and the attacker is a small model.
- Neither classifier identified any session as an AI agent: the rules labeled all 16 `HUMAN`, the random forest 14 `HUMAN` and 2 `SCRIPTED_AUTOMATION`. The model thinks for seconds between commands, so timing-based features cannot tell it from a person. The high scores on generated traffic do not carry over.

## Tech stack

- Backend: Python 3.12, FastAPI, SQLAlchemy (async), Alembic, PostgreSQL 16
- Analysis: NumPy, scikit-learn (DBSCAN, IsolationForest, PCA, metrics)
- Honeypots and actors: FastAPI, httpx
- Frontend: Next.js 14, React 18, TypeScript, Tailwind CSS, Recharts
- Docker Compose, GitHub Actions CI (pytest)

## Configuration, tests, and evaluation

Settings live in `.env` (copied from `.env.example`, which holds synthetic values only). Variables: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DATABASE_URL`, `DATABASE_URL_SYNC`, `BACKEND_HOST`, `BACKEND_PORT`, `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL`, `EMBEDDING_MODEL`, `RANDOM_SEED`, `RATE_LIMIT_PER_MINUTE`, `MAX_REQUEST_BYTES`, `HONEYMIND_ENV`, `INGEST_TOKEN`, `CORS_ORIGINS`, `NEXT_PUBLIC_API_URL`.

Published ports: dashboard 3001, API 8000, SSH emulator 2222 (HTTP) and 2223 (SSH, localhost only), HTTP honeypot 8080, fake API 8081. The backend container runs `alembic upgrade head` before starting.

Tests need Python 3.12. They cover unit logic, containment checks on `docker-compose.yml`, and API routes against in-memory SQLite:

```bash
pip install -r backend/requirements.txt
PYTHONPATH=backend:tests:. pytest tests/ -q
```

The offline evaluation scores the hand-written fixture sessions in `tests/fixtures/sessions.py`. That fixture set is fixtures only. The same run also scores a larger generated set on a held-out test split and writes `datasets/evaluation_report.json`:

```bash
python scripts/run_evaluation.py
```

## How it works

1. Honeypots (`honeypots/ssh/app.py`, `honeypots/http/app.py`, `honeypots/api/app.py`) post each interaction to `POST /ingest/events` with the `x-ingest-token` header. The SSH emulator asks `POST /deception/respond` for command output.
2. `backend/deception/policy.py` picks a strategy, either from simple rules over the session's features and actions (`DeceptionPolicy`, the default) or from an epsilon-greedy Q-learning agent over the same five strategies (`QLearningPolicy`, `DECEPTION_POLICY_MODE=qlearning`) whose state is a discretized (command-count bucket, recon-ratio bucket, decoy-touched, deception-level) tuple and whose Q-table persists as JSON so learning survives a restart. `backend/deception/engine.py` answers known commands deterministically from a per-session fictional environment. With a model configured, other commands are answered by the model; without one they return "command not found". Input matching prompt-injection patterns (checked after Unicode normalization and base64 decoding) never reaches the model, and replies that would expose the decoy are discarded. Pattern filtering can still be bypassed.
3. `POST /analysis/recompute` (`backend/services/analysis.py`) maps raw actions to semantic labels, extracts features (`backend/ml/features/extractor.py`), embeds a text summary (SHA-256 feature hashing by default, or a neural model via `EMBEDDING_MODEL`), then runs DBSCAN, IsolationForest, and the rule-based actor classifier. Each run records algorithm, version, params, and seed.
4. The dashboard (`frontend/src/app/`) shows an overview, live sessions, a session explorer, clusters, anomalies, experiments, and per-session analysis.
5. Actors (`actors/scripted/`, `actors/llm/research_agent.py`) replay fixed command lists with different pacing. The "LLM agent" actor follows a scripted plan; it does not call a model.

Containment details (internal honeypot network, read-only containers, dropped capabilities, resource limits) are in `docker-compose.yml`, `ARCHITECTURE.md`, and `infrastructure/THREAT_MODEL.md`.

## Project structure

```
backend/        FastAPI app, models, Alembic migrations
  api/          REST routes, rate limiting, ingest token check
  ml/           features, embeddings, clustering, anomaly, classification
  deception/    policy, response engine, fictional environment
  experiments/  deception experiments and evaluation metrics
  services/     telemetry ingest and analysis pipeline
honeypots/      ssh, http, api decoy services
actors/         allowlisted simulated clients
frontend/       Next.js dashboard
scripts/        run_evaluation.py
tests/          unit, containment, and API tests plus fixture sessions
datasets/       evaluation output
```

## Contributing

Open an issue or a focused pull request. Run `pytest` before submitting; CI runs the same suite on every push and PR. Keep all credentials and hosts synthetic, and keep actors restricted to the lab allowlist.

## License

MIT. See LICENSE.
