from __future__ import annotations

import re
import urllib.parse
from typing import Optional, Iterable, List, Dict, Any

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://accs-market.com"
LIST_URL = f"{BASE_URL}/youtube"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
REQUEST_TIMEOUT = 20
DEFAULT_MAX_PAGES = 3

TOPIC_MAP: Dict[int, str] = {
    1: "Cars & Bikes",
    2: "Luxury & Motivation",
    4: "Pets & Animals",
    6: "Games",
    9: "Movies & Music",
    14: "Fashion & Style",
    16: "Educational & QA",
    17: "Food",
    19: "Nature",
    30: "Fitness & Sports",
    34: "Travel",
    38: "Beautiful girls",
    39: "Humor",
    41: "Models & Celebrities",
    42: "Reviews & How-to",
    43: "YouTube shorts & Facebook reels",
    44: "Crypto & NFT",
}


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Referer": LIST_URL})
    return s


def build_filter_url(
    *,
    topics: Optional[Iterable[int]] = None,
    subscribers_from: Optional[int] = None,
    subscribers_to: Optional[int] = None,
    price_from: Optional[int] = None,
    price_to: Optional[int] = None,
    income_from: Optional[int] = None,
    income_to: Optional[int] = None,
    monetization: bool = False,
    sort_created_at: Optional[int] = None,
    sort_price: Optional[int] = None,
    sort_subscribers: Optional[int] = None,
    sort_income: Optional[int] = None,
    keywords: Optional[str] = None,
) -> str:
    query_items: List[tuple[str, str]] = []

    if keywords:
        query_items.append(("keywords", keywords))

    if topics:
        for t in topics:
            query_items.append(("theme[]", str(int(t))))

    if subscribers_from is not None:
        query_items.append(("subscribe_from", str(subscribers_from)))
    if subscribers_to is not None:
        query_items.append(("subscribe_to", str(subscribers_to)))

    if price_from is not None:
        query_items.append(("price_from", str(price_from)))
    if price_to is not None:
        query_items.append(("price_to", str(price_to)))

    if income_from is not None:
        query_items.append(("gain_from", str(income_from)))
    if income_to is not None:
        query_items.append(("gain_to", str(income_to)))

    if monetization:
        query_items.append(("monetization", "1"))

    if sort_created_at is not None:
        query_items.append(("created_at", str(int(sort_created_at))))
    if sort_price is not None:
        query_items.append(("order_price", str(int(sort_price))))
    if sort_subscribers is not None:
        query_items.append(("order_subscribers", str(int(sort_subscribers))))
    if sort_income is not None:
        query_items.append(("order_gain", str(int(sort_income))))

    query_items.append(("filter", "1"))

    query = urllib.parse.urlencode(query_items, doseq=True)
    return f"{LIST_URL}?{query}" if query else LIST_URL


def _clean_number_text(txt: str) -> Optional[int]:
    if not txt:
        return None
    cleaned = re.sub(r"[^\d]", "", txt)
    if cleaned == "":
        return None
    try:
        return int(cleaned)
    except Exception:
        return None


def _extract_first_int(pattern: str, text: str, flags: int = re.I) -> Optional[int]:
    m = re.search(pattern, text, flags)
    if m:
        return _clean_number_text(m.group(1))
    return None


def scrape_list_page(url: str) -> List[Dict[str, Any]]:
    s = _session()
    resp = s.get(url, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    cards = soup.select("div.posts div.post")
    items: List[Dict[str, Any]] = []

    for node in cards:
        a = node.select_one(".post__content .post__title a[href]")
        title = a.get_text(strip=True) if a else None
        href = urllib.parse.urljoin(BASE_URL, a["href"]) if a and a.has_attr("href") else None

        source_id = None
        if href:
            m = re.search(r"/group/(\d+)", href)
            if m:
                source_id = m.group(1)
        if not source_id:
            btn = node.select_one(".post__content form button[data-id]")
            if btn and btn.has_attr("data-id"):
                source_id = btn["data-id"]

        topic = None
        topic_el = node.select_one(".post__type")
        if topic_el:
            topic = topic_el.get_text(strip=True) or None

        price = None
        price_el = node.select_one(".post__price")
        if price_el:
            price = _clean_number_text(price_el.get_text(" ", strip=True))

        subscribers = None
        income_month = None
        data_blob = " ".join(x.get_text(" ", strip=True) for x in node.select(".post__data p"))
        if data_blob:
            subs = _extract_first_int(r"([\d\ \,\.]+)\s*(subs|subscribers?)", data_blob)
            if subs is None:
                subs = _extract_first_int(r"Subscribers?\s*[:\-]?\s*([\d\ \,\.]+)", data_blob)
            subscribers = subs

            inc = _extract_first_int(r"\$\s*([\d\ \,\.]+)\s*(/|\s*per\s*)\s*month", data_blob)
            if inc is None:
                inc = _extract_first_int(r"Income\s*[:\-]?\s*\$([\d\ \,\.]+)", data_blob)
            income_month = inc

        items.append({
            "title": title or "Unknown",
            "url": href or LIST_URL,
            "topic": topic,
            "subscribers": subscribers,
            "price_usd": price,
            "income_usd_month": income_month,
            "source_id": source_id or href,
        })

    return items


def scrape_all_pages(url: str, max_pages: int = DEFAULT_MAX_PAGES) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for page in range(1, max_pages + 1):
        page_url = url
        if page > 1:
            sep = "&" if "?" in url else "?"
            page_url = f"{url}{sep}page={page}"
        try:
            items = scrape_list_page(page_url)
        except Exception:
            break
        if not items:
            break
        results.extend(items)
    return results


def enforce_watch_filters(item: Dict[str, Any], *,
                          topics: Optional[Iterable[int]] = None,
                          subs_from: Optional[int] = None,
                          subs_to: Optional[int] = None,
                          price_from: Optional[int] = None,
                          price_to: Optional[int] = None,
                          income_from: Optional[int] = None,
                          income_to: Optional[int] = None,
                          monetization: bool = False) -> bool:
    if topics:
        valid_names = {TOPIC_MAP.get(int(t)) for t in topics if int(t) in TOPIC_MAP}
        if valid_names and item.get("topic") and item["topic"] not in valid_names:
            return False

    subs = item.get("subscribers")
    if subs_from is not None:
        if subs is None or subs < subs_from:
            return False
    if subs_to is not None:
        if subs is None or subs > subs_to:
            return False

    price = item.get("price_usd")
    if price_from is not None:
        if price is None or price < price_from:
            return False
    if price_to is not None:
        if price is None or price > price_to:
            return False

    inc = item.get("income_usd_month")
    if income_from is not None:
        if inc is None or inc < income_from:
            return False
    if income_to is not None:
        if inc is None or inc > income_to:
            return False

    if monetization:
        pass

    return True
