# Code Hub - Usage Guide

## Quick Start

```bash
# 1. Install dependencies and package
pip install -r requirements.txt
pip install -e .

# 2. Scan projects in ~/Code and save to ~/.code_hub/code_hub.db
code-hub scan

# 3. Generate missing METADATA.json files with Claude
code-hub generate

# 4. Build FTS5 and ChromaDB search indexes
code-hub index

# 5. Start the web server
code-hub serve
```

Open http://localhost:8000 to browse and search projects, or http://localhost:8000/docs for interactive API docs.

You can also invoke the CLI via `python -m code_hub` or use the convenience script `python run.py`.

## Installation

### Prerequisites

- Python 3.11+
- Claude Code CLI (`claude`) installed and authenticated (only required for `generate` commands and UI generation actions)

### Install

```bash
cd ~/Code/code_hub
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

Optional development dependencies (`pytest`, `pytest-asyncio`, `black`, `ruff`, `mypy`):

```bash
pip install -e ".[dev]"
```

Verify installation:

```bash
code-hub --help
```

### Data Storage

Code Hub stores persistent state in `DATA_DIR` (default `~/.code_hub/`):

- `~/.code_hub/code_hub.db` - SQLite database (WAL mode) with FTS5 index
- `~/.code_hub/chroma/` - ChromaDB vector store for semantic search

Temporary output files written by Claude CLI during generation are placed in `/tmp/code_hub/output/` and removed after reading.

## CLI Reference

Global options:

- `-v, --verbose` - Enable debug logging
- `--version` - Show version (`1.0.0`)

### `code-hub scan`

Discover projects in `CODE_BASE_PATH`, extract file stats, languages, git metadata, and recent commits (up to 15), and save to the database. When saving, renamed git repos are detected by matching remote URLs and orphaned projects no longer on disk are removed from both the database and search indexes.

**Options:**
- `-p, --path PATH` - Directory to scan (default: `CODE_BASE_PATH`, i.e. `~/Code`)
- `--save / --no-save` - Save results to database (default: `--save`)

```bash
code-hub scan
code-hub scan --path ~/Code/python-projects
code-hub scan --no-save
```

### `code-hub generate`

Generate documentation for projects using Claude Code CLI in headless mode. By default, only missing `METADATA.json` files are generated. Projects are processed in descending order of lines of code.

**Options:**
- `-p, --project NAME` - Generate for a single project directory under `CODE_BASE_PATH`
- `--with-readme` - Also generate `README.md` (when missing or shorter than 50 characters)
- `--with-usage` - Also generate `USAGE.md` (when missing)
- `--all` - Generate `README.md`, `METADATA.json`, and `USAGE.md`
- `-f, --force` - Regenerate selected files even if they already exist
- `--dry-run` - Show which files would be generated without calling Claude

```bash
# Generate missing METADATA.json for all projects
code-hub generate

# Preview what would be generated
code-hub generate --dry-run

# Generate all three doc types for one project
code-hub generate --project my-project --all

# Force regenerate METADATA.json and README.md for one project
code-hub generate --project my-project --with-readme --force

