from simple_image_download import Downloader

downloader = Downloader()
downloader.directory = "learning_images"

# Search and download up to five pictures for a multi-word topic.
saved = downloader.download("human digestive system", limit=5, verbose=True)
print("Saved files:", saved)

# Search multiple topics in one run.
saved = downloader.download(
    ["parts of a flower", "plant cell structure"],
    limit=3,
    verbose=True,
)
print("Saved files:", saved)
