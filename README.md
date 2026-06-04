# Travel Planner API

[![Postman Link](https://img.shields.io/badge/Postman-Collection-orange?style=flat-square&logo=postman)](https://documenter.getpostman.com/view/54762875/2sBXwpPXFr)

## Documentation & API Reference

Before building or running the application, you can refer to the following official resources:

* **Postman Collection**: [Postman API Documentation](https://documenter.getpostman.com/view/54762875/2sBXwpPXFr)
* **Interactive API Reference Documentation**:
  See [FastAPI - Swagger UI.pdf](file:///c:/Users/2006m/PycharmProjects/DevelopsTodayAssessment/FastAPI%20-%20Swagger%20UI.pdf) (
  Local workspace link: [FastAPI - Swagger UI.pdf](FastAPI%20-%20Swagger%20UI.pdf))
* **OpenAPI Specification**:
  See [openapi.json](file:///c:/Users/2006m/PycharmProjects/DevelopsTodayAssessment/openapi.json) (Local workspace
  link: [openapi.json](docs/openapi.json))

---

## Project Overview

**Travel Planner** is a FastAPI-based REST API designed for managing travel projects containing curated places/artworks
retrieved from the [Art Institute of Chicago API](https://api.artic.edu/docs/).

A travel project bundles places users want to visit, with notes and visit tracking per place. The project incorporates
strict domain business validation logic:

1. **Art Institute API Validation**: Verifies that any added `external_id` represents a valid artwork in the Art
   Institute API.
2. **Capacity Constraint**: A project can contain at most 10 places.
3. **Uniqueness**: Prevent adding duplicate places (by `external_id`) within the same project.
4. **Delete Protection**: Projects with any place already marked as `visited` cannot be deleted.
5. **Auto-Completion**: When all places within a project are marked as `visited`, the project's status automatically
   transitions to `completed`.

---

## Tech Stack

* **Web Framework**: FastAPI (Asynchronous)
* **Database**: PostgreSQL
* **ORM & Migrations**: SQLAlchemy (Async Engine) & Alembic
* **Package & Dependency Manager**: `uv`
* **Log & Trace**: Loguru
* **Containerization**: Docker & Docker Compose
* **Testing & Quality**: Ruff & Basedpyright

---

## Environment Variables Configuration

To customize runtime and database parameters, copy the sample environment file to `.env` and adjust the values:

```bash
cp .env.sample .env
```

### Supported Variables

| Variable                          | Description                                                           | Default Value                           |
|-----------------------------------|-----------------------------------------------------------------------|-----------------------------------------|
| `PORT`                            | Local runtime port of the FastAPI app                                 | `8000`                                  |
| `DB_HOST`                         | Database server host (`localhost` for local, `db` for Docker Compose) | `db`                                    |
| `DB_PORT`                         | Database server port                                                  | `5432`                                  |
| `POSTGRES_DB`                     | PostgreSQL database name                                              | `db`                                    |
| `POSTGRES_USER`                   | PostgreSQL username                                                   | `user`                                  |
| `POSTGRES_PASSWORD`               | PostgreSQL password                                                   | `passw`                                 |
| `DEFAULT_PAGINATION_LIMIT`        | Default number of records per page returned                           | `20`                                    |
| `MAX_PAGINATION_LIMIT`            | Max allowed value for pagination limit parameters                     | `100`                                   |
| `HTTPX_TIMEOUT_SECONDS`           | Timeout (in seconds) for HTTP requests to external APIs               | `60`                                    |
| `HTTPX_MAX_CONNECTIONS`           | Connection pool size for the httpx client                             | `100`                                   |
| `HTTPX_MAX_KEEPALIVE_CONNECTIONS` | Max keep-alive connections in httpx client pool                       | `20`                                    |
| `EXTERNAL_API_BASE_URL`           | Base endpoint of the Art Institute of Chicago API                     | `https://api.artic.edu/api/v1/artworks` |

---

## Getting Started

### Method 1: Docker Compose (Recommended)

You can run the entire application, including the database and automatic migrations, in single-command mode:

1. **Start Containers**:
   ```bash
   docker-compose up --build
   ```
   This spins up:
    * **Database container** (`postgres:16-alpine`) pre-configured with health checks.
    * **API web container** which awaits the database to become healthy, automatically runs all Alembic migrations (
      `alembic upgrade head`), and starts the Uvicorn server on port `8000`.

2. **Access App**:
    * Open the Swagger interactive docs at: [http://localhost:8000/docs](http://localhost:8000/docs)
    * Open the alternative ReDoc documentation at: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

### Method 2: Local Development Setup

If you want to run the project locally on your machine, you must have Python 3.13+ installed and a running PostgreSQL
instance.

1. **Install uv Package Manager** (if not already installed):
   Refer to [Astral's uv installation guide](https://github.com/astral-sh/uv).

2. **Sync Dependencies**:
   ```bash
   uv sync --dev
   ```
   This creates a virtual environment `.venv` and installs all base and development dependencies.

3. **Configure Environment File**:
   Copy `.env.sample` to `.env` and change `DB_HOST` to `localhost` (or your local Postgres host IP).
   ```bash
   cp .env.sample .env
   ```

4. **Run Database Migrations**:
   Make sure your local Postgres database is running and matching the credentials in `.env`, then run:
   ```bash
   uv run alembic upgrade head
   ```

5. **Start the FastAPI server**:
   ```bash
   uv run uvicorn src.app.main:app --reload
   ```

---

## Code Quality & Tooling

Maintain style guidelines and type safety before committing:

* **Linting & Code Style**:
  ```bash
  uv run ruff check src/
  ```
* **Auto-Formatting**:
  ```bash
  uv run ruff format src/
  ```
* **Static Type Checking**:
  ```bash
  uv run basedpyright
  ```

---

## Example REST Requests (API Walkthrough)

Below are sample HTTP actions illustrating key operations of the endpoint design:

### 1. Create a Travel Project

* **Endpoint**: `POST /api/v1/projects`
* **Note**: You can pass initial `places` containing artwork ID strings (e.g., `"129112"`, `"16568"`). They will be
  validated against the Art Institute of Chicago API prior to creation.

```bash
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Content-Type: application/json" \
  -d '{
    "name": "European & Classical Masterpieces",
    "description": "My upcoming summer travel to visit the art exhibits",
    "start_date": "2026-06-15T09:00:00",
    "places": ["129112", "16568"]
  }'
```

### 2. List Travel Projects

* **Endpoint**: `GET /api/v1/projects`
* **Query Parameters**: `skip` (default 0), `limit` (default 20, max 100).

```bash
curl -X GET "http://localhost:8000/api/v1/projects?skip=0&limit=10"
```

### 3. Retrieve a Project by ID

* **Endpoint**: `GET /api/v1/projects/{id}`

```bash
curl -X GET http://localhost:8000/api/v1/projects/YOUR_PROJECT_UUID_HERE
```

### 4. Update Project Details

* **Endpoint**: `PATCH /api/v1/projects/{id}`

```bash
curl -X PATCH http://localhost:8000/api/v1/projects/YOUR_PROJECT_UUID_HERE \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Updated Masterpieces Tour",
    "description": "An updated description of my travel goals"
  }'
```

### 5. Add a Place to an Existing Project

* **Endpoint**: `POST /api/v1/projects/{id}/places`
* **Note**: The API verifies the place limit does not exceed 10, ensures it is not a duplicate `external_id`, and checks
  the external Art Institute API.

```bash
curl -X POST http://localhost:8000/api/v1/projects/YOUR_PROJECT_UUID_HERE/places \
  -H "Content-Type: application/json" \
  -d '{
    "external_id": "27992",
    "notes": "Must see the details of this item in person!"
  }'
```

### 6. List Places in a Project

* **Endpoint**: `GET /api/v1/projects/{id}/places`

```bash
curl -X GET http://localhost:8000/api/v1/projects/YOUR_PROJECT_UUID_HERE/places
```

### 7. Update Visit Status and Notes for a Place

* **Endpoint**: `PATCH /api/v1/projects/{id}/places/{place_id}`
* **Note**: Setting all places to `visited: true` will automatically set the corresponding project status to
  `COMPLETED`.

```bash
curl -X PATCH http://localhost:8000/api/v1/projects/YOUR_PROJECT_UUID_HERE/places/YOUR_PLACE_UUID_HERE \
  -H "Content-Type: application/json" \
  -d '{
    "visited": true,
    "notes": "Visits completed on June 4th. Simply incredible."
  }'
```

### 8. Delete a Project

* **Endpoint**: `DELETE /api/v1/projects/{id}`
* **Note**: The API protects visited places and will return `HTTP 400 Bad Request` if any place in the project is marked
  `visited`.

```bash
curl -X DELETE http://localhost:8000/api/v1/projects/YOUR_PROJECT_UUID_HERE
```
