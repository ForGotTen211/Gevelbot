#!/bin/bash
set -e

echo "Applying database migrations..."
# Use uv to run alembic upgrade
uv run alembic upgrade head

echo "Starting the application..."
uv run main.py
