# Official Astral uv image with Python 3.14
FROM ghcr.io/astral-sh/uv:bookworm-slim

WORKDIR /app

# Enable bytecode compilation and disable python output buffering for instant logging
ENV UV_COMPILE_BYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV UV_PYTHON=3.14
ENV UV_PYTHON_PREFERENCE=only-managed

# Explicitly install Python 3.14 runtime via uv
RUN uv python install 3.14

# Copy project specification files and README first for caching
COPY pyproject.toml README.md /app/

# Install dependencies using uv sync with Python 3.14
RUN uv sync --python 3.14 --no-install-project

# Copy application source code
COPY app /app/app
COPY scripts /app/scripts

# Sync the project itself into the environment
RUN uv sync --python 3.14

# Create datasets storage directory
RUN mkdir -p /app/storage/datasets

# Expose backend port
EXPOSE 8000

# Run uvicorn server via uv run with Python 3.14
CMD ["uv", "run", "--python", "3.14", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