# Generate missing USAGE.md across all projects
code-hub generate --with-usage
```

### `code-hub index`

Build or update SQLite FTS5 and ChromaDB vector indexes for projects whose `indexed_at` is null or older than `updated_at`.

**Options:**
- `-r, --rebuild` - Clear existing FTS and vector indexes and rebuild from scratch

```bash
code-hub index
code-hub index --rebuild
```

### `code-hub search`

Search indexed projects from the terminal. Defaults to hybrid search (weighted 30% FTS, 70% semantic). If the vector store or embedding model is unavailable, hybrid search automatically falls back to FTS results.

**Arguments:**
- `QUERY` - Search query string

**Options:**
- `-s, --semantic` - Semantic (vector) search only
- `--fts` - Full-text search only
- `-n, --limit INTEGER` - Maximum number of results (default: `10`)

```bash
code-hub search "machine learning"
code-hub search --semantic "projects that handle authentication"
code-hub search --fts "fastapi" -n 20
```

### `code-hub show`

Display stored details for a project (path, languages, frameworks, file count, LOC, git/GitHub info, keywords, and up to 15 modules).

**Arguments:**
- `PROJECT_NAME` - Project name as stored in the database

```bash
code-hub show my-project
```

### `code-hub stats`

Display summary tables for total projects, git repositories, documentation coverage, modules, keywords, total lines of code, top 10 languages, and top 15 keywords.

```bash
code-hub stats
```

### `code-hub serve`

Start the FastAPI web server with Uvicorn. On startup, the server also starts a background APScheduler job that runs an incremental scan daily at `07:00`.

**Options:**
- `-h, --host TEXT` - Bind host (default: `0.0.0.0`)
- `-p, --port INTEGER` - Bind port (default: `8000`)

```bash
code-hub serve
code-hub serve --host 127.0.0.1 --port 3000
```

### `code-hub reset`

Drop and recreate all database tables and clear the ChromaDB vector store. Prompts for confirmation unless `--yes` is passed.

```bash
code-hub reset
code-hub reset --yes
```

## Runner Script (`run.py`)

`run.py` provides a single entry point for initializing the database, optionally scanning and indexing, and starting the web server:

```bash
python run.py              # Index unindexed/updated projects, then start server
python run.py --scan       # Scan all projects, build indexes, then start server
python run.py --index-only # Build indexes and exit without starting server
python run.py --no-index   # Start server without running indexing first
python run.py --rebuild    # Rebuild all indexes from scratch before starting
python run.py --host 127.0.0.1 --port 3000
```

## Web Interface

When running `code-hub serve`, the following pages are available:

- `/` - Dashboard with project/LOC totals, recently scanned projects, top languages, and top keywords
- `/browse` - Paginated project browser (`?language=`, `?keyword=`, `?sort=name|recent|created|loc|files`, `?page=`)
- `/project/{name}` - Project overview with rendered README, metadata, frameworks, keywords, modules, recent commits, inline root file browser, and on-demand README/USAGE generate buttons
- `/project/{name}/files` and `/project/{name}/files/{dir_path}` - Directory file browser with breadcrumbs
- `/project/{name}/view/{file_path}` - Syntax-highlighted file viewer (files up to 1 MB) supporting `?line=42` or `?lines=10-20`
- `/project/{name}/search?q=...` - Deep grep search within a project, grouped by file with context lines
- `/project/{name}/stats` - Project statistics and LOC history chart
- `/search?q=...&mode=hybrid|fts|semantic` - Global project search
- `/admin` - Admin dashboard for viewing changed projects, triggering background incremental/full/single-project scans or bulk missing-doc generation, streaming live logs via SSE, viewing scan history, and checking the daily scheduler

## REST API Reference

### Projects

#### `GET /api/projects`
List projects with optional filtering and offset pagination.

**Query parameters:**
- `language` (string, optional) - Filter by `primary_language`
- `keyword` (string, optional) - Filter by keyword (case-insensitive)
- `limit` (int, default `50`, max `500`)
- `offset` (int, default `0`)

**Response:** JSON array of `ProjectResponse` objects:
```json
[
  {
    "id": 1,
    "name": "my-project",
    "path": "/Users/user/Code/my-project",
    "short_description": "One-line description",
    "long_description": "Detailed description...",
    "primary_language": "python",
    "languages": ["python"],
    "frameworks": ["fastapi"],
    "is_git_repo": true,
    "github_name": "user/my-project",
    "github_url": "https://github.com/user/my-project",
    "git_remote_url": "https://github.com/user/my-project.git",
    "default_branch": "main",
    "last_commit_at": "2026-04-01T12:00:00",
    "file_count": 24,
    "lines_of_code": 1850,
    "keywords": ["api", "python"],
    "modules": [
      {"name": "server", "path": "my_project/server.py", "description": "FastAPI server"}
    ]
  }
]
```

#### `GET /api/projects/{name}`
Return a single `ProjectResponse` by project name (`404` if not found).

#### `GET /api/projects/{name}/readme`
Return raw and rendered README content:
```json
{
  "content": "# Project...",
  "html": "<h1>Project...</h1>"
}
```

#### `GET /api/projects/{name}/files`
List entries in a project directory.

**Query parameters:**
- `dir` (string, default `""`) - Subdirectory path relative to project root

**Response:** JSON array of `{path, name, is_directory, size_bytes, modified_at, language}` sorted directories first, then alphabetically.

#### `GET /api/projects/{name}/file/{file_path}`
Return file content and Pygments-highlighted HTML (`413` if file exceeds 1 MB; `404` if outside project root or missing).

**Response:** `{path, name, content, language, highlighted_html, size_bytes, modified_at}`.

#### `GET /api/projects/{name}/search`
Run grep search across source files in a project (skips `EXCLUDE_DIRS`).

**Query parameters:**
- `q` (string, required) - Search pattern
- `limit` (int, default `100`, range `1..500`)
- `context` (int, default `2`, range `0..5`) - Lines of context before/after each match

**Response:**
```json
{
  "query": "FastAPI",
  "total_matches": 1,
  "matches": [
    {
      "file_path": "code_hub/server.py",
      "file_name": "server.py",
      "line_number": 306,
      "line_content": "app = FastAPI(",
      "context_before": ["..."],
      "context_after": ["..."],
      "language": "python"
    }
  ]
}
```

#### `GET /api/projects/{name}/loc-history`
Return recorded lines-of-code snapshots (newest first).

**Query parameters:**
- `limit` (int, default `100`, max `500`)

**Response:** JSON array of `{recorded_at, lines_of_code, file_count}`.

#### `POST /api/projects/{name}/generate/readme`
Generate `README.md` with Claude if missing (or <= 50 bytes), then rescan, save, and reindex the project.

#### `POST /api/projects/{name}/generate/usage`
Generate `USAGE.md` with Claude if missing (or <= 50 bytes), then rescan, save, and reindex the project.

**Response (both generate endpoints):** `{success: bool, message: str, content: str | null}`.

### Search and Discovery

#### `GET /api/search`
Search across all projects.

**Query parameters:**
- `q` (string, required)
- `mode` (string, default `hybrid`, one of `fts`, `semantic`, `hybrid`)
- `limit` (int, default `20`, max `100`)

**Response:** JSON array of `{project: ProjectResponse, score: float}`.

#### `GET /api/keywords`
List keywords with non-zero counts, sorted descending.

**Query parameters:** `limit` (int, default `100`, max `500`).

**Response:** JSON array of `{"name": "...", "count": 12}`.

#### `GET /api/languages`
List primary languages with project counts, sorted descending.

**Response:** JSON array of `{"language": "python", "count": 45}`.

#### `GET /api/stats`
Return aggregate statistics:
```json
{
  "total_projects": 120,
  "total_modules": 410,
  "total_keywords": 95,
  "total_lines_of_code": 250000,
  "languages": {"python": 45, "javascript": 20},
  "top_keywords": [{"name": "cli", "count": 18}]
}
```

### Admin and Background Tasks

Only one background task (scan or bulk generation) can run at a time; concurrent starts return HTTP `409`. Finished background runs automatically update the search index for new or changed projects.

- `GET /api/admin/changed-projects` - List projects created or modified since their last scan (`[{name, path, last_modified, scanned_at, is_new}]`)
- `POST /api/admin/scan/incremental` - Start background scan of changed projects. Optional JSON body: `{"regenerate_metadata": false}`
- `POST /api/admin/scan/full` - Start background scan of all projects. Optional JSON body: `{"regenerate_metadata": false}`
- `POST /api/admin/scan/project/{name}` - Start background scan of one project. Optional JSON body: `{"regenerate_metadata": false}`
- `POST /api/admin/generate/missing` - Generate missing docs across all DB projects. Optional JSON body: `{"readme": true, "usage": true, "metadata": true}`
- `GET /api/admin/scan/status` - Current or last background task status (`scan_id`, `scan_type`, `status`, `total_projects`, `scanned_count`, `current_project`, `progress_percent`, `started_at`, `completed_at`, `errors`, `error_count`), or `{"status": "idle", ...}`
- `GET /api/admin/scan/logs?limit=100` - Recent log entries for the active/last background task (`limit` max `500`)
- `GET /api/admin/scan/stream` - Server-Sent Events (`text/event-stream`) pushing `{"status": ..., "logs": [...]}` updates until completion
- `GET /api/admin/scan-logs?limit=20` - Historical `ScanLog` records (`limit` max `100`)
- `GET /api/admin/scheduler-status` - `{"running": true, "next_scan": "2026-12-15T07:00:00+..."}`

## Python API

### Scanning Projects

```python
from pathlib import Path
from code_hub.scanner import ProjectScanner, get_changed_projects, scan_changed_projects

