"""Unit tests for nlweb-sitemap-llms-txt-compiler."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from nlweb_sitemap_llms_txt_compiler import (
    NlwebCompileError,
    SiteMetadata,
    compile_discovery_bundle,
    parse_sitemap_xml,
)
from nlweb_sitemap_llms_txt_compiler.cli import main as cli_main


class TestNlwebSitemapLlmsTxtCompiler(unittest.TestCase):
    def test_parse_sitemap_and_compile_llms_txt(self) -> None:
        xml = """<?xml version="1.0" encoding="UTF-8"?>
        <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>https://site.org/guides/intro</loc><priority>0.9</priority></url>
          <url><loc>https://site.org/guides/faq</loc><priority>0.6</priority></url>
        </urlset>"""
        entries = parse_sitemap_xml(xml)
        self.assertEqual(len(entries), 2)
        bundle = compile_discovery_bundle(
            SiteMetadata("Site Docs", "Official docs", "https://site.org"),
            sitemap_xml=xml,
        )
        self.assertIn("# Site Docs", bundle.llms_txt)
        self.assertIn("## Guides", bundle.llms_txt)
        self.assertEqual(bundle.nlweb_manifest["ask_endpoint"], "https://site.org/ask")

    def test_deduplicates_by_highest_priority_and_merges_sources(self) -> None:
        xml = """<urlset><url><loc>https://site.org/api/items</loc><priority>0.3</priority></url></urlset>"""
        schema = [{"@type": "Product", "name": "Items API", "url": "https://site.org/api/items", "description": "Rich desc"}]
        oas = {"paths": {"/v1/orders": {"get": {"operationId": "listOrders", "summary": "List orders"}}}}
        bundle = compile_discovery_bundle(
            SiteMetadata("Shop", "Catalog", "https://site.org"),
            sitemap_xml=xml,
            openapi_spec=oas,
            schema_org_items=schema,
        )
        self.assertEqual(len(bundle.entries), 2)
        by_url = {e.url: e for e in bundle.entries}
        self.assertEqual(by_url["https://site.org/api/items"].source, "schema_org")
        self.assertIn("Product", bundle.nlweb_manifest["supported_schema_types"])

    def test_enforces_token_budget(self) -> None:
        urls = "".join(f"<url><loc>https://site.org/page-{i}</loc><priority>0.5</priority></url>" for i in range(40))
        xml = f"<urlset>{urls}</urlset>"
        bundle = compile_discovery_bundle(
            SiteMetadata("BudgetSite", "Summary", "https://site.org", token_budget=80),
            sitemap_xml=xml,
        )
        self.assertGreater(bundle.truncated_count, 0)
        self.assertLessEqual(bundle.estimated_tokens, 95)

    def test_rejects_bad_xml_or_empty_sources(self) -> None:
        with self.assertRaises(NlwebCompileError):
            parse_sitemap_xml("<urlset><broken>")
        with self.assertRaises(NlwebCompileError):
            compile_discovery_bundle(SiteMetadata("X", "Y", "https://x.org"))

    def test_sitemapindex_and_missing_metadata_error(self) -> None:
        idx_xml = """<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <sitemap><loc>https://site.org/sitemap-docs.xml</loc></sitemap>
        </sitemapindex>"""
        entries = parse_sitemap_xml(idx_xml)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].section, "Sub-Sitemaps")
        with self.assertRaises(NlwebCompileError):
            compile_discovery_bundle(SiteMetadata("", "Summary", "https://site.org"), sitemap_xml=idx_xml)

    def test_cli_demo_and_input(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["--demo", "--format", "llms"])
        self.assertEqual(rc, 0)
        self.assertIn("# Acme Developer Portal", buf.getvalue())

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "nlweb.json"
            p.write_text(json.dumps({
                "site_name": "Mini",
                "summary": "Tiny site",
                "base_url": "https://mini.dev",
                "schema_org_items": [{"@type": "Article", "name": "Hello", "url": "/hello"}],
            }), encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                rc2 = cli_main(["--input", str(p)])
            self.assertEqual(rc2, 0)
            self.assertEqual(json.loads(out.getvalue())["nlweb_manifest"]["entry_count"], 1)
