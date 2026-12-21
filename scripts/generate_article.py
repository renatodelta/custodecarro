#!/usr/bin/env python3
"""Gerador automático de artigos SEO para custodecarro.com via Gemini API."""

from __future__ import annotations

import html
import json
import os
import re
import sys
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
ARTIGOS_DIR = ROOT_DIR / "artigos"
SITEMAP_PATH = ROOT_DIR / "sitemap.xml"
HISTORY_PATH = ROOT_DIR / "data" / "artigos_topics_history.json"
BASE_URL = "https://custodecarro.com"
BRT = timezone(timedelta(hours=-3))

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_og_covers import build_og_svg, infer_badge  # noqa: E402


def slugify(text: str, max_len: int = 68) -> str:
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    norm = re.sub(r"[^a-zA-Z0-9]+", "-", norm.lower()).strip("-")
    norm = re.sub(r"-{2,}", "-", norm)
    return norm[:max_len].rstrip("-")


def load_history() -> dict[str, list[str]]:
    if HISTORY_PATH.is_file():
        return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    return {"topics": []}


def save_history(data: dict[str, list[str]]) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def discover_gemini_models(api_key: str) -> list[str]:
    preferred = [
        os.getenv("GEMINI_TEXT_MODEL", "").strip(),
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-3-flash-preview",
        "gemini-flash-latest",
        "gemini-2.0-flash",
    ]
    ordered = [m for m in preferred if m]
    try:
        resp = requests.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}", timeout=30)
        if resp.ok:
            available = []
            for item in resp.json().get("models", []):
                methods = item.get("supportedGenerationMethods") or []
                name = (item.get("name") or "").replace("models/", "")
                if "generateContent" in methods and name and not any(x in name for x in ("embedding", "aqa", "image", "tts", "audio")):
                    available.append(name)
            flash = [m for m in available if "flash" in m]
            pro = [m for m in available if "pro" in m]
            for m in flash + pro + available:
                if m not in ordered:
                    ordered.append(m)
        else:
            print(f"[warn] ListModels HTTP {resp.status_code}: {resp.text[:300]}")
    except Exception as exc:
        print(f"[warn] Falha ao listar modelos Gemini: {exc}")
    return ordered


def call_gemini(api_key: str, prompt: str) -> dict[str, Any]:
    last_err = ""
    for model in discover_gemini_models(api_key):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.7, "responseMimeType": "application/json"},
        }
        for attempt in range(2):
            try:
                resp = requests.post(url, json=payload, timeout=120)
                if resp.status_code in (429, 503) and attempt == 0:
                    print(f"[warn] {model} HTTP {resp.status_code}, aguardando 5s para tentar novamente...")
                    time.sleep(5)
                    continue
                if not resp.ok:
                    last_err = f"{model} HTTP {resp.status_code}: {resp.text[:300]}"
                    print(f"[warn] {last_err}")
                    break
                parts = resp.json()["candidates"][0]["content"]["parts"]
                raw = "".join(p.get("text", "") for p in parts).strip()
                raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
                return json.loads(raw)
            except Exception as exc:
                last_err = f"{model} erro: {exc}"
                print(f"[warn] {last_err}")
                break
    raise RuntimeError(f"Nenhum modelo Gemini respondeu com JSON válido. Último erro: {last_err}")


