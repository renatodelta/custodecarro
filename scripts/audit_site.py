#!/usr/bin/env python3
"""Auditor determinístico de SEO, HTML, JSON-LD, links locais, codificação e Sitemap para custodecarro.com."""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
SITEMAP_PATH = ROOT_DIR / "sitemap.xml"
BASE_URL = "https://custodecarro.com"
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}
MOJIBAKE_PATTERNS = ("Ã¡", "Ã£", "Ã§", "Ã©", "Ãª", "Ã³", "Ãµ", "Ãº", "Â©")


class HTMLAuditor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.errors: list[str] = []
        self.has_title = False
        self.has_desc = False
        self.has_h1 = False
        self.has_canonical = False
        self.canonical_href = ""
        self.has_og_image = False
        self.local_refs: list[str] = []
        self.json_ld_blocks: list[str] = []
        self._in_title = False
        self._title_buf: list[str] = []
        self._in_jsonld = False
        self._jsonld_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        amap = {k.lower(): (v or "") for k, v in attrs}

        if t == "h1":
            self.has_h1 = True
        elif t == "title":
            self._in_title = True
            self._title_buf = []
        elif t == "meta":
            if amap.get("name", "").lower() == "description" and amap.get("content", "").strip():
                self.has_desc = True
            if amap.get("property", "").lower() == "og:image" and amap.get("content", "").strip():
                self.has_og_image = True
        elif t == "link" and "canonical" in amap.get("rel", "").lower().split():
            self.has_canonical = True
            self.canonical_href = amap.get("href", "").strip()
        elif t == "script" and amap.get("type", "").lower() == "application/ld+json":
            self._in_jsonld = True
            self._jsonld_buf = []

        for attr in ("href", "src"):
            val = amap.get(attr, "").strip()
            if not val or val.startswith(("#", "mailto:", "tel:", "data:", "javascript:")):
                continue
            parsed = urlparse(val)
            if not parsed.scheme and not val.startswith("//"):
                self.local_refs.append(val.split("#", 1)[0].split("?", 1)[0])

        if t not in VOID_TAGS:
            self.stack.append(t)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self._in_title = False
            if "".join(self._title_buf).strip():
                self.has_title = True
        elif t == "script" and self._in_jsonld:
            self._in_jsonld = False
            self.json_ld_blocks.append("".join(self._jsonld_buf).strip())

        if t in VOID_TAGS:
            return
        if t in self.stack:
            while self.stack:
                top = self.stack.pop()
                if top == t:
                    break
        else:
            self.errors.append(f"Tag de fechamento </{t}> sem abertura")

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_buf.append(data)
        if self._in_jsonld:
            self._jsonld_buf.append(data)


def resolve_local_target(source_file: Path, ref: str) -> Path | None:
    if ref == "./" or ref == ".":
        return source_file.parent / "index.html"
    if ref.startswith("/"):
        target = ROOT_DIR / ref.lstrip("/")
    else:
        target = (source_file.parent / ref).resolve()

    if target.is_dir():
        return target / "index.html"
    if target.is_file():
        return target
    if not target.suffix and target.with_suffix(".html").is_file():
        return target.with_suffix(".html")
    return None


def audit_html(path: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    raw_bytes = path.read_bytes()

    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        errors.append("Arquivo com UTF-8 BOM (deve ser UTF-8 sem BOM)")

    content = raw_bytes.decode("utf-8", errors="replace")
    for bad in MOJIBAKE_PATTERNS:
        if bad in content:
            errors.append(f"Possível mojibake detectado: '{bad}'")
            break

    if "ca-pub-0000000000000000" in content:
        errors.append("Tag placeholder do AdSense (ca-pub-0000000000000000) encontrada")

    if "G-PZ6RXCVQFZ" not in content:
        warnings.append("Tag GA4 (G-PZ6RXCVQFZ) ausente")

    parser = HTMLAuditor()
    try:
        parser.feed(content)
        parser.close()
    except Exception as exc:
        errors.append(f"Erro ao parsear HTML: {exc}")
        return errors, warnings

    errors.extend(parser.errors)
    if not parser.has_title:
        errors.append("<title> ausente ou vazio")
    if not parser.has_desc:
        warnings.append("Meta description ausente ou vazia")
    if not parser.has_h1:
        errors.append("<h1> ausente")
    if not parser.has_canonical:
        errors.append("Tag canonical ausente")
    elif parser.canonical_href.endswith(".html"):
        errors.append(f"Canonical contém .html: {parser.canonical_href}")

    rel = path.relative_to(ROOT_DIR).as_posix()
    if rel.startswith("artigos/") and path.name != "index.html" and not parser.has_og_image:
        warnings.append("Artigo sem meta og:image")

    for i, block in enumerate(parser.json_ld_blocks, 1):
        try:
            json.loads(block)
        except json.JSONDecodeError as exc:
            errors.append(f"JSON-LD #{i} inválido: {exc}")

    for ref in parser.local_refs:
        if resolve_local_target(path, ref) is None:
            errors.append(f"Referência local quebrada: '{ref}'")

    return errors, warnings


def audit_sitemap() -> list[str]:
    errors: list[str] = []
    if not SITEMAP_PATH.is_file():
        return ["sitemap.xml não encontrado"]
    try:
        tree = ET.parse(SITEMAP_PATH)
    except ET.ParseError as exc:
        return [f"sitemap.xml inválido: {exc}"]

    root = tree.getroot()
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    for loc_el in root.findall("sm:url/sm:loc", ns):
        loc = (loc_el.text or "").strip()
        if not loc.startswith(BASE_URL):
            errors.append(f"URL fora do domínio no sitemap: {loc}")
            continue
        if loc.endswith(".html"):
            errors.append(f"URL com .html no sitemap: {loc}")
        rel = loc[len(BASE_URL):].lstrip("/")
        if not rel or rel.endswith("/"):
            target = ROOT_DIR / rel / "index.html"
        else:
            target = ROOT_DIR / f"{rel}.html"
        if not target.is_file():
            errors.append(f"URL do sitemap sem arquivo correspondente: {loc}")
    return errors


def main() -> int:
    html_files = sorted(
        p for p in ROOT_DIR.rglob("*.html")
        if "templates" not in p.parts
    )

    total_errors = 0
    total_warnings = 0

    for html_file in html_files:
        errs, warns = audit_html(html_file)
        rel = html_file.relative_to(ROOT_DIR).as_posix()
        if errs or warns:
            for e in errs:
                print(f"[ERRO] {rel}: {e}")
            for w in warns:
                print(f"[AVISO] {rel}: {w}")
        total_errors += len(errs)
        total_warnings += len(warns)

    sm_errors = audit_sitemap()
    for e in sm_errors:
        print(f"[ERRO] sitemap.xml: {e}")
    total_errors += len(sm_errors)

    print(f"\nResumo: {len(html_files)} HTMLs auditados | {total_errors} erros | {total_warnings} avisos.")
    return 1 if total_errors > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
