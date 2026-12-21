#!/usr/bin/env python3
"""Gera capas Open Graph (1200x630 SVG) dedicadas por artigo e injeta meta og:image / twitter:image."""

from __future__ import annotations

import html
import re
import textwrap
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ARTIGOS_DIR = ROOT_DIR / "artigos"
ASSETS_DIR = ROOT_DIR / "assets"
BASE_URL = "https://custodecarro.com"


def extract_title(content: str, fallback: str) -> str:
    m = re.search(r"<h1[^>]*>(.*?)</h1>", content, flags=re.IGNORECASE | re.DOTALL)
    if m:
        raw = re.sub(r"<[^>]+>", " ", m.group(1))
        clean = " ".join(html.unescape(raw).split())
        if clean:
            return clean
    m_t = re.search(r"<title[^>]*>(.*?)</title>", content, flags=re.IGNORECASE | re.DOTALL)
    if m_t:
        return " ".join(html.unescape(m_t.group(1)).split()).split("|")[0].strip()
    return fallback


def infer_badge(slug: str) -> str:
    if "uber" in slug or "transporte" in slug:
        return "MOBILIDADE & APP"
    if "revisao" in slug or "manutencao" in slug or "oleo" in slug or "pneu" in slug or "suv" in slug:
        return "MANUTENÇÃO & REVISÃO"
    if "combustivel" in slug or "gasolina" in slug or "100-km" in slug or "viajar" in slug:
        return "COMBUSTÍVEL & VIAGEM"
    if "financiar" in slug or "ipva" in slug or "depreciacao" in slug:
        return "FINANÇAS AUTOMOTIVAS"
    return "GUIA CUSTO DE CARRO"


def build_og_svg(title: str, badge: str) -> str:
    lines = textwrap.wrap(title, width=30)[:3]
    if len(lines) == 3 and len(title) > 90:
        lines[2] = lines[2].rstrip(".") + "..."

    tspans = []
    start_y = 265
    for idx, line in enumerate(lines):
        y = start_y + idx * 66
        tspans.append(
            f'<text x="84" y="{y}" font-family="Inter, Segoe UI, Arial, sans-serif" '
            f'font-size="52" font-weight="800" fill="#ffffff">{html.escape(line)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0f172a"/>
      <stop offset="65%" stop-color="#1e1b4b"/>
      <stop offset="100%" stop-color="#3b0764"/>
    </linearGradient>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#8b5cf6"/>
      <stop offset="100%" stop-color="#f97316"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="630" fill="url(#bg)"/>
  <circle cx="1080" cy="110" r="220" fill="#8b5cf6" fill-opacity="0.16"/>
  <circle cx="1020" cy="540" r="190" fill="#f97316" fill-opacity="0.14"/>
  <rect x="84" y="86" width="54" height="8" rx="4" fill="url(#accent)"/>
  <text x="152" y="96" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="22" font-weight="700" fill="#e2e8f0" letter-spacing="1.5">CUSTODECARRO.COM</text>
  <rect x="84" y="150" width="290" height="40" rx="20" fill="#8b5cf6" fill-opacity="0.25" stroke="#a78bfa" stroke-width="1.5"/>
  <text x="104" y="176" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="18" font-weight="700" fill="#ddd6fe" letter-spacing="1">{html.escape(badge)}</text>
  {"".join(tspans)}
  <rect x="84" y="510" width="1032" height="2" fill="#ffffff" fill-opacity="0.14"/>
  <text x="84" y="556" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="24" font-weight="500" fill="#cbd5e1">Cálculos reais, tabelas de revisão e comparativos no Brasil</text>
</svg>
'''


def inject_og_meta(content: str, slug: str, title: str) -> str:
    og_url = f"{BASE_URL}/assets/og-{slug}.svg"
    article_url = f"{BASE_URL}/artigos/{slug}"

    if 'property="og:image"' not in content and "property='og:image'" not in content:
        og_block = (
            f'  <meta property="og:type" content="article" />\n'
            f'  <meta property="og:locale" content="pt_BR" />\n'
            f'  <meta property="og:site_name" content="Custo de Carro" />\n'
            f'  <meta property="og:title" content="{html.escape(title, quote=True)}" />\n'
            f'  <meta property="og:url" content="{article_url}" />\n'
            f'  <meta property="og:image" content="{og_url}" />\n'
            f'  <meta property="og:image:width" content="1200" />\n'
            f'  <meta property="og:image:height" content="630" />\n'
            f'  <meta name="twitter:card" content="summary_large_image" />\n'
            f'  <meta name="twitter:title" content="{html.escape(title, quote=True)}" />\n'
            f'  <meta name="twitter:image" content="{og_url}" />\n'
        )
        content = content.replace("</head>", og_block + "</head>", 1)
    return content


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    generated = 0
    updated_html = 0

    for html_path in sorted(ARTIGOS_DIR.glob("*.html")):
        if html_path.name == "index.html":
            continue
        slug = html_path.stem
        content = html_path.read_text(encoding="utf-8")
        title = extract_title(content, slug.replace("-", " ").title())
        badge = infer_badge(slug)

        svg_path = ASSETS_DIR / f"og-{slug}.svg"
        svg_path.write_text(build_og_svg(title, badge), encoding="utf-8")
        generated += 1

        new_content = inject_og_meta(content, slug, title)
        if new_content != content:
            html_path.write_bytes(new_content.encode("utf-8"))
            updated_html += 1

    print(f"Capas OG geradas: {generated} | Artigos atualizados com og:image: {updated_html}")


if __name__ == "__main__":
    main()
