# AGENTS.md

## Build & Test Commands

- Install: `pdm sync`
- Run: `pdm run python -m jobhound.main`
- Syntax check: `pdm run python -m py_compile src/jobhound/main.py`

## Project Structure

```
src/jobhound/
├── main.py              # CLI entry point
├── core/                # Domain (pure Python, no framework deps)
│   ├── job.py           # Job dataclass
│   └── helpers.py       # extract_*, get_source_from_url
├── repositories/        # Data layer with repository pattern
│   ├── interfaces.py   # Abstract base classes (ABC)
│   ├── sqlite_repo.py  # SQLite implementation + DatabaseConnectionFactory
│   └── notion_repo.py  # Notion implementation + NotionClientFactory
├── services/            # Use cases
│   ├── search.py       # search_jobs()
│   └── sync.py        # sync_jobs_to_local, sync_jobs_to_notion
└── commands/           # CLI adapters
    ├── find.py
    ├── init.py
    ├── list.py
    ├── sankey.py
    └── schedule.py
```

## Code Conventions

- Use `pdm` for dependency management (defined in `pyproject.toml`)
- Follow existing patterns in `src/jobhound/main.py`
- Import order: stdlib, third-party, local
- SQLite: use parameterized queries (no f-strings for values)
- Notion: use tenacity retry decorator on API calls

## Notion Integration (in repositories/notion_repo.py)

- Parent for new pages: database_id from `NOTION_DB_ID` env var
- Properties mapping (from JobSpy):
  - Company (title) ← jobspy.company
  - Hiring Manager (rich_text) ← jobspy.title
  - Location (rich_text) ← jobspy.location
  - Job Link (url) ← jobspy.job_url
  - Source (select) ← inferred from URL domain
  - Frameworks / Tools (multi_select) ← extracted from skills/description
  - Primary Languages (multi_select) ← extracted programming languages
  - Main Lesson (rich_text) ← truncated description
  - Team Size (number) ← jobspy.company_num_employees
- Use `NotionSyncRepositoryImpl.sync_job()` with retry decorator for creates/updates
- Use `NotionSyncRepositoryImpl.sync_jobs()` for batch operations (max 5 workers)
- Use `NotionClientFactory` to create Notion client

## SQLite Operations (in repositories/sqlite_repo.py)

- Table: `notion_data` (id, company, hiring_manager, location, job_link, source, frameworks_/_tools, primary_languages, main_lesson, team_size, status)
- Primary key: id (UUID, NOT job_link)
- Use `DatabaseConnectionFactory` to create connections
- Upsert strategy: check by job_link, update if exists, insert if new

## Repository Pattern

- `JobRepository` - Interface for local job storage (in interfaces.py)
- `NotionSyncRepository` - Interface for Notion sync (in interfaces.py)
- Implementations: `SQLiteJobRepository`, `NotionSyncRepositoryImpl`
- Factories: `DatabaseConnectionFactory`, `NotionClientFactory`

## Field Extraction (in core/helpers.py)

- `extract_frameworks_and_languages()` - extracts programming languages and frameworks/technologies from skills and description using keyword matching
- `get_source_from_url()` - infers Notion Source from URL domain (LinkedIn, Indeed, ZipRecruiter, CompuTrabajo, Lever, GetOnBoard, Job Board, Company Website)
- `extract_main_lesson()` - truncates description to 1000 chars
- `FRAMEWORKS_KEYWORDS` - Set of framework/tech keywords for matching
- `PROGRAMMING_LANGUAGES` - Set of programming language keywords for matching

## Guardrails

- Never commit secrets or API keys
- Test with small datasets first (--results=5)
- Verify Notion env vars are set before running find command
- Use uuid for new record IDs, not URL

## When Adding Dependencies

- Add to `pyproject.toml` dependencies list
- Run `pdm sync` to install
- Verify import works: `pdm run python -c "from module import func"`