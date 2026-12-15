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

### Signal web interface

From the project root, run:

```sh
uv run python web/serve.py
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). Use the same credentials
as the command-line agent: `TAVILY_API_KEY` for search and, with the current
OpenRouter model configuration, set `OPENAI_API_KEY` to your OpenRouter key.
The local adapter reads the project’s `.env` or your shell environment. It
calls the existing news agent and validates the structured response. If the
port is in use, pass `--port 8766`.

Use **Text mode** to type a question or pick a topic. In **Voice mode**, click
**Start listening**, allow microphone access, and ask a question. The browser
shows interim transcription, sends the finalized question, and highlights each
story as it reads it aloud. The **Listen** button can read a briefing in either
mode. Browser speech recognition support varies and may use an online service.
Text mode works independently of microphone support.

For a frontend-only preview without credentials, run
`python3 -m http.server 8765 --bind 127.0.0.1 --directory web`.
It shows sample stories, supports searching the sample topics, and can import
the agent’s structured JSON through **Import briefing**. Live requests require
the local adapter.
