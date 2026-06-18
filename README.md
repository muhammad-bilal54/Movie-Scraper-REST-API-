# Movie Scraper API

FastAPI REST API for scraping movie listings, storing them in PostgreSQL, and exposing authenticated CRUD endpoints.

## What It Does

- Scrapes public movie listings from Metacritic and FilmAffinity-style pages
- Stores movies in PostgreSQL with duplicate protection on `source_url`
- Secures CRUD and scrape endpoints with JWT authentication
- Runs background scraping through Celery + Redis
- Ships with Alembic migrations and a Docker Compose stack

## Quick Start

If you want the fastest reviewer path, this is it:

1. Copy the example environment file.

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

2. Start the full stack.

```bash
docker compose up --build
```

3. Open [http://localhost:8000/docs](http://localhost:8000/docs).

4. Click `Authorize`.

5. Enter the demo credentials:

   - Username: `admin`
   - Password: `admin123`

6. Click `Authorize` again to apply the token.

7. Test `GET /movies`.

8. Test `POST /scrape/run`.

## Demo Credentials

Use these local-only evaluation credentials:

- Username: `admin`
- Password: `admin123`

These values come from `ADMIN_USERNAME` and `ADMIN_PASSWORD` in `.env` and are intended only for local development and reviewer evaluation.

## Service URLs

- Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- OpenAPI Schema: [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json)
- Health Check: [http://localhost:8000/health](http://localhost:8000/health)

## Project Layout

```text
project-root/
|-- alembic/          # Database migrations
|-- app/
|   |-- api/          # FastAPI route handlers
|   |-- core/         # Config, security, database
|   |-- dependencies/ # FastAPI dependencies
|   |-- models/       # SQLModel entities
|   |-- schemas/      # Pydantic request/response models
|   |-- services/     # Business logic
|   |-- tasks/        # Celery tasks
|   `-- main.py       # Application entry point
|-- scraper/          # Scraping workflow and HTML parser
|-- tests/            # Pytest suite
`-- scrape.py         # CLI scraper entrypoint
```

## Local Development

Use this flow if you want to run the app without Docker.

1. Install dependencies.

```bash
uv sync --all-extras
```

2. Create your environment file.

```bash
cp .env.example .env
```

3. Start PostgreSQL and Redis locally, or point `DATABASE_URL` and `REDIS_URL` at existing services.

4. Run database migrations.

```bash
uv run alembic upgrade head
```

5. Start the API.

```bash
uv run uvicorn app.main:app --reload
```

6. Optional: run the scraper CLI.

```bash
uv run scrape.py
```

7. Optional: run the tests.

```bash
uv run pytest -q
```

## Docker

The compose stack includes:

- `api` on port `8000`
- `postgres` on port `5432`
- `redis` on port `6379`
- `celery` worker

Single-command startup:

```bash
docker compose up --build
```

Useful follow-up commands:

```bash
docker compose logs -f api
docker compose down
```

## API Authentication

### JSON login

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

Response shape:

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer"
}
```

### Swagger UI login

Swagger UI uses the OAuth2 password flow at `/auth/login/form`; use the same demo credentials listed above.

### Authenticated request example

```bash
curl http://localhost:8000/movies?page=1&limit=20 \
  -H "Authorization: Bearer $TOKEN"
```

## Scraper Usage

### CLI

```bash
uv run scrape.py
```

### API trigger

```bash
curl -X POST http://localhost:8000/scrape/run \
  -H "Authorization: Bearer $TOKEN"
```

## Environment Variables

| Variable | Description | Default |
| --- | --- | --- |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://postgres:postgres@localhost:5432/movie_scraper` |
| `JWT_SECRET_KEY` | Secret used to sign JWTs | placeholder value; set a real secret in production |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiry in minutes | `30` |
| `ADMIN_USERNAME` | Demo admin username | `admin` |
| `ADMIN_PASSWORD` | Demo admin password | `admin123` |
| `REDIS_URL` | Redis URL for Celery | `redis://localhost:6379/0` |
| `SCRAPER_BASE_URL` | Listing URL to scrape | Metacritic top-rated movies |
| `SCRAPER_MAX_PAGES` | Max listing pages per run | `3` |
| `SCRAPER_REQUEST_TIMEOUT` | HTTP timeout in seconds | `30` |
| `SCRAPER_MAX_RETRIES` | Retry attempts per page | `3` |

## Testing

```bash
uv run pytest -q
```

## Submission Readiness

Implemented safeguards:

- PostgreSQL-backed persistence with Alembic migrations
- JWT-protected API endpoints
- Celery worker for background scraping
- Docker Compose orchestration for the full stack
- Duplicate protection on `source_url`
- Test coverage for auth, movie CRUD, and scraper persistence guards

## Duplicate Prevention

The app prevents duplicate movie rows by:

1. A database `UniqueConstraint` on `source_url`
2. An application-level upsert flow in `MovieService.upsert_movie()`
3. A retry path that recovers cleanly if two writers race on the same URL

## License

MIT
