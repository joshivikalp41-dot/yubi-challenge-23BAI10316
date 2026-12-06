FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pytest.ini .
COPY src/ ./src/
COPY tests/ ./tests/

CMD ["sh", "-c", "pytest -q && python -m src.main"]
