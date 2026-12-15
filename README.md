# Participant Module

A standalone module for managing participant pseudonyms and collecting demographic data per experiment run. Part of a three-module experiment management system.

## Technologies

- **FastAPI** — REST API framework
- **SQLAlchemy** — ORM for database access
- **PostgreSQL** — database
- **Docker** — containerization

## Configuration

The module reads its configuration from environment variables. Create a `.env` file based on the example below:

```env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@participant-db:5432/participant_modul
BASE_URL=http://localhost:8090
```

| Variable       | Description                                           | Default                                                                         |
| -------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------- |
| `DATABASE_URL` | PostgreSQL connection string                          | `postgresql+psycopg2://postgres:postgres@participant-db:5432/participant_modul` |
| `BASE_URL`     | Base URL of this module, used to generate display_url | `http://localhost:8090`                                                         |

## Getting started

### Prerequisites

- Docker
- Docker Compose
- A running `shared-network` Docker network (shared with the Experiment module)

```bash
docker network create shared-network
```

### Start with Docker

```bash
docker compose up --build
```

The API will be available at `http://localhost:8090`.
API documentation: `http://localhost:8090/docs`

### Run tests

```bash
python -m pytest tests/ -v
```

## API endpoints

| Method | Path                          | Description                         |
| ------ | ----------------------------- | ----------------------------------- |
| `POST` | `/demographics`               | Start a demographic data collection |
| `GET`  | `/demographics/{id}`          | Get a demographic record by ID      |
| `GET`  | `/demographics?group_ref=...` | Get all demographics for a group    |
| `GET`  | `/health`                     | Health check                        |

## Notes

- The participant-facing form (`display_url`) is not yet implemented
- API key authentication is not yet implemented
- This module is intended to be called by the Experiment module, not directly by the frontend
