# CodeLens AI — Codebase Understanding Engine

> Upload any GitHub repository and ask natural-language questions about it. Powered by GPT-4o, Tree-sitter, and Graphviz.

---

## Features

| Feature | Details |
|---|---|
| 🔍 Natural Language Q&A | Ask "How does authentication work?" — get streamed answers |
| 📊 Call & Dependency Graph | Force-directed, interactive graph with 5 node types |
| 🔎 Semantic Code Search | Embeddings-based search via ChromaDB |
| 🏗️ Architecture Diagrams | Server-side Graphviz SVG/PNG generation |
| 💀 Dead Code Detection | Finds uncalled functions |
| 🔒 Private Repo Support | GitHub Personal Access Token flow |
| ⚡ Real-time Streaming | SSE-based GPT-4o streaming responses |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, Uvicorn |
| Code Parsing | Tree-sitter (Python, JS, TS, Java) |
| Graph Engine | NetworkX |
| Vector DB | ChromaDB |
| Embeddings | OpenAI `text-embedding-3-small` |
| LLM | OpenAI GPT-4o |
| Diagrams | Graphviz |
| Frontend | Next.js 14, TypeScript, TailwindCSS |
| Deployment | Docker Compose |

---

## Quick Start

### 1. Prerequisites

- Docker & Docker Compose
- OpenAI API key

### 2. Configure environment

```bash
cd backend
cp .env.example .env
# Edit .env and set OPENAI_API_KEY=sk-...
```

### 3. Run with Docker Compose

```bash
docker compose up --build
```

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

## Local Development (without Docker)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # fill in your OPENAI_API_KEY
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/api/upload-repo` | Ingest GitHub URL or ZIP file |
| GET | `/api/parse-status/{task_id}` | Poll indexing progress |
| GET | `/api/graph/{repo_id}` | Get the full dependency graph |
| GET | `/api/graph/{repo_id}/dead-code` | Detect unused functions |
| POST | `/api/query` | Ask a question (SSE streaming) |
| GET | `/api/search` | Semantic code search |
| GET | `/api/diagram/{repo_id}` | Generate architecture diagram |
| GET | `/health` | Health check |

---

## Supported Languages

- Python (`.py`)
- JavaScript (`.js`, `.mjs`)
- TypeScript (`.ts`, `.tsx`)
- Java (`.java`)

---

## Project Structure

```
github_codebase/
├── backend/
│   ├── main.py                # FastAPI entry point
│   ├── config.py              # Settings
│   ├── api/routes/            # HTTP route handlers
│   ├── services/
│   │   ├── ingestion/         # Git cloning, ZIP extraction, file indexing
│   │   ├── parsing/           # Tree-sitter AST parsing & extraction
│   │   ├── graph/             # NetworkX graph builder, store, dead code
│   │   ├── vector/            # ChromaDB, embeddings, chunking
│   │   └── llm/               # Orchestrator, context builder, prompts, diagrams
│   ├── models/                # Pydantic schemas & type enums
│   └── utils/                 # Logger, task store
├── frontend/
│   └── src/
│       ├── app/               # Next.js App Router pages
│       ├── components/        # UI components
│       └── lib/api.ts         # Typed API client
└── docker-compose.yml
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | *(required)* | OpenAI API key |
| `OPENAI_CHAT_MODEL` | `gpt-4o` | Chat model |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model |
| `REPO_STORAGE_PATH` | `/app/repos` | Where repos are cloned |
| `CHROMA_PERSIST_PATH` | `/app/chroma_db` | ChromaDB storage |
| `DIAGRAM_OUTPUT_PATH` | `/app/diagrams` | Graphviz output |
| `CORS_ORIGINS` | `http://localhost:3000` | Allowed CORS origins |

---

## Future Enhancements

- [ ] Multi-repository analysis
- [ ] Live GitHub integration (webhooks)
- [ ] CI/CD analysis suggestions
- [ ] Team collaboration mode
- [ ] Auto-documentation generator
- [ ] Code quality scoring
- [ ] Support for Go, Rust, C/C++
