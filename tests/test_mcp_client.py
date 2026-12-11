import json
import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

import httpx2
from mcp import MCPError

from quick_multi_agent.mcp_client import perform_search, search_tavily


class TavilyClientTests(unittest.IsolatedAsyncioTestCase):
    async def run_search(self, *, tool_error=False, status_code=200, api_key=None):
        requests = []
        http_client_class = httpx2.AsyncClient

        def handle(request):
            self.assertEqual(request.url, httpx2.URL("https://mcp.tavily.com/mcp/"))
            self.assertEqual(request.headers["Authorization"], "Bearer test-key")
            self.assertIn("application/json", request.headers["Accept"])
            self.assertIn("text/event-stream", request.headers["Accept"])
            if status_code != 200:
                return httpx2.Response(status_code)
            if request.method != "POST":
                return httpx2.Response(405)
            message = json.loads(request.content)
            requests.append(message)
            method = message["method"]
            if "id" not in message:
                return httpx2.Response(202)
            if method == "initialize":
                result = {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "test-tavily", "version": "1.0"},
                }
            elif method == "tools/list":
                result = {"tools": [{
                    "name": "tavily_search",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"],
                    },
                }]}
            elif method == "tools/call":
                self.assertEqual(message["params"]["name"], "tavily_search")
                self.assertEqual(message["params"]["arguments"], {"query": "test query"})
                result = {
                    "content": [{"type": "text", "text": "quota exceeded" if tool_error else "search results"}],
                    "isError": tool_error,
                }
            else:
                self.fail(f"Unexpected MCP method: {method}")
            return httpx2.Response(200, json={"jsonrpc": "2.0", "id": message["id"], "result": result})

        def make_client(**kwargs):
            return http_client_class(transport=httpx2.MockTransport(handle), **kwargs)

        with (
            patch("quick_multi_agent.mcp_client.httpx2.AsyncClient", side_effect=make_client),
            patch("quick_multi_agent.mcp_client.load_dotenv"),
            patch.dict("os.environ", {"TAVILY_API_KEY": "other-key" if api_key else "test-key"}),
        ):
            result = await search_tavily("test query", api_key=api_key)
        self.assertEqual(requests[0]["method"], "initialize")
        self.assertIn("notifications/initialized", [item["method"] for item in requests])
        self.assertIn("tools/call", [item["method"] for item in requests])
        return result

    async def test_authenticated_mcp_search(self):
        result = await self.run_search()
        self.assertFalse(result.is_error)
        self.assertEqual(result.content[0].text, "search results")

    async def test_explicit_key_overrides_environment(self):
        result = await self.run_search(api_key=" test-key ")
        self.assertFalse(result.is_error)

    async def test_tool_error_raises(self):
        with self.assertRaisesRegex(RuntimeError, "quota exceeded"):
            await self.run_search(tool_error=True)

    async def test_authentication_error_propagates(self):
        # The SDK can wrap HTTP failures in a task group's ExceptionGroup.
        with self.assertRaises(Exception) as caught:
            await self.run_search(status_code=401)
        def mcp_errors(exc):
            if isinstance(exc, BaseExceptionGroup):
                return [error for child in exc.exceptions for error in mcp_errors(child)]
            return [exc] if isinstance(exc, MCPError) else []

        errors = mcp_errors(caught.exception)
        self.assertTrue(errors, str(caught.exception))
        self.assertIn("Server returned an error response", str(errors[0]))

    async def test_missing_api_key(self):
        with (
            patch("quick_multi_agent.mcp_client.load_dotenv"),
            patch.dict("os.environ", {}, clear=True),
            self.assertRaisesRegex(ValueError, "TAVILY_API_KEY"),
        ):
            await search_tavily("test query")

    async def test_empty_query(self):
        with self.assertRaisesRegex(ValueError, "query must not be empty"):
            await search_tavily("   ", api_key="test-key")


class SyncClientTests(unittest.TestCase):
    def test_sync_wrapper(self):
        async def search(query, *, api_key):
            return (query, api_key)

        with patch("quick_multi_agent.mcp_client.search_tavily", side_effect=search):
            self.assertEqual(perform_search("query", api_key="key"), ("query", "key"))

    def test_cli_reports_nested_errors_and_redacts_key(self):
        from quick_multi_agent.mcp_client import main

        error = ExceptionGroup("outer", [ExceptionGroup("inner", [
            ConnectionError("connection failed for Bearer secret-key"),
            TimeoutError("server timed out"),
        ])])
        stderr = io.StringIO()
        with (
            patch("sys.argv", ["mcp_client", "query"]),
            patch.dict("os.environ", {"TAVILY_API_KEY": "secret-key"}),
            patch("quick_multi_agent.mcp_client.perform_search", side_effect=error),
            redirect_stderr(stderr),
            self.assertRaises(SystemExit) as caught,
        ):
            main()
        self.assertEqual(caught.exception.code, 1)
        self.assertIn("ConnectionError: connection failed", stderr.getvalue())
        self.assertIn("TimeoutError: server timed out", stderr.getvalue())
        self.assertNotIn("secret-key", stderr.getvalue())

    def test_cli_reports_simple_errors(self):
        from quick_multi_agent.mcp_client import main

        for error in (ValueError("Set TAVILY_API_KEY"), RuntimeError("quota exceeded")):
            with self.subTest(error=error):
                stderr = io.StringIO()
                with (
                    patch("sys.argv", ["mcp_client", "query"]),
                    patch("quick_multi_agent.mcp_client.perform_search", side_effect=error),
                    redirect_stderr(stderr),
                    self.assertRaises(SystemExit),
                ):
                    main()
                self.assertIn(str(error), stderr.getvalue())
