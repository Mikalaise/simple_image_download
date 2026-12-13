from pathlib import Path
from setuptools import setup, find_packages

README = (Path(__file__).parent / "README.md").read_text(encoding="utf-8")

setup(
    name="simple_image_download",
    version="0.5.1",
    description="Search and download images by topic",
    long_description=README,
    long_description_content_type="text/markdown",
    license="MIT",
    packages=find_packages(exclude=("tests",)),
    python_requires=">=3.8",
    install_requires=["requests>=2.28"],
    author="Jakub Dobies and contributors",
    url="https://github.com/Mikalaise/simple_image_download",
    keywords=["image search", "image downloader", "education"],
)
