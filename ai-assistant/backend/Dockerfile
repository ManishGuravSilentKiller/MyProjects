# Build container using official uv image
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

# Enable bytecode compilation and disable python output buffering for instant logging
ENV UV_COMPILE_BYTECODE=1
ENV PYTHONUNBUFFERED=1

# Copy project specification files and README first for caching
COPY pyproject.toml README.md /app/

# Install dependencies using uv sync
RUN uv sync --no-install-project

# Copy application source code
COPY app /app/app

# Sync the project itself into the environment
RUN uv sync

# Expose port 8000
EXPOSE 8000

# Run uvicorn server via uv run
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
