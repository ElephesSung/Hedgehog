from __future__ import annotations
import gzip
import io
import xml.etree.ElementTree as ET
from typing import Iterable

def parse_sitemap_urls(xml_gz_bytes: bytes) -> list[str]:
    with gzip.GzipFile(fileobj=io.BytesIO(xml_gz_bytes)) as gz:
        xml_bytes = gz.read()
    root = ET.fromstring(xml_bytes)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = []
    for url_el in root.findall("sm:url", ns):
        loc = url_el.find("sm:loc", ns)
        if loc is not None and loc.text:
            urls.append(loc.text.strip())
    return urls

def filter_project_urls(urls: Iterable[str]) -> list[str]:
    return [u for u in urls if "/phds/project/" in u]