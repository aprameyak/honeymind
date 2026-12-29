# honeymind

A lab for studying how people, scripts and AI agents behave against honeypots. Decoy SSH, HTTP, API and database services record every session, a FastAPI backend classifies and scores them, and a Next.js dashboard shows the results. It runs in an isolated Docker network and is not meant to face the internet.

## Quick start

Requires Docker with Compose.

```bash
git clone https://github.com/aprameyak/honeymind.git
cd honeymind
cp .env.example .env
docker compose up --build
```

The dashboard is at http://localhost:3001 and the API docs at http://localhost:8000/docs.

Generate traffic with the simulated actors, then rebuild the analysis:

```bash
docker compose --profile actors run --rm actors
curl -X POST http://localhost:8000/analysis/recompute
```

Or connect yourself. Any password works and nothing is executed:

```bash
ssh -p 2223 deploy@localhost
```

## What it does

- **Decoys** for a fictional company with synthetic hosts and credentials. What a client does on one shapes how the others respond.
- **Deception** by rules or Q-learning, with optional responses written by a language model.
- **Classification** of each session as human, script or AI agent, by rules or a trained model.
- **Clustering and anomaly detection** over behavioral features and text embeddings.
- **Defenses** for the models themselves: prompt injection filtering, quarantine of poisoned sessions, and detection of altered embeddings.

Findings, with their limits, are in [RESULTS.md](RESULTS.md). A paper draft is in [PAPER.md](PAPER.md). The design is in [ARCHITECTURE.md](ARCHITECTURE.md).

## Configuration

Settings live in `.env`; `.env.example` lists and explains them.

| Setting | Options |
|---|---|
| `ACTOR_CLASSIFIER` | `rules` (default), `learned` |
| `DECEPTION_POLICY_MODE` | `rule_based` (default), `qlearning` |
| `EMBEDDING_MODEL` | `hash` (default), or a model served at `LLM_BASE_URL`; a neural model also quarantines disguised copies |
| `LLM_PROVIDER` | `none` (default), or a name such as `ollama` |

To use a local model through [Ollama](https://ollama.com):

```bash
LLM_PROVIDER=ollama
LLM_BASE_URL=http://host.docker.internal:11434/v1
LLM_MODEL=qwen3.5:9b
LLM_REASONING_EFFORT=none
```

To let a model attack the lab:

```bash
docker compose --profile actors run actors python -m actors.llm.llm_agent
```

Ports: dashboard 3001, API 8000, SSH 2223, SSH over HTTP 2222, web portal 8080, fake API 8081, database 8082. Everything but the dashboard listens on localhost only. The decoys sit on a network with no internet access, and a small gateway forwards these ports to them, so they see the gateway as the address of anything connecting from your machine.

## Environment Variables

The scripted actors read these variables from the environment. The defaults below match `actors/scripted/human_sim.py`, `actors/scripted/recon_bot.py`, and `actors/allowlist.py`; override them when running the actors against custom hosts or ports.

| Variable | Default | Description |
|---|---|---|
| `SSH_HOST` | `localhost` | Host the scripted actors use to reach the SSH-over-HTTP decoy. |
| `SSH_PORT` | `2222` | Port of the SSH-over-HTTP decoy on `SSH_HOST`. |
| `HTTP_URL` | `http://localhost:8080` | Base URL of the web portal decoy used by the recon actor. |
| `API_URL` | `http://localhost:8081` | Base URL of the fake API decoy used by the recon actor. |
| `ALLOWLIST` | *(empty)* | Comma-separated extra hostnames the actors may contact, added to the built-in lab hosts (`honeypot-ssh`, `honeypot-http`, `honeypot-api`, `backend`, `localhost`, `127.0.0.1`). |

## Development

Python 3.12:

```bash
pip install -r backend/requirements.txt
PYTHONPATH=backend:tests:. pytest tests/ -q
ruff check backend tests scripts actors honeypots
```

## Contributing

Open an issue or a focused pull request. Run `pytest` before submitting; CI runs the same suite on every push and PR. Keep all credentials and hosts synthetic, and keep actors restricted to the lab allowlist.

## License

MIT. See LICENSE.
