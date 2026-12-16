---
name: job-search-mcp-starter
description: Search remote jobs across 7 job boards with country-checked remote eligibility plus Germany's federal Arbeitsagentur Jobsuche from the terminal or Python. Use when a user wants remote roles they can legally do from a given country, visa-sponsoring or salary-filtered remote jobs, German jobs (including Ausbildung, Minijob, Homeoffice or Arbeitsagentur reference details), or a scriptable client for the hosted Job Search MCP server.
---

# Job Search MCP Starter

Zero-dependency Python CLI and client for the hosted Job Search MCP server. It searches Arbeitnow, Jobicy, Himalayas, RemoteOK, Remotive, Working Nomads and We Work Remotely with country-checked eligibility, plus Germany's federal Arbeitsagentur board. One tool call returns up to 30 jobs (default 15).

- Free CLI docs: https://github.com/benthepythondev00/job-search-mcp-starter/blob/main/README.md
- Source and issues: https://github.com/benthepythondev00/job-search-mcp-starter
- Live listing and API key: https://mcpize.com/mcp/job-search-remote-german-jobs?utm_source=agent-skill&utm_medium=skill-md&utm_campaign=job_search_mcp_starter
- Plans: Free 50 calls/month (no card), Individual $5/month (500 calls), Power $9/month (2,000 calls). 1 tool call = 1 call.

## Setup

Requires Python 3.9+. No dependencies, no local MCP server.

```bash
git clone https://github.com/benthepythondev00/job-search-mcp-starter.git
cd job-search-mcp-starter
export JOB_SEARCH_MCP_TOKEN="YOUR_MCPIZE_API_KEY"
```

Get an MCPize API key from the live listing. The CLI reads `--token`, then `JOB_SEARCH_MCP_TOKEN`, then `MCPIZE_API_KEY`. The default MCP endpoint is `https://job-search-remote-german-jobs.mcpize.run/mcp`.

## Commands

```bash
python3 job_search_mcp.py health
python3 job_search_mcp.py tools
python3 job_search_mcp.py remote --query "python developer" --eligible-from DE --exclude-hybrid --limit 10
python3 job_search_mcp.py german --keyword Softwareentwickler --location Berlin --offer-type 4 --work-schedule ho
python3 job_search_mcp.py details 12336-a26f539j0456738-S --summary-json '{"title":"Senior Python Developer","employer":"BWI GmbH","city":"Berlin"}'
python3 job_search_mcp.py all "python developer" --eligible-from DE --german-location Berlin --limit 10
```

Add `--format json|table|csv`, `--out FILE` or `--dry-run` to any command. `--dry-run` prints the JSON-RPC request and spends no call. `--url` targets a self-hosted endpoint instead of the MCPize gateway.

## Tools and arguments

- `search_remote_jobs`: `queries` (1-10), `platforms` (arbeitnow, jobicy, himalayas, remoteok, remotive, workingnomads, weworkremotely), `eligible_from` (country names or ISO-2 codes such as `DE`, `US`, `IN`, `Europe`), `include_unclear_eligibility`, `exclude_hybrid`, `visa_sponsorship_only`, `min_salary_usd`, `salary_only`, `job_types`, `seniority_levels`, `exclude_keywords`, `company_keywords`, `location_keywords`, `posted_within_days`, `include_description`, `fields`, `limit`. Returns `jobs`, `count`, `limit`, `dropped_invalid_urls`, `sources_failed`. Each job carries `remote_scope` (`worldwide`, `restricted`, `unknown`), `eligible_locations`, `eligibility_evidence` (exact employer quote), `visa_sponsorship`, salary fields and a validated canonical `url`.
- `search_german_jobs`: `keywords`, `locations` (German cities, regions or postcodes), `radius_km` (0-200, default 50), `offer_type` (`1` Employment, `2` Self-employment, `4` Ausbildung/dual study, `34` Internship), `work_schedules` (`vz`, `tz`, `snw`, `ho` Homeoffice, `mj` Minijob), `posted_within_days` (0-100, default 14), `include_temporary_agencies`, `include_description`, `fields`, `limit`. Returns `jobs`, `count`, `limit`, `dropped_invalid_urls`, `sources_failed`.
- `get_german_job_details`: `reference` (required), `fallback_summary` (object), `include_description` (default true). Returns description and public `contact_emails` / `contact_phones`. On HTTP 404 or missing detail fields it returns `details_available: false`, `fallback_reason`, the fallback summary and canonical URL `https://www.arbeitsagentur.de/jobsuche/jobdetail/{reference}` instead of failing.
- `search_all_jobs`: `query` (required), `eligible_from`, `german_locations`, `exclude_hybrid`, `visa_sponsorship_only`, `posted_within_days`, `include_description`, `fields`, `limit`. Returns `jobs`, `count`, `remote_count`, `german_count`, `limit`, `dropped_invalid_urls`, `sources_succeeded`, `sources_failed`.

## Python client

```python
from job_search_mcp import MCPClient

client = MCPClient(token="YOUR_MCPIZE_API_KEY")
result = client.search_remote_jobs(queries=["python developer"], eligible_from=["DE"], exclude_hybrid=True, limit=5)
print(result["count"], result["jobs"][0]["url"])
```

## Limits and failures

- Missing or wrong token: HTTP 401. Quota or rate limit: HTTP 429. Invalid tool arguments: HTTP 200 with `result.isError: true`; the CLI prints the tool error and exits 1.
- Each tools/call consumes one monthly call. Discovery (`initialize`, `tools/list`) does not consume a call.
- The CLI handles both JSON and SSE (`text/event-stream`) MCP responses. It keeps bearer tokens out of output and error messages.

## Scope

The server is read-only job search. It does not apply for jobs, message employers or store CVs. The paid hosted service, plans and API keys live at the live listing above; the starter repository is MIT-licensed.