def build_article_html(data: dict[str, Any], slug: str, now_iso: str, date_br: str) -> str:
    title = data["title"].strip()
    seo_title = data.get("seo_title", f"{title} | Custo de Carro").strip()
    desc = data["description"].strip()
    body_html = data["body_html"].strip()
    faqs = data.get("faqs") or []
    calc_path = data.get("calc_path", "../calculadoras/simulador-principal").strip()
    calc_label = data.get("calc_label", "Simulador Completo de Custo do Carro").strip()

    og_url = f"{BASE_URL}/assets/og-{slug}.svg"
    article_url = f"{BASE_URL}/artigos/{slug}"

    faq_ld = [
        {
            "@type": "Question",
            "name": f["q"],
            "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
        }
        for f in faqs
    ]

    ld_json = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "mainEntityOfPage": {"@type": "WebPage", "@id": article_url},
                "headline": title,
                "description": desc,
                "image": og_url,
                "datePublished": now_iso,
                "dateModified": now_iso,
                "inLanguage": "pt-BR",
                "author": {"@type": "Organization", "name": "Equipe Custo de Carro"},
                "publisher": {
                    "@type": "Organization",
                    "name": "Custo de Carro",
                    "logo": {"@type": "ImageObject", "url": f"{BASE_URL}/assets/logo.svg"},
                },
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Início", "item": f"{BASE_URL}/"},
                    {"@type": "ListItem", "position": 2, "name": "Artigos", "item": f"{BASE_URL}/artigos/"},
                    {"@type": "ListItem", "position": 3, "name": title, "item": article_url},
                ],
            },
        ],
    }
    if faq_ld:
        ld_json["@graph"].append({"@type": "FAQPage", "mainEntity": faq_ld})

    faq_html = ""
    if faqs:
        items = "\n".join(
            f'          <details class="faq-item">\n            <summary>{html.escape(f["q"])}</summary>\n            <p>{html.escape(f["a"])}</p>\n          </details>'
            for f in faqs
        )
        faq_html = f'\n      <div class="faq-section">\n        <h2>Perguntas frequentes</h2>\n        <div class="faq-list">\n{items}\n        </div>\n      </div>'

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-PZ6RXCVQFZ"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', 'G-PZ6RXCVQFZ');
  </script>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(seo_title)}</title>
  <meta name="description" content="{html.escape(desc, quote=True)}" />
  <meta name="robots" content="index,follow,max-image-preview:large" />
  <link rel="canonical" href="{article_url}" />
  <meta property="og:type" content="article" />
  <meta property="og:locale" content="pt_BR" />
  <meta property="og:site_name" content="Custo de Carro" />
  <meta property="og:title" content="{html.escape(title, quote=True)}" />
  <meta property="og:description" content="{html.escape(desc, quote=True)}" />
  <meta property="og:url" content="{article_url}" />
  <meta property="og:image" content="{og_url}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{html.escape(title, quote=True)}" />
  <meta name="twitter:image" content="{og_url}" />
  <script type="application/ld+json">
{json.dumps(ld_json, ensure_ascii=False, indent=2)}
  </script>
  <link rel="icon" href="/favicon.ico" sizes="any" />
  <link rel="icon" type="image/svg+xml" href="../assets/favicon.svg" />
  <link rel="icon" type="image/png" sizes="48x48" href="../assets/favicon-48x48.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="../assets/apple-touch-icon.png" />
  <link rel="preload" href="../css/base.css" as="style" />
  <link rel="stylesheet" href="../css/base.css" />
  <link rel="stylesheet" href="../css/compliance.css" />
  <link rel="stylesheet" href="../css/theme.css" />
  <script defer src="../js/compliance.js"></script>
</head>
<body>
  <header>
    <div class="container topbar">
      <a class="brand" href="../"><img class="brand-logo" src="../assets/logo.svg" alt="Custo de Carro" width="250" height="58" /></a>
      <nav>
        <a href="../calculadoras/">Calculadoras</a>
        <a href="./">Artigos</a>
        <a href="../sobre">Sobre</a>
        <a href="../contato">Contato</a>
        <a href="../politica-de-privacidade">Privacidade</a>
      </nav>
    </div>
  </header>
  <main class="container hero">
    <nav class="breadcrumbs" aria-label="Breadcrumb">
      <a href="../">Início</a> <span>/</span> <a href="./">Artigos</a> <span>/</span> <span>{html.escape(title)}</span>
    </nav>
    <article class="card">
      <h1>{html.escape(title)}</h1>
      <div class="article-meta">Publicado em {date_br} • Equipe Custo de Carro</div>
      {body_html}
      <div class="data-note" style="margin-top: 24px;">
        <strong>Simule no seu carro:</strong> acesse a <a href="{html.escape(calc_path, quote=True)}">{html.escape(calc_label)}</a> para calcular seus valores exatos.
      </div>{faq_html}
      <p style="margin-top: 24px;"><a href="./">Voltar ao índice de artigos</a></p>
    </article>
  </main>
  <footer class="site-footer">
    <div class="container site-footer__inner">
      <p class="site-footer__copy">© 2026 Custo de Carro - Todos os direitos reservados.</p>
      <p class="site-footer__links">
        <a href="../sobre">Sobre</a> <span>|</span> <a href="../contato">Contato</a> <span>|</span> <a href="../politica-de-privacidade">Política de Privacidade</a>
      </p>
    </div>
  </footer>
