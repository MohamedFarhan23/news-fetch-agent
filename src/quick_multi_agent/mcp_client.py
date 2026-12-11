"""Search Tavily through its remote MCP server."""

import argparse
import asyncio
import os
import re
import httpx2
from dotenv import load_dotenv
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.types import CallToolResult

TAVILY_MCP_URL = "https://mcp.tavily.com/mcp/"


async def search_tavily(query="", *, api_key: str | None = None,**kwargs) -> CallToolResult:
    """Return an MCP result; raise on configuration, transport, or tool errors.

    Async callers should await this function. Synchronous callers can use
    ``perform_search``. Credentials can be supplied explicitly or through
    TAVILY_API_KEY in the environment or a project .env file.
    """

    # if not query.strip():
    #     raise ValueError("Search query must not be empty.")

    load_dotenv()
    key = (api_key if api_key is not None else os.getenv("TAVILY_API_KEY", "")).strip()
    if not key:
        raise ValueError("Set TAVILY_API_KEY in your environment or .env file.")

    async with httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {key}"},
        timeout=httpx2.Timeout(30.0, read=120.0),
    ) as http_client:
        transport = streamable_http_client(TAVILY_MCP_URL, http_client=http_client)
        # Tavily supports the initialize handshake used by legacy MCP servers.
        async with Client(transport, mode="legacy", read_timeout_seconds=120.0) as client:
            result = await client.call_tool("tavily_search", {"query": query})

    if result.is_error:
        details = "\n".join(
            block.text for block in result.content if block.type == "text"
        )
        raise RuntimeError(f"Tavily search failed: {details or 'unknown tool error'}")
    return result


def perform_search(query: str, *, api_key: str | None = None) -> CallToolResult:
    """Use to do web search and return the response"""
    return asyncio.run(search_tavily(query, api_key=api_key))


def _format_error(exc: BaseException) -> str:
    """Expose nested errors without printing configured credentials."""
    def leaves(error: BaseException):
        if isinstance(error, BaseExceptionGroup):
            for child in error.exceptions:
                yield from leaves(child)
        else:
            yield error
            if error.__cause__ is not None:
                yield from leaves(error.__cause__)

    messages = []
    key = os.getenv("TAVILY_API_KEY", "").strip()
    for error in leaves(exc):
        message = f"{type(error).__name__}: {error}"
        if key:
            message = message.replace(key, "[REDACTED]")
        message = re.sub(r"(?i)(bearer\s+)[^\s,;]+", r"\1[REDACTED]", message)
        message = re.sub(r"(?i)(tavilyApiKey=)[^&\s]+", r"\1[REDACTED]", message)
        if message not in messages:
            messages.append(message)
    return "\n".join(messages)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Search query to send to Tavily")
    args = parser.parse_args()
    try:
        result = perform_search(args.query)
    except Exception as exc:
        parser.exit(1, f"Tavily search failed: {_format_error(exc)}\n")
    print(result.model_dump_json(indent=2, exclude_none=True))


if __name__ == "__main__":
    main()
