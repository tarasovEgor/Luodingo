# Luodingo 🦉

A Duolingo-inspired language learning app, built as a hands-on learning project for practicing **Python microservices architecture**. Each service is an independent FastAPI application with its own database, communicating over REST (and eventually RabbitMQ events), containerized with Docker and designed to run on Kubernetes.

This is primarily a learning repo — the goal is to go from junior to mid-level Python developer by building something real, end to end, the way it'd actually be architected in production.

## Tech stack

| Layer | Technology |
|---|---|
| API framework | FastAPI (fully async) |
| Database | PostgreSQL, one schema per service |
| ORM | SQLAlchemy 2.0 (async) + asyncpg |
| Migrations | Alembic (per service) |
| Cache / sessions | Redis (`redis.asyncio`) |
| Messaging | RabbitMQ (`aio-pika`) — introduced in a later phase |
| Auth | JWT (PyJWT) + bcrypt |
| Containerization | Docker, Docker Compose (local), Kubernetes (deploy) |
| Validation / config | Pydantic v2, pydantic-settings |

## Architecture

Luodingo is split into independent services, each owning its own data and exposing its own API. There's no shared database — services that need data from one another either call the owning service's API or, later, consume events over RabbitMQ.

```
Client → API Gateway → Auth Service
                     → User Service
                     → Course Service
```

| Service | Responsibility | Status |
|---|---|---|
| **API Gateway** | Stateless entrypoint. Validates JWTs via Auth, injects `X-User-Id` / `X-User-Email` headers, routes requests, rate limits. | 🔜 Not started |
| **Auth Service** | Owns identity: registration, login, JWT issuing/refresh, logout. | 🚧 In progress |
| **User Service** | Owns profile data, settings, and language enrollments. | 🔜 Not started |
| **Course Service** | Owns languages, units, lessons, exercises, and answer checking. | 🔜 Not started |
| **Progress Service** | Tracks XP, streaks, hearts. Publishes events. | 📋 Planned (phase 2) |
| **Gamification Service** | Badges and leaderboards, consumes progress events. | 📋 Planned (phase 2) |
| **Notification Service** | Consumes events, sends push/email notifications. | 📋 Planned (phase 2) |
| **ML Service** | Spaced repetition scheduling (starts as SM-2, later a real model). | 📋 Planned (phase 3) |

Every service follows the same internal structure:

```
service/
├── app/
│   ├── main.py          # FastAPI entrypoint
│   ├── config.py        # env-based settings
│   ├── database.py      # async engine + session
│   ├── models/          # SQLAlchemy ORM models
│   ├── schemas/          # Pydantic request/response shapes
│   ├── routers/          # HTTP layer only
│   ├── services/         # business logic
│   └── migrations/       # Alembic
├── tests/
├── Dockerfile
└── requirements.txt
```

Dependency direction is one-way: `routers → services → models`. A small `shared/` package at the repo root holds only code genuinely needed by multiple services (e.g. the JWT decode helper).

## Getting started

> Currently only the **Auth Service** is runnable. Other services and the full Docker Compose setup are still being built — see [Roadmap](#roadmap).

### Prerequisites

- Python 3.12+
- Docker
- `pip` / a virtual environment tool of your choice

### Running the Auth Service locally

1. Start a Postgres container:

   ```bash
   docker run --name luodingo-postgres \
     -e POSTGRES_USER=luodingo_user \
     -e POSTGRES_PASSWORD=supersecretpassword \
     -e POSTGRES_DB=auth_db \
     -p 5432:5432 \
     -d postgres:16
   ```

2. Set up the environment:

   ```bash
   cd services/auth
   cp .env.example .env   # fill in DATABASE_URL, REDIS_URL, JWT_SECRET
   python -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
   ```

3. Run database migrations:

   ```bash
   alembic upgrade head
   ```

4. Start the service:

   ```bash
   uvicorn app.main:app --reload --port 8001
   ```

5. Visit `http://localhost:8001/docs` for the interactive Swagger UI.

## Roadmap

- [x] Project structure and architecture planning
- [ ] Auth Service — register, login, refresh, logout
- [ ] Alembic migrations wired up for Auth
- [ ] API Gateway — routing + JWT validation
- [ ] User Service — profiles + language enrollments
- [ ] Course Service — languages, units, lessons, exercises
- [ ] Docker Compose for full local stack
- [ ] RabbitMQ + Progress / Gamification / Notification services
- [ ] Kubernetes manifests
- [ ] ML Service — spaced repetition

## Why this project exists

Luodingo isn't trying to compete with Duolingo — it's a sandbox for deliberately practicing the skills that come with real-world backend systems: service boundaries, async Python, event-driven communication, container orchestration, and the kind of architectural decision-making that's hard to learn from tutorials alone.
