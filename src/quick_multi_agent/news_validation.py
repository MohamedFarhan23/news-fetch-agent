"""Validate news agent JSON before it reaches downstream agents."""

from datetime import date
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, HttpUrl, TypeAdapter, ValidationError


class NewsItem(BaseModel):
    published_date: date | None = Field(default=None, description="Publication date in YYYY-MM-DD format, if known")
    location: str = Field(description="Location covered by the news")
    headline: str = Field(description="A short news headline")
    content: str = Field(description="A concise summary")
    source_url: str | None = Field(default=None, description="Source URL, if available")


class NewsResponse(BaseModel):
    requested_date: date | None = Field(default=None, description="Date the user requested the news for, if specified")
    articles: list[NewsItem]


_http_url = TypeAdapter(HttpUrl)


def validate_news_json(news_json: str) -> NewsResponse:
    """Parse news JSON and require exactly five articles with HTTP(S) URLs.

    This checks URL syntax only; it does not request the URLs.
    Raises ValueError with details when validation fails.
    """
    try:
        response = NewsResponse.model_validate_json(news_json)
    except ValidationError as exc:
        raise ValueError(f"Invalid news JSON: {exc}") from exc

    if len(response.articles) != 5:
        raise ValueError(f"Expected exactly 5 articles; received {len(response.articles)}.")

    for index, article in enumerate(response.articles, start=1):
        try:
            if not article.source_url or article.source_url != article.source_url.strip():
                raise ValueError("URL is missing or contains surrounding whitespace")
            parts = urlsplit(article.source_url)
            if parts.scheme.lower() not in ("http", "https") or not parts.netloc or not parts.hostname:
                raise ValueError("URL must be absolute and include a hostname")
            _http_url.validate_python(article.source_url)
        except (ValidationError, ValueError) as exc:
            raise ValueError(f"Article {index} has an invalid source URL; an absolute HTTP(S) URL is required.") from exc
    return response
