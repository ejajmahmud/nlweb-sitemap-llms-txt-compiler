"""CLI entrypoint for nlweb-sitemap-llms-txt-compiler."""
import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from .core import NlwebCompileError, SiteMetadata, compile_discovery_bundle


DEMO_SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://acme.dev/docs/getting-started</loc><priority>0.95</priority></url>
  <url><loc>https://acme.dev/docs/authentication</loc><priority>0.85</priority></url>
</urlset>"""

DEMO_OPENAPI = {
    "paths": {
        "/v1/search": {"get": {"operationId": "searchCatalog", "summary": "Search products and guides"}},
    }
}

DEMO_SCHEMA = [
    {"@type": "SoftwareApplication", "name": "Acme CLI", "url": "/cli", "description": "Developer CLI toolkit"}
]


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="nlweb-sitemap-llms-txt-compiler", description="Compile llms.txt and NLWeb manifests.")
    parser.add_argument("--demo", action="store_true", help="Run built-in sitemap + OpenAPI + Schema.org demo")
    parser.add_argument("--input", type=str, help="Path to JSON bundle {site_name, summary, base_url, sitemap_xml, openapi_spec, schema_org_items}")
    parser.add_argument("--format", choices=("json", "llms"), default="json", help="Output full JSON bundle or raw llms.txt")
    args = parser.parse_args(argv)

    if args.demo:
        bundle = compile_discovery_bundle(
            SiteMetadata(site_name="Acme Developer Portal", summary="Docs, APIs, and NLWeb catalog.", base_url="https://acme.dev"),
            sitemap_xml=DEMO_SITEMAP,
            openapi_spec=DEMO_OPENAPI,
            schema_org_items=DEMO_SCHEMA,
        )
        print(bundle.llms_txt if args.format == "llms" else json.dumps({"demo": True, "bundle": bundle.to_dict()}, indent=2))
        return 0

    if not args.input:
        parser.error("Provide --input <file.json> or --demo")

    try:
        raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
        meta = SiteMetadata(
            site_name=raw["site_name"],
            summary=raw["summary"],
            base_url=raw["base_url"],
            ask_path=raw.get("ask_path", "/ask"),
            token_budget=int(raw.get("token_budget", 2000)),
        )
        bundle = compile_discovery_bundle(
            meta,
            sitemap_xml=raw.get("sitemap_xml"),
            openapi_spec=raw.get("openapi_spec"),
            schema_org_items=raw.get("schema_org_items"),
        )
    except (OSError, KeyError, TypeError, json.JSONDecodeError, NlwebCompileError) as exc:
        print(json.dumps({"error": str(exc)}, indent=2), file=sys.stderr)
        return 1

    print(bundle.llms_txt if args.format == "llms" else json.dumps(bundle.to_dict(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
