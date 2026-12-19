# Job Search MCP Starter: remote jobs and German Arbeitsagentur jobs from the terminal

`job_search_mcp.py` is a free, MIT-licensed Python 3.9+ CLI and importable client for the hosted **Job Search MCP** server, with no third-party dependencies and no local MCP runtime. It searches 7 remote job boards (Arbeitnow, Jobicy, Himalayas, RemoteOK, Remotive, Working Nomads, We Work Remotely) with country-checked remote eligibility (`eligible_from`, `remote_scope`, `eligible_locations`, `eligibility_evidence`, `exclude_hybrid`, `visa_sponsorship_only`), plus Germany's federal Arbeitsagentur Jobsuche board (including Ausbildung, Minijob and Homeoffice filters).

It is the open-source starter for the hosted [Job Search MCP: Remote Jobs (7 Boards) & German Jobs (Arbeitsagentur)](https://mcpize.com/mcp/job-search-remote-german-jobs?utm_source=github_oss&utm_medium=readme&utm_campaign=job_search_mcp_starter) on MCPize. Free tier: 50 calls/month, no card. Individual: $5/month for 500 calls. Power: $9/month for 2,000 calls. 1 tool call = 1 call, default 15 jobs, max 30 jobs per call.

## Quickstart

Requires Python 3.9 or newer. There are no pip dependencies.

```bash
git clone https://github.com/benthepythondev00/job-search-mcp-starter.git
cd job-search-mcp-starter
export JOB_SEARCH_MCP_TOKEN="YOUR_MCPIZE_API_KEY"
python3 job_search_mcp.py health --url https://job-search-mcp.45-81-7-108.nip.io/mcp
python3 job_search_mcp.py remote --query "python developer" --eligible-from DE --exclude-hybrid --limit 5 --format table
python3 job_search_mcp.py german --keyword Softwareentwickler --location Berlin --limit 5 --format table
```

Get an MCPize API key from the [live listing](https://mcpize.com/mcp/job-search-remote-german-jobs?utm_source=github_oss&utm_medium=readme&utm_campaign=job_search_mcp_starter). The CLI reads the token from `--token`, then `JOB_SEARCH_MCP_TOKEN`, then `MCPIZE_API_KEY`. The default endpoint is the MCPize gateway at `https://job-search-remote-german-jobs.mcpize.run/mcp`. Pass `--url` to target a self-hosted server instead.

## Connect in Claude, Cursor, or any MCP client

The server speaks stateless Streamable HTTP MCP at `https://job-search-remote-german-jobs.mcpize.run/mcp`. Add the config in [examples/mcp-client-config.json](examples/mcp-client-config.json) to your client:

```json
{
  "mcpServers": {
    "job-search": {
      "url": "https://job-search-remote-german-jobs.mcpize.run/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_MCPIZE_API_KEY"
      }
    }
  }
}
```

Claude Code:

```bash
claude mcp add --transport http job-search https://job-search-remote-german-jobs.mcpize.run/mcp \
  --header "Authorization: Bearer YOUR_MCPIZE_API_KEY"
```

Ask your assistant: "Search remote Python jobs I can do from Germany, no hybrid, and search Arbeitsagentur jobs in Berlin for Softwareentwickler." The client calls `search_remote_jobs`, `search_german_jobs`, `get_german_job_details` or `search_all_jobs`.

## Commands

Every command accepts `--format json|table|csv`, `--out FILE`, `--url URL`, `--token TOKEN`, `--timeout SECONDS` and `--dry-run`.

| Command | What it does |
| --- | --- |
| `health` | Check `GET /health` on the endpoint host. |
| `tools` | Run MCP `initialize` and `tools/list`, and print the four tools. |
| `remote` | Run `search_remote_jobs` on the 7 remote boards with country-checked eligibility filters. |
| `german` | Run `search_german_jobs` on Germany's federal Arbeitsagentur Jobsuche board. |
| `details REFERENCE` | Run `get_german_job_details`; `--summary-json` preserves search-row fields on a 404 fallback. |
| `all QUERY` | Run `search_all_jobs` across remote boards and Arbeitsagentur in one call. |
| `--version` | Print the CLI version. |

### Remote job examples

```bash
# Remote roles open to Germany, excluding hybrid roles, with a JSON report on disk
python3 job_search_mcp.py remote \
  --query "python developer" --query "backend engineer" \
  --eligible-from DE --exclude-hybrid \
  --posted-within-days 14 --limit 10 \
  --format json --out remote-jobs.json

# Only roles with published salary and explicit visa sponsorship
python3 job_search_mcp.py remote --query "data engineer" \
  --visa-sponsorship-only --salary-only --min-salary-usd 90000 --format table

# Filter one board and keep output small for agent context
python3 job_search_mcp.py remote --platform himalayas --job-type full-time \
  --fields title,company,platform,remote_scope,eligible_locations,eligibility_evidence,url
```

### German Arbeitsagentur examples

```bash
# Ausbildung (dual study) roles in Berlin
python3 job_search_mcp.py german \
  --keyword "Fachinformatiker" --location Berlin \
  --offer-type 4 --posted-within-days 30 --format table

# Homeoffice or Minijob roles within 25 km of München
python3 job_search_mcp.py german \
  --keyword "Softwareentwickler" --location "München" --radius-km 25 \
  --work-schedule ho --work-schedule mj --format csv --out german-jobs.csv

# Fetch full details for the first search result, keeping its summary as a fallback
python3 job_search_mcp.py german --keyword Python --location Berlin --limit 1 --out first.json
python3 job_search_mcp.py details 12336-a26f539j0456738-S \
  --summary-json '{"title":"Senior Python Developer","employer":"BWI GmbH","city":"Berlin"}'
```

### Combined search

```bash
python3 job_search_mcp.py all "python developer" \
  --eligible-from DE --german-location Berlin --limit 10 --format table
```

### Inspect requests without spending a call

```bash
python3 job_search_mcp.py remote --query "python developer" --eligible-from DE --dry-run
```

`--dry-run` prints the JSON-RPC request and exits 0 without touching the network or quota. The body matches what the CLI sends to `POST /mcp`.

## Tool reference

All four tools are read-only. One tool call uses one call from your monthly plan. Invalid arguments return an MCP tool error (`result.isError: true`) with HTTP 200. Missing or wrong tokens return HTTP 401. Quota or rate limits return HTTP 429.

| Tool | Inputs | Returns |
| --- | --- | --- |
| `search_remote_jobs` | `queries` (1-10), `platforms`, `eligible_from`, `include_unclear_eligibility`, `exclude_hybrid`, `visa_sponsorship_only`, `min_salary_usd`, `salary_only`, `job_types`, `seniority_levels`, `exclude_keywords`, `company_keywords`, `location_keywords`, `posted_within_days`, `include_description`, `fields`, `limit` | `jobs`, `count`, `limit`, `dropped_invalid_urls`, `sources_failed`. Each job carries `remote_scope` (`worldwide`, `restricted`, `unknown`), `eligible_locations`, `eligibility_evidence` (the exact employer quote), `work_arrangement`, `visa_sponsorship`, salary fields and a validated canonical `url`. |
| `search_german_jobs` | `keywords`, `locations`, `radius_km` (0-200), `offer_type` (`1` Employment, `2` Self-employment, `4` Ausbildung, `34` Internship), `work_schedules` (`vz`, `tz`, `snw`, `ho`, `mj`), `posted_within_days`, `include_temporary_agencies`, `include_description`, `fields`, `limit` | `jobs`, `count`, `limit`, `dropped_invalid_urls`, `sources_failed`. Each job carries `reference`, `title`, `employer`, `city`, `region`, `home_office_possible`, `details_available` and the canonical `https://www.arbeitsagentur.de/jobsuche/jobdetail/{reference}` URL. |
| `get_german_job_details` | `reference` (required), `fallback_summary`, `include_description` (default true) | Full description and public `contact_emails` / `contact_phones` when available. On HTTP 404 or missing detail fields it returns `details_available: false`, `fallback_reason`, the fallback summary fields and the canonical Arbeitsagentur URL instead of failing. |
| `search_all_jobs` | `query` (required), `eligible_from`, `german_locations`, `exclude_hybrid`, `visa_sponsorship_only`, `posted_within_days`, `include_description`, `fields`, `limit` | `jobs`, `count`, `remote_count`, `german_count`, `limit`, `dropped_invalid_urls`, `sources_succeeded`, `sources_failed`. Per-source failures are isolated so one broken board does not fail the call. |

The full machine-readable contract is in [openapi-3.1.json](openapi-3.1.json), with ready-to-run requests in [postman_collection.json](postman_collection.json).

## Python client

```python
from job_search_mcp import MCPClient

client = MCPClient(token="YOUR_MCPIZE_API_KEY")
result = client.search_remote_jobs(
    queries=["python developer"],
    eligible_from=["DE"],
    exclude_hybrid=True,
    limit=5,
)
for job in result["jobs"]:
    print(job["title"], job["remote_scope"], job["url"])
```

`MCPClient` exposes `health()`, `list_tools()`, `call_tool(name, arguments)` and the four convenience methods `search_remote_jobs`, `search_german_jobs`, `get_german_job_details` and `search_all_jobs`. It uses only the Python standard library and handles both JSON and SSE (`text/event-stream`) MCP responses.

## Verified sample result

Captured from a live call on 2026-12-16 with `search_remote_jobs` (`queries=["python developer"]`, `eligible_from=["DE"]`, `exclude_hybrid=true`, `limit=1`). Exact response:

```json
{
  "jobs": [
    {
      "title": "Infrastructure Security Engineer",
      "company": "lemon.io",
      "platform": "workingnomads",
      "remote_scope": "restricted",
      "eligible_locations": [
        "United States",
        "Canada",
        "Mexico",
        "European Union",
        "United Kingdom",
        "Norway",
        "Switzerland",
        "Iceland"
      ],
      "visa_sponsorship": null,
      "salary": null,
      "url": "https://www.workingnomads.com/job/go/2100640/"
    }
  ],
  "count": 1,
  "limit": 1,
  "dropped_invalid_urls": 0,
  "sources_failed": []
}
```

Full saved responses: [examples/sample-remote-output.json](examples/sample-remote-output.json) and [examples/sample-german-output.json](examples/sample-german-output.json). A live German search for `Python` in `Berlin` (limit 2) returned reference `12336-a26f539j0456738-S` (BWI GmbH, Berlin) with canonical URL `https://www.arbeitsagentur.de/jobsuche/jobdetail/12336-a26f539j0456738-S`. A live `search_all_jobs` call returned `count: 3`, `remote_count: 2`, `german_count: 1`, `sources_succeeded: ["remote_boards", "arbeitsagentur"]` and no failed sources.

## Plans and pricing

| Plan | Price | Monthly calls | Notes |
| --- | --- | --- | --- |
| Free | $0/month | 50 calls | No credit card required |
| Individual | $5/month | 500 calls | Best for active job seekers; $0.01/call |
| Power | $9/month | 2,000 calls | For daily multi-role searches; $0.0045/call |

1 tool call = 1 call. Up to 30 jobs per call. Cancel anytime, no annual lock-in. Create a key and see current terms on the [live listing](https://mcpize.com/mcp/job-search-remote-german-jobs?utm_source=github_oss&utm_medium=readme&utm_campaign=job_search_mcp_starter).

## FAQ

**Which remote job boards does the server search?**
Seven boards: Arbeitnow, Jobicy, Himalayas, RemoteOK, Remotive, Working Nomads and We Work Remotely.

**How does country-checked remote eligibility work?**
Pass `eligible_from` with country names or ISO-2 codes such as `["DE"]`, `["IN"]` or `["Europe"]`. Worldwide jobs pass. Restricted jobs pass only when their `eligible_locations` match your country or region. Every result includes `remote_scope`, `eligible_locations` and `eligibility_evidence`, the exact sentence from the employer text. Use `include_unclear_eligibility: true` to keep jobs that state no country rule.

**Can it search German Arbeitsagentur jobs for Ausbildung, Minijob or Homeoffice?**
Yes. `search_german_jobs` accepts `offer_type: "4"` for Ausbildung or dual study, `work_schedules: ["ho", "mj"]` for Homeoffice and Minijob, and `radius_km` up to 200 around German cities or postcodes. `get_german_job_details` returns descriptions and public contact emails or phones.

**What happens when an Arbeitsagentur job detail page returns 404?**
`get_german_job_details` never crashes the call. It returns `details_available: false`, a `fallback_reason`, any `fallback_summary` fields you supplied, and the canonical `https://www.arbeitsagentur.de/jobsuche/jobdetail/{reference}` URL.

**How does this compare with other job search MCP servers?**
[Live Job Search](https://mcpize.com/mcp/livejobsearch) starts paid plans at $9/month for 1,000 calls and lists 34 boards, without the same employer-quote eligibility check. [ATS Jobs](https://mcpize.com/mcp/ats-jobs) targets recruiters at $12 to $39/month and notes an irregular index refresh. [Remote Jobs & ATS Data Intelligence](https://mcpize.com/mcp/jobs-data-intelligence) costs $9 to $29/month for 20 B2B tools. [Greenhouse Jobs Search](https://mcpize.com/mcp/greenhouse-jobs-search) costs $10/month and covers one ATS source. Job Search MCP starts at $5/month for 500 calls, includes a free 50-call tier, and combines remote eligibility checking with Germany's federal Arbeitsagentur board.

**Which MCP clients set the bearer token header?**
Claude Code, Claude Desktop, Cursor and any client that supports remote Streamable HTTP servers with custom headers. The [Postman collection](postman_collection.json) covers the raw JSON-RPC requests for other clients. For custom integrations, send `Accept: application/json, text/event-stream`; the server may answer with JSON or SSE, and the CLI handles both.

## Localized docs

Localized store listing metadata, landing copy, AI-search fact sheets and schema.org JSON-LD for German (`de`), Spanish (`es`), French (`fr`), Brazilian Portuguese (`pt-BR`), Japanese (`ja`) and Korean (`ko`) live in [`i18n/`](i18n/README.md). All six locales keep the same endpoints, tool names, plan names, prices and quotas as this English README, and every localized landing page links back to the live listing with UTM attribution. The origin server also serves the pack at `/i18n` once deployed.

## Tests and development

```bash
python3 -m unittest discover -s tests -v
python3 job_search_mcp.py remote --query "python developer" --eligible-from DE --dry-run
```

The offline suite starts a local HTTP MCP server and exercises `health`, `tools`, all four tools, JSON and SSE responses, 401/429 errors, MCP tool errors, CSV and table output, OpenAPI references and documentation links. A live contract test runs when `JOB_SEARCH_MCP_LIVE_TOKEN` is set (with `JOB_SEARCH_MCP_LIVE_URL` optional):

```bash
JOB_SEARCH_MCP_LIVE_TOKEN="YOUR_MCPIZE_API_KEY" \
JOB_SEARCH_MCP_LIVE_URL="https://job-search-remote-german-jobs.mcpize.run/mcp" \
python3 -m unittest tests.contract.test_mcp_contract -v
```

## License and attribution

MIT. See [LICENSE](LICENSE). The hosted product, plans and API key live at [Job Search MCP on MCPize](https://mcpize.com/mcp/job-search-remote-german-jobs?utm_source=github_oss&utm_medium=readme&utm_campaign=job_search_mcp_starter). Data sources belong to their respective job boards and Arbeitsagentur; this CLI only calls the hosted MCP server.
