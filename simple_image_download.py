"""Simple image search and downloader.

Searches Bing Images for image URLs and downloads the resulting files.
The public Downloader API retains the original project's basic workflow.
"""
from __future__ import annotations

import html
import json
import mimetypes
import os
import re
import uuid
from pathlib import Path
from urllib.parse import quote, urlparse

import requests


SEARCH_URL = "https://www.bing.com/images/search"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}
DEFAULT_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tiff"}


def generate_search_url(keywords):
    """Return search phrases, preserving spaces inside each phrase.

    A string may contain comma-separated search phrases. A list/tuple may
    also be supplied to search several phrases independently.
    """
    if isinstance(keywords, str):
        terms = keywords.split(",")
    elif isinstance(keywords, (list, tuple, set)):
        terms = list(keywords)
    else:
        raise TypeError("keywords must be a string or a list of strings")

    cleaned = [str(term).strip() for term in terms if str(term).strip()]
    if not cleaned:
        raise ValueError("At least one non-empty search phrase is required")
    return cleaned


def generate_urls(search):
    """Build Bing Images search URLs for one or more search phrases."""
    return [f"{SEARCH_URL}?q={quote(str(term))}&form=HDRSC2" for term in search]


def parse_bing_image_results(page):
    """Extract original image URLs from Bing's image-result metadata."""
    found = []
    # Bing embeds JSON metadata in the HTML `m` attribute of `iusc` elements.
    for raw in re.findall(r"""\bm=['"]([^'"]+)['"]""", page, flags=re.IGNORECASE):
        try:
            metadata = json.loads(html.unescape(raw))
        except (json.JSONDecodeError, TypeError):
            continue
        image_url = metadata.get("murl")
        if isinstance(image_url, str) and image_url.startswith(("http://", "https://")):
            found.append(image_url)

    # Some response variants use a JSON-escaped murl field outside the
    # attribute pattern. This fallback keeps parsing tolerant of markup changes.
    if not found:
        for raw in re.findall(r'"murl"\s*:\s*"([^"]+)"', page):
            try:
                image_url = json.loads('"' + raw + '"')
            except json.JSONDecodeError:
                continue
            if image_url.startswith(("http://", "https://")):
                found.append(image_url)

    # Preserve order while removing duplicates.
    return list(dict.fromkeys(found))


class Downloader:
    """Search for images and download them into topic-named folders."""

    def __init__(self, extensions=None, timeout=20, session=None):
        self._extensions = self._normalise_extensions(
            extensions if extensions is not None else DEFAULT_EXTENSIONS
        )
        self._directory = "simple_images"
        self.get_dirs = set()
        self._cached_urls = {}
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.headers.update(HEADERS)

    @staticmethod
    def _normalise_extensions(value):
        if isinstance(value, str):
            values = [value]
        else:
            values = list(value)
        return {
            ext.lower() if str(ext).startswith(".") else "." + str(ext).lower()
            for ext in values
        }

    @property
    def directory(self):
        return self._directory

    @directory.setter
    def directory(self, value):
        self._directory = os.fspath(value)

    @property
    def cached_urls(self):
        return self._cached_urls

    @property
    def extensions(self):
        return self._extensions

    @extensions.setter
    def extensions(self, value):
        self._extensions = self._normalise_extensions(value)

    def get_urls(self):
        """Return the image URLs currently held in the cache."""
        return [item[1] for item in self._cached_urls.values()]

    def _safe_folder_name(self, name):
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", str(name)).strip("._")
        return safe or "images"

    def generate_dir(self, dir_name):
        folder = self._safe_folder_name(dir_name)
        path = Path(self._directory) / folder
        path.mkdir(parents=True, exist_ok=True)
        self.get_dirs.add(folder)
        return str(path)

    def _search_query(self, query, limit):
        response = self.session.get(
            SEARCH_URL,
            params={"q": query, "form": "HDRSC2"},
            timeout=self.timeout,
        )
        response.raise_for_status()
        urls = parse_bing_image_results(response.text)
        return urls[:limit]

    @staticmethod
    def extension_from_content_type(content_type):
        mime_type = (content_type or "").split(";", 1)[0].strip().lower()
        if mime_type == "image/jpeg":
            return ".jpg"
        extension = mimetypes.guess_extension(mime_type) if mime_type else None
        return extension if extension and extension.lower() in DEFAULT_EXTENSIONS else None

    @staticmethod
    def _extension_from_url(url):
        suffix = Path(urlparse(url).path).suffix.lower()
        return suffix if suffix in DEFAULT_EXTENSIONS else None

    def _fetch_image(self, url):
        response = self.session.get(url, timeout=self.timeout, stream=False)
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "")
        if not content_type.lower().startswith("image/"):
            # Some hosts omit the MIME type. Accept recognizable image bytes.
            data = response.content
            if not (
                data.startswith(b"\xff\xd8\xff")
                or data.startswith(b"\x89PNG\r\n\x1a\n")
                or data.startswith((b"GIF87a", b"GIF89a"))
                or data.startswith(b"RIFF") and data[8:12] == b"WEBP"
            ):
                raise ValueError(f"URL did not return an image: {url}")
        return response

    def search_urls(self, keywords, limit=1, verbose=False, cache=True, timer=None):
        """Search for up to ``limit`` images per search phrase.

        ``timer`` is retained for compatibility with the old API but is no
        longer needed because the search is a single HTTP request per phrase.
        """
        if not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be a positive integer")

        results = {}
        for phrase in generate_search_url(keywords):
            folder = self.generate_dir(phrase)
            for image_url in self._search_query(phrase, limit):
                extension = self._extension_from_url(image_url) or ".jpg"
                filename = f"{self._safe_folder_name(phrase)}_{uuid.uuid4().hex[:8]}{extension}"
                results[filename] = [folder, image_url]
                if verbose:
                    print(f"Found: {image_url}")

        if cache:
            self._cached_urls = results
        if not results:
            print("No pictures found for the supplied search phrase(s).")
        return results

    def download(self, keywords=None, limit=1, verbose=False, cache=True,
                 download_cache=False, timer=None):
        """Search and download images, or download the current cache.

        Returns a list of successfully saved file paths.
        """
        if download_cache:
            content = dict(self._cached_urls)
        else:
            if keywords is None:
                raise ValueError("keywords are required unless download_cache=True")
            content = self.search_urls(keywords, limit, verbose, cache, timer)

        saved = []
        for filename, (folder, url) in content.items():
            try:
                response = self._fetch_image(url)
                extension = self.extension_from_content_type(
                    response.headers.get("Content-Type", "")
                ) or self._extension_from_url(url) or Path(filename).suffix or ".jpg"
                if self._extensions and extension.lower() not in self._extensions:
                    if verbose:
                        print(f"Skipped unsupported image type: {url}")
                    continue
                stem = Path(filename).stem
                final_path = Path(folder) / (stem + extension)
                final_path.parent.mkdir(parents=True, exist_ok=True)
                final_path.write_bytes(response.content)
                saved.append(str(final_path))
                if verbose:
                    print(f"Downloaded: {final_path}")
            except (requests.RequestException, OSError, ValueError) as error:
                if verbose:
                    print(f"Could not download {url}: {error}")
        return saved

    def flush_cache(self):
        """Clear cached search results without changing the cache's type."""
        self._cached_urls = {}
