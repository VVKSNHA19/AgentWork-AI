"""MCP server with isolated document retrieval."""

import os
import sys
import json
import asyncio
import logging
import subprocess

from typing import Literal
from dotenv import load_dotenv

from app.config import ROOT

load_dotenv(ROOT / ".env", override=False)

from mcp.server.fastmcp import FastMCP
from app.store import aggregate, initialize

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr
)

logger = logging.getLogger(__name__)

mcp = FastMCP("agentwork-tools")


def isolated_retrieval(query):

    child_env = os.environ.copy()
    child_env["PYTHONUNBUFFERED"] = "1"
    child_env["PYTHONIOENCODING"] = "utf-8"

    logger.info("Starting retrieval worker")

    try:
        result = subprocess.run(
            [
                sys.executable,
                "-u",
                "-m",
                "app.retrieval_worker",
                query
            ],
            cwd=str(ROOT),
            env=child_env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            timeout=30
        )

    except subprocess.TimeoutExpired as exc:

        logger.error(
            "Worker timed out. STDERR: %r",
            exc.stderr
        )

        raise RuntimeError(
            f"Worker timed out. STDERR: {exc.stderr!r}"
        ) from exc

    if result.returncode != 0:
        raise RuntimeError(
            f"Worker failed: {result.stderr}"
        )

    documents = json.loads(result.stdout)

    logger.info(
        "Retrieved %s documents",
        len(documents)
    )

    return documents


@mcp.tool()
async def search_documents(query: str) -> list[dict]:
    """Retrieve relevant policy documents."""

    return await asyncio.to_thread(
        isolated_retrieval,
        query
    )


@mcp.tool()
async def sales_summary(
    group: Literal["region", "month", "product"]
) -> list[dict]:
    """Return synthetic sales aggregates."""

    return await asyncio.to_thread(
        aggregate,
        group
    )


if __name__ == "__main__":
    initialize()
    mcp.run(transport="stdio")
