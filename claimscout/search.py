"""Keyless web search and page fetching for ClaimScout.

No API keys, no paid services, no card-bound services.
Search uses the DuckDuckGo HTML endpoint (no key required).
All functions fail soft: they return empty results instead of raising,
so the agent can always answer honestly when the network is unavailable.
"""

import re

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    )
}

DDG_HTML_URL = "https://html.duckduckgo.com/html/"
BING_URL = "https://www.bing.com/search"

# Result container: {"title": str, "url": str, "snippet": str}


def _decode_bing_url(url: str):
    """Bing ck/a links carry the target base64url-encoded in the `u`
    param (a1<base64url(target)>_<junk>). Decode it directly: following
    the redirect needs Bing cookies and lands back on bing.com."""
    try:
        from urllib.parse import parse_qs, urlparse

        u = parse_qs(urlparse(url).query).get("u", [""])[0]
        if not u.startswith("a1"):
            return None
        seg = u[2:].split("_")[0]
        import base64

        raw = base64.urlsafe_b64decode(seg + "=" * (-len(seg) % 4))
        target = raw.decode("utf-8", errors="ignore")
        return target if target.startswith("http") else None
    except Exception:
        return None


def _resolve_url(url: str, timeout: int = 10) -> str:
    """Resolve tracker/redirect links to the real target URL."""
    if "bing.com/ck/a" in url:
        decoded = _decode_bing_url(url)
        if decoded:
            return decoded
    if "bing.com/ck/a" not in url and "duckduckgo.com/l/?uddg=" not in url:
        return url
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout, stream=True)
        final = resp.url
        resp.close()
        return final
    except Exception:
        return url


def _search_ddg(query: str, max_results: int, timeout: int):
    try:
        resp = requests.post(
            DDG_HTML_URL,
            data={"q": query},
            headers=HEADERS,
            timeout=timeout,
        )
        resp.raise_for_status()
    except Exception:
        return []
    soup = BeautifulSoup(resp.text, "html.parser")
    results = []
    for link in soup.select("a.result__a"):
        title = link.get_text(strip=True)
        url = link.get("href", "")
        snippet_tag = link.find_parent("div", class_="result")
        snippet = ""
        if snippet_tag is not None:
            snip = snippet_tag.select_one("a.result__snippet")
            if snip is not None:
                snippet = snip.get_text(" ", strip=True)
        if title and url:
            results.append({"title": title, "url": url, "snippet": snippet})
        if len(results) >= max_results:
            break
    return results


def _search_bing(query: str, max_results: int, timeout: int):
    try:
        resp = requests.get(
            BING_URL,
            params={"q": query},
            headers=HEADERS,
            timeout=timeout,
        )
        resp.raise_for_status()
    except Exception:
        return []
    soup = BeautifulSoup(resp.text, "html.parser")
    results = []
    for item in soup.select("li.b_algo"):
        link = item.select_one("h2 a")
        if link is None:
            continue
        title = link.get_text(strip=True)
        url = _resolve_url(link.get("href", ""), timeout=timeout)
        snip = item.select_one("div.b_caption p")
        snippet = snip.get_text(" ", strip=True) if snip is not None else ""
        if title and url:
            results.append({"title": title, "url": url, "snippet": snippet})
        if len(results) >= max_results:
            break
    return results


def search_web(query: str, max_results: int = 5, timeout: int = 20):
    """Keyless search. Tries DuckDuckGo HTML first, falls back to Bing HTML
    (both get bot-filtered on some egress IPs; Bing works from this sandbox).
    Returns a list of results; [] when nothing is reachable."""
    results = _search_ddg(query, max_results, timeout)
    if results:
        return results
    return _search_bing(query, max_results, timeout)


def fetch_page_text(url: str, max_chars: int = 8000, timeout: int = 20) -> str:
    """Fetch a page and return its visible text (truncated). Empty on failure."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
    except Exception:
        return ""
    try:
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "noscript", "header", "footer", "nav"]):
            tag.decompose()
        text = soup.get_text(" ", strip=True)
        text = re.sub(r"\s+", " ", text)
        return text[:max_chars]
    except Exception:
        return ""