scanner = ProjectScanner()

# Discover all projects under CODE_BASE_PATH
project_paths = list(scanner.discover_projects())

# Scan a single project
scanned = scanner.scan_project(Path("~/Code/my-project").expanduser())
print(scanned.name, scanned.languages, scanned.stats.lines_of_code, scanned.git.github_name)

# Find projects changed since last scan
changed = get_changed_projects()
```

### Generating Documentation and Saving to Database

```python
from pathlib import Path
from code_hub.scanner import ProjectScanner
from code_hub.generator import DocumentationGenerator, generate_all
from code_hub.models import create_tables, db

db.connect(reuse_if_open=True)
create_tables()

scanner = ProjectScanner()
generator = DocumentationGenerator(
    skip_readme=False,  # Generate README.md if missing/short
    skip_usage=True,    # Skip USAGE.md
    force=False,        # Do not overwrite existing files
)

scanned = scanner.scan_project(Path("~/Code/my-project").expanduser())
result = generator.generate_for_project(
    scanned,
    on_progress=lambda msg: print(msg),
)

# Save project and record LOC history if new or changed
db_project, old_loc = generator.save_scan(scanned)
```

Batch generation across all discovered projects:

```python
from code_hub.generator import generate_all

results = generate_all(
    with_readme=True,
    with_usage=False,
    force=False,
    on_progress=lambda msg, cur, total: print(f"[{cur}/{total}] {msg}"),
)
```

### Indexing and Searching

```python
from code_hub.indexer import get_indexer

indexer = get_indexer()

