import requests
from bs4 import BeautifulSoup
from requests.exceptions import Timeout, HTTPError, RequestException

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

MAX_WORDS = 10000


def fetch_url(url: str) -> dict:
    """Fetch and parse a URL, returning cleaned text content."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)
        words = text.split()

        if len(words) < 100:
            return {
                "url": url,
                "text": "",
                "success": False,
                "error": f"Insufficient content ({len(words)} words)",
            }

        if len(words) > MAX_WORDS:
            words = words[:MAX_WORDS]

        return {
            "url": url,
            "text": " ".join(words),
            "success": True,
            "error": None,
        }

    except Timeout:
        return {"url": url, "text": "", "success": False, "error": "Request timed out"}
    except HTTPError as e:
        return {"url": url, "text": "", "success": False, "error": f"HTTP error: {e}"}
    except RequestException as e:
        return {"url": url, "text": "", "success": False, "error": f"Request error: {e}"}
    except Exception as e:
        return {"url": url, "text": "", "success": False, "error": f"Unexpected error: {e}"}

def fetch_sources(candidate: dict) -> dict:
    """Fetch all source URLs for a candidate and aggregate the results.

    Always attempts Ballotpedia in addition to configured sources.
    background_notes are appended as a named content block.
    """
    sources = candidate.get("sources", [])
    results = []
    successful_texts = []
    successful_urls = []
    failed_urls = []

    for url in sources:
        result = fetch_url(url)
        results.append(result)
        if result["success"]:
            successful_texts.append(f"--- Source: {url} ---\n{result['text']}")
            successful_urls.append(url)
        else:
            failed_urls.append(url)

    # Always try Ballotpedia unless it was already in sources
    if candidate.get("name"):
        bp_url = candidate["sources"][1]
        result = fetch_url(bp_url)
        results.append(result)
        if result["success"]:
            successful_texts.append(f"--- Source: {bp_url} ---\n{result['text']}")
            successful_urls.append(bp_url)
        else:
            failed_urls.append(bp_url)

    # Append manually entered background notes as a named content block
    background_notes = candidate.get("background_notes", "").strip()
    if background_notes:
        successful_texts.append(f"--- Source: background_notes (manually entered) ---\n{background_notes}")

    aggregate_text = "\n\n".join(successful_texts)

    return {
        "results": results,
        "aggregate_text": aggregate_text,
        "successful_urls": successful_urls,
        "failed_urls": failed_urls,
    }
