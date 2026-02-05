# Use a Python image with uv pre-installed
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

# Set working directory
WORKDIR /app

# Enable bytecode compilation
ENV UV_COMPILE_BYTECODE=1

# Copy dependency files first (better caching)
COPY pyproject.toml .
# COPY uv.lock . # Uncomment after you run 'uv lock' locally

# Install dependencies into a virtual environment
# --no-dev: Production only
# --frozen: Require uv.lock (optional, remove if you don't have lock file yet)
# For now, we use --no-cache to ensure fresh install without lock file or generates one on fly
RUN uv venv /app/.venv && \
  uv pip install -r pyproject.toml

# --- Final Stage ---
FROM python:3.12-slim-bookworm

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app"

# Copy application code
COPY . .

# Create volume directory for data and ensure entrypoint is executable
RUN mkdir -p /app/data && chmod 777 /app/data && chmod +x /app/scripts/entrypoint.sh

# Command to run the application via entrypoint
CMD ["/app/scripts/entrypoint.sh"]
