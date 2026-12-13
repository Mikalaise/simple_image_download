# Simple Image Download

A small Python library for searching Bing Images and downloading image files into topic-named folders.

## Requirements

- Python 3.8 or newer
- `requests`

## Installation

Install from this repository:

```bash
python -m pip install .
```

Or install the dependency directly when working from a source checkout:

```bash
python -m pip install requests
```

## Quick start

```python
from simple_image_download import Downloader

downloader = Downloader()
downloader.directory = "learning_images"

# A multi-word topic is treated as one search phrase.
saved_files = downloader.download("human digestive system", limit=5, verbose=True)
print(saved_files)
```

Search several topics in one call:

```python
downloader.download(
    ["human digestive system", "plant cell structure"],
    limit=5,
    verbose=True,
)
```

Or use comma-separated phrases:

```python
downloader.download("human digestive system, plant cell structure", limit=5)
```

## Search first, download later

```python
results = downloader.search_urls("parts of a flower", limit=10)
print(downloader.get_urls())

# Download all results currently held in this Downloader's cache.
saved_files = downloader.download(download_cache=True)

# Clear the cache when finished.
downloader.flush_cache()
```

## Choose image extensions

```python
downloader = Downloader(extensions=[".jpg", ".png", ".webp"])
# Or later:
downloader.extensions = ".jpg"
```

Supported formats include JPEG, PNG, GIF, WebP, BMP and TIFF when the image host supplies a recognizable content type or URL extension.

## Output folders

Files are saved under the configured directory, grouped by search phrase:

```text
learning_images/
  human_digestive_system/
    human_digestive_system_a1b2c3d4.jpg
  plant_cell_structure/
    plant_cell_structure_0123abcd.png
```

## API

### `Downloader(extensions=None, timeout=20, session=None)`

Create a downloader. `extensions` controls which image formats are saved. `timeout` is the HTTP timeout in seconds. `session` can be supplied for testing or custom HTTP configuration.

### `search_urls(keywords, limit=1, verbose=False, cache=True, timer=None)`

Search for up to `limit` image URLs per phrase. `keywords` may be a phrase, a comma-separated string of phrases, or a list/tuple of phrases. Returns a dictionary in the form:

```python
{"filename.jpg": ["/output/topic", "https://image-host/image.jpg"]}
```

`timer` remains accepted for compatibility with the older API and is ignored.

### `download(keywords=None, limit=1, verbose=False, cache=True, download_cache=False, timer=None)`

Search and download images, returning a list of saved file paths. Set `download_cache=True` to download the results already stored in the instance cache.

### Other properties and methods

- `directory`: base output directory. Defaults to `simple_images`.
- `extensions`: allowed file extensions.
- `cached_urls`: cached search results.
- `get_urls()`: return URLs in the cache.
- `flush_cache()`: clear the cache.
- `generate_dir(name)`: create and return a topic folder.

## Notes

- Image search providers may change their page markup or limit automated requests. If a provider blocks a request, the search will raise a `requests` error rather than silently returning misleading results.
- Only use this tool with websites and networks you are permitted to access. Respect applicable site terms and content requirements.

## Tests

Run the test suite from the repository root:

```bash
python -m unittest discover -s tests -v
```

## License

MIT. See `LICENSE.txt`.
