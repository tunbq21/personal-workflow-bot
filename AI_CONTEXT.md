# AI Context: Personal Workflow Bot

**Goal**: Provide AI assistants with a dense, token-efficient summary of the project architecture, tech stack, and structure to quickly establish context without reading multiple files.

## 1. Project Overview
A microservices-based personal assistant and workflow automation bot.

## 2. Tech Stack & Infrastructure
- **Backend**: Python 3, FastAPI, Uvicorn
- **Frontend**: Static HTML/CSS/JS (served by FastAPI)
- **Database**: MongoDB
- **Message Broker**: RabbitMQ
- **Cache**: Redis
- **Workflow Automation**: n8n
- **Containerization**: Docker & Docker Compose

## 3. Architecture & Service Map (Docker Compose)
All services communicate via the Docker bridge network `personal-network`.
1. `mongodb` (Port 27017): Primary database.
2. `rabbitmq` (Ports 5672, 15672): Message queue for async tasks.
3. `redis` (Port 6379): Caching.
4. `backend` (Port 8000): FastAPI server. Connects to Mongo, Redis, RabbitMQ.
5. `n8n` (Port 5678): Workflow orchestrator.
6. `ai-service`: Separate AI module/service (context pending, see `/ai-service/`).

## 4. Directory Structure & Key Files
- `docker-compose.yml`: Central orchestrator for all services.
- `/backend/`
  - `src/main.py`: FastAPI entry point. Defines CORS, SlowAPI rate-limiter, global DB exception handler, mounts `/frontend` as static, serves `index.html` at `/`, and includes `/api` router.
  - `src/core/`: Configuration (`config.py`), rate limiting logic, custom exceptions.
  - `src/api/`: API routers and endpoints.
  - `src/services/`: Business logic, e.g., `database.py` for MongoDB connection.
  - `Dockerfile`: Build instructions for the backend service.
- `/frontend/`: Contains `index.html` and static assets. No Node.js build step; vanilla web technologies.
- `/n8n-workflow/`: Holds exported configurations and workflow data for n8n.
- `/ai-service/`: Source code for the dedicated AI processing service.

## 5. Conventions & Patterns
- **API Routing**: All backend API routes are prefixed with `/api`.
- **Error Handling**: Centralized exception handlers in `main.py` (e.g., `DatabaseConnectionError` returns 500 JSON).
- **Rate Limiting**: Applied via `slowapi` globally or per-route.
- **Frontend Serving**: FastAPI handles frontend serving (avoid creating a separate Nginx container for it unless explicitly requested).

**Note to AI**: When suggesting code changes, ensure they align with the microservice structure. Do not introduce Node.js frontend frameworks (React/Vue/etc.) unless requested, as the current frontend is intentionally static and served by FastAPI.
