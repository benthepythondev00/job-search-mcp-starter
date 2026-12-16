"""Contract tests: start a local MCP HTTP server and call every CLI command and tool end to end."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BUNDLE_ROOT = Path(__file__).resolve().parents[2]
if str(BUNDLE_ROOT) not in sys.path:
    sys.path.insert(0, str(BUNDLE_ROOT))

import job_search_mcp as cli  # noqa: E402

TOKEN = "contract-token-12345"
REMOTE_JOBS = [
    {
        "source_group": "remote",
        "job_id": "rm-1",
        "title": "Senior Python Engineer",
        "company": "Acme Cloud",
        "location": "Remote - Europe",
        "platform": "himalayas",
        "sources": ["himalayas", "remotive"],
        "remote_scope": "restricted",
        "eligible_locations": ["Germany", "Europe"],
        "eligibility_evidence": "Must be based in Germany or the EU.",
        "work_arrangement": "remote",
        "visa_sponsorship": True,
        "visa_sponsorship_evidence": "Visa sponsorship available for EU relocation.",
        "salary": "$110k-$140k",
        "salary_usd_yearly_min": 110000,
        "salary_usd_yearly_max": 140000,
        "job_type": "full-time",
        "seniority": "senior",
        "posted_date": "2026-12-10",
        "url": "https://himalayas.app/companies/acme/jobs/senior-python-engineer",
        "application_url": None,
        "url_valid": True,
        "apply_url_status": "canonical",
    },
    {
        "source_group": "remote",
        "job_id": "rm-2",
        "title": "Backend Developer",
        "company": "Beispiel GmbH",
        "location": "Worldwide",
        "platform": "jobicy",
        "sources": ["jobicy"],
        "remote_scope": "worldwide",
        "eligible_locations": [],
        "eligibility_evidence": "Work from anywhere.",
        "work_arrangement": "remote",
        "visa_sponsorship": None,
        "visa_sponsorship_evidence": None,
        "salary": None,
        "salary_usd_yearly_min": None,
        "salary_usd_yearly_max": None,
        "job_type": "full-time",
        "seniority": "unspecified",
        "posted_date": "2026-12-11",
        "url": "https://jobicy.com/jobs/123-backend-developer",
        "application_url": None,
        "url_valid": True,
        "apply_url_status": "canonical",
    },
]
GERMAN_JOBS = [
    {
        "source_group": "german",
        "reference": "10000-1200000000-S",
        "title": "Senior Python Developer",
        "occupation": "Informatik",
        "employer": "BWI GmbH",
        "city": "Berlin",
        "postal_code": "10115",
        "region": "Berlin",
        "country": "Deutschland",
        "home_office_possible": True,
        "home_office_type": "teilweise",
        "full_time": True,
        "offer_type": "1",
        "published_at": "2026-12-10",
        "entry_date": "2027-01-01",
        "compensation": "Auf Anfrage",
        "contact_emails": [],
        "contact_phones": [],
        "details_available": True,
        "url": "https://www.arbeitsagentur.de/jobsuche/jobdetail/10000-1200000000-S",
        "application_url": None,
        "url_valid": True,
        "apply_url_status": "canonical",
    },
    {
        "source_group": "german",
        "reference": "10000-1300000000-S",
        "title": "Data Engineer",
        "occupation": "Informatik",
        "employer": "via Futuri GmbH",
        "city": "Berlin",
        "postal_code": "10115",
        "region": "Berlin",
        "country": "Deutschland",
        "home_office_possible": False,
        "home_office_type": None,
        "full_time": True,
        "offer_type": "1",
        "published_at": "2026-12-09",
        "entry_date": None,
        "compensation": None,
        "contact_emails": [],
        "contact_phones": [],
        "details_available": True,
        "url": "https://www.arbeitsagentur.de/jobsuche/jobdetail/10000-1300000000-S",
        "application_url": None,
        "url_valid": True,
        "apply_url_status": "canonical",
    },
]
TOOL_DEFS = [
    {"name": name, "description": f"{name} tool", "inputSchema": {"type": "object", "properties": {}}}
    for name in cli.TOOL_NAMES
]


class MCPHandler(BaseHTTPRequestHandler):
    mode = "sse"
    token = TOKEN
    requests: list[dict] = []

    def log_message(self, format, *args):  # noqa: A002
        return

    def _send(self, status, payload, content_type="application/json", headers=None):
        body = payload if isinstance(payload, (bytes, str)) else json.dumps(payload)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _send_rpc(self, request_id, result):
        message = {"jsonrpc": "2.0", "id": request_id, "result": result}
        if self.mode == "json":
            self._send(200, message)
        else:
            body = "event: message\ndata: " + json.dumps(message) + "\n\n"
            self._send(200, body, "text/event-stream")

    def _tool_result(self, payload):
        return {
            "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
            "structuredContent": payload,
        }

    def _tool_error(self, text):
        return {"isError": True, "content": [{"type": "text", "text": text}]}

    def do_GET(self):  # noqa: N802
        if self.path == "/health":
            self._send(200, {"status": "healthy"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):  # noqa: N802
        if self.path != "/mcp":
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except ValueError:
            self._send(
                400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
            )
            return
        type(self).requests.append(
            {
                "auth": self.headers.get("Authorization"),
                "accept": self.headers.get("Accept"),
                "content_type": self.headers.get("Content-Type"),
                "payload": payload,
            }
        )
        method = payload.get("method")
        request_id = payload.get("id")
        if method == "initialize":
            self._send_rpc(
                request_id,
                {
                    "protocolVersion": "2025-06-18",
                    "serverInfo": {"name": "Job Search MCP Contract Stub", "version": "1.0.0"},
                    "capabilities": {"tools": {}},
                },
            )
            return
        if method == "tools/list":
            self._send_rpc(request_id, {"tools": TOOL_DEFS})
            return
        if method != "tools/call":
            self._send_rpc(request_id, {})
            return
        if self.headers.get("Authorization") != f"Bearer {self.token}":
            self._send(
                401,
                {"error": "Bearer token required"},
                headers={"WWW-Authenticate": "Bearer"},
            )
            return
        params = payload.get("params") or {}
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name == "search_remote_jobs":
            if arguments.get("queries") == ["rate-limit"]:
                self._send(429, {"error": "rate limit exceeded"}, headers={"Retry-After": "60"})
                return
            limit = max(1, min(30, int(arguments.get("limit") or 15)))
            jobs = REMOTE_JOBS[:limit]
            result = {
                "jobs": jobs,
                "count": len(jobs),
                "limit": limit,
                "dropped_invalid_urls": 1,
                "sources_failed": [{"source": "remoteok", "error": "board timeout"}],
            }
            self._send_rpc(request_id, self._tool_result(result))
            return
        if name == "search_german_jobs":
            if str(arguments.get("offer_type") or "1") not in ("1", "2", "4", "34"):
                self._send_rpc(request_id, self._tool_error("offer_type must be one of: 1, 2, 4, 34."))
                return
            limit = max(1, min(30, int(arguments.get("limit") or 15)))
            jobs = GERMAN_JOBS[:limit]
            result = {
                "jobs": jobs,
                "count": len(jobs),
                "limit": limit,
                "dropped_invalid_urls": 0,
                "sources_failed": [],
            }
            self._send_rpc(request_id, self._tool_result(result))
            return
        if name == "get_german_job_details":
            reference = str(arguments.get("reference") or "").strip()
            if not reference:
                self._send_rpc(request_id, self._tool_error("Provide a valid Arbeitsagentur reference number."))
                return
            fallback = arguments.get("fallback_summary") or {}
            result = {
                "source_group": "german",
                "reference": reference,
                "title": fallback.get("title"),
                "employer": fallback.get("employer"),
                "city": fallback.get("city"),
                "region": None,
                "country": "Deutschland",
                "contact_emails": [],
                "contact_phones": [],
                "details_available": False,
                "fallback_reason": "detail_endpoint_404",
                "url": f"https://www.arbeitsagentur.de/jobsuche/jobdetail/{reference}",
                "application_url": None,
                "url_valid": True,
                "apply_url_status": "canonical",
            }
            self._send_rpc(request_id, self._tool_result(result))
            return
        if name == "search_all_jobs":
            query = str(arguments.get("query") or "").strip()
            if not query or query == "tool-error":
                self._send_rpc(request_id, self._tool_error("Give a search query."))
                return
            limit = max(1, min(30, int(arguments.get("limit") or 15)))
            if query == "one-source-down":
                result = {
                    "jobs": GERMAN_JOBS[:1],
                    "count": 1,
                    "remote_count": 0,
                    "german_count": 1,
                    "limit": limit,
                    "dropped_invalid_urls": 0,
                    "sources_succeeded": ["arbeitsagentur"],
                    "sources_failed": [{"source": "remote_boards", "error": "timed out"}],
                }
                self._send_rpc(request_id, self._tool_result(result))
                return
            remote_count = max(1, (limit + 1) // 2)
            german_count = max(1, limit - remote_count)
            remote_jobs = REMOTE_JOBS[:remote_count]
            german_jobs = GERMAN_JOBS[:german_count]
            jobs = remote_jobs + german_jobs
            result = {
                "jobs": jobs,
                "count": len(jobs),
                "remote_count": len(remote_jobs),
                "german_count": len(german_jobs),
                "limit": limit,
                "dropped_invalid_urls": 0,
                "sources_succeeded": ["remote_boards", "arbeitsagentur"],
                "sources_failed": [],
            }
            self._send_rpc(request_id, self._tool_result(result))
            return
        self._send_rpc(request_id, self._tool_error(f"Unknown tool: {name}"))


class ContractServer:
    def __init__(self, mode="sse"):
        handler = type("Handler", (MCPHandler,), {"mode": mode, "requests": []})
        self.handler = handler
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        host, port = self.httpd.server_address
        self.base = f"http://{host}:{port}"
        self.endpoint = self.base + "/mcp"

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def set_mode(self, mode):
        self.handler.mode = mode

    @property
    def requests(self):
        return self.handler.requests


def run_cli(args, endpoint, token=TOKEN, extra_env=None):
    env = {
        **os.environ,
        "JOB_SEARCH_MCP_TOKEN": token,
        "MCPIZE_API_KEY": "",
    }
    env.update(extra_env or {})
    return subprocess.run(
        [sys.executable, str(BUNDLE_ROOT / "job_search_mcp.py"), *args, "--url", endpoint],
        cwd=str(BUNDLE_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


class OfflineContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ContractServer(mode="sse")

    @classmethod
    def tearDownClass(cls):
        cls.server.close()

    def test_health_and_tools_discovery(self):
        r = run_cli(["health"], self.server.endpoint)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), {"status": "healthy"})

        r_tools = run_cli(["tools"], self.server.endpoint, token="")
        self.assertEqual(r_tools.returncode, 0, r_tools.stderr)
        tools = json.loads(r_tools.stdout)
        self.assertEqual(sorted(t["name"] for t in tools), sorted(cli.TOOL_NAMES))

        r_unknown = run_cli(["tools"], self.server.endpoint + "/", token="")
        self.assertEqual(r_unknown.returncode, 0, r_unknown.stderr)

    def test_remote_search_truth_and_error_paths(self):
        r = run_cli(
            [
                "remote",
                "--query",
                "python developer",
                "--eligible-from",
                "DE",
                "--exclude-hybrid",
                "--limit",
                "5",
            ],
            self.server.endpoint,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["count"], 2)
        self.assertEqual(data["limit"], 5)
        self.assertEqual(data["dropped_invalid_urls"], 1)
        self.assertEqual(data["sources_failed"], [{"source": "remoteok", "error": "board timeout"}])
        self.assertEqual([j["title"] for j in data["jobs"]], ["Senior Python Engineer", "Backend Developer"])
        self.assertEqual(data["jobs"][0]["remote_scope"], "restricted")
        self.assertEqual(data["jobs"][0]["eligible_locations"], ["Germany", "Europe"])
        self.assertEqual(
            data["jobs"][0]["url"],
            "https://himalayas.app/companies/acme/jobs/senior-python-engineer",
        )
        self.assertTrue(data["jobs"][0]["visa_sponsorship"])
        self.assertEqual(data["jobs"][0]["salary"], "$110k-$140k")

        # Verify the wire requests: initialize then tools/call with mapped arguments and Bearer auth.
        calls = [
            req for req in self.server.requests if req["payload"].get("method") == "tools/call"
        ]
        self.assertTrue(calls)
        last = calls[-1]
        self.assertEqual(last["auth"], f"Bearer {TOKEN}")
        self.assertIn("application/json", last["content_type"])
        self.assertIn("text/event-stream", last["accept"])
        self.assertEqual(
            last["payload"]["params"],
            {
                "name": "search_remote_jobs",
                "arguments": {
                    "queries": ["python developer"],
                    "eligible_from": ["DE"],
                    "exclude_hybrid": True,
                    "limit": 5,
                },
            },
        )

        r_limit = run_cli(["remote", "--query", "python", "--limit", "1", "--format", "table"], self.server.endpoint)
        self.assertEqual(r_limit.returncode, 0, r_limit.stderr)
        self.assertIn("Senior Python Engineer", r_limit.stdout)
        self.assertNotIn("Backend Developer", r_limit.stdout)

        r_quota = run_cli(["remote", "--query", "rate-limit"], self.server.endpoint)
        self.assertEqual(r_quota.returncode, 1)
        self.assertIn("HTTP 429", r_quota.stderr)

    def test_json_and_sse_transport_modes(self):
        self.server.set_mode("json")
        try:
            r = run_cli(["german", "--keyword", "Python", "--location", "Berlin", "--limit", "2"], self.server.endpoint)
            self.assertEqual(r.returncode, 0, r.stderr)
            data = json.loads(r.stdout)
            self.assertEqual(data["count"], 2)
            self.assertEqual(data["jobs"][0]["reference"], "10000-1200000000-S")
            self.assertEqual(
                data["jobs"][0]["url"],
                "https://www.arbeitsagentur.de/jobsuche/jobdetail/10000-1200000000-S",
            )
            calls = [
                req for req in self.server.requests if req["payload"].get("method") == "tools/call"
            ]
            self.assertEqual(
                calls[-1]["payload"]["params"]["arguments"],
                {"keywords": ["Python"], "locations": ["Berlin"], "limit": 2},
            )
        finally:
            self.server.set_mode("sse")

    def test_german_table_csv_and_details_fallback(self):
        r_table = run_cli(
            [
                "german",
                "--keyword",
                "Python",
                "--location",
                "Berlin",
                "--offer-type",
                "4",
                "--work-schedule",
                "ho",
                "--limit",
                "1",
                "--format",
                "table",
            ],
            self.server.endpoint,
        )
        self.assertEqual(r_table.returncode, 0, r_table.stderr)
        self.assertIn("Senior Python Developer", r_table.stdout)
        self.assertIn("BWI GmbH", r_table.stdout)
        calls = [req for req in self.server.requests if req["payload"].get("method") == "tools/call"]
        self.assertEqual(
            calls[-1]["payload"]["params"]["arguments"],
            {
                "keywords": ["Python"],
                "locations": ["Berlin"],
                "offer_type": "4",
                "work_schedules": ["ho"],
                "limit": 1,
            },
        )

        r_csv = run_cli(
            ["german", "--keyword", "Python", "--format", "csv"],
            self.server.endpoint,
        )
        self.assertEqual(r_csv.returncode, 0, r_csv.stderr)
        self.assertTrue(r_csv.stdout.startswith("source_group,title,"))
        self.assertIn("10000-1200000000-S", r_csv.stdout)

        r_details = run_cli(
            [
                "details",
                "00000-0000000000-TEST",
                "--summary-json",
                '{"title":"Contract Test Entwickler","employer":"Test GmbH","city":"Berlin"}',
                "--no-description",
            ],
            self.server.endpoint,
        )
        self.assertEqual(r_details.returncode, 0, r_details.stderr)
        detail = json.loads(r_details.stdout)
        self.assertEqual(detail["reference"], "00000-0000000000-TEST")
        self.assertEqual(detail["title"], "Contract Test Entwickler")
        self.assertEqual(detail["employer"], "Test GmbH")
        self.assertEqual(detail["city"], "Berlin")
        self.assertEqual(
            detail["url"],
            "https://www.arbeitsagentur.de/jobsuche/jobdetail/00000-0000000000-TEST",
        )
        self.assertIs(detail["details_available"], False)
        self.assertEqual(detail["fallback_reason"], "detail_endpoint_404")
        calls = [req for req in self.server.requests if req["payload"].get("method") == "tools/call"]
        self.assertEqual(
            calls[-1]["payload"]["params"]["arguments"],
            {
                "reference": "00000-0000000000-TEST",
                "fallback_summary": {
                    "title": "Contract Test Entwickler",
                    "employer": "Test GmbH",
                    "city": "Berlin",
                },
                "include_description": False,
            },
        )

    def test_all_jobs_combined_and_source_isolation(self):
        r = run_cli(
            [
                "all",
                "python developer",
                "--eligible-from",
                "DE",
                "--german-location",
                "Berlin",
                "--limit",
                "4",
            ],
            self.server.endpoint,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["count"], 4)
        self.assertEqual(data["remote_count"], 2)
        self.assertEqual(data["german_count"], 2)
        self.assertEqual(data["limit"], 4)
        self.assertEqual(data["sources_succeeded"], ["remote_boards", "arbeitsagentur"])
        self.assertEqual(data["sources_failed"], [])
        self.assertEqual(
            [j["source_group"] for j in data["jobs"]],
            ["remote", "remote", "german", "german"],
        )
        calls = [req for req in self.server.requests if req["payload"].get("method") == "tools/call"]
        self.assertEqual(
            calls[-1]["payload"]["params"]["arguments"],
            {
                "query": "python developer",
                "eligible_from": ["DE"],
                "german_locations": ["Berlin"],
                "limit": 4,
            },
        )

        r_partial = run_cli(["all", "one-source-down", "--limit", "2"], self.server.endpoint)
        self.assertEqual(r_partial.returncode, 0, r_partial.stderr)
        partial = json.loads(r_partial.stdout)
        self.assertEqual(partial["count"], 1)
        self.assertEqual(partial["remote_count"], 0)
        self.assertEqual(partial["german_count"], 1)
        self.assertEqual(partial["sources_succeeded"], ["arbeitsagentur"])
        self.assertEqual(partial["sources_failed"][0]["source"], "remote_boards")

    def test_auth_quota_and_tool_error_contracts(self):
        r_wrong = run_cli(["remote", "--query", "python"], self.server.endpoint, token="wrong-token")
        self.assertEqual(r_wrong.returncode, 1)
        self.assertIn("HTTP 401", r_wrong.stderr)
        self.assertNotIn("wrong-token", r_wrong.stderr)

        r_no_token = run_cli(["remote", "--query", "python"], self.server.endpoint, token="")
        self.assertEqual(r_no_token.returncode, 1)
        self.assertIn("token", r_no_token.stderr.lower())

        r_tool_err = run_cli(["all", "tool-error"], self.server.endpoint)
        self.assertEqual(r_tool_err.returncode, 1)
        self.assertIn("Tool error", r_tool_err.stderr)

        client = cli.MCPClient(endpoint=self.server.endpoint, token=TOKEN)
        with self.assertRaises(cli.MCPError) as ctx:
            client.call_tool("search_german_jobs", {"offer_type": "999"})
        self.assertIn("offer_type", str(ctx.exception))

        with self.assertRaises(cli.MCPError):
            cli.MCPClient(endpoint=self.server.endpoint, token=TOKEN).call_tool("unknown_tool", {})

        # Raw protocol guards: malformed JSON -> 400 -32700; unauthenticated tools/call -> 401.
        req_bad = urllib.request.Request(
            self.server.endpoint,
            data=b"{not-valid-json",
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(req_bad, timeout=5)
        self.assertEqual(exc.exception.code, 400)
        body = json.loads(exc.exception.read().decode())
        self.assertEqual(body["error"]["code"], -32700)

        req_unauth = urllib.request.Request(
            self.server.endpoint,
            data=json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "search_remote_jobs", "arguments": {}},
                }
            ).encode(),
            method="POST",
            headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
        )
        with self.assertRaises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(req_unauth, timeout=5)
        self.assertEqual(exc.exception.code, 401)
        self.assertEqual(exc.exception.headers.get("WWW-Authenticate"), "Bearer")


LIVE_TOKEN = os.environ.get("JOB_SEARCH_MCP_LIVE_TOKEN", "").strip()
LIVE_URL = os.environ.get(
    "JOB_SEARCH_MCP_LIVE_URL", "https://job-search-remote-german-jobs.mcpize.run/mcp"
).strip()


@unittest.skipUnless(LIVE_TOKEN, "set JOB_SEARCH_MCP_LIVE_TOKEN to run the live contract test")
class LiveContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        extra = json.loads(os.environ.get("JOB_SEARCH_MCP_EXTRA_HEADERS", "{}") or "{}")
        cls.client = cli.MCPClient(endpoint=LIVE_URL, token=LIVE_TOKEN, extra_headers=extra)

    def test_health_and_tool_list(self):
        health = self.client.health()
        self.assertEqual(health.get("status"), "healthy")
        tools = self.client.list_tools()
        self.assertEqual(sorted(t["name"] for t in tools), sorted(cli.TOOL_NAMES))

    def test_remote_search_live_shape(self):
        data = self.client.search_remote_jobs(
            queries=["python developer"],
            eligible_from=["DE"],
            exclude_hybrid=True,
            limit=2,
            fields=[
                "title",
                "company",
                "platform",
                "remote_scope",
                "eligible_locations",
                "eligibility_evidence",
                "visa_sponsorship",
                "url",
            ],
        )
        for key in ("jobs", "count", "limit", "dropped_invalid_urls", "sources_failed"):
            self.assertIn(key, data)
        self.assertEqual(data["count"], len(data["jobs"]))
        self.assertEqual(data["limit"], 2)
        self.assertGreaterEqual(data["count"], 1)
        for job in data["jobs"]:
            self.assertTrue(job["title"])
            self.assertIn(job["remote_scope"], ("worldwide", "restricted", "unknown"))
            self.assertIsInstance(job["eligible_locations"], list)
            self.assertTrue(job["url"].startswith("https://"))

    def test_german_search_and_details_fallback_live(self):
        data = self.client.search_german_jobs(
            keywords=["Python"],
            locations=["Berlin"],
            limit=2,
            fields=["reference", "title", "employer", "city", "url"],
        )
        self.assertEqual(data["count"], len(data["jobs"]))
        self.assertEqual(data["limit"], 2)
        self.assertGreaterEqual(data["count"], 1)
        first = data["jobs"][0]
        self.assertTrue(first["reference"])
        self.assertEqual(
            first["url"],
            "https://www.arbeitsagentur.de/jobsuche/jobdetail/" + first["reference"],
        )

        known_ref = "00000-0000000000-TEST"
        detail = self.client.get_german_job_details(
            reference=known_ref,
            fallback_summary={"title": "Live Contract Entwickler", "employer": "Test GmbH", "city": "Berlin"},
        )
        self.assertEqual(detail["reference"], known_ref)
        self.assertEqual(detail["title"], "Live Contract Entwickler")
        self.assertEqual(detail["employer"], "Test GmbH")
        self.assertEqual(detail["city"], "Berlin")
        self.assertEqual(
            detail["url"], f"https://www.arbeitsagentur.de/jobsuche/jobdetail/{known_ref}"
        )
        self.assertIs(detail["details_available"], False)
        self.assertIsNotNone(detail["fallback_reason"])

    def test_all_jobs_live_shape(self):
        data = self.client.search_all_jobs(
            query="python developer",
            eligible_from=["DE"],
            german_locations=["Berlin"],
            limit=3,
            fields=["title", "company", "employer", "city", "remote_scope", "url"],
        )
        self.assertEqual(data["count"], len(data["jobs"]))
        self.assertLessEqual(data["count"], 3)
        self.assertEqual(data["remote_count"] + data["german_count"], data["count"])
        self.assertTrue(data["sources_succeeded"])
        self.assertIsInstance(data["sources_failed"], list)


if __name__ == "__main__":
    unittest.main()
