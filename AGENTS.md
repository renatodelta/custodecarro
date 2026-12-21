# Diretrizes do Projeto — custodecarro.com

## 1. Git Push Obrigatório
- **Regra:** Toda vez que houver qualquer atualização neste projeto (`custodecarro.com`), é obrigatório executar `git add`, `git commit` e `git push` para o repositório remoto ao final das alterações.

## 2. Padrão de SEO e URLs
- URLs limpas sem extensão `.html` em links internos, `canonical` e `sitemap.xml` (ver `SEO_Standardization_Skill.md`).
- Todas as calculadoras devem conter conteúdo explicativo, tabela de referência, `FAQPage` e `WebApplication` JSON-LD, além de links internos para artigos relacionados (nunca publicar formulário isolado / *thin content*).
- Títulos orientados a CTR no padrão brasileiro direto (ex.: `Online e Grátis (2026)`, `Tabela Pronta`).
- Codificação sempre em **UTF-8 sem BOM**.

## 3. Monetização e Afiliados
- O CSS (`.affiliate-box` em `css/theme.css`) e a configuração (`js/afiliados-config.js`) já estão prontos para Amazon e Shopee, mas os links de afiliado permanecem desativados nas páginas enquanto o foco principal é crescimento de tráfego orgânico e cliques.
- Não incluir tags placeholder de AdSense (`ca-pub-0000000000000000`).

## 4. Contexto Histórico e Infraestrutura
- Para detalhes sobre infraestrutura (Cloudflare Pages `custodecarro-site`, GitHub Actions `auto-artigos.yml`/`seo-audit.yml`/`og-covers.yml`), histórico de decisões de SEO, análise de dados do Cloudflare/GSC e linha do tempo do projeto, consulte [CONTEXTO_PROJETO.md](CONTEXTO_PROJETO.md).
