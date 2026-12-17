# NLWeb & llms.txt Compiler ⚡

<p align="center">
  <img src="assets/architecture.svg" alt="NLWeb & llms.txt Compiler Architecture" width="100%">
</p>

<p align="center">
  <a href="https://github.com/ejajmahmud/nlweb-sitemap-llms-txt-compiler/releases"><img src="https://img.shields.io/github/v/release/ejajmahmud/nlweb-sitemap-llms-txt-compiler?color=blue&label=version" alt="GitHub release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/python-3.9+-3776AB.svg?style=flat&logo=python&logoColor=white" alt="Python 3.9+"></a>
  <a href="https://github.com/ejajmahmud/nlweb-sitemap-llms-txt-compiler/actions"><img src="https://img.shields.io/badge/tests-passing-brightgreen.svg" alt="Tests"></a>
</p>

**NLWeb & llms.txt Compiler** is a production-ready developer tool and connector: Compiles llms.txt and NLWeb conversational entry-point indexes from site sitemaps, OpenAPI specs, and Schema.org feeds.

---

## 🚀 Problem Statement

Sites publishing XML sitemaps, OpenAPI endpoints, and Schema.org JSON-LD lack automated pipelines to synthesize token-budgeted llms.txt Markdown indexes and NLWeb /ask conversational search manifests.

---

## ⚡ Architecture Flow

```mermaid
flowchart LR
    XML["XML Sitemap"] --> Ingest["Multi-Source Feed Parser"]
    OAS["OpenAPI 3.x Spec"] --> Ingest
    LD["Schema.org JSON-LD"] --> Ingest
    Ingest --> Rank["Deduplicate & Token-Budget Ranker"]
    Rank --> LLMS["llms.txt Markdown"]
    Rank --> NLW["NLWeb /ask JSON Index"]
```

---

## 📊 Performance Benchmarks

| Metric | Manual llms.txt Authoring | Raw Sitemap Dump | NLWeb & llms.txt Compiler | Improvement |
|---|---|---|---|---|
| Token Budget Compliance | Unbounded / manual trim | ~85k+ raw URLs | Exact budget cap (e.g. 4k tok) | **Fits context windows** |
| Conversational Binding | Static links only | None | Auto NLWeb /ask + Schema.org | **Agent-queryable site** |
| Cross-Feed Deduplication | Manual copy-paste | Duplicate URLs | Canonical URL merge | **Zero redundant links** |

---

## 🛠️ Installation & Quickstart

```bash
pip install nlweb_sitemap_llms_txt_compiler
```

### Python API

```python
from nlweb_sitemap_llms_txt_compiler import SiteMetadata, compile_discovery_bundle

sitemap_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://docs.example.com/quickstart</loc><priority>0.9</priority></url>
  <url><loc>https://docs.example.com/api/auth</loc><priority>0.8</priority></url>
</urlset>'''
schema_items = [{"@type": "Product", "name": "Cloud Widget", "url": "https://docs.example.com/widget", "description": "Managed widget"}]
bundle = compile_discovery_bundle(
    SiteMetadata(site_name="Example Docs", summary="Developer documentation and product catalog.", base_url="https://docs.example.com"),
    sitemap_xml=sitemap_xml,
    schema_org_items=schema_items,
)
print(len(bundle.entries), "# Example Docs" in bundle.llms_txt, bundle.nlweb_manifest["ask_endpoint"])
```

### CLI Usage

```bash
nlweb-sitemap-llms-txt-compiler --help
```

---

## 📄 License

MIT License © 2026 Ejaj Mahmud
