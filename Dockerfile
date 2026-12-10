FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml requirements-dev.txt ./
COPY src/ ./src/
COPY tests/ ./tests/

RUN pip install --no-cache-dir . -r requirements-dev.txt

ENTRYPOINT ["python", "-m", "sales_analyser"]
