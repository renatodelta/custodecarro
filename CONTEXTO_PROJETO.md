# Contexto Consolidado do Projeto — custodecarro.com

> Documento criado a partir do histórico de conversas do workspace anterior (`custodecarro.com`) para manter todo o contexto técnico, decisões de SEO, dados de tráfego e infraestrutura acessíveis automaticamente no projeto `custodecarro`.

---

## 1. Infraestrutura, Repositório e Deploy
- **Repositório GitHub (independente):** `https://github.com/renatodelta/custodecarro.git` (branch `main`, pasta local `C:\xampp\htdocs\custodecarro`).
  - O site foi desacoplado do repositório antigo `renatodelta/microsites` (`sites/custodecarro.com`), cujo conteúdo e workflows antigos já foram removidos (`fc7d494`).
  - A credencial Git (`renatodelta@github.com`) já está salva no Windows Credential Manager e em `.git-credentials` para `git push` direto sem prompt interativo.
- **Hospedagem (Cloudflare Pages):**
  - Projeto ativo: **`custodecarro-site`** (`https://custodecarro-site.pages.dev`), conectado diretamente a `renatodelta/custodecarro` (`main`, raiz `/`).
  - Domínios configurados: `custodecarro.com` e `www.custodecarro.com` (CNAME com proxy Cloudflare ativo na zona `37a4d33df7e67eb2da941a2318f247d5`).
  - O projeto antigo `custodecarro` no Pages (ligado ao `microsites`) já foi excluído.

---

## 2. Automação (GitHub Actions e Scripts)
- **`.github/workflows/auto-artigos.yml`:** Publicação automática de artigos com IA (segunda, quarta e sexta às 08h BRT + execução manual via *Run workflow*).
  - Usa `scripts/generate_article.py`, `requirements.txt`, `data/artigos_topics_history.json` e o secret `GEMINI_API_KEY` configurado no GitHub.
  - O script faz descoberta dinâmica de modelos Gemini via `ListModels` e possui retry automático (5s) para erros temporários `429`/`503`.
- **`.github/workflows/seo-audit.yml`:** Executa `python scripts/audit_site.py` a cada `push`/`pull_request` para garantir **0 erros** (HTML, JSON-LD, links locais, UTF-8 sem BOM, mojibake, ausência de placeholder AdSense, `canonical` sem `.html`, `og:image` nos artigos e consistência do `sitemap.xml`).
- **`.github/workflows/og-covers.yml`:** Executa `python scripts/generate_og_covers.py` semanalmente (ou manual) para gerar capas Open Graph SVG em `assets/` para artigos novos.

---

## 3. Dados de Tráfego, Cloudflare e Google Search Console (Dez/2026)
- **Google Analytics (GA4):** Tag `G-PZ6RXCVQFZ` presente em 100% das páginas.
- **Cloudflare Web Analytics (RUM):** Ativo via *auto-install* (`site_tag: 4b0cd4d9fcdf4a5ca5c07fdcf281b2c9`), mede apenas usuários reais com JS:
  - Em 30 dias (21/11 a 21/12/2026): ~530 pageviews e 500 visitas; principais páginas: `/`, `/artigos/quanto-custa-manutencao-de-carro-por-ano`, `/artigos/quanto-custa-trocar-oleo-do-carro-por-ano`, `/calculadoras/simulador-principal`.
- **Tráfego HTTP de Zona na Cloudflare (`httpRequests1dGroups`):**
  - Conta **todas as requisições de borda** (bots, crawlers, scanners como `/wp-admin/install.php`, desafios ACME/SSL e subrequisições `nginx-ssl early hints` com 504). Não deve ser confundido com visitas humanas.
  - HTML no Cloudflare Pages é servido majoritariamente como `dynamic`/`miss` (cache baixo na zona sem Cache Rule explícita), enquanto `308` é o comportamento padrão removendo `.html`.
- **Google Search Console (últimos 3 meses até 19/12/2026):**
  - ~8,6 mil impressões, posição média `11,6`, 27 cliques (`0,3%` CTR).
  - **Diagnóstico das consultas:** Posições `1–9` com 0 cliques vêm majoritariamente de **buscas de agentes/IAs (RAG)** ou **consultas em inglês/outros idiomas** (`jeep cherokee maintenance cost`, etc.).
  - **Oportunidades reais no Brasil:**
    - *Quick wins* (posições 12–22): `calculadora custo carro`, `custo de manutenção do carro`, `custo de revisão de carros` e tabelas de revisão por modelo/marca (Kwid, HB20, Onix, VW).
    - *Demanda forte a escalar* (posições 40–60): `custo por km` / `valor do km rodado` e `calculadora de viagem (combustível + pedágio)`.

---

## 4. Padrões de SEO, Conteúdo e Monetização
- **Inspiração de referência:** Padrão aplicado no `calculadoradeobraonline` (títulos orientados a CTR no padrão brasileiro direto como `Online e Grátis (2026)` / `Tabela Pronta`, calculadoras completas com tabela + `WebApplication` + `FAQPage` JSON-LD + links internos, zero *thin content* e zero canibalização).
- **URLs e Encoding:** Links internos, `canonical` e `sitemap.xml` sempre **sem `.html`** (ver `SEO_Standardization_Skill.md`); arquivos sempre em **UTF-8 sem BOM**.
- **Monetização:**
  - AdSense não é usado inicialmente (placeholder `ca-pub-0000000000000000` removido de todas as páginas).
  - Estrutura de afiliados (**Amazon e Shopee**) pronta em `css/theme.css` (`.affiliate-box`) e `js/afiliados-config.js`, porém **mantida desativada** nas páginas enquanto o foco é crescimento de tráfego orgânico e cliques.

---

## 5. Linha do Tempo das Conversas Anteriores (`custodecarro.com`)
- **Abril/2026:**
  - *Fixing Redirect Error On Article*: Correção de redirecionamentos 301/308 e criação do `SEO_Standardization_Skill.md`.
  - *Proofreading Article for Errors*, *Optimizing Calculator Performance Metrics*, *Updating Sitemap And Article Metadata*, *Verifying Sitemap Integrity*, *Updating Article Metadata And Imagery*: Revisão de artigos, otimização de métricas das calculadoras, atualização de `sitemap.xml` e criação/padronização de metadados e imagens.
- **Dezembro/2026:**
  - *Entender Dados Do Cloudflare*: Análise conjunta de Cloudflare + GSC, reformulação completa de SEO/calculadoras, criação de `AGENTS.md`, implementação de `scripts/audit_site.py`, `scripts/generate_og_covers.py` e `scripts/generate_article.py`, criação dos GitHub Actions e migração para o repositório independente `renatodelta/custodecarro` + Cloudflare Pages `custodecarro-site`.
