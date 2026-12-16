#!/usr/bin/env python3
"""Zero-dependency CLI and Python client for the hosted Job Search MCP server.

Searches 7 remote job boards with country-checked remote eligibility plus Germany's
federal Arbeitsagentur Jobsuche board over the Model Context Protocol (Streamable HTTP).

Live listing: https://mcpize.com/mcp/job-search-remote-german-jobs
Docs: https://github.com/benthepythondev00/job-search-mcp-starter
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Iterable, Sequence

__version__ = "1.0.0"

DEFAULT_ENDPOINT = "https://job-search-remote-german-jobs.mcpize.run/mcp"
LISTING_URL = (
    "https://mcpize.com/mcp/job-search-remote-german-jobs"
    "?utm_source=github_oss&utm_medium=readme&utm_campaign=job_search_mcp_starter"
)
TOKEN_ENV_VARS = ("JOB_SEARCH_MCP_TOKEN", "MCPIZE_API_KEY")
USER_AGENT = f"job-search-mcp-starter/{__version__}"

PLATFORMS = (
    "arbeitnow",
    "jobicy",
    "himalayas",
    "remoteok",
    "remotive",
    "workingnomads",
    "weworkremotely",
)
JOB_TYPES = ("full-time", "part-time", "contract", "freelance", "internship")
SENIORITY_LEVELS = ("entry", "senior", "lead", "manager", "executive", "unspecified")
OFFER_TYPES = ("1", "2", "4", "34")
WORK_SCHEDULES = ("vz", "tz", "snw", "ho", "mj")

TOOL_NAMES = (
    "search_remote_jobs",
    "search_german_jobs",
    "get_german_job_details",
    "search_all_jobs",
)

CSV_COLUMN_ORDER = (
    "source_group",
    "title",
    "company",
    "employer",
    "location",
    "city",
    "region",
    "country",
    "platform",
    "sources",
    "remote_scope",
    "eligible_locations",
    "visa_sponsorship",
    "work_arrangement",
    "salary",
    "salary_usd_yearly_min",
    "salary_usd_yearly_max",
    "job_type",
    "seniority",
    "posted_date",
    "reference",
    "offer_type",
    "home_office_possible",
    "published_at",
    "url",
)

TABLE_COLUMN_ORDER = (
    "title",
    "company",
    "employer",
    "location",
    "city",
    "platform",
    "remote_scope",
    "eligible_locations",
    "visa_sponsorship",
    "salary",
    "home_office_possible",
    "reference",
    "url",
)


class MCPError(RuntimeError):
    """A network, authentication, quota, or MCP protocol failure."""


def _endpoint_urls(endpoint: str) -> tuple[str, str]:
    """Return (mcp_endpoint, health_url) for an MCP endpoint or base URL."""
    parsed = urllib.parse.urlsplit(endpoint.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("--url must be an http:// or https:// URL")
    path = parsed.path.rstrip("/")
    if not path:
        path = "/mcp"
    mcp_url = urllib.parse.urlunsplit(
        (parsed.scheme, parsed.netloc, path, parsed.query, parsed.fragment)
    )
    if path.endswith("/mcp"):
        health_path = path[: -len("/mcp")] + "/health"
    else:
        health_path = "/health"
    health_url = urllib.parse.urlunsplit(
        (parsed.scheme, parsed.netloc, health_path, "", "")
    )
    return mcp_url, health_url


def _decode_mcp_body(body: str, content_type: str = "") -> dict[str, Any]:
    """Decode an MCP Streamable HTTP response, either application/json or text/event-stream."""
    text = body.strip()
    if not text:
        raise MCPError("Empty response from the MCP server.")
    is_sse = "text/event-stream" in content_type.lower() or text.startswith(
        ("event:", "data:")
    )
    if is_sse:
        messages: list[Any] = []
        for block in re.split(r"\r?\n\r?\n", text):
            data_lines = [
                line[len("data:") :].strip()
                for line in block.splitlines()
                if line.startswith("data:")
            ]
            if not data_lines:
                continue
            try:
                messages.append(json.loads("\n".join(data_lines)))
            except ValueError:
                continue
        for message in messages:
            if isinstance(message, dict) and ("result" in message or "error" in message):
                return message
        for message in messages:
            if isinstance(message, dict):
                return message
        raise MCPError("Could not decode the SSE response from the MCP server.")
    try:
        parsed = json.loads(text)
    except ValueError as exc:
        raise MCPError(f"Could not decode the MCP response as JSON: {exc}") from exc
    if isinstance(parsed, list):
        for item in parsed:
            if isinstance(item, dict) and ("result" in item or "error" in item):
                return item
        if parsed and isinstance(parsed[0], dict):
            return parsed[0]
        raise MCPError("Unexpected empty JSON-RPC batch response from the MCP server.")
    if not isinstance(parsed, dict):
        raise MCPError("Unexpected response shape from the MCP server.")
    return parsed


def _tool_text(result: dict[str, Any]) -> str:
    parts: list[str] = []
    for item in result.get("content") or []:
        if isinstance(item, dict) and item.get("type") == "text":
            text = item.get("text")
            if isinstance(text, str):
                parts.append(text)
    return "\n".join(parts).strip()


class MCPClient:
    """Minimal Streamable HTTP MCP client for the Job Search MCP server (stdlib only)."""

    def __init__(
        self,
        endpoint: str = DEFAULT_ENDPOINT,
        token: str | None = None,
        timeout: float = 45.0,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.endpoint, self.health_url = _endpoint_urls(endpoint)
        self.token = (token or "").strip() or None
        self.timeout = float(timeout)
        self.extra_headers = dict(extra_headers or {})
        self._request_id = 0
        self._initialized = False

    def _headers(self, *, json_body: bool = True) -> dict[str, str]:
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json, text/event-stream"}
        if json_body:
            headers["Content-Type"] = "application/json"
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        headers.update(self.extra_headers)
        return headers

    def _http(
        self,
        url: str,
        *,
        method: str = "GET",
        payload: dict[str, Any] | None = None,
        json_body: bool = True,
        auth_required_hint: str = "",
    ) -> tuple[str, str]:
        data = None
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers=self._headers(json_body=json_body or payload is not None),
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8", errors="replace")
                return raw, response.headers.get("content-type", "")
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read().decode("utf-8", errors="replace")[:240].strip()
            except Exception:  # noqa: BLE001
                detail = ""
            if exc.code == 401:
                hint = auth_required_hint or (
                    "Check your MCP token (JOB_SEARCH_MCP_TOKEN or MCPIZE_API_KEY) and endpoint."
                )
                raise MCPError(f"Authentication failed (HTTP 401). {hint}") from exc
            if exc.code == 429:
                raise MCPError(
                    "Rate limit or monthly quota reached (HTTP 429). "
                    "Wait for the window to reset or check your plan at "
                    "https://mcpize.com/mcp/job-search-remote-german-jobs."
                ) from exc
            suffix = f": {detail}" if detail else ""
            raise MCPError(f"MCP request failed (HTTP {exc.code}){suffix}") from exc
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            raise MCPError(f"Could not reach the MCP server at {url}: {reason}") from exc
        except TimeoutError as exc:
            raise MCPError(f"The MCP server at {url} timed out after {self.timeout:g}s.") from exc

    def _rpc(
        self,
        method: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self._request_id += 1
        payload: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": self._request_id,
            "method": method,
        }
        if params is not None:
            payload["params"] = params
        raw, content_type = self._http(
            self.endpoint, method="POST", payload=payload, json_body=True
        )
        message = _decode_mcp_body(raw, content_type)
        if "error" in message and message["error"]:
            error = message["error"]
            if isinstance(error, dict):
                code = error.get("code")
                text = error.get("message") or json.dumps(error, ensure_ascii=False)
                raise MCPError(f"MCP error {code}: {text}")
            raise MCPError(f"MCP error: {error}")
        result = message.get("result")
        return result if isinstance(result, dict) else {}

    def initialize(self) -> dict[str, Any]:
        if not self._initialized:
            self._initialized = True
            return self._rpc(
                "initialize",
                {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "job-search-mcp-starter", "version": __version__},
                },
            )
        return {}

    def list_tools(self) -> list[dict[str, Any]]:
        self.initialize()
        result = self._rpc("tools/list", {})
        tools = result.get("tools")
        return tools if isinstance(tools, list) else []

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.token:
            raise MCPError(
                "An MCP token is required for tool calls. Set JOB_SEARCH_MCP_TOKEN or "
                "MCPIZE_API_KEY, or pass --token. Create a key from the live listing: "
                f"{LISTING_URL}"
            )
        self.initialize()
        result = self._rpc("tools/call", {"name": name, "arguments": arguments or {}})
        if result.get("isError"):
            text = _tool_text(result) or "Tool call failed."
            raise MCPError(f"Tool error: {text}")
        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            return structured
        text = _tool_text(result)
        if text:
            try:
                parsed = json.loads(text)
            except ValueError:
                return {"text": text}
            if isinstance(parsed, dict):
                return parsed
            return {"data": parsed}
        return {}

    def health(self) -> dict[str, Any]:
        raw, _ = self._http(self.health_url, method="GET", json_body=False)
        try:
            parsed = json.loads(raw)
        except ValueError as exc:
            raise MCPError(f"Health endpoint returned non-JSON: {raw[:120]}") from exc
        return parsed if isinstance(parsed, dict) else {"status": str(parsed)}

    def search_remote_jobs(self, **arguments: Any) -> dict[str, Any]:
        return self.call_tool("search_remote_jobs", arguments)

    def search_german_jobs(self, **arguments: Any) -> dict[str, Any]:
        return self.call_tool("search_german_jobs", arguments)

    def get_german_job_details(self, **arguments: Any) -> dict[str, Any]:
        return self.call_tool("get_german_job_details", arguments)

    def search_all_jobs(self, **arguments: Any) -> dict[str, Any]:
        return self.call_tool("search_all_jobs", arguments)


def _comma_list(values: Iterable[str] | None) -> list[str]:
    items: list[str] = []
    for value in values or []:
        for part in str(value).split(","):
            part = part.strip()
            if part:
                items.append(part)
    return items


def _json_ready(value: Any) -> Any:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return ""
    return value


def _rows_from(data: Any) -> tuple[list[dict[str, Any]], bool]:
    if isinstance(data, dict) and isinstance(data.get("jobs"), list):
        rows = [r for r in data["jobs"] if isinstance(r, dict)]
        return rows, True
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)], False
    if isinstance(data, dict):
        return [data], False
    return [], False


def _csv_columns(rows: Sequence[dict[str, Any]]) -> list[str]:
    present = {key for row in rows for key in row}
    ordered = [col for col in CSV_COLUMN_ORDER if col in present]
    ordered.extend(sorted(present - set(ordered)))
    return ordered


def format_csv(data: Any) -> str:
    rows, _ = _rows_from(data)
    if not rows:
        return ""
    columns = _csv_columns(rows)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({col: _json_ready(row.get(col)) for col in columns})
    return buffer.getvalue()


def _cell(value: Any) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return "yes" if value else "no"
    if value is None:
        return ""
    return str(value)


def format_table(data: Any) -> str:
    rows, is_job_result = _rows_from(data)
    if rows:
        present = {key for row in rows for key in row}
        if is_job_result:
            columns = [col for col in TABLE_COLUMN_ORDER if col in present]
            columns.extend(sorted(present - set(columns)))
        else:
            columns = sorted(present)
        cells = [[_cell(row.get(col)) for col in columns] for row in rows]
        widths = [len(col) for col in columns]
        for line in cells:
            for idx, value in enumerate(line):
                widths[idx] = max(widths[idx], len(value))
        header = " | ".join(col.ljust(widths[i]) for i, col in enumerate(columns))
        divider = "-+-".join("-" * width for width in widths)
        body = [" | ".join(value.ljust(widths[i]) for i, value in enumerate(line)) for line in cells]
        return "\n".join([header, divider, *body]) + "\n"
    if isinstance(data, dict):
        width = max((len(str(k)) for k in data), default=0)
        return "\n".join(f"{str(k).ljust(width)}: {_cell(v)}" for k, v in data.items()) + "\n"
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def format_output(data: Any, fmt: str) -> str:
    if fmt == "json":
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if fmt == "table":
        return format_table(data)
    if fmt == "csv":
        return format_csv(data)
    raise ValueError(f"unsupported format: {fmt}")


def build_remote_arguments(ns: argparse.Namespace) -> dict[str, Any]:
    args: dict[str, Any] = {}
    if ns.query:
        args["queries"] = [q.strip() for q in ns.query if q and q.strip()]
    if ns.platform:
        args["platforms"] = _comma_list(ns.platform)
    if ns.eligible_from:
        args["eligible_from"] = _comma_list(ns.eligible_from)
    if ns.include_unclear_eligibility:
        args["include_unclear_eligibility"] = True
    if ns.exclude_hybrid:
        args["exclude_hybrid"] = True
    if ns.visa_sponsorship_only:
        args["visa_sponsorship_only"] = True
    if ns.min_salary_usd:
        args["min_salary_usd"] = ns.min_salary_usd
    if ns.salary_only:
        args["salary_only"] = True
    if ns.job_type:
        args["job_types"] = _comma_list(ns.job_type)
    if ns.seniority:
        args["seniority_levels"] = _comma_list(ns.seniority)
    if ns.exclude_keyword:
        args["exclude_keywords"] = _comma_list(ns.exclude_keyword)
    if ns.company_keyword:
        args["company_keywords"] = _comma_list(ns.company_keyword)
    if ns.location_keyword:
        args["location_keywords"] = _comma_list(ns.location_keyword)
    if ns.posted_within_days is not None:
        args["posted_within_days"] = ns.posted_within_days
    if ns.include_description:
        args["include_description"] = True
    if ns.fields:
        args["fields"] = _comma_list(ns.fields)
    if ns.limit is not None:
        args["limit"] = ns.limit
    return args


def build_german_arguments(ns: argparse.Namespace) -> dict[str, Any]:
    args: dict[str, Any] = {}
    if ns.keyword:
        args["keywords"] = _comma_list(ns.keyword)
    if ns.location:
        args["locations"] = _comma_list(ns.location)
    if ns.radius_km is not None:
        args["radius_km"] = ns.radius_km
    if ns.offer_type is not None:
        args["offer_type"] = ns.offer_type
    if ns.work_schedule:
        args["work_schedules"] = _comma_list(ns.work_schedule)
    if ns.posted_within_days is not None:
        args["posted_within_days"] = ns.posted_within_days
    if ns.include_temporary_agencies:
        args["include_temporary_agencies"] = True
    if ns.include_description:
        args["include_description"] = True
    if ns.fields:
        args["fields"] = _comma_list(ns.fields)
    if ns.limit is not None:
        args["limit"] = ns.limit
    return args


def build_details_arguments(ns: argparse.Namespace) -> dict[str, Any]:
    reference = str(ns.reference or "").strip()
    if not reference:
        raise ValueError("reference must not be empty")
    args: dict[str, Any] = {"reference": reference}
    if ns.summary_json:
        try:
            summary = json.loads(ns.summary_json)
        except ValueError as exc:
            raise ValueError(f"--summary-json is not valid JSON: {exc}") from exc
        if not isinstance(summary, dict):
            raise ValueError("--summary-json must be a JSON object")
        args["fallback_summary"] = summary
    if ns.no_description:
        args["include_description"] = False
    return args


def build_all_arguments(ns: argparse.Namespace) -> dict[str, Any]:
    query = str(ns.query or "").strip()
    if not query:
        raise ValueError("query must not be empty")
    args: dict[str, Any] = {"query": query}
    if ns.eligible_from:
        args["eligible_from"] = _comma_list(ns.eligible_from)
    if ns.german_location:
        args["german_locations"] = _comma_list(ns.german_location)
    if ns.exclude_hybrid:
        args["exclude_hybrid"] = True
    if ns.visa_sponsorship_only:
        args["visa_sponsorship_only"] = True
    if ns.posted_within_days is not None:
        args["posted_within_days"] = ns.posted_within_days
    if ns.include_description:
        args["include_description"] = True
    if ns.fields:
        args["fields"] = _comma_list(ns.fields)
    if ns.limit is not None:
        args["limit"] = ns.limit
    return args


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--url", default=DEFAULT_ENDPOINT, help="MCP endpoint URL")
    parser.add_argument(
        "--token",
        default=None,
        help="Bearer token (default: JOB_SEARCH_MCP_TOKEN or MCPIZE_API_KEY env var)",
    )
    parser.add_argument("--timeout", type=float, default=45.0, help="Request timeout in seconds")
    parser.add_argument(
        "--format", choices=("json", "table", "csv"), default="json", help="Output format"
    )
    parser.add_argument("--out", help="Write output to a file instead of stdout")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the JSON-RPC request without calling the server",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="job_search_mcp.py",
        description=(
            "Search remote jobs (7 boards) and German Arbeitsagentur jobs through the hosted "
            "Job Search MCP server."
        ),
        epilog=f"Live listing and API key: {LISTING_URL}",
    )
    parser.add_argument("--version", action="version", version=f"job-search-mcp {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    health = sub.add_parser("health", help="Check the server (or gateway) health endpoint")
    _add_common(health)

    tools = sub.add_parser("tools", help="List the MCP tools exposed by the server")
    _add_common(tools)

    remote = sub.add_parser("remote", help="Search 7 remote job boards with eligibility filters")
    _add_common(remote)
    remote.add_argument("--query", action="append", help="Search query (repeatable, max 10)")
    remote.add_argument("--platform", action="append", help="Board: " + ", ".join(PLATFORMS))
    remote.add_argument(
        "--eligible-from",
        action="append",
        help="Country name or ISO-2 code where you can work, e.g. DE or US (comma-separated or repeatable)",
    )
    remote.add_argument(
        "--include-unclear-eligibility",
        action="store_true",
        help="Keep jobs that state no country or worldwide rule when --eligible-from is set",
    )
    remote.add_argument("--exclude-hybrid", action="store_true", help="Drop hybrid/office-days roles")
    remote.add_argument(
        "--visa-sponsorship-only",
        action="store_true",
        help="Keep only jobs whose text explicitly offers visa sponsorship",
    )
    remote.add_argument("--min-salary-usd", type=int, default=0, help="Minimum yearly salary in USD")
    remote.add_argument("--salary-only", action="store_true", help="Keep only jobs with salary data")
    remote.add_argument("--job-type", action="append", help="Job type: " + ", ".join(JOB_TYPES))
    remote.add_argument(
        "--seniority", action="append", help="Seniority: " + ", ".join(SENIORITY_LEVELS)
    )
    remote.add_argument("--exclude-keyword", action="append", help="Drop jobs containing these terms")
    remote.add_argument("--company-keyword", action="append", help="Keep jobs matching company names")
    remote.add_argument("--location-keyword", action="append", help="Keep jobs matching location text")
    remote.add_argument("--posted-within-days", type=int, help="Only jobs posted within N days (0-365)")
    remote.add_argument("--include-description", action="store_true", help="Include full descriptions")
    remote.add_argument("--fields", action="append", help="Field names to keep per job row")
    remote.add_argument("--limit", type=int, help="Jobs to return (1-30, default 15)")

    german = sub.add_parser("german", help="Search Germany's Arbeitsagentur Jobsuche board")
    _add_common(german)
    german.add_argument("--keyword", action="append", help="Role or skill, e.g. Softwareentwickler")
    german.add_argument("--location", action="append", help="German city, region, or postcode")
    german.add_argument("--radius-km", type=int, help="Search radius in km (0-200, default 50)")
    german.add_argument(
        "--offer-type",
        choices=OFFER_TYPES,
        help="1 Employment, 2 Self-employment, 4 Ausbildung, 34 Internship",
    )
    german.add_argument(
        "--work-schedule",
        action="append",
        help="vz Full-time, tz Part-time, snw Shift/night/weekend, ho Homeoffice, mj Minijob",
    )
    german.add_argument("--posted-within-days", type=int, help="Maximum posting age in days (0-100)")
    german.add_argument(
        "--include-temporary-agencies",
        action="store_true",
        help="Include Zeitarbeit / temporary-work agencies",
    )
    german.add_argument("--include-description", action="store_true", help="Include descriptions")
    german.add_argument("--fields", action="append", help="Field names to keep per job row")
    german.add_argument("--limit", type=int, help="Jobs to return (1-30, default 15)")

    details = sub.add_parser("details", help="Fetch details and public contacts for one reference")
    _add_common(details)
    details.add_argument("reference", help="Arbeitsagentur Referenznummer from the german command")
    details.add_argument(
        "--summary-json",
        help="Optional search-row JSON object used as fallback if the detail endpoint returns 404",
    )
    details.add_argument(
        "--no-description", action="store_true", help="Exclude the full description text"
    )

    all_jobs = sub.add_parser("all", help="Search remote boards and Arbeitsagentur in one call")
    _add_common(all_jobs)
    all_jobs.add_argument("query", help="Role or skill to search across both sources")
    all_jobs.add_argument("--eligible-from", action="append", help="Country name or ISO-2 code")
    all_jobs.add_argument("--german-location", action="append", help="German city or region")
    all_jobs.add_argument("--exclude-hybrid", action="store_true", help="Drop hybrid remote roles")
    all_jobs.add_argument(
        "--visa-sponsorship-only", action="store_true", help="Keep only visa-sponsoring roles"
    )
    all_jobs.add_argument("--posted-within-days", type=int, help="Maximum posting age in days")
    all_jobs.add_argument("--include-description", action="store_true", help="Include descriptions")
    all_jobs.add_argument("--fields", action="append", help="Field names to keep per job row")
    all_jobs.add_argument("--limit", type=int, help="Total combined jobs to return (1-30, default 15)")

    return parser


def _resolve_token(ns: argparse.Namespace) -> str | None:
    if ns.token:
        return ns.token.strip() or None
    for name in TOKEN_ENV_VARS:
        value = os.environ.get(name)
        if value and value.strip():
            return value.strip()
    return None


def _emit(text: str, out: str | None) -> None:
    if out and out != "-":
        with open(out, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    else:
        sys.stdout.write(text)


def _dry_run_payload(ns: argparse.Namespace, tool_name: str | None, args: dict[str, Any] | None) -> Any:
    if ns.command == "health":
        return {"method": "GET", "url": _endpoint_urls(ns.url)[1]}
    if ns.command == "tools":
        return {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": args or {}},
    }


def run(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    ns = parser.parse_args(argv)
    tool_name: str | None = None
    arguments: dict[str, Any] | None = None
    if ns.command == "remote":
        tool_name, arguments = "search_remote_jobs", build_remote_arguments(ns)
    elif ns.command == "german":
        tool_name, arguments = "search_german_jobs", build_german_arguments(ns)
    elif ns.command == "details":
        tool_name, arguments = "get_german_job_details", build_details_arguments(ns)
    elif ns.command == "all":
        tool_name, arguments = "search_all_jobs", build_all_arguments(ns)

    if ns.dry_run:
        payload = _dry_run_payload(ns, tool_name, arguments)
        _emit(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", ns.out)
        return 0

    token = _resolve_token(ns)
    client = MCPClient(endpoint=ns.url, token=token, timeout=ns.timeout)

    if ns.command == "health":
        data: Any = client.health()
    elif ns.command == "tools":
        data = client.list_tools()
    elif tool_name is not None:
        data = client.call_tool(tool_name, arguments or {})
    else:  # pragma: no cover - argparse requires a subcommand
        parser.error("unknown command")
        return 2

    _emit(format_output(data, ns.format), ns.out)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    try:
        return run(argv)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except MCPError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
