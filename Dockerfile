# Use a lightweight python image
FROM python:3.13-slim

# Install uv using the official pre-built binary
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Set working directory
WORKDIR /app

# Enable bytecode compilation and output buffering
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Copy dependency definition files
COPY pyproject.toml uv.lock ./

# Install dependencies using uv sync without installing the main package itself
RUN uv sync --frozen --no-cache --no-install-project

# Copy application source and config
COPY src /app/src
COPY alembic /app/alembic
COPY alembic.ini /app/alembic.ini

# Expose FastAPI port
EXPOSE 8000

# Add the virtual environment to the system PATH
ENV PATH="/app/.venv/bin:$PATH"

# Default command to run the application
CMD ["uvicorn", "src.app.main:app", "--host", "0.0.0.0", "--port", "8000"]