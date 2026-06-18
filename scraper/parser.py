"""HTML parsing logic for movie listing pages."""

import logging
import re
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup, Tag

logger = logging.getLogger(__name__)

YEAR_PATTERN = re.compile(r"\b(18\d{2}|19\d{2}|20\d{2})\b")
SLUG_YEAR_PATTERN = re.compile(r"-(\d{4})$")
METACRITIC_MOVIE_PATH = re.compile(r"^/(?:film|movie)/[a-z0-9-]+/?$")


@dataclass(frozen=True)
class ParsedMovie:
    """Structured movie data extracted from HTML."""

    title: str
    thumbnail_url: str | None
    genres: str
    release_year: int | None
    source_url: str


def _extract_year(text: str) -> int | None:
    """Extract a four-digit release year from text."""
    match = YEAR_PATTERN.search(text)
    if match:
        return int(match.group(1))
    return None


def _extract_year_from_slug(slug: str) -> int | None:
    """Extract release year from a URL slug suffix like `citizen-kane-1941`."""
    match = SLUG_YEAR_PATTERN.search(slug)
    if match:
        return int(match.group(1))
    return None


def _extract_genres(element: Tag) -> str:
    """Extract genre text from a movie card element."""
    genre_elem = element.select_one(".mc-gen.genre, .genre, .mc-gen")
    if genre_elem:
        return genre_elem.get_text(strip=True)

    text = element.get_text(" ", strip=True)
    if "|" in text:
        parts = text.split("|")
        if len(parts) >= 2:
            return parts[1].strip()
    return ""


def _extract_thumbnail(element: Tag, base_url: str) -> str | None:
    """Extract thumbnail URL from img tags within a movie card."""
    img = element.select_one("img[src], img[data-src]")
    if img:
        src = img.get("data-src") or img.get("src")
        if src and not src.startswith("data:"):
            return urljoin(base_url, src)
    return None


def _extract_title_and_url(element: Tag, base_url: str) -> tuple[str, str] | None:
    """Extract movie title and detail page URL."""
    link = element.select_one("a[href*='/film'], a[href*='/movie/']")
    if link and link.get("href"):
        title = link.get_text(strip=True) or link.get("title", "").strip()
        if not title:
            title = (link.get("aria-label") or "").strip()
        if title:
            return title, urljoin(base_url, link["href"])

    title_elem = element.select_one(".mc-title, .title, h3, h4")
    if title_elem:
        title = title_elem.get_text(strip=True)
        nested_link = title_elem.find("a", href=True)
        if nested_link:
            return title, urljoin(base_url, nested_link["href"])
        if title:
            return title, urljoin(base_url, "#")
    return None


def parse_movie_card(element: Tag, base_url: str) -> ParsedMovie | None:
    """Parse a single movie card element into structured data."""
    try:
        title_url = _extract_title_and_url(element, base_url)
        if not title_url:
            return None

        title, source_url = title_url
        if not title or source_url.endswith("#"):
            return None

        release_year = _extract_year(element.get_text(" ", strip=True))
        genres = _extract_genres(element)
        thumbnail_url = _extract_thumbnail(element, base_url)

        return ParsedMovie(
            title=title,
            thumbnail_url=thumbnail_url,
            genres=genres,
            release_year=release_year,
            source_url=source_url,
        )
    except Exception as exc:
        logger.warning("Failed to parse movie card: %s", exc)
        return None


def parse_metacritic_listing(html: str, base_url: str) -> list[ParsedMovie]:
    """Parse Metacritic browse pages using movie detail links."""
    soup = BeautifulSoup(html, "html.parser")
    site_root = f"{urlparse(base_url).scheme}://{urlparse(base_url).netloc}"
    movies: list[ParsedMovie] = []
    seen_urls: set[str] = set()

    for link in soup.find_all("a", href=True):
        href = link["href"]
        if not METACRITIC_MOVIE_PATH.match(href):
            continue

        title = (link.get_text(" ", strip=True) or link.get("title", "") or link.get("aria-label", "")).strip()
        if not title or len(title) < 2:
            continue

        source_url = urljoin(site_root, href)
        if source_url in seen_urls:
            continue

        slug = href.strip("/").split("/")[-1]
        release_year = _extract_year_from_slug(slug)
        parent = link.find_parent(["div", "li", "article"]) or link
        thumbnail_url = _extract_thumbnail(parent, site_root)

        seen_urls.add(source_url)
        movies.append(
            ParsedMovie(
                title=title,
                thumbnail_url=thumbnail_url,
                genres="",
                release_year=release_year,
                source_url=source_url,
            )
        )

    logger.info("Parsed %d unique movies from Metacritic listing", len(movies))
    return movies


def parse_filmaffinity_listing(html: str, base_url: str) -> list[ParsedMovie]:
    """Parse FilmAffinity listing pages using movie card selectors."""
    soup = BeautifulSoup(html, "html.parser")
    movies: list[ParsedMovie] = []
    seen_urls: set[str] = set()

    selectors = [
        "div.mc-item",
        "li.mitem",
        "div.item",
        "div.movie-card",
        "article",
    ]

    cards: list[Tag] = []
    for selector in selectors:
        found = soup.select(selector)
        if found:
            cards = found
            logger.debug("Using selector '%s' — found %d cards", selector, len(found))
            break

    if not cards:
        cards = [
            link.parent
            for link in soup.select("a[href*='/film']")
            if link.parent and isinstance(link.parent, Tag)
        ]

    for card in cards:
        if not isinstance(card, Tag):
            continue
        parsed = parse_movie_card(card, base_url)
        if parsed and parsed.source_url not in seen_urls:
            seen_urls.add(parsed.source_url)
            movies.append(parsed)

    logger.info("Parsed %d unique movies from FilmAffinity listing", len(movies))
    return movies


def parse_listing_page(html: str, base_url: str) -> list[ParsedMovie]:
    """Parse a movie listing page and return all extractable movies."""
    hostname = urlparse(base_url).netloc.lower()

    if "metacritic.com" in hostname:
        return parse_metacritic_listing(html, base_url)
    if "filmaffinity.com" in hostname:
        return parse_filmaffinity_listing(html, base_url)

    logger.warning("Unknown listing host '%s', using generic card parser", hostname)
    return parse_filmaffinity_listing(html, base_url)
