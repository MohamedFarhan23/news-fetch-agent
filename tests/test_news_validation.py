import json
import runpy
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from quick_multi_agent.news_validation import validate_news_json


def news_json(count=5, url="https://example.com/news"):
    return json.dumps({"articles": [
        {"location": "Chennai", "headline": "Headline", "content": "Summary", "source_url": url}
        for _ in range(count)
    ]})


class NewsValidationTests(unittest.TestCase):
    def test_five_articles_and_optional_dates(self):
        response = validate_news_json(news_json())
        self.assertEqual(len(response.articles), 5)
        self.assertIsNone(response.requested_date)
        self.assertIsNone(response.articles[0].published_date)
        self.assertEqual(response.articles[0].source_url, "https://example.com/news")
        validate_news_json(news_json(url="http://example.com/article"))

    def test_invalid_count(self):
        for count in (0, 4, 6):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, f"received {count}"):
                validate_news_json(news_json(count))

    def test_invalid_url(self):
        for url in (None, "", "example.com/news", "https:example.com", "https://", "ftp://example.com/news", " https://example.com ", "https://bad host/"):
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, "Article 1.*invalid source URL"):
                validate_news_json(news_json(url=url))

    def test_malformed_json_and_missing_fields(self):
        for text in ("{", '{"articles": [{}]}'):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "Invalid news JSON"):
                validate_news_json(text)

    def test_pipeline_stops_before_downstream_agents(self):
        package_dir = Path(__file__).resolve().parents[1] / "src" / "quick_multi_agent"
        structured = Mock()
        structured.model_dump_json.return_value = news_json(count=4)
        news_agent = types.ModuleType("news_agent")
        news_agent.invoke = Mock(return_value={"structured_response": structured})
        speech = types.ModuleType("speech_agent")
        speech.invoke = Mock()
        html = types.ModuleType("html_drafter_agent")
        html.invoke = Mock()
        stt = types.ModuleType("stt")
        stt.start_recording = Mock(return_value="news")
        tts = types.ModuleType("tts")
        tts.text_to_speech = Mock()
        modules = {"news_agent": news_agent, "speech_agent": speech, "html_drafter_agent": html, "stt": stt, "tts": tts}
        with patch.dict(sys.modules, modules), patch.object(sys, "path", [str(package_dir), *sys.path]):
            with self.assertRaisesRegex(ValueError, "Expected exactly 5"):
                runpy.run_path(str(package_dir / "main.py"))
        speech.invoke.assert_not_called()
        html.invoke.assert_not_called()
        tts.text_to_speech.assert_not_called()


if __name__ == "__main__":
    unittest.main()
