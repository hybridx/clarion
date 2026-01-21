# Clarion

A minimal, self-hosted personal knowledge base with AI-powered note expansion and semantic search.

## Features

- **Immutable Notes**: Original notes are never modified
- **AI Expansion**: Expand rough notes into detailed explanations
- **Pluggable AI**: Ollama (default), OpenAI, or any compatible API
- **Semantic Search**: Find related notes via vector similarity (pgvector)
- **Knowledge Graph**: Create explicit relationships between notes
- **Fully Local**: Works completely offline with Ollama

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Frontend  │────▶│   Backend   │────▶│  PostgreSQL │
│   (nginx)   │     │  (FastAPI)  │     │  (pgvector) │
└─────────────┘     └──────┬──────┘     └─────────────┘
                          │
                          ▼
                   ┌─────────────┐
                   │ AI Provider │
                   │ (pluggable) │
                   └─────────────┘
```

## Prerequisites

- [Podman](https://podman.io/) and podman-compose
- ~8GB RAM (for Ollama models, less if using cloud API)
- ~10GB disk space (for models and data)

## Quick Start

### Option 1: Ollama (Local, Default)

```bash
cd clarion
podman-compose up -d

# Wait for Ollama to start, then pull models
podman exec -it clarion-ollama ollama pull llama3.2
podman exec -it clarion-ollama ollama pull nomic-embed-text
```

### Option 2: OpenAI (or compatible API)

```bash
cd clarion
OPENAI_API_KEY=sk-your-key podman-compose -f podman-compose.openai.yml up -d
```

### Access the Application

- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **API**: http://localhost:8000

## AI Providers

Clarion supports pluggable AI providers. Configure via the `AI_PROVIDER` environment variable.

### Ollama (Default)

Local inference, fully offline, no API keys needed.

```yaml
AI_PROVIDER: ollama
OLLAMA_BASE_URL: http://ollama:11434
OLLAMA_MODEL: llama3.2
OLLAMA_EMBEDDING_MODEL: nomic-embed-text
```

### OpenAI

Use OpenAI's API or any OpenAI-compatible endpoint.

```yaml
AI_PROVIDER: openai
OPENAI_API_KEY: sk-your-key
OPENAI_BASE_URL: https://api.openai.com/v1
OPENAI_MODEL: gpt-4o-mini
OPENAI_EMBEDDING_MODEL: text-embedding-3-small
```

### OpenAI-Compatible APIs

Works with any API that follows the OpenAI format:

| Provider | Base URL |
|----------|----------|
| OpenAI | `https://api.openai.com/v1` |
| Azure OpenAI | `https://{resource}.openai.azure.com/openai/deployments/{deployment}` |
| Together | `https://api.together.xyz/v1` |
| Groq | `https://api.groq.com/openai/v1` |
| Anyscale | `https://api.endpoints.anyscale.com/v1` |
| Local (Ollama OpenAI mode) | `http://localhost:11434/v1` |

### Adding New Providers

To add a new AI provider:

1. Create a new file in `backend/app/ai/`
2. Implement the `AIProvider` interface from `base.py`
3. Register in `factory.py`

```python
from .base import AIProvider, AIConfig

class MyProvider(AIProvider):
    async def expand_note(self, title: str, raw_text: str, config: AIConfig | None = None) -> str:
        # Your implementation
        pass
    
    async def generate_embedding(self, text: str) -> list[float]:
        # Your implementation
        pass
    
    # ... other required methods
```

## Usage

### Creating a Note

1. Enter a title and your rough notes in the form
2. Click "Save Note"
3. The original text is stored immutably

### Expanding a Note

1. Select a note from the list
2. Click "Expand with AI"
3. The AI generates a detailed explanation while preserving the original

### Finding Related Notes

