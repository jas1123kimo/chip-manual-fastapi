FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 appuser && mkdir /data && chown appuser:appuser /data
COPY --chown=appuser:appuser app.py pdf_lookup.py rag.py rag_api.py ingest.py demo_manual.pdf ./
USER appuser
ENV QDRANT_PATH=/data/qdrant
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
