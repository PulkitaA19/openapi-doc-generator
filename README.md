# 📘 Automated OpenAPI & REST Documentation Generator

> Turn raw FastAPI code into a validated **OpenAPI 3.0 spec** and clean **Markdown API docs**, using static code analysis, a fast LLM, and built-in cost/reliability tracking.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-009688)
![Groq](https://img.shields.io/badge/LLM-Groq-orange)
![MLflow](https://img.shields.io/badge/Tracking-MLflow-0194E2)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)

---

## 📌 Overview

Backend routes change all the time, and API docs (Swagger/OpenAPI specs, READMEs) quickly fall out of date. This project keeps them in sync automatically.

You upload a Python file (or paste code), and the service returns:

- ✅ an **OpenAPI 3.0** specification (`openapi.json`)
- ✅ human-friendly **Markdown documentation** (`API_DOCS.md`)
- ✅ **latency and token usage** for every run, logged to MLflow

### Why this approach?

| Approach | Problem |
| --- | --- |
| Send the whole `.py` file to an LLM | Wastes most tokens (roughly 70–80%) on business logic, DB queries and imports; slower and costlier |
| Import the user's file with `importlib` to inspect it | Unsafe. Malicious code could run, and missing dependencies crash the server |
| **Static AST analysis + structured LLM call (this project)** | Code is never executed, and only the API surface is sent to the LLM |

---

## ✨ Features

- 🔒 **Safe by design:** code is parsed with Python's `ast` module and is never executed
- ✂️ **Token efficient:** only routes, HTTP methods, parameters, type hints, docstrings and Pydantic models are extracted and sent to the LLM
- ⚡ **Fast inference:** Groq API with `llama-3.3-70b-versatile`
- 🧾 **Strict JSON output:** JSON mode with low temperature (`0.1`) and a schema check on the response
- 📊 **Observability:** MLflow tracks latency, prompt/completion/total tokens and schema validity, and saves generated files as artifacts
- 🛡️ **Fault-tolerant telemetry:** the API keeps working even if MLflow is down
- 🖥️ **Simple web UI:** drag-and-drop `.py` upload, raw code input and tabbed previews (no frontend build step)
- 🐳 **Docker ready:** multi-stage build, non-root user and health check

---

## 🏗️ How It Works

```mermaid
flowchart LR
    A[Python file / code string] --> B[FastAPI endpoint]
    B --> C[AST Extractor]
    C -->|compact API metadata| D[Groq LLM]
    D -->|JSON: spec + docs| E[Schema validation]
    E --> F[MLflow telemetry]
    E --> G[Response to UI / client]
```

1. **Ingestion:** `POST /api/v1/generate/file` accepts a `.py` upload, and `POST /api/v1/generate/code` accepts raw code as JSON.
2. **Static AST extraction:** `ast.parse()` builds a syntax tree in memory. `EndpointVisitor` (an `ast.NodeVisitor`) collects `@app.get/post/put/delete/patch` routes, parameters, type hints, docstrings and Pydantic model classes.
3. **LLM synthesis:** `DocumentationService` sends the compact metadata to Groq and asks for one JSON object with `openapi_spec` and `markdown_docs`.
4. **Validation and telemetry:** the response is parsed and checked, then `TelemetryTracker` logs metrics and artifacts to MLflow.
5. **Delivery:** the result is returned to the dashboard or any API client.

---

## 🧰 Tech Stack

| Area | Tools |
| --- | --- |
| Language | Python |
| Backend | FastAPI, Pydantic v2, pydantic-settings |
| Code analysis | Python `ast` module |
| LLM | Groq API (`llama-3.3-70b-versatile`) |
| Observability | MLflow (SQLite backend) |
| Frontend | Vanilla HTML, CSS, JavaScript |
| Testing | pytest, FastAPI `TestClient` |
| DevOps | Docker, Docker Compose |

---

## 📁 Project Structure

```
openapi-doc-generator/
├── openapi_gen/
│   ├── config.py              # Environment settings (pydantic-settings)
│   ├── logging_conf.py        # Logging setup
│   ├── core/
│   │   ├── models.py          # Pydantic data models
│   │   └── ast_extractor.py   # AST visitor for routes and schemas
│   ├── services/
│   │   ├── groq_service.py    # Groq client + JSON validation
│   │   └── telemetry.py       # MLflow tracking wrapper
│   ├── api/
│   │   ├── dependencies.py    # Dependency injection
│   │   ├── routes.py          # REST endpoints
│   │   └── server.py          # App factory, lifespan, static UI
│   └── static/                # Web dashboard
├── tests/                     # Unit and API tests
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- A free [Groq API key](https://console.groq.com/)
- Docker (optional)

### Option 1: Run locally

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/openapi-doc-generator.git
cd openapi-doc-generator

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
cp .env.example .env            # then add your GROQ_API_KEY

# 5. Start the server
uvicorn openapi_gen.api.server:create_app --factory --reload
```

Open **http://localhost:8000** for the dashboard, or **http://localhost:8000/docs** for Swagger UI.

### Option 2: Run with Docker

```bash
docker compose up --build
```

This starts the API and the MLflow UI together, sharing one SQLite volume.

---

## ⚙️ Configuration

Create a `.env` file in the project root:

| Variable | Description | Example |
| --- | --- | --- |
| `GROQ_API_KEY` | Your Groq API key (required) | `gsk_...` |
| `GROQ_MODEL` | Model used for generation | `llama-3.3-70b-versatile` |
| `MLFLOW_TRACKING_URI` | MLflow backend store | `sqlite:///mlflow.db` |

---

## 📡 API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Health check (includes MLflow ping) |
| `POST` | `/api/v1/generate/code` | Generate docs from a raw Python code string |
| `POST` | `/api/v1/generate/file` | Generate docs from an uploaded `.py` file |

Error responses: `400` for bad input (e.g. a file that is not valid UTF-8) and `422` for invalid requests or code with syntax errors.

### Example: generate from a code string

```bash
curl -X POST http://localhost:8000/api/v1/generate/code \
  -H "Content-Type: application/json" \
  -d '{"code": "from fastapi import FastAPI\napp = FastAPI()\n\n@app.get(\"/users/{user_id}\")\ndef get_user(user_id: int):\n    \"\"\"Fetch a user by ID.\"\"\"\n    ...\n"}'
```

### Example: generate from a file

```bash
curl -X POST http://localhost:8000/api/v1/generate/file \
  -F "file=@main.py"
```

The response contains the OpenAPI spec, the Markdown docs and the run metrics (latency and token counts).

---

## 📊 Tracking with MLflow

Every generation run logs:

- **Metrics:** `latency_ms`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `is_valid_schema`
- **Artifacts:** `openapi.json` and `API_DOCS.md`

To view them locally:

```bash
mlflow ui --backend-store-uri sqlite:///mlflow.db
```

---

## 🧪 Running Tests

```bash
pytest
```

Tests cover AST parsing edge cases (such as `SyntaxError` handling) and API integration using FastAPI's `TestClient`.

---

## ⚠️ Known Limitations

- **Single-file analysis:** if a Pydantic model is imported from another file, only its type name is captured, not its fields.
- **Router prefixes:** `APIRouter(prefix=...)` mounted in a different file is not resolved, so the prefix is not added automatically.
- **SQLite for MLflow:** fine for local use and a single instance. For heavy traffic, switch to PostgreSQL and S3.

## 🔮 Future Improvements

- Multi-file AST resolution (imported schemas and router prefixes)
- Support for more frameworks (Flask, Django REST)
- PostgreSQL + S3 backend for MLflow
- CI pipeline with GitHub Actions

---

## 👩‍💻 Pulkita Agrawal

****
[GitHub](https://github.com/PulkitaA19) | 
[LinkedIn](www.linkedin.com/in/pulkitaagrawal319)

---

⭐ If you found this project useful, consider giving it a star!