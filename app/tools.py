"""Direct and MCP tool execution with detailed diagnostics."""

import os
import sys
import json
import asyncio
import logging

from dotenv import load_dotenv

load_dotenv()

from app.retrieval import retrieve
from app.store import aggregate
from app.config import ROOT

logger = logging.getLogger(__name__)


async def call_tool(name, args):

    allowed_tools = {
        "search_documents": retrieve,
        "sales_summary": aggregate
    }

    if name not in allowed_tools:
        raise ValueError("Unknown tool")

    transport = os.getenv("TOOL_TRANSPORT", "mcp")

    if transport == "direct":
        return await asyncio.to_thread(
            allowed_tools[name], **args
        )

    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    timeout = float(os.getenv("MCP_TIMEOUT", "45"))

    params = StdioServerParameters(
        command=sys.executable,
        args=["-u", "-m", "app.tool_server"],
        cwd=str(ROOT),
        env=dict(os.environ)
    )

    try:
        async with asyncio.timeout(timeout):

            async with stdio_client(
                params, errlog=sys.stderr
            ) as (reader, writer):

                async with ClientSession(
                    reader, writer
                ) as session:

                    await session.initialize()

                    result = await session.call_tool(
                        name,
                        arguments=args
                    )

                    if result.isError:
                        details = "\n".join(
                            getattr(item, "text", str(item))
                            for item in result.content
                        )

                        print(
                            "ACTUAL MCP ERROR:",
                            details,
                            file=sys.stderr,
                            flush=True
                        )

                        raise RuntimeError(
                            f"MCP tool {name} failed: {details}"
                        )

                    structured = getattr(
                        result,
                        "structuredContent",
                        None
                    )

                    if isinstance(structured, dict):
                        if isinstance(
                            structured.get("result"), list
                        ):
                            return structured["result"]

                    if isinstance(structured, list):
                        return structured

                    items = [
                        json.loads(item.text)
                        for item in result.content
                        if item.type == "text"
                    ]

                    if len(items) == 1 and isinstance(
                        items[0], list
                    ):
                        return items[0]

                    return items

    except TimeoutError:
        logger.error(
            "MCP tool %s exceeded %s seconds",
            name,
            timeout
        )
        raise
