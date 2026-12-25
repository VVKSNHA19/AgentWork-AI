
"""Compare sparse, dense and hybrid retrieval."""

import os
import json
import time
from pathlib import Path
from statistics import mean, median

from app.retrieval import retrieve

CASES = [
    ("What is the refund policy?",
     ["refunds.txt"]),

    ("Can I get my money back?",
     ["refunds.txt"]),

    ("How can I recover my payment?",
     ["refunds.txt"]),

    ("How many days to submit expense claims?",
     ["expenses.txt"]),

    ("How do I get reimbursed for purchases?",
     ["expenses.txt"]),

    ("What is the MFA access security rule?",
     ["security.txt"]),

    ("How do I protect my account?",
     ["security.txt"]),

    ("What is the Priority 1 incident response target?",
     ["support.txt"]),

    ("When does the manager assign a mentor?",
     ["onboarding.txt"]),

    ("Explain refund and expense reimbursement rules.",
     ["refunds.txt", "expenses.txt"]),

    ("What is the company's maternity leave policy?",
     []),

    ("quasar zephyr xenolith",
     [])
]


def evaluate(mode):

    os.environ["RETRIEVAL_MODE"] = mode
    os.environ["RETRIEVAL_STRICT"] = "1"

    results = []

    for question, expected in CASES:

        start = time.perf_counter()

        hits = retrieve(question, k=3)

        elapsed = (
            time.perf_counter() - start
        ) * 1000

        sources = [
            hit["source"] for hit in hits
        ]

        ranks = [
            rank
            for rank, source in enumerate(
                sources, start=1
            )
            if source in expected
        ]

        results.append({
            "question": question,
            "expected": expected,
            "retrieved": sources,
            "hit_at_1": bool(
                sources and sources[0] in expected
            ),
            "hit_at_3": bool(ranks),
            "recall_at_3": (
                len(set(sources) & set(expected))
                / len(expected)
                if expected else None
            ),
            "reciprocal_rank": (
                1 / min(ranks) if ranks else 0
            ),
            "abstained": not sources,
            "latency_ms": round(elapsed, 2)
        })

    positive = [
        r for r in results if r["expected"]
    ]

    negative = [
        r for r in results if not r["expected"]
    ]

    summary = {
        "mode": mode,
        "cases": len(results),
        "hit_at_1": mean(
            r["hit_at_1"] for r in positive
        ),
        "hit_at_3": mean(
            r["hit_at_3"] for r in positive
        ),
        "recall_at_3": mean(
            r["recall_at_3"] for r in positive
        ),
        "mrr": mean(
            r["reciprocal_rank"] for r in positive
        ),
        "negative_abstention_rate": mean(
            r["abstained"] for r in negative
        ),
        "median_latency_ms": median(
            r["latency_ms"] for r in results
        )
    }

    return {
        "summary": summary,
        "results": results
    }


def main():

    reports = []

    for mode in [
        "bm25", "semantic", "hybrid"
    ]:

        report = evaluate(mode)
        reports.append(report)

        print(
            json.dumps(
                report["summary"], indent=2
            )
        )

    output = Path(__file__).with_name(
        "retrieval_comparison.json"
    )

    output.write_text(
        json.dumps(reports, indent=2),
        encoding="utf-8"
    )

    print("Results saved:", output)


if __name__ == "__main__":
    main()
