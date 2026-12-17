"""Core compiler for llms.txt Markdown and NLWeb conversational discovery manifests."""
import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple
from urllib.parse import urljoin, urlparse


class NlwebCompileError(ValueError):
    """Raised when sitemap XML, OpenAPI specs, or site metadata are invalid."""


@dataclass(frozen=True)
class SiteMetadata:
    """Top-level site metadata for llms.txt and NLWeb manifest generation."""

    site_name: str
    summary: str
    base_url: str
    ask_path: str = "/ask"
    token_budget: int = 2000


@dataclass(frozen=True)
class DiscoveryEntry:
    """Normalized URL/API/Schema.org entry ranked for llms.txt and NLWeb."""

    title: str
    url: str
    description: str
    section: str
    priority: float
    schema_type: str = "WebPage"
    source: str = "sitemap"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "url": self.url,
            "description": self.description,
            "section": self.section,
            "priority": round(self.priority, 3),
            "schema_type": self.schema_type,
            "source": self.source,
        }


@dataclass(frozen=True)
class DiscoveryBundle:
    """Compiled llms.txt Markdown text and NLWeb conversational index JSON."""

    llms_txt: str
    nlweb_manifest: Dict[str, Any]
    entries: Tuple[DiscoveryEntry, ...]
    estimated_tokens: int
    truncated_count: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "llms_txt": self.llms_txt,
            "nlweb_manifest": self.nlweb_manifest,
            "entries": [e.to_dict() for e in self.entries],
            "estimated_tokens": self.estimated_tokens,
            "truncated_count": self.truncated_count,
        }


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _derive_title_and_section(url: str) -> Tuple[str, str]:
    path = urlparse(url).path.strip("/")
    if not path:
        return "Home", "Core Pages"
    parts = [p for p in path.split("/") if p]
    section = parts[0].replace("-", " ").replace("_", " ").title() if len(parts) > 1 else "Docs"
    title = parts[-1].replace("-", " ").replace("_", " ").title()
    return title, section


def parse_sitemap_xml(sitemap_xml: str) -> List[DiscoveryEntry]:
    """Parse an XML <urlset> or <sitemapindex> into ranked DiscoveryEntry records."""
    if not isinstance(sitemap_xml, str) or not sitemap_xml.strip():
        raise NlwebCompileError("Sitemap XML cannot be empty")
    try:
        root = ET.fromstring(sitemap_xml)
    except ET.ParseError as exc:
        raise NlwebCompileError(f"Invalid sitemap XML: {exc}") from exc

    entries: List[DiscoveryEntry] = []
    for elem in root:
        tag_name = _strip_ns(elem.tag)
        if tag_name not in ("url", "sitemap"):
            continue
        loc = ""
        priority = 0.5
        for child in elem:
            cname = _strip_ns(child.tag)
            text = (child.text or "").strip()
            if cname == "loc":
                loc = text
            elif cname == "priority" and text:
                try:
                    priority = max(0.0, min(1.0, float(text)))
                except ValueError:
                    priority = 0.5
        if not loc:
            continue
        title, section = _derive_title_and_section(loc)
        entries.append(
            DiscoveryEntry(
                title=title,
                url=loc,
                description=f"{title} page",
                section=section if tag_name == "url" else "Sub-Sitemaps",
                priority=priority,
                schema_type="WebPage",
                source="sitemap",
            )
        )
    return entries


def parse_openapi_endpoints(spec: Dict[str, Any], base_url: str) -> List[DiscoveryEntry]:
    """Extract API operation endpoints from an OpenAPI 3.x spec into DiscoveryEntry records."""
    if not isinstance(spec, dict) or not isinstance(spec.get("paths"), dict):
        raise NlwebCompileError("OpenAPI spec must contain a 'paths' object")

    entries: List[DiscoveryEntry] = []
    for path, item in sorted(spec["paths"].items()):
        if not isinstance(item, dict):
            continue
        for method, op in sorted(item.items()):
            if method.lower() not in ("get", "post", "put", "delete", "patch") or not isinstance(op, dict):
                continue
            op_id = str(op.get("operationId") or f"{method.upper()} {path}")
            desc = str(op.get("summary") or op.get("description") or f"{method.upper()} endpoint {path}")
            full_url = urljoin(base_url.rstrip("/") + "/", path.lstrip("/"))
            entries.append(
                DiscoveryEntry(
                    title=f"{method.upper()} {op_id}",
                    url=full_url,
                    description=desc,
                    section="API Endpoints",
                    priority=0.85 if method.lower() == "get" else 0.75,
                    schema_type="WebAPI",
                    source="openapi",
                )
            )
    return entries


