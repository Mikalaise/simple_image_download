import unittest
from unittest.mock import Mock, patch
from pathlib import Path
import tempfile

from simple_image_download.simple_image_download import (
    Downloader, generate_search_url, parse_bing_image_results
)


class SearchParsingTests(unittest.TestCase):
    def test_keeps_multiword_phrase_as_one_search(self):
        self.assertEqual(generate_search_url("human digestive system"), ["human digestive system"])

    def test_accepts_multiple_queries_as_list(self):
        self.assertEqual(generate_search_url(["human digestive system", "plant cells"]),
                         ["human digestive system", "plant cells"])

    def test_splits_comma_separated_queries_not_words(self):
        self.assertEqual(generate_search_url("human digestive system, plant cells"),
                         ["human digestive system", "plant cells"])

    def test_parses_bing_image_metadata(self):
        html = '<a class="iusc" m=\'{"murl":"https://example.com/image.jpg","t":"Example"}\'></a>'
        self.assertEqual(parse_bing_image_results(html), ["https://example.com/image.jpg"])


class DownloaderTests(unittest.TestCase):
    def test_flush_cache_keeps_cache_as_dictionary(self):
        downloader = Downloader()
        downloader._cached_urls = {"one.jpg": ["folder", "https://example.com/one.jpg"]}
        downloader.flush_cache()
        self.assertEqual(downloader.cached_urls, {})
        self.assertEqual(downloader.get_urls(), [])

    def test_extension_setter_accepts_single_extension(self):
        downloader = Downloader()
        downloader.extensions = ".jpg"
        self.assertEqual(downloader.extensions, {".jpg"})

    def test_generate_dir_creates_nested_output_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            downloader = Downloader()
            downloader.directory = str(Path(tmp) / "images")
            folder = downloader.generate_dir("human digestive system")
            self.assertTrue(Path(folder).is_dir())
            self.assertTrue(folder.endswith("human_digestive_system"))

    def test_download_cache_saves_image_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample.jpg"
            downloader = Downloader()
            downloader._cached_urls = {"sample.jpg": [tmp, "https://example.com/sample.jpg"]}
            fake_response = Mock()
            fake_response.content = b"\\xff\\xd8\\xffimage"
            fake_response.headers = {"Content-Type": "image/jpeg"}
            with patch.object(downloader, "_fetch_image", return_value=fake_response):
                saved = downloader.download(download_cache=True)
            self.assertEqual(saved, [str(target)])
            self.assertEqual(target.read_bytes(), b"\\xff\\xd8\\xffimage")

    def test_search_results_are_cached_when_requested(self):
        with tempfile.TemporaryDirectory() as tmp:
            downloader = Downloader()
            downloader.directory = tmp
            with patch.object(downloader, "_search_query", return_value=[
                "https://example.com/picture.jpg"
            ]):
                results = downloader.search_urls("human digestive system", limit=1)
            self.assertEqual(len(results), 1)
            self.assertEqual(downloader.cached_urls, results)


    def test_fetch_accepts_jpeg_bytes_when_content_type_is_missing(self):
        downloader = Downloader()
        fake_response = Mock()
        fake_response.headers = {"Content-Type": "application/octet-stream"}
        fake_response.content = bytes([255, 216, 255, 0])
        fake_response.raise_for_status.return_value = None
        with patch.object(downloader.session, "get", return_value=fake_response):
            result = downloader._fetch_image("https://example.com/photo")
        self.assertIs(result, fake_response)

    def test_filename_extension_uses_content_type(self):
        self.assertEqual(Downloader.extension_from_content_type("image/jpeg"), ".jpg")
        self.assertEqual(Downloader.extension_from_content_type("image/webp"), ".webp")


if __name__ == "__main__":
    unittest.main()