# Index new or modified projects (pass rebuild=True to recreate from scratch)
indexer.index_all(rebuild=False)

# Full-text search returns List[Project]
for project in indexer.search_fts("fastapi", limit=10):
    print(project.name, project.short_description)

# Semantic search returns List[Tuple[Project, float]]
for project, score in indexer.search_semantic("web authentication", limit=10):
    print(f"{project.name}: {score:.2f}")

# Hybrid search returns List[Tuple[Project, float]]
for project, score in indexer.search_hybrid("machine learning", limit=10):
    print(f"{project.name}: {score:.2f}")

# Module-level semantic search returns List[Tuple[Module, float]]
for module, score in indexer.search_modules("database orm", limit=10):
    print(f"{module.project.name}/{module.path}: {score:.2f}")
```

### Querying Models Directly

```python
from code_hub.models import Project, Keyword, ProjectKeyword, create_tables, db

db.connect(reuse_if_open=True)
create_tables()

python_projects = Project.select().where(Project.primary_language == "python")
for p in python_projects:
    print(p.name, p.get_frameworks())

kw = Keyword.get(Keyword.name == "cli")
cli_projects = (
    Project.select()
    .join(ProjectKeyword)
    .where(ProjectKeyword.keyword == kw)
)
```

## Configuration

Settings are loaded by `code_hub.config.Settings` (Pydantic Settings) from environment variables and an optional `.env` file in the working directory.

| Variable | Default | Description |
|---|---|---|
| `CODE_BASE_PATH` | `~/Code` | Root directory to scan for projects |
| `DATA_DIR` | `~/.code_hub` | Directory for `code_hub.db` and `chroma/` |
| `EXCLUDE_DIRS` | `["node_modules","venv",".venv","__pycache__",".git","dist","build",".tox","eggs","*.egg-info",".next",".nuxt","target","vendor",".cargo"]` | Directories skipped during scanning and deep search (JSON array when set via env) |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence Transformers model for ChromaDB embeddings |
| `CLAUDE_PATH` | `""` | Explicit path to `claude` binary; empty auto-searches `PATH`, `~/.nvm`, `~/.local/bin`, `/usr/local/bin`, `/usr/bin` |
| `CLAUDE_TIMEOUT` | `300` | Subprocess timeout in seconds per Claude CLI invocation |
| `CLAUDE_MAX_RETRIES` | `3` | Retry attempts with exponential backoff on Claude CLI errors |
| `CLAUDE_RATE_LIMIT` | `10` | Maximum Claude CLI requests per minute |
| `CLAUDE_README_MODEL` | `claude-haiku-5-5` | Model ID or alias (`haiku`, `sonnet`, `opus`) for `README.md` |
| `CLAUDE_METADATA_MODEL` | `claude-haiku-5-5` | Model ID or alias for `METADATA.json` |
| `CLAUDE_USAGE_MODEL` | `claude-sonnet-5-5` | Model ID or alias for `USAGE.md` |
| `SERVER_HOST` | `0.0.0.0` | Default host for `run.py` / `server.py` |
| `SERVER_PORT` | `8000` | Default port for `run.py` / `server.py` |
| `BATCH_SIZE` | `10` | Batch size setting |
| `MAX_WORKERS` | `4` | Max workers setting |

### Customizing Prompts

Prompt templates live in `code_hub/prompts/`:
- `readme.txt`
- `metadata.txt`
- `usage.txt`

Edit these files to adjust how Claude generates each document type.

## Troubleshooting

- **Claude CLI not found**: Ensure `claude` is on your `PATH` or set `CLAUDE_PATH=/path/to/claude` in `.env`.
- **Claude CLI timeouts on large projects**: Increase `CLAUDE_TIMEOUT` (e.g. `CLAUDE_TIMEOUT=600`).
- **Rate limit errors**: Lower `CLAUDE_RATE_LIMIT` (e.g. `CLAUDE_RATE_LIMIT=5`).
- **Malformed `METADATA.json`**: Regenerate a single project's metadata with `code-hub generate --project <name> --force`. During scanning, `save_to_database()` ignores malformed `METADATA.json` files and falls back to scanned language and file stats.
- **Empty or stale search results**: Run `code-hub index --rebuild` to recreate both FTS5 and ChromaDB indexes.
- **Semantic search unavailable**: If ChromaDB or Sentence Transformers fails to load, `search_semantic()` returns an empty list and `search_hybrid()` automatically falls back to FTS5 results.
- **Background task already running (`409 Conflict`)**: Wait for the active scan or bulk generation task to finish; check progress at `GET /api/admin/scan/status` or `/admin`.
- **Database locked**: Avoid running concurrent CLI write commands (`scan`, `generate`, `index`) while a background scan is active in the server.
- **Port already in use**: Start on a different port with `code-hub serve --port 3000`.
