# Quick Multi Agent

Install dependencies with `uv sync`. Set `TAVILY_API_KEY` in your shell or copy
`.env.example` to `.env` and replace the placeholder with your Tavily API key.

Run a search:

```sh
uv run python -m quick_multi_agent.mcp_client "latest multi agent development news"
```

Use the client from Python:

```python
from quick_multi_agent.mcp_client import perform_search, search_tavily

result = perform_search("multi agent development")
print(result.model_dump_json(indent=2))

# Inside an async function, use:
# result = await search_tavily("multi agent development")
```

Both functions return an MCP `CallToolResult` and raise exceptions on failed
requests. The client authenticates to Tavily's remote MCP server using a bearer
header and calls the `tavily_search` tool.

Run the client checks with `uv run python -m unittest discover -s tests -v`.
