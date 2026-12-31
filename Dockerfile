FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
COPY experiments/requirements-extraction.txt experiments/
RUN pip install --no-cache-dir -r requirements.txt
COPY catalog.py jobs.py imports_api.py reviewer.py telemetry.py operations.py app.py chat.py claims.py nli.py repair.py research.py workspace.py inference.py workspace.js index.html ./
COPY experiments/ experiments/
ENV HOME=/home/reader
RUN mkdir -p /home/reader /app/papers && chown 10001:10001 /home/reader /app/papers
USER 10001
CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
