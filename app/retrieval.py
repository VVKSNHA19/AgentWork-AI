
"""BM25, semantic and hybrid document retrieval."""

import os
import math
import re
import logging

from collections import Counter
from dotenv import load_dotenv

from app.config import DATA

load_dotenv()

logger = logging.getLogger(__name__)

STOP = set(
    "the a an is are to of for in on and or "
    "what how when which can i my me do does "
    "about please tell show draft email reply "
    "explain explaining".split()
)


def tokens(text):

    return [
        token
        for token in re.findall(
            r"[a-z0-9]+", text.lower()
        )
        if token not in STOP
    ]


def load_documents():

    return [
        {
            "source": path.name,
            "passage": path.read_text(
                encoding="utf-8"
            ).strip()
        }
        for path in sorted(
            (DATA / "documents").glob("*.txt")
        )
    ]


def bm25_search(query, docs):

    terms = set(tokens(query))

    if not docs or not terms:
        return []

    counts = [
        Counter(tokens(doc["passage"]))
        for doc in docs
    ]

    lengths = [
        sum(counter.values())
        for counter in counts
    ]

    avg = sum(lengths) / len(lengths) or 1

    hits = []

    for doc, counter, length in zip(
        docs, counts, lengths
    ):

        score = 0.0

        for term in terms:

            df = sum(
                term in item for item in counts
            )

            tf = counter[term]

            idf = math.log(
                1 + (len(docs) - df + 0.5)
                / (df + 0.5)
            )

            score += (
                idf * tf * 2.2
                / (
                    tf + 1.2 * (
                        0.25 + 0.75 * length / avg
                    )
                )
            )

        if score > 0:

            hits.append({
                **doc,
                "score": round(score, 4)
            })

    hits.sort(
        key=lambda x: (-x["score"], x["source"])
    )

    if not hits:
        return []

    threshold = hits[0]["score"] * 0.50

    return [
        hit for hit in hits
        if hit["score"] >= threshold
    ]


def semantic_search(query, docs):

    from app.embeddings import (
        embed,
        cosine_similarity
    )

    query_vector = embed(
        query, "RETRIEVAL_QUERY"
    )

    threshold = float(
        os.getenv(
            "SEMANTIC_THRESHOLD", "0.50"
        )
    )

    hits = []

    for doc in docs:

        document_vector = embed(
            doc["passage"],
            "RETRIEVAL_DOCUMENT"
        )

        score = cosine_similarity(
            query_vector,
            document_vector
        )

        if score >= threshold:

            hits.append({
                **doc,
                "score": round(score, 4)
            })

    return sorted(
        hits,
        key=lambda x: (-x["score"], x["source"])
    )


def reciprocal_rank_fusion(
    rankings, constant=60
):

    scores = {}
    documents = {}

    for ranking in rankings:

        for rank, hit in enumerate(
            ranking, start=1
        ):

            source = hit["source"]

            documents[source] = hit

            scores[source] = (
                scores.get(source, 0.0)
                + 1.0 / (constant + rank)
            )

    return sorted(
        [
            {
                **documents[source],
                "score": round(score, 6)
            }
            for source, score in scores.items()
        ],
        key=lambda x: (-x["score"], x["source"])
    )


def retrieve(query: str, k: int = 3):

    docs = load_documents()

    if not docs or not tokens(query):
        return []

    limit = max(1, min(k, 5))

    mode = os.getenv(
        "RETRIEVAL_MODE", "bm25"
    ).strip().lower()

    if mode not in {
        "bm25", "semantic", "hybrid"
    }:
        raise ValueError("Invalid retrieval mode")

    if mode == "bm25":
        return bm25_search(query, docs)[:limit]

    try:

        dense = semantic_search(query, docs)

        if mode == "semantic":
            return dense[:limit]

        sparse = bm25_search(query, docs)

        return reciprocal_rank_fusion(
            [sparse, dense]
        )[:limit]

    except Exception as exc:

        logger.warning(
            "Embedding retrieval failed: %s",
            type(exc).__name__
        )

        if os.getenv(
            "RETRIEVAL_STRICT", "0"
        ) == "1":
            raise

        return bm25_search(query, docs)[:limit]
