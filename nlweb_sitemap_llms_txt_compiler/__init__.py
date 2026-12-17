"""NLWeb & llms.txt Compiler: builds llms.txt and NLWeb indexes from sitemaps, OpenAPI, and Schema.org."""
from .core import (
    DiscoveryBundle,
    DiscoveryEntry,
    NlwebCompileError,
    SiteMetadata,
    compile_discovery_bundle,
    parse_openapi_endpoints,
    parse_schema_org_feed,
    parse_sitemap_xml,
)

__version__ = "0.1.0"
__all__ = [
    "DiscoveryBundle",
    "DiscoveryEntry",
    "NlwebCompileError",
    "SiteMetadata",
    "compile_discovery_bundle",
    "parse_openapi_endpoints",
    "parse_schema_org_feed",
    "parse_sitemap_xml",
]
