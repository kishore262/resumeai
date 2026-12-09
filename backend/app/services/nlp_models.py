"""Lazy loaders for the heavier NLP models (spaCy and Sentence Transformers).

Both are optional at runtime: if a model cannot be loaded (e.g. offline first run),
the engine falls back to rule-based extraction and TF-IDF similarity from scikit-learn,
so the application keeps working. `model_status()` reports which engine is active.
"""
import logging
import math
import re
import threading
from collections import Counter

import numpy as np

# scikit-learn is optional: the lightweight Vercel build leaves it out to stay under the
# serverless size limit and uses the NumPy TF-IDF implementation below instead.
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
except ImportError:  # pragma: no cover - depends on the deployment
    TfidfVectorizer = None

log = logging.getLogger(__name__)

_STOP_WORDS = set(
    "a about above after again against all am an and any are as at be because been before being below between both but by "
    "can could did do does doing down during each few for from further had has have having he her here hers him his how i "
    "if in into is it its itself just me more most my no nor not now of off on once only or other our ours out over own "
    "same she should so some such than that the their theirs them then there these they this those through to too under "
    "until up very was we were what when where which while who whom why will with would you your yours".split()
)
_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+#.]*")

_lock = threading.Lock()
_spacy_nlp = None
_spacy_failed = False
_st_model = None
_st_failed = False
_settings = {"use_transformers": True, "embedding_model": "sentence-transformers/all-MiniLM-L6-v2", "spacy_model": "en_core_web_sm"}


def configure(use_transformers: bool, embedding_model: str, spacy_model: str):
    _settings.update(use_transformers=use_transformers, embedding_model=embedding_model, spacy_model=spacy_model)


def get_spacy():
    global _spacy_nlp, _spacy_failed
    if _spacy_nlp is None and not _spacy_failed:
        with _lock:
            if _spacy_nlp is None and not _spacy_failed:
                try:
                    import spacy

                    _spacy_nlp = spacy.load(_settings["spacy_model"], disable=["lemmatizer"])
                    log.info("spaCy model loaded: %s", _settings["spacy_model"])
                except Exception as exc:  # pragma: no cover - environment dependent
                    _spacy_failed = True
                    log.warning("spaCy model unavailable (%s); using rule-based NER fallback.", exc)
    return _spacy_nlp


def get_sentence_model():
    global _st_model, _st_failed
    if not _settings["use_transformers"]:
        return None
    if _st_model is None and not _st_failed:
        with _lock:
            if _st_model is None and not _st_failed:
                try:
                    from sentence_transformers import SentenceTransformer

                    try:
                        # Use the cached copy without contacting the Hugging Face hub (fast start-up).
                        _st_model = SentenceTransformer(_settings["embedding_model"], device="cpu", local_files_only=True)
                    except Exception:
                        _st_model = SentenceTransformer(_settings["embedding_model"], device="cpu")  # first run: download
                    log.info("Sentence Transformer loaded: %s", _settings["embedding_model"])
                except Exception as exc:  # pragma: no cover - environment dependent
                    _st_failed = True
                    log.warning("Sentence Transformer unavailable (%s); using TF-IDF similarity.", exc)
    return _st_model


def model_status():
    return {
        "spacy": "loaded" if _spacy_nlp is not None else ("unavailable" if _spacy_failed else "not_loaded"),
        "sentence_transformer": "loaded" if _st_model is not None else ("unavailable" if (_st_failed or not _settings["use_transformers"]) else "not_loaded"),
        "embedding_model": _settings["embedding_model"],
    }


def active_engine() -> str:
    return "sentence-transformers" if get_sentence_model() is not None else "tfidf"


def calibrate(score: float) -> float:
    """Map raw similarity onto 0..1 so both engines produce comparable percentages."""
    if active_engine() == "sentence-transformers":
        lo, hi = 0.15, 0.65
    else:
        lo, hi = 0.0, 0.30
    return float(max(0.0, min(1.0, (score - lo) / (hi - lo))))


def semantic_similarity(query: str, documents: list[str]) -> list[float]:
    """Cosine similarity of `query` against each document, scaled to 0..1.

    Uses Sentence Transformer embeddings when available, otherwise TF-IDF vectors.
    """
    if not documents:
        return []
    model = get_sentence_model()
    if model is not None:
        vecs = model.encode([query] + documents, normalize_embeddings=True, show_progress_bar=False)
        sims = vecs[1:] @ vecs[0]
        # MiniLM cosine scores for related texts typically fall in 0.1..0.8; clip to 0..1.
        return [float(max(0.0, min(1.0, s))) for s in sims]

    if TfidfVectorizer is not None:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        matrix = vectorizer.fit_transform([query] + documents)
        sims = cosine_similarity(matrix[0:1], matrix[1:]).ravel()
        return [float(s) for s in np.clip(sims, 0, 1)]
    return _numpy_tfidf_similarity(query, documents)


def _terms(text: str) -> list[str]:
    words = [w.rstrip(".") for w in _TOKEN_RE.findall(text.lower())]
    words = [w for w in words if w and w not in _STOP_WORDS]
    return words + [f"{a} {b}" for a, b in zip(words, words[1:])]  # unigrams + bigrams


def _numpy_tfidf_similarity(query: str, documents: list[str]) -> list[float]:
    """TF-IDF (sublinear tf, smoothed idf, L2-normalised) cosine similarity, matching scikit-learn's defaults."""
    docs = [Counter(_terms(t)) for t in [query] + documents]
    n = len(docs)
    df = Counter(term for d in docs for term in d)
    vocab = {t: i for i, t in enumerate(df)}
    if not vocab:
        return [0.0] * len(documents)
    idf = np.array([math.log((1 + n) / (1 + df[t])) + 1 for t in vocab])
    matrix = np.zeros((n, len(vocab)))
    for row, d in enumerate(docs):
        for term, count in d.items():
            matrix[row, vocab[term]] = 1 + math.log(count)
    matrix *= idf
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    matrix = np.divide(matrix, norms, out=np.zeros_like(matrix), where=norms > 0)
    sims = matrix[1:] @ matrix[0]
    return [float(s) for s in np.clip(sims, 0, 1)]


def sentence_similarity_matrix(sentences: list[str], prototypes: list[str]):
    """Matrix [len(sentences) x len(prototypes)] of cosine similarities, or None without a transformer."""
    model = get_sentence_model()
    if model is None or not sentences or not prototypes:
        return None
    a = model.encode(sentences, normalize_embeddings=True, show_progress_bar=False, batch_size=64)
    b = model.encode(prototypes, normalize_embeddings=True, show_progress_bar=False)
    return a @ b.T
