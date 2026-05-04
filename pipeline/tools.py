"""Web scraping tools used by scraper agents."""

import re
import requests
from bs4 import BeautifulSoup


def fetch_url(url: str, timeout: int = 10) -> dict:
    """Fetch and parse text content from a URL."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; ResearchBot/1.0)"}
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else "No title"

        content = soup.get_text(separator="\n", strip=True)
        content = re.sub(r"\n{3,}", "\n\n", content)

        return {
            "success": True,
            "url": url,
            "title": title,
            "content": content[:5000],
        }
    except Exception as e:
        return {"success": False, "url": url, "error": str(e)}
