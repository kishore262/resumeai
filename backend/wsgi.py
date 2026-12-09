"""Production entry point: `gunicorn wsgi:app` (used by the Dockerfile)."""
import threading

from app import create_app
from app.services import nlp_models

app = create_app()

# Load the NLP models in the background so the first resume upload is fast.
threading.Thread(target=lambda: (nlp_models.get_spacy(), nlp_models.get_sentence_model()), daemon=True).start()
