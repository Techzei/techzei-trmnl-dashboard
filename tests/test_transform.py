import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch, MagicMock
from zipfile import ZipFile

import requests

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("transform", ROOT / "plugin/transform.py")
transform = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transform)


def feed(content="<p>First paragraph.</p><p>Second paragraph.</p>", count=8,
         description="<p>Summary fallback.</p>", title="Phone &amp; laptop", link="https://techzei.com/story/?a=1&amp;b=2"):
    entries = []
    for n in range(count):
        entries.append(f"""<item><title>{title} {n}</title><link>{link}</link>
          <pubDate>Wed, 30 Dec 2026 07:41:00 +0000</pubDate>
          <content:encoded><![CDATA[{content}]]></content:encoded>
          <description><![CDATA[{description}]]></description>
          <unused>{'x' * 50_000}</unused></item>""")
    return ('<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>' +
            ''.join(entries) + '</channel></rss>').encode()


class TransformTests(unittest.TestCase):
    def test_large_feed_becomes_small_object_with_content_and_exact_links(self):
        raw = feed()
        self.assertGreater(len(raw), 382_300)
        result = transform.parse_feed(raw)
        self.assertEqual(set(result), {"items"})
        self.assertEqual(len(result["items"]), 5)
        lead = result["items"][0]
        self.assertEqual(lead["title"], "Phone & laptop 0")
        self.assertEqual(lead["link"], "https://techzei.com/story/?a=1&b=2")
        self.assertEqual(lead["paragraphs"], ["First paragraph.", "Second paragraph."])
        self.assertEqual(set(result["items"][1]), {"title", "link", "pubDate"})
        self.assertLess(len(json.dumps(result).encode()), 2000)

    def test_wordpress_html_entities_inline_text_and_hidden_blocks(self):
        result = transform.parse_feed(feed(content='''<style>.bad {display:none}</style>
          <script>ignore me</script><figure><p>Caption</p></figure>
          <p>Costs &#8377;99 &amp; includes <strong>two</strong> cables.<br>Next line.</p>
          <p>It&#8217;s good.</p><table><tr><td><p>Table cell</p></td></tr></table>'''))
        self.assertEqual(result["items"][0]["paragraphs"], ["Costs Rs 99 & includes two cables. Next line.", "It’s good."])

    def test_missing_content_uses_description(self):
        self.assertEqual(transform.parse_feed(feed(content=""))["items"][0]["paragraphs"], ["Summary fallback."])
        self.assertEqual(transform.parse_feed(feed(content="", description="Plain text."))["items"][0]["paragraphs"], ["Plain text."])

    def test_visible_text_limits_and_unicode_result_budget(self):
        result = transform.parse_feed(feed(content=f'<p>{"😀" * 10_000}</p><p>{"文" * 10_000}</p>',
                                           title="文" * 2000, count=5))
        self.assertEqual([len(p) for p in result["items"][0]["paragraphs"]], [280, 185])
        self.assertLess(len(json.dumps(result).encode()), 90_000)

    def test_invalid_empty_or_unsafe_feed_fails_instead_of_blank_success(self):
        for raw in (b"<html>error</html>", b"not xml", feed(count=0),
                    feed(link="javascript:bad"), feed(link="https://techzei.com/" + "x" * 2048),
                    b'<!DOCTYPE rss [<!ENTITY x "bad">]><rss><channel/></rss>',
                    b"x" * (transform.MAX_FEED_BYTES + 1)):
            with self.subTest(raw_prefix=raw[:30]), self.assertRaises(Exception):
                transform.parse_feed(raw)

    @patch.object(transform.requests, "get")
    def test_run_fetches_in_serverless_and_never_returns_input(self, get):
        response = MagicMock()
        response.iter_content.return_value = [feed()]
        get.return_value.__enter__.return_value = response
        result = transform.run({"huge": "x" * 400_000, "trmnl": {"previous_merge_variables": {"old": "data"}}})
        self.assertEqual(set(result), {"items"})
        self.assertEqual(get.call_args.args, (transform.FEED_URL,))
        self.assertEqual(get.call_args.kwargs["timeout"], (1, 2))
        self.assertIn("Techzei-TRMNL", get.call_args.kwargs["headers"]["User-Agent"])
        response.raise_for_status.assert_called_once()

    @patch.object(transform.requests, "get", side_effect=requests.Timeout("timeout"))
    def test_network_error_propagates(self, get):
        with self.assertRaises(requests.Timeout):
            transform.run({})

    def test_zip_contains_serverless_settings_and_exact_layout_sources(self):
        with ZipFile(ROOT / "techzei-trmnl-dashboard.zip") as archive:
            expected = {"settings.yml", "transform.py", "full.liquid", "half_horizontal.liquid", "half_vertical.liquid", "quadrant.liquid"}
            self.assertEqual(set(archive.namelist()), expected)
            self.assertIsNone(archive.testzip())
            for name in expected:
                self.assertEqual(archive.read(name), (ROOT / "plugin" / name).read_bytes())
            settings = archive.read("settings.yml").decode()
            self.assertIn("polling_url: ''", settings)
            self.assertIn("refresh_interval: 60", settings)
            self.assertIn("serverless_language: python", settings)


if __name__ == "__main__":
    unittest.main()
