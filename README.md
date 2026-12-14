# Code Hub

A self-documenting code project management system that uses Claude Code in headless mode to generate documentation, extract metadata, and provide full-text, semantic, and code-level search across your local codebase.

## Overview

Code Hub scans your `~/Code` directory (configurable), tracks project statistics, files, git commits, and lines-of-code history in SQLite, indexes project metadata and documentation with SQLite FTS5 and ChromaDB vector embeddings, and serves a FastAPI web interface and REST API.

## Features

- **Automated Documentation**: Uses Claude Code CLI in headless mode to generate:
  - `METADATA.json` - Structured metadata for indexing and filtering (default)
  - `README.md` - Project overview and documentation
  - `USAGE.md` - Self-contained usage guide with examples
- **Full-Text Search**: SQLite FTS5-powered search across project names, descriptions, READMEs, and keywords
- **Vector Search (RAG)**: Semantic search over projects and modules using Sentence Transformers and ChromaDB, with automatic fallback to FTS when semantic search is unavailable
- **Deep Code Search**: Grep-based search within project files with context lines and excluded-directory filtering
- **File Browser and Code Viewer**: Directory browsing with modification dates, file sizes, Pygments syntax highlighting, and line/range highlighting
- **Git and LOC Tracking**: Captures recent git commit history, GitHub links, and lines-of-code history over time
- **Admin Dashboard and Scheduler**: Trigger background incremental, full, or single-project scans and bulk missing-doc generation with live Server-Sent Events (SSE) progress, inspect changed projects and scan logs, and run daily automated incremental scans at 07:00
- **Rename and Orphan Handling**: Detects renamed git repositories by remote URL and cleans up removed projects from the database and search indexes

## Project Structure

```
code_hub/
├── pyproject.toml              # Package metadata and entry points
├── requirements.txt            # Runtime dependencies (including APScheduler)
├── .env.example                # Example environment configuration
├── README.md
├── USAGE.md
├── run.py                      # Convenience runner (scan, index, serve)
├── code_hub/                   # Main package
│   ├── __init__.py
│   ├── __main__.py             # python -m code_hub entry point
│   ├── config.py               # Pydantic settings with dotenv support
│   ├── models.py               # Peewee ORM and SQLite FTS5 models
│   ├── claude_wrapper.py       # Claude Code CLI headless wrapper
│   ├── scanner.py              # Project discovery, git/stats scanning, rename detection
│   ├── generator.py            # Documentation generation and DB persistence
│   ├── vectorstore.py          # ChromaDB vector store and embeddings
│   ├── indexer.py              # FTS5 and vector indexing/search
│   ├── scheduler.py            # APScheduler daily incremental scan scheduler
│   ├── server.py               # FastAPI web UI and REST API
│   ├── cli.py                  # Click + Rich CLI
│   ├── prompts/                # Claude prompt templates
│   │   ├── readme.txt
│   │   ├── metadata.txt
│   │   └── usage.txt
│   └── templates/              # Jinja2 HTML templates
│       ├── base.html
│       ├── index.html
│       ├── browse.html
│       ├── project.html
│       ├── project_stats.html
│       ├── files.html
│       ├── file_view.html
│       ├── search.html
│       ├── deep_search.html
│       └── admin.html
└── tests/                      # Pytest test suite
```

## Requirements

- Python 3.11+
- Claude Code CLI (`claude`) installed and authenticated (required for documentation generation)
- Disk space for SQLite database, ChromaDB vector store, and the local Sentence Transformers embedding model

## Installation

```bash
cd ~/Code/code_hub
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

To include development tools (`pytest`, `black`, `ruff`, `mypy`):

```bash
pip install -e ".[dev]"
```

## Data Storage

By default, all data is stored in `~/.code_hub/` (configurable via `DATA_DIR`):

- `code_hub.db` - SQLite database (WAL mode) with FTS5 search index
- `chroma/` - ChromaDB persistent vector store

## Quick Start

```bash
# 1. Scan all projects in ~/Code and save to the database
code-hub scan

# 2. Generate missing METADATA.json files (add --all for README and USAGE too)
code-hub generate