1. Click "Generate Embedding" on a note
2. Similar notes appear automatically based on semantic similarity
3. The more notes with embeddings, the better the recommendations

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/notes/` | Create a new note |
| `GET` | `/notes/` | List all notes |
| `GET` | `/notes/{id}` | Get a single note |
| `GET` | `/notes/{id}/full` | Get note with relations and similar notes |
| `PATCH` | `/notes/{id}` | Update note title |
| `DELETE` | `/notes/{id}` | Delete a note |
| `POST` | `/notes/{id}/expand` | Expand note using AI |
| `POST` | `/notes/{id}/embed` | Generate embedding |
| `GET` | `/notes/{id}/similar` | Find similar notes |
| `POST` | `/relations/` | Create relation between notes |
| `DELETE` | `/relations/{id}` | Delete a relation |
| `GET` | `/health` | Health check with AI provider status |

## Configuration

### Core Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://clarion:clarion@db:5432/clarion` | PostgreSQL connection |
| `AI_PROVIDER` | `ollama` | AI provider: `ollama` or `openai` |

### Ollama Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://ollama:11434` | Ollama API URL |
| `OLLAMA_MODEL` | `llama3.2` | LLM for text expansion |
| `OLLAMA_EMBEDDING_MODEL` | `nomic-embed-text` | Model for embeddings (768 dims) |

### OpenAI Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | (required) | API key |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | API base URL |
| `OPENAI_MODEL` | `gpt-4o-mini` | LLM for text expansion |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model (1536 dims) |

### AI Generation Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `AI_TEMPERATURE` | `0.1` | Low for reproducibility |
| `AI_SEED` | `42` | Fixed seed for determinism |

## Data Model

### Note

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Primary key |
| `title` | string | Note title |
| `raw_text` | text | Original note (immutable) |
| `ai_text` | text | AI-expanded explanation |
| `embedding` | vector(768) | Semantic embedding |
| `created_at` | timestamp | Creation time |
| `updated_at` | timestamp | Last update time |

### Relation

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Primary key |
| `from_note_id` | UUID | Source note |
| `to_note_id` | UUID | Target note |
| `relation_type` | string | Type of relationship |
| `created_at` | timestamp | Creation time |

## Development

### Local Development (without containers)

```bash
# Start PostgreSQL and Ollama containers
podman-compose up -d db ollama

# Install Poetry (if not already installed)
curl -sSL https://install.python-poetry.org | python3 -

# Install Python dependencies
cd backend
poetry install

# Run the backend
DATABASE_URL=postgresql://clarion:clarion@localhost:5432/clarion \
OLLAMA_BASE_URL=http://localhost:11434 \
poetry run uvicorn app.main:app --reload

# Serve frontend (in another terminal)
cd frontend
python -m http.server 3000
```

### Adding Dependencies

```bash
cd backend
poetry add <package-name>
```

### Linting & Type Checking

```bash
cd backend
poetry run ruff check .
poetry run mypy app/
```

### Viewing Logs

```bash
podman-compose logs -f backend
podman-compose logs -f ollama
```

### Stopping

```bash
podman-compose down
```

### Reset Everything

```bash
podman-compose down -v  # Removes volumes too
```

## Project Structure

```
clarion/
├── README.md
├── podman-compose.yml           # Default (Ollama)
├── podman-compose.openai.yml    # OpenAI alternative
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml           # Poetry configuration
│   ├── poetry.lock              # Locked dependencies
│   └── app/
│       ├── main.py              # FastAPI application
│       ├── config.py            # Configuration
│       ├── database.py          # Database connection
│       ├── models.py            # SQLAlchemy models
│       ├── schemas.py           # Pydantic schemas
│       ├── crud.py              # Database operations
│       ├── ai/                  # Pluggable AI providers
│       │   ├── base.py          # Abstract interface
│       │   ├── factory.py       # Provider factory
│       │   ├── ollama.py        # Ollama implementation
│       │   └── openai_provider.py  # OpenAI implementation
│       └── routers/
│           └── notes.py         # API routes
├── frontend/
│   ├── Dockerfile
│   └── index.html               # Single-page app
└── db/
    └── init.sql                 # Database schema
```

## Design Decisions

1. **Immutable raw_text**: User input is sacred; never overwritten
2. **Deterministic AI**: Fixed temperature (0.1) and seed (42) for reproducible outputs
3. **Pluggable AI**: Abstract interface allows swapping providers without code changes
4. **Local-first**: Ollama default means everything runs locally
5. **Simple frontend**: Single HTML file, no build step required
6. **pgvector**: Native PostgreSQL vector search, no external vector DB
7. **Poetry**: Modern Python dependency management with lockfile

## License

MIT
