# Job Search MCP localization pack

Localized metadata, landing copy, store listing text, FAQ, `llms.txt` facts and schema.org `Service` JSON-LD for six locales:

| Locale | Language | Market | Register |
|---|---|---|---|
| `de` | Deutsch | Germany, Austria, Switzerland | formal (Sie) |
| `es` | Español | Spain and Latin America | neutral, direct (tú) |
| `fr` | Français | France, Canada, Belgium, Morocco | formal (vous) |
| `pt-BR` | Português (Brasil) | Brazil | neutral, direct (você) |
| `ja` | 日本語 | Japan | polite neutral (です・ます) |
| `ko` | 한국어 | South Korea | polite neutral (합니다체) |

English remains the source of truth in [`../listing.json`](../listing.json) and [`../README.md`](../README.md). Every localized file keeps the canonical slug, endpoint URL, plan names, plan prices, quotas, rate limits, tool names, parameter names and data sources identical to the English product.

## Layout

- `locales.json`: locale index with BCP47 codes, `hreflang` alternates, markets, registers and endpoint paths.
- `listing/<locale>.json`: localized MCPize-format store listing (`name`, `description`, `seo_title`, `seo_description`, `tags`, `keywords`, `long_description`, `faq`, canonical `plans` with localized descriptions and display names, attribution links).
- `landing/<locale>.md`: localized landing copy with setup commands, JSON client config, pricing table, FAQ and attribution links.
- `llms/<locale>.txt`: localized AI-search fact sheet with pricing, tools, setup, error behavior and links.
- `schema/<locale>.json`: schema.org `Service` JSON-LD with truthful `Offer` prices for all three plans and no invented ratings or reviews.

## Live endpoints

The FastMCP server in [`../server.py`](../server.py) serves this pack without authentication, next to `/health`:

- `GET /i18n` (also `/i18n/`): locale index and endpoint map.
- `GET /i18n/{locale}`: combined JSON bundle with listing, landing markdown, llms text, schema and hreflang alternates. Locale aliases such as `de-DE`, `pt-br`, `fr-CA`, `ja-JP` and `ko-kr` resolve to the canonical locale.
- `GET /i18n/{locale}/listing.json`: localized store listing metadata.
- `GET /i18n/{locale}/metadata.json`: localized metadata with listing, schema and sibling URLs.
- `GET /i18n/{locale}/landing.md`: localized landing copy as `text/markdown`.
- `GET /i18n/{locale}/llms.txt`: localized AI-search fact sheet as `text/plain`.
- `GET /i18n/{locale}/schema.json`: schema.org JSON-LD.

All localized responses send `Content-Language: <locale>`. Unknown locales return JSON `404` with the available locale list. Example live URLs after deploy:

- https://job-search-mcp.45-81-7-108.nip.io/i18n
- https://job-search-mcp.45-81-7-108.nip.io/i18n/de/landing.md
- https://job-search-mcp.45-81-7-108.nip.io/i18n/pt-BR/listing.json

## Store publication status

On 2026-12-19 the MCPize listing page (https://mcpize.com/mcp/job-search-remote-german-jobs) exposes a single English listing; no per-locale listing fields were available there. The localized listing JSON is therefore committed as a complete staged package for any locale-aware storefront or landing surface, while the origin server serves the localized metadata, landing copy, llms facts and schema live. The MCPize listing text and prices are unchanged.

## Updating a locale

1. Edit the locale files directly. Keep plan names, prices, quotas, tool names, parameter names, endpoints and dates identical to the English source.
2. Run the full test suite with `uv run pytest`. `tests/test_localization.py` checks plan parity, localized key terms, complete landing/llms/schema content, attribution links, prose hygiene and non-UI scope; `tests/contract/test_localization_contract.py` starts the real HTTP server and checks every endpoint and a known-value truth check per locale.
3. Deploy through the normal engine ship slot and `deploy/install.sh`; the installer rsyncs `i18n/` into `/opt/job-search-mcp/i18n`.

Quality review notes per locale live in [`../docs/localization/`](../docs/localization/). Only JSON, Markdown and text files belong here; visual UI files (`.html`, `.css`, JS frameworks, web fonts) are intentionally out of scope for this pack.