def parse_schema_org_feed(items: Sequence[Dict[str, Any]], base_url: str) -> List[DiscoveryEntry]:
    """Extract Schema.org JSON-LD entities into DiscoveryEntry records."""
    entries: List[DiscoveryEntry] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        raw_url = str(item.get("url") or "").strip()
        if not raw_url:
            continue
        full_url = raw_url if raw_url.startswith("http") else urljoin(base_url.rstrip("/") + "/", raw_url.lstrip("/"))
        stype = str(item.get("@type") or "Thing")
        name = str(item.get("name") or _derive_title_and_section(full_url)[0])
        desc = str(item.get("description") or f"{stype}: {name}")
        entries.append(
            DiscoveryEntry(
                title=name,
                url=full_url,
                description=desc,
                section=f"Schema.org {stype}",
                priority=0.9,
                schema_type=stype,
                source="schema_org",
            )
        )
    return entries


def _estimate_tokens(text: str) -> int:
    return max(1, (len(text) + 3) // 4)


def compile_discovery_bundle(
    metadata: SiteMetadata,
    sitemap_xml: Optional[str] = None,
    openapi_spec: Optional[Dict[str, Any]] = None,
    schema_org_items: Optional[Sequence[Dict[str, Any]]] = None,
) -> DiscoveryBundle:
    """Compile llms.txt Markdown and an NLWeb /ask conversational index under token_budget."""
    if not metadata.site_name.strip() or not metadata.base_url.strip():
        raise NlwebCompileError("SiteMetadata requires non-empty site_name and base_url")

    raw_entries: List[DiscoveryEntry] = []
    if sitemap_xml:
        raw_entries.extend(parse_sitemap_xml(sitemap_xml))
    if openapi_spec:
        raw_entries.extend(parse_openapi_endpoints(openapi_spec, metadata.base_url))
    if schema_org_items:
        raw_entries.extend(parse_schema_org_feed(schema_org_items, metadata.base_url))

    if not raw_entries:
        raise NlwebCompileError("Provide at least one sitemap, OpenAPI spec, or Schema.org feed with entries")

    dedup: Dict[str, DiscoveryEntry] = {}
    for entry in raw_entries:
        existing = dedup.get(entry.url)
        if existing is None or entry.priority > existing.priority:
            dedup[entry.url] = entry

    ranked = sorted(dedup.values(), key=lambda e: (-e.priority, e.section, e.title, e.url))

    header_lines = [
        f"# {metadata.site_name}",
        "",
        f"> {metadata.summary.strip()}",
        "",
    ]
    used_tokens = _estimate_tokens("\n".join(header_lines))

    kept: List[DiscoveryEntry] = []
    by_section: Dict[str, List[DiscoveryEntry]] = {}
    truncated = 0

    for entry in ranked:
        line = f"- [{entry.title}]({entry.url}): {entry.description}"
        section_overhead = 0 if entry.section in by_section else _estimate_tokens(f"\n## {entry.section}\n")
        needed = _estimate_tokens(line) + section_overhead
        if used_tokens + needed > metadata.token_budget:
            truncated += 1
            continue
        used_tokens += needed
        kept.append(entry)
        by_section.setdefault(entry.section, []).append(entry)

    md_lines = list(header_lines)
    for sec in sorted(by_section.keys()):
        md_lines.append(f"## {sec}")
        for entry in by_section[sec]:
            md_lines.append(f"- [{entry.title}]({entry.url}): {entry.description}")
        md_lines.append("")

    llms_txt = "\n".join(md_lines).rstrip() + "\n"
    ask_endpoint = urljoin(metadata.base_url.rstrip("/") + "/", metadata.ask_path.lstrip("/"))
    schema_types = sorted({e.schema_type for e in kept})
    nlweb_manifest = {
        "protocol": "nlweb/1.0",
        "site_name": metadata.site_name,
        "base_url": metadata.base_url.rstrip("/"),
        "ask_endpoint": ask_endpoint,
        "query_param": "query",
        "supported_schema_types": schema_types,
        "entry_count": len(kept),
        "entries": [e.to_dict() for e in kept],
    }
    return DiscoveryBundle(
        llms_txt=llms_txt,
        nlweb_manifest=nlweb_manifest,
        entries=tuple(kept),
        estimated_tokens=_estimate_tokens(llms_txt),
        truncated_count=truncated,
    )
