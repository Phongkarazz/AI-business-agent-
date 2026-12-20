FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-server.txt requirements-web.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py ./
COPY server/ ./server/
COPY apps/ ./apps/
COPY data/seeds/ ./data/seeds/
COPY .streamlit/ ./.streamlit/

EXPOSE 8501 8000

HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Default: Streamlit Web UI (override CMD with: uvicorn server.api.app:app --host 0.0.0.0 --port 8000)
ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