</body>
</html>
"""


def update_sitemap_and_index(slug: str, title: str, summary: str, date_iso: str) -> None:
    url = f"{BASE_URL}/artigos/{slug}"
    sm = SITEMAP_PATH.read_text(encoding="utf-8")
    if f"<loc>{url}</loc>" not in sm:
        entry = f"  <url><loc>{url}</loc><lastmod>{date_iso}</lastmod></url>\n"
        sm = sm.replace("</urlset>", entry + "</urlset>")
        SITEMAP_PATH.write_bytes(sm.encode("utf-8"))

    idx_path = ARTIGOS_DIR / "index.html"
    idx = idx_path.read_text(encoding="utf-8")
    card = f'      <a class="card" href="./{slug}"><h3>{html.escape(title)}</h3><p>{html.escape(summary)}</p></a>\n'
    if f'href="./{slug}"' not in idx:
        idx = idx.replace('<div class="grid">\n', f'<div class="grid">\n{card}', 1)
        idx_path.write_bytes(idx.encode("utf-8"))


def main() -> int:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY não configurada.")

    existing = {p.stem for p in ARTIGOS_DIR.glob("*.html") if p.name != "index.html"}
    history = load_history()
    used = sorted(existing | set(history.get("topics", [])))

    prompt = f"""Você é editor-chefe do portal brasileiro custodecarro.com (focado em custo real de carro, manutenção, tabelas de revisão por modelo, custo por km, Uber/99, combustível e financiamento no Brasil).

Slugs já publicados (NÃO repita nem crie tema idêntico):
{json.dumps(used, ensure_ascii=False)}

Escolha UM tema inédito de alta intenção de busca no Brasil (ex.: tabela de manutenção de um modelo popular específico como Argo, Cronos, Polo, Tracker, Creta, Strada, Toro, Corolla, Civic; ou custo por km para motorista de aplicativo; ou comparação prática de custos no Brasil em 2026).

Retorne APENAS um JSON válido com estas chaves:
- "slug": slug limpo em português sem acentos (ex: "quanto-custa-manter-um-chevrolet-onix-por-mes")
- "title": título H1 direto e útil
- "seo_title": título SEO de até 62 caracteres com gatilho de clique (ex: "Quanto Custa Manter um Onix (2026)? Tabela Pronta")
- "description": meta description de 130 a 155 caracteres
- "summary": resumo curto de 1 linha (até 110 caracteres) para o card do índice
- "calc_path": um destes caminhos exatos: "../calculadoras/simulador-principal", "../calculadoras/custo-por-km", "../calculadoras/manutencao-anual-do-carro", "../calculadoras/gasto-combustivel", "../calculadoras/viagem-de-carro-com-pedagio", "../calculadoras/carro-vs-uber", "../calculadoras/ipva-do-carro", "../calculadoras/depreciacao-de-carro"
- "calc_label": nome amigável da calculadora escolhida
- "body_html": HTML semântico usando apenas <h2>, <h3>, <p>, <ul>, <ol>, <li>, <strong> e uma tabela comparativa dentro de <div class="article-table-wrap"><table class="article-table">...</table></div>. Mínimo de 600 palavras com valores realistas em R$ para o Brasil. Não inclua <h1> nem scripts.
- "faqs": lista com 2 objetos {{"q": "...", "a": "..."}}
"""

    data = call_gemini(api_key, prompt)
    slug = slugify(data.get("slug") or data["title"])
    if not slug or slug in existing:
        raise RuntimeError(f"Slug inválido ou duplicado: {slug}")

    now = datetime.now(BRT)
    html_out = build_article_html(data, slug, now.isoformat(timespec="seconds"), now.strftime("%d/%m/%Y"))
    (ARTIGOS_DIR / f"{slug}.html").write_bytes(html_out.encode("utf-8"))

    svg_path = ROOT_DIR / "assets" / f"og-{slug}.svg"
    svg_path.parent.mkdir(parents=True, exist_ok=True)
    svg_path.write_text(build_og_svg(data["title"], infer_badge(slug)), encoding="utf-8")

    update_sitemap_and_index(slug, data["title"], data.get("summary", data["description"][:110]), now.strftime("%Y-%m-%d"))

    history.setdefault("topics", []).append(slug)
    save_history(history)
    print(f"Artigo gerado com sucesso: artigos/{slug}.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
