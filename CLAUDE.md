# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a research/experimentation project ("vboss") for low-cost experiments to test ideas that may improve other projects. It follows the LabsNFoundries development process documented in `process_docs/`.

## Development Commands

```bash
# Run all tests
uv run pytest

# Run a specific test
uv run pytest tests/test_1.py::test_tasks_1

# Run tests with specific marker
uv run pytest -m "not slow"
```

## Architecture

### Core Component: TaskDB (`src/vboss/store/task_db.py`)

A SQLite-based task management system with three main entities:

- **ProjectRecord**: Hierarchical projects with parent/child relationships
- **PhaseRecord**: Ordered phases within a project (linked list via `follows_id`, ordered by `position`)
- **TaskRecord**: Tasks belonging to projects and optionally to phases, with blocker dependencies

Key patterns:
- All record classes hold a reference to their `TaskDB` instance for database operations
- Records use `*_id` properties for foreign keys and `@property` getters for related objects
- `TrackingWrapper` provides change detection and revert capabilities for records
- `FilterWrapper` enables JSON serialization with field exclusion

### Directory Structure

- `src/vboss/store/` - Database layer (task_db.py)
- `src/vboss/fastapi/` - FastAPI endpoints (placeholder)
- `tests/` - Pytest test suite
- `process_docs/` - Development process documentation

## Development Philosophy (from process_docs/)

This project uses a staged development approach. Code investment should be minimal:

**Don't:**
- Add parameters without clear current need
- Add error handling except for shutdown logic (sockets closing, task cancellation)
- Refactor to extract shared code without direction
- Add unrequested features for "completeness"

**Do:**
- Use type annotations
- Use Enums and Dataclasses for clarity
- Provide comments that increase comprehension

The goal is to avoid adding code that must be studied when there's no immediate need, while making necessary code easier to understand.
