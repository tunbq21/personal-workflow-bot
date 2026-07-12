FROM python:3.13-slim

# Install uv for fast builds
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Set working directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install project dependencies
RUN uv sync --frozen --no-dev

# Copy application source code
COPY src/ ./src/

# The ai-service runs as a background worker (not an HTTP server)
# It listens for messages from RabbitMQ and streams results to Redis.
CMD ["/app/.venv/bin/python", "-m", "src.worker"]