# 3. Build full-text and vector search indexes
code-hub index

# 4. Start the web server (also starts daily 07:00 incremental scan scheduler)
code-hub serve
# Open http://localhost:8000
```

Or use the convenience runner script:

```bash
python run.py --scan    # Scan, index, and start the server
```

## CLI Overview

```bash
code-hub scan [--path PATH] [--save/--no-save]
code-hub generate [--project NAME] [--with-readme] [--with-usage] [--all] [--force] [--dry-run]
code-hub index [--rebuild]
code-hub search [--semantic | --fts] [-n LIMIT] QUERY
code-hub show PROJECT_NAME
code-hub stats
code-hub serve [--host HOST] [--port PORT]
code-hub reset
```

See [USAGE.md](USAGE.md) for detailed command options, REST API reference, Python API examples, configuration variables, and troubleshooting.

## Web Interface

- `/` - Dashboard with totals, recent projects, top languages, and top keywords
- `/browse` - Paginated project list with sorting (`name`, `recent`, `created`, `loc`, `files`) and language/keyword filtering
- `/project/{name}` - Project detail view with README, metadata, modules, keywords, recent commits, inline file browser, and generate buttons
- `/project/{name}/files` - File browser with breadcrumbs and modification dates
- `/project/{name}/view/{path}` - Syntax-highlighted code viewer with optional `?line=` or `?lines=start-end` highlighting
- `/project/{name}/search` - Grep-based deep code search within a project
- `/project/{name}/stats` - Project statistics and LOC history chart
- `/search` - Full-text, semantic, and hybrid project search
- `/admin` - Changed projects list, background scan/generation controls with live SSE logs, scan history, and scheduler status

## API Endpoints

```
GET  /api/projects                          # List projects (language, keyword, limit, offset)
GET  /api/projects/{name}                   # Project details
GET  /api/projects/{name}/readme            # README raw content and rendered HTML
GET  /api/projects/{name}/files             # List directory entries (dir)
GET  /api/projects/{name}/file/{file_path}  # File content with syntax highlighting
GET  /api/projects/{name}/search            # Deep grep search within project (q, limit, context)
GET  /api/projects/{name}/loc-history       # Lines-of-code history (limit)
POST /api/projects/{name}/generate/readme   # Generate README.md
POST /api/projects/{name}/generate/usage    # Generate USAGE.md
GET  /api/search                            # Search projects (q, mode, limit)
GET  /api/keywords                          # List keywords with counts (limit)
GET  /api/languages                         # List primary languages with counts
GET  /api/stats                             # System statistics
GET  /api/admin/changed-projects            # Projects modified since last scan
POST /api/admin/scan/incremental            # Start background incremental scan
POST /api/admin/scan/full                   # Start background full scan
POST /api/admin/scan/project/{name}         # Start background single-project scan
POST /api/admin/generate/missing            # Start background bulk missing-doc generation
GET  /api/admin/scan/status                 # Current background task status
GET  /api/admin/scan/logs                   # Current background task logs (limit)
GET  /api/admin/scan/stream                 # SSE stream for live task progress
GET  /api/admin/scan-logs                   # Historical scan logs (limit)
GET  /api/admin/scheduler-status            # Daily scheduler status and next run time
```

Interactive OpenAPI documentation is available at `/docs` when the server is running.

## Configuration

Copy `.env.example` to `.env` or set environment variables:

```bash
# Paths
CODE_BASE_PATH=~/Code
DATA_DIR=~/.code_hub

# Claude CLI
CLAUDE_PATH=
CLAUDE_README_MODEL=claude-haiku-5-5
CLAUDE_METADATA_MODEL=claude-haiku-5-5
CLAUDE_USAGE_MODEL=claude-sonnet-5-5
CLAUDE_TIMEOUT=300
CLAUDE_MAX_RETRIES=3
CLAUDE_RATE_LIMIT=10

# Vector Store
EMBEDDING_MODEL=all-MiniLM-L6-v2

# Server
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
```

## Development

```bash
pip install -r requirements.txt
pip install -e ".[dev]"

pytest
black code_hub/
ruff check --fix code_hub/
mypy code_hub/
```
