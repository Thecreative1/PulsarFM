"""Every product link to Amazon on the published pages must be attributed and measured. Reads the built HTML."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
PRODUCT = re.compile(r"https://www\.amazon\.es/dp/[A-Z0-9]{10}/\?tag=([a-z0-9-]+)")


class AmazonLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        host = urlsplit(attrs.get("href") or "").hostname or ""
        if tag == "a" and ("amazon." in host or host.startswith("amzn.")) and "/gp/help/" not in attrs["href"]:
            self.links.append(attrs)


class PublishedAmazonLinks(unittest.TestCase):
    def test_every_link_has_the_market_tag_and_the_click_data(self):
        total = 0
        for url in re.findall(r"<loc>https://pulsarfm\.eu(.*?)</loc>", (ROOT / "sitemap.xml").read_text(encoding="utf-8")):
            parser = AmazonLinks()
            parser.feed((ROOT / (url.lstrip("/") + ("index.html" if url.endswith("/") else ""))).read_text(encoding="utf-8"))
            expected = "pulsarfmes-21" if url.startswith("/es/") else "pulsarfm-21"
            for link in parser.links:
                with self.subTest(page=url, href=link["href"]):
                    match = PRODUCT.fullmatch(link["href"])
                    self.assertTrue(match, "not a plain tagged product link")
                    self.assertEqual(match[1], expected)
                    self.assertEqual(link.get("data-tracking-id"), expected)
                    for name in ("data-affiliate-link", "data-product-name", "data-position"):
                        self.assertIn(name, link)
                    self.assertIn("sponsored", link["rel"])
            total += len(parser.links)
        self.assertGreater(total, 400)


if __name__ == "__main__":
    unittest.main()
