# Backend image for free container hosts (Hugging Face Spaces, Render, Railway, Koyeb...).
# The NLP models are downloaded at build time so the container starts without internet access
# to the model hubs and the first request is fast.
FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface \
    PORT=7860

# Hugging Face Spaces runs containers as user 1000.
RUN useradd -m -u 1000 appuser
WORKDIR /app

# CPU-only PyTorch keeps the image ~1.5 GB smaller than the default CUDA build.
RUN pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install -r requirements.txt gunicorn==23.0.0 \
 && python -m spacy download en_core_web_sm \
 && python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

COPY --chown=appuser:appuser . .
RUN mkdir -p /app/uploads && chown -R appuser:appuser /app
USER appuser

EXPOSE 7860
# One worker (the models use ~400 MB RAM per process) with threads for concurrent requests.
CMD gunicorn wsgi:app --bind 0.0.0.0:${PORT} --workers 1 --threads 4 --timeout 180
