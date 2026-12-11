
# 1. Start with Python 3.13
FROM python:3.13-slim

# 2. Set working directory
WORKDIR /app

# 3. Install uv package manager
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# 4. Copy dependency files
COPY pyproject.toml uv.lock ./

# 5. Install project dependencies
RUN uv sync --frozen --no-dev --no-install-project

# 6. Add virtual environment to PATH
ENV PATH="/app/.venv/bin:$PATH"

# 7. Copy application source code
COPY . .

# 8. Expose application port
EXPOSE 8000

# 9. Apply database migrations before starting the API.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
