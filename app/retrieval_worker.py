import os
import sys
import json
import time
import faulthandler

faulthandler.enable(file=sys.stderr)

faulthandler.dump_traceback_later(
    15,
    repeat=False,
    file=sys.stderr
)

print("WORKER STARTED", file=sys.stderr, flush=True)

from dotenv import load_dotenv

load_dotenv(override=False)

print(
    "MODE:", os.getenv("RETRIEVAL_MODE"),
    file=sys.stderr,
    flush=True
)

print(
    "API KEY CONFIGURED:",
    bool(os.getenv("GEMINI_API_KEY")),
    file=sys.stderr,
    flush=True
)

from app.retrieval import retrieve

print("IMPORT COMPLETED", file=sys.stderr, flush=True)


def main():

    start = time.perf_counter()

    try:

        query = sys.argv[1]

        print(
            "RETRIEVAL STARTED",
            file=sys.stderr,
            flush=True
        )

        results = retrieve(query)

        print(
            "RETRIEVAL COMPLETED:",
            round(time.perf_counter() - start, 2),
            file=sys.stderr,
            flush=True
        )

        print(
            json.dumps(results, ensure_ascii=True),
            flush=True
        )

    finally:
        faulthandler.cancel_dump_traceback_later()


if __name__ == "__main__":
    main()
