
"""Gemini embeddings with persistent document caching."""

import os
import json
import hashlib
import tempfile
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

from app.config import ROOT

load_dotenv()

CACHE = ROOT / ".embedding_cache"


def embed(text, task_type="RETRIEVAL_QUERY"):

    model = os.getenv(
        "EMBEDDING_MODEL",
        "gemini-embedding-001"
    )

    dimension = int(
        os.getenv("EMBEDDING_DIMENSION", "768")
    )

    cache_key = hashlib.sha256(
        json.dumps(
            [model, dimension, task_type, text]
        ).encode("utf-8")
    ).hexdigest()

    cache_file = CACHE / f"{cache_key}.json"

    def normalize(values):
        vector = np.asarray(values, dtype=float)

        if vector.shape != (dimension,):
            raise ValueError("Invalid embedding dimension")

        norm = np.linalg.norm(vector)

        if not np.isfinite(vector).all() or norm == 0:
            raise ValueError("Invalid embedding values")

        return vector / norm

    if task_type == "RETRIEVAL_DOCUMENT":
        if cache_file.exists():
            try:
                return normalize(
                    json.loads(cache_file.read_text())
                )
            except (ValueError, OSError):
                pass

    with genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    ) as client:

        response = client.models.embed_content(
            model=model,
            contents=text,
            config=types.EmbedContentConfig(
                task_type=task_type,
                output_dimensionality=dimension
            )
        )

    vector = normalize(
        response.embeddings[0].values
    )

    if task_type == "RETRIEVAL_DOCUMENT":

        CACHE.mkdir(parents=True, exist_ok=True)

        with tempfile.NamedTemporaryFile(
            mode="w",
            dir=CACHE,
            delete=False,
            encoding="utf-8"
        ) as file:

            json.dump(vector.tolist(), file)
            temporary = Path(file.name)

        try:
            temporary.replace(cache_file)
        finally:
            temporary.unlink(missing_ok=True)

    return vector


def cosine_similarity(a, b):

    return float(np.dot(a, b))
