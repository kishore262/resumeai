"""Development entry point: `python run.py` starts the API on http://localhost:5000."""
import os
import threading

from app import create_app
from app.services import nlp_models

app = create_app()

if __name__ == "__main__":
    # Warm up the NLP models in the background so the first upload is fast.
    threading.Thread(target=lambda: (nlp_models.get_spacy(), nlp_models.get_sentence_model()), daemon=True).start()
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG", "0") == "1", use_reloader=False)
