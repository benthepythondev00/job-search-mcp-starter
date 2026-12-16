"""Unit tests for the Job Search MCP starter CLI, schemas and docs contracts."""

from __future__ import annotations

import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

BUNDLE_ROOT = Path(__file__).resolve().parents[1]
if str(BUNDLE_ROOT) not in sys.path:
    sys.path.insert(0, str(BUNDLE_ROOT))

import job_search_mcp as cli  # noqa: E402

RAW_REMOTE = {
    "jobs": [
        {
            "source_group": "remote",
            "title": "Senior Python Engineer",
            "company": "Acme Cloud",
            "platform": "himalayas",
            "sources": ["himalayas", "remotive"],
            "remote_scope": "restricted",
            "eligible_locations": ["Germany", "Europe"],
            "eligibility_evidence": "Must be based in Germany or the EU.",
            "visa_sponsorship": True,
            "salary": "$110k-$140k",
            "url": "https://himalayas.app/companies/acme/jobs/senior-python-engineer",
            "application_url": None,
            "url_valid": True,
            "apply_url_status": "canonical",
        },
        {
            "source_group": "remote",
            "title": "Backend Developer",
            "company": "Beispiel GmbH",
            "platform": "jobicy",
            "sources": ["jobicy"],
            "remote_scope": "worldwide",
            "eligible_locations": [],
            "eligibility_evidence": "Work from anywhere.",
            "visa_sponsorship": None,
            "salary": None,
            "url": "https://jobicy.com/jobs/123-backend-developer",
            "application_url": None,
            "url_valid": True,
            "apply_url_status": "canonical",
        },
    ],
    "count": 2,
    "limit": 5,
    "dropped_invalid_urls": 1,
    "sources_failed": [{"source": "remoteok", "error": "board timeout"}],
}

RAW_GERMAN = {
    "jobs": [
        {
            "source_group": "german",
            "reference": "10000-1200000000-S",
            "title": "Senior Python Developer",
            "employer": "BWI GmbH",
            "city": "Berlin",
            "region": "Berlin",
            "country": "Deutschland",
            "home_office_possible": True,
            "details_available": True,
            "url": "https://www.arbeitsagentur.de/jobsuche/jobdetail/10000-1200000000-S",
            "url_valid": True,
            "apply_url_status": "canonical",
        }
    ],
    "count": 1,
    "limit": 2,
    "dropped_invalid_urls": 0,
    "sources_failed": [],
}

RAW_DETAIL = {
    "source_group": "german",
    "reference": "00000-0000000000-TEST",
    "title": "Contract Test Entwickler",
    "employer": "Test GmbH",
    "city": "Berlin",
    "contact_emails": [],
    "contact_phones": [],
    "url": "https://www.arbeitsagentur.de/jobsuche/jobdetail/00000-0000000000-TEST",
    "url_valid": True,
    "apply_url_status": "canonical",
    "details_available": False,
    "fallback_reason": "detail_endpoint_404",
}

RAW_ALL = {
    "jobs": [RAW_REMOTE["jobs"][0], RAW_GERMAN["jobs"][0]],
    "count": 2,
    "remote_count": 1,
    "german_count": 1,
    "limit": 4,
    "dropped_invalid_urls": 0,
    "sources_succeeded": ["remote_boards", "arbeitsagentur"],
    "sources_failed": [],
}


def parse(argv):
    return cli.build_parser().parse_args(argv)


class EndpointAndTransportTests(unittest.TestCase):
    def test_endpoint_urls(self):
        self.assertEqual(
            cli._endpoint_urls("https://job-search-remote-german-jobs.mcpize.run/mcp"),
            (
                "https://job-search-remote-german-jobs.mcpize.run/mcp",
                "https://job-search-remote-german-jobs.mcpize.run/health",
            ),
        )
        self.assertEqual(
            cli._endpoint_urls("https://job-search-mcp.45-81-7-108.nip.io/"),
            (
                "https://job-search-mcp.45-81-7-108.nip.io/mcp",
                "https://job-search-mcp.45-81-7-108.nip.io/health",
            ),
        )
        with self.assertRaises(ValueError):
            cli._endpoint_urls("ftp://example.test/mcp")

    def test_decode_json_and_sse(self):
        msg = {"jsonrpc": "2.0", "id": 1, "result": {"ok": True}}
        self.assertEqual(cli._decode_mcp_body(json.dumps(msg), "application/json"), msg)
        sse = "event: message\ndata: " + json.dumps(msg) + "\n\n"
        self.assertEqual(cli._decode_mcp_body(sse, "text/event-stream"), msg)
        multi = (
            "event: message\ndata: {\"jsonrpc\":\"2.0\",\"method\":\"notifications/progress\"}\n\n"
            "event: message\ndata: {\"jsonrpc\":\"2.0\",\"id\":2,\"result\":{\"value\":7}}\n\n"
        )
        self.assertEqual(
            cli._decode_mcp_body(multi, "text/event-stream")["result"], {"value": 7}
        )
        with self.assertRaises(cli.MCPError):
            cli._decode_mcp_body("", "application/json")
        with self.assertRaises(cli.MCPError):
            cli._decode_mcp_body("not json", "application/json")

    def test_tool_result_prefers_structured_content_and_surfaces_tool_errors(self):
        result = {
            "content": [{"type": "text", "text": json.dumps({"jobs": [], "count": 0})}],
            "structuredContent": {"jobs": [], "count": 0},
        }
        self.assertEqual(cli._tool_text(result), '{"jobs": [], "count": 0}')

        class StubClient(cli.MCPClient):
            def __init__(self, payload):
                super().__init__(token="token")
                self._payload = payload
                self._initialized = True

            def _rpc(self, method, params=None):
                return self._payload

        ok = StubClient({"content": [{"type": "text", "text": '{"count":2,"jobs":[]}'}]})
        self.assertEqual(ok.call_tool("search_remote_jobs"), {"count": 2, "jobs": []})

        err = StubClient(
            {"isError": True, "content": [{"type": "text", "text": "offer_type must be one of: 1, 2, 4, 34."}]}
        )
        with self.assertRaises(cli.MCPError) as ctx:
            err.call_tool("search_german_jobs")
        self.assertIn("offer_type", str(ctx.exception))

        no_token = StubClient({})
        no_token.token = None
        with self.assertRaises(cli.MCPError) as ctx:
            no_token.call_tool("search_remote_jobs")
        self.assertIn("token", str(ctx.exception).lower())


class ArgumentMappingTests(unittest.TestCase):
    def test_remote_arguments(self):
        ns = parse(
            [
                "remote",
                "--query",
                "python developer",
                "--query",
                "backend",
                "--platform",
                "himalayas,remotive",
                "--eligible-from",
                "DE",
                "--eligible-from",
                "Europe",
                "--exclude-hybrid",
                "--visa-sponsorship-only",
                "--min-salary-usd",
                "90000",
                "--salary-only",
                "--job-type",
                "full-time,contract",
                "--seniority",
                "senior",
                "--exclude-keyword",
                "intern",
                "--company-keyword",
                "Acme",
                "--location-keyword",
                "Berlin",
                "--posted-within-days",
                "14",
                "--include-description",
                "--fields",
                "title,url",
                "--limit",
                "10",
            ]
        )
        self.assertEqual(
            cli.build_remote_arguments(ns),
            {
                "queries": ["python developer", "backend"],
                "platforms": ["himalayas", "remotive"],
                "eligible_from": ["DE", "Europe"],
                "exclude_hybrid": True,
                "visa_sponsorship_only": True,
                "min_salary_usd": 90000,
                "salary_only": True,
                "job_types": ["full-time", "contract"],
                "seniority_levels": ["senior"],
                "exclude_keywords": ["intern"],
                "company_keywords": ["Acme"],
                "location_keywords": ["Berlin"],
                "posted_within_days": 14,
                "include_description": True,
                "fields": ["title", "url"],
                "limit": 10,
            },
        )
        # Defaults stay out of the request so the server applies its own defaults.
        self.assertEqual(cli.build_remote_arguments(parse(["remote"])), {})

    def test_german_details_all_arguments(self):
        ns = parse(
            [
                "german",
                "--keyword",
                "Softwareentwickler",
                "--location",
                "Berlin,München",
                "--radius-km",
                "25",
                "--offer-type",
                "4",
                "--work-schedule",
                "ho,mj",
                "--posted-within-days",
                "30",
                "--include-temporary-agencies",
                "--include-description",
                "--fields",
                "reference,title",
                "--limit",
                "5",
            ]
        )
        self.assertEqual(
            cli.build_german_arguments(ns),
            {
                "keywords": ["Softwareentwickler"],
                "locations": ["Berlin", "München"],
                "radius_km": 25,
                "offer_type": "4",
                "work_schedules": ["ho", "mj"],
                "posted_within_days": 30,
                "include_temporary_agencies": True,
                "include_description": True,
                "fields": ["reference", "title"],
                "limit": 5,
            },
        )
        self.assertEqual(cli.build_german_arguments(parse(["german"])), {})

        details = parse(
            [
                "details",
                "10000-1200000000-S",
                "--summary-json",
                '{"title": "Dev", "city": "Berlin"}',
                "--no-description",
            ]
        )
        self.assertEqual(
            cli.build_details_arguments(details),
            {
                "reference": "10000-1200000000-S",
                "fallback_summary": {"title": "Dev", "city": "Berlin"},
                "include_description": False,
            },
        )
        self.assertEqual(
            cli.build_details_arguments(parse(["details", "abc"])), {"reference": "abc"}
        )
        with self.assertRaises(ValueError):
            cli.build_details_arguments(parse(["details", "abc", "--summary-json", "[1,2]"]))
        with self.assertRaises(ValueError):
            cli.build_details_arguments(parse(["details", "abc", "--summary-json", "{bad"]))

        all_ns = parse(
            [
                "all",
                "python developer",
                "--eligible-from",
                "DE",
                "--german-location",
                "Berlin",
                "--exclude-hybrid",
                "--visa-sponsorship-only",
                "--posted-within-days",
                "14",
                "--include-description",
                "--fields",
                "title,url",
                "--limit",
                "4",
            ]
        )
        self.assertEqual(
            cli.build_all_arguments(all_ns),
            {
                "query": "python developer",
                "eligible_from": ["DE"],
                "german_locations": ["Berlin"],
                "exclude_hybrid": True,
                "visa_sponsorship_only": True,
                "posted_within_days": 14,
                "include_description": True,
                "fields": ["title", "url"],
                "limit": 4,
            },
        )
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                parse(["german", "--offer-type", "999"])
        self.assertEqual(ctx.exception.code, 2)


class OutputAndDryRunTests(unittest.TestCase):
    def test_json_csv_and_table_output(self):
        as_json = cli.format_output(RAW_REMOTE, "json")
        self.assertEqual(json.loads(as_json), RAW_REMOTE)

        as_csv = cli.format_output(RAW_REMOTE, "csv")
        rows = list(csv.DictReader(io.StringIO(as_csv)))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["title"], "Senior Python Engineer")
        self.assertEqual(rows[0]["eligible_locations"], '["Germany", "Europe"]')
        self.assertEqual(rows[0]["visa_sponsorship"], "true")
        self.assertEqual(rows[1]["visa_sponsorship"], "")

        as_table = cli.format_output(RAW_GERMAN, "table")
        self.assertIn("Senior Python Developer", as_table)
        self.assertIn("BWI GmbH", as_table)
        self.assertIn("https://www.arbeitsagentur.de/jobsuche/jobdetail/10000-1200000000-S", as_table)
        detail_table = cli.format_output(RAW_DETAIL, "table")
        self.assertIn("details_available", detail_table)
        self.assertIn("details_available", detail_table)
        self.assertIn("no", detail_table)
        self.assertEqual(cli.format_csv({"jobs": [], "count": 0}), "")

    def test_dry_run_matches_documented_jsonrpc_without_network(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(
                ["remote", "--query", "python developer", "--eligible-from", "DE", "--exclude-hybrid", "--dry-run"]
            )
        self.assertEqual(code, 0)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["jsonrpc"], "2.0")
        self.assertEqual(payload["method"], "tools/call")
        self.assertEqual(payload["params"]["name"], "search_remote_jobs")
        self.assertEqual(
            payload["params"]["arguments"],
            {
                "queries": ["python developer"],
                "eligible_from": ["DE"],
                "exclude_hybrid": True,
            },
        )
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "request.json"
            self.assertEqual(
                cli.main(["german", "--keyword", "Python", "--dry-run", "--out", str(dest)]), 0
            )
            self.assertEqual(json.loads(dest.read_text())["params"]["name"], "search_german_jobs")

        health_out = io.StringIO()
        with contextlib.redirect_stdout(health_out):
            self.assertEqual(cli.main(["health", "--dry-run"]), 0)
        self.assertEqual(
            json.loads(health_out.getvalue()),
            {"method": "GET", "url": "https://job-search-remote-german-jobs.mcpize.run/health"},
        )

    def test_missing_token_is_reported_without_spilling_secrets(self):
        env_backup = {k: cli.os.environ.pop(k, None) for k in cli.TOKEN_ENV_VARS}
        try:
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = cli.main(["remote", "--query", "python", "--url", "http://127.0.0.1:9/mcp"])
            self.assertEqual(code, 1)
            self.assertIn("token", err.getvalue().lower())
            self.assertNotIn("Bearer", err.getvalue())
        finally:
            for key, value in env_backup.items():
                if value is not None:
                    cli.os.environ[key] = value


class SchemaAndDocsContractTests(unittest.TestCase):
    def _load(self, name):
        return json.loads((BUNDLE_ROOT / name).read_text(encoding="utf-8"))

    def _resolve(self, root, schema):
        if isinstance(schema, dict) and "$ref" in schema:
            ref = schema["$ref"]
            self.assertTrue(ref.startswith("#/"), ref)
            node = root
            for part in ref[2:].split("/"):
                node = node[part]
            return node
        return schema

    def _walk_refs(self, node, refs):
        if isinstance(node, dict):
            if "$ref" in node:
                refs.append(node["$ref"])
            for value in node.values():
                self._walk_refs(value, refs)
        elif isinstance(node, list):
            for value in node:
                self._walk_refs(value, refs)

    def _assert_schema(self, root, schema, value, path="$"):
        schema = self._resolve(root, schema)
        if "allOf" in schema:
            for part in schema["allOf"]:
                self._assert_schema(root, part, value, path)
            return
        if "oneOf" in schema or "anyOf" in schema:
            keyword = "oneOf" if "oneOf" in schema else "anyOf"
            matches = 0
            for part in schema[keyword]:
                try:
                    self._assert_schema(root, part, value, path)
                    matches += 1
                except AssertionError:
                    pass
            if keyword == "oneOf":
                self.assertEqual(matches, 1, f"{path} matched {matches} oneOf branches")
            else:
                self.assertGreaterEqual(matches, 1, f"{path} matched no anyOf branch")
            return
        if "const" in schema:
            self.assertEqual(value, schema["const"], path)
        if "enum" in schema:
            self.assertIn(value, schema["enum"], path)
        expected = schema.get("type")
        if expected is not None:
            types = expected if isinstance(expected, list) else [expected]

            def matches_type(kind):
                if kind == "object":
                    return isinstance(value, dict)
                if kind == "array":
                    return isinstance(value, list)
                if kind == "string":
                    return isinstance(value, str)
                if kind == "integer":
                    return isinstance(value, int) and not isinstance(value, bool)
                if kind == "number":
                    return isinstance(value, (int, float)) and not isinstance(value, bool)
                if kind == "boolean":
                    return isinstance(value, bool)
                if kind == "null":
                    return value is None
                return True

            if not any(matches_type(kind) for kind in types):
                raise AssertionError(
                    f"{path}: expected {types}, got {type(value).__name__} ({value!r})"
                )
        if isinstance(value, dict):
            for required in schema.get("required") or []:
                self.assertIn(required, value, f"{path}: missing required {required}")
            props = schema.get("properties") or {}
            for key, sub in props.items():
                if key in value:
                    self._assert_schema(root, sub, value[key], f"{path}.{key}")
            if schema.get("additionalProperties") is False:
                self.assertTrue(set(value) <= set(props), f"{path}: unexpected keys")
        if isinstance(value, list):
            if "maxItems" in schema:
                self.assertLessEqual(len(value), schema["maxItems"], path)
            if "items" in schema:
                for idx, item in enumerate(value):
                    self._assert_schema(root, schema["items"], item, f"{path}[{idx}]")

    def test_openapi_is_valid_and_matches_server_tool_contract(self):
        spec = self._load("openapi-3.1.json")
        self.assertEqual(spec["openapi"], "3.1.0")
        self.assertTrue(spec["info"]["title"])
        self.assertTrue(spec["info"]["version"])
        self.assertEqual({server["url"] for server in spec["servers"]} >= {
            "https://job-search-remote-german-jobs.mcpize.run",
            "https://job-search-mcp.45-81-7-108.nip.io",
        }, True)
        self.assertEqual(set(spec["paths"]), {"/health", "/mcp"})
        for path_item in spec["paths"].values():
            for op in path_item.values():
                self.assertTrue(op.get("operationId"))
                self.assertTrue(op.get("summary"))
                self.assertIn("200", op["responses"])

        refs = []
        self._walk_refs(spec, refs)
        self.assertTrue(refs)
        for ref in refs:
            self.assertIsNotNone(self._resolve(spec, {"$ref": ref}))

        request_schemas = {
            "search_remote_jobs": "SearchRemoteJobsRequest",
            "search_german_jobs": "SearchGermanJobsRequest",
            "get_german_job_details": "GetGermanJobDetailsRequest",
            "search_all_jobs": "SearchAllJobsRequest",
        }
        self.assertEqual(set(request_schemas), set(cli.TOOL_NAMES))
        arg_expectations = (
            ("search_remote_jobs", "SearchRemoteJobsArguments", ("queries", "eligible_from", "exclude_hybrid")),
            ("search_german_jobs", "SearchGermanJobsArguments", ("keywords", "locations", "offer_type")),
            ("get_german_job_details", "GetGermanJobDetailsArguments", ("reference", "fallback_summary")),
            ("search_all_jobs", "SearchAllJobsArguments", ("query", "german_locations")),
        )
        for tool, schema, keys in arg_expectations:
            props = spec["components"]["schemas"][schema]["properties"]
            for key in keys:
                self.assertIn(key, props, f"{schema} missing {key}")
        for tool, schema_name in request_schemas.items():
            self.assertIn(tool, json.dumps(spec["components"]["schemas"][schema_name]))

        # Every saved live output and every OpenAPI example must satisfy its response schema.
        self._assert_schema(spec, {"$ref": "#/components/schemas/RemoteJobsResult"}, RAW_REMOTE)
        self._assert_schema(spec, {"$ref": "#/components/schemas/GermanJobsResult"}, RAW_GERMAN)
        self._assert_schema(spec, {"$ref": "#/components/schemas/AllJobsResult"}, RAW_ALL)
        self._assert_schema(spec, {"$ref": "#/components/schemas/GermanJobDetail"}, RAW_DETAIL)
        sample_remote = self._load("examples/sample-remote-output.json")
        sample_german = self._load("examples/sample-german-output.json")
        self._assert_schema(spec, {"$ref": "#/components/schemas/RemoteJobsResult"}, sample_remote)
        self._assert_schema(spec, {"$ref": "#/components/schemas/GermanJobsResult"}, sample_german)
        self.assertEqual(sample_remote["count"], len(sample_remote["jobs"]))
        self.assertEqual(sample_remote["count"], 1)
        self.assertEqual(sample_german["count"], len(sample_german["jobs"]))

        body_examples = spec["paths"]["/mcp"]["post"]["requestBody"]["content"][
            "application/json"
        ]["examples"]
        request_schemas = spec["paths"]["/mcp"]["post"]["requestBody"]["content"][
            "application/json"
        ]["schema"]
        for name, example in body_examples.items():
            self._assert_schema(spec, request_schemas, example["value"], name)

    def test_postman_collection_contract(self):
        collection = self._load("postman_collection.json")
        self.assertEqual(
            collection["info"]["schema"],
            "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        )
        self.assertIn("https://mcpize.com/mcp/job-search-remote-german-jobs", collection["info"]["description"])
        variables = {v["key"]: v["value"] for v in collection["variable"]}
        for key in ("baseUrl", "originUrl", "token", "sampleReference"):
            self.assertIn(key, variables)
        names = [item["name"] for item in collection["item"]]
        self.assertGreaterEqual(len(names), 7)
        called_tools = set()
        for item in collection["item"]:
            request = item["request"]
            self.assertTrue(request["method"])
            self.assertTrue(request["url"]["raw"].startswith("{{"))
            self.assertTrue(item.get("event"), item["name"])
            script = json.dumps(item["event"])
            self.assertIn("pm.test", script)
            body = request.get("body")
            if body:
                payload = json.loads(body["raw"])
                if payload.get("method") == "tools/call":
                    called_tools.add(payload["params"]["name"])
                    self.assertTrue(payload["params"]["name"] in cli.TOOL_NAMES)
        self.assertEqual(called_tools, set(cli.TOOL_NAMES))
        # The API key request must be present plus a 401 auth guard example.
        self.assertTrue(any("401" in item["name"] for item in collection["item"]))
        whole = json.dumps(collection).lower()
        for forbidden in ("gumroad", "stripe.com", "rapidapi", "apify.com"):
            self.assertNotIn(forbidden, whole)

    def test_docs_metadata_and_attribution(self):
        readme = (BUNDLE_ROOT / "README.md").read_text(encoding="utf-8")
        skill = (BUNDLE_ROOT / "SKILL.md").read_text(encoding="utf-8")
        llms = (BUNDLE_ROOT / "llms.txt").read_text(encoding="utf-8")
        context7 = self._load("context7.json")
        apis = self._load("apis.json")
        mcp_config = self._load("examples/mcp-client-config.json")

        self.assertIn("https://mcpize.com/mcp/job-search-remote-german-jobs", readme)
        self.assertIn("https://mcpize.com/mcp/job-search-remote-german-jobs", skill)
        self.assertIn("https://mcpize.com/mcp/job-search-remote-german-jobs", llms)
        for tool in cli.TOOL_NAMES:
            self.assertIn(tool, readme)
            self.assertIn(tool, skill)
            self.assertIn(tool, llms)
            self.assertIn(tool, json.dumps(context7))
            self.assertIn(tool, json.dumps(apis))

        for doc in (readme, llms):
            self.assertIn("$5/month", doc)
            self.assertIn("$9/month", doc)
            self.assertIn("50 calls", doc)
        self.assertIn("50 calls", json.dumps(apis))
        self.assertIn("50 calls", json.dumps(context7))
        self.assertIn("$5/month", json.dumps(context7))

        self.assertTrue(skill.startswith("---\n"))
        frontmatter = skill.split("---\n", 2)[1]
        self.assertIn("name: job-search-mcp-starter", frontmatter)
        self.assertIn("description:", frontmatter)

        self.assertEqual(context7["$schema"], "https://context7.com/schema/context7.json")
        self.assertTrue(context7["rules"])
        self.assertEqual(apis["specificationVersion"], "0.19")
        self.assertEqual(apis["apis"][0]["baseURL"], "https://job-search-remote-german-jobs.mcpize.run")
        repo_base = "https://raw.githubusercontent.com/benthepythondev00/job-search-mcp-starter/main/"
        property_urls = {p["type"]: p["url"] for p in apis["apis"][0]["properties"]}
        for kind in ("OpenAPI", "Documentation", "GitHub", "Postman", "AI Skill", "LLMs", "Context7"):
            self.assertIn(kind, property_urls)
        github_base = "https://github.com/benthepythondev00/job-search-mcp-starter"
        for kind, url in property_urls.items():
            if kind in ("Documentation", "GitHub"):
                self.assertTrue(url.startswith(github_base), f"{kind}: {url}")
            else:
                self.assertTrue(url.startswith(repo_base), f"{kind}: {url}")
        self.assertEqual(
            mcp_config["mcpServers"]["job-search"]["url"],
            "https://job-search-remote-german-jobs.mcpize.run/mcp",
        )
        self.assertEqual(
            mcp_config["mcpServers"]["job-search"]["headers"]["Authorization"],
            "Bearer YOUR_MCPIZE_API_KEY",
        )
        for doc in (readme, skill, llms):
            self.assertNotIn("\u2014", doc)
            self.assertNotIn("\u2013", doc)
            self.assertNotIn("TODO", doc)

    def test_scope_guard_has_no_html_or_ui_files(self):
        forbidden_suffixes = {
            ".html",
            ".htm",
            ".css",
            ".scss",
            ".jsx",
            ".tsx",
            ".vue",
            ".svelte",
            ".astro",
            ".woff",
            ".woff2",
        }
        for path in BUNDLE_ROOT.rglob("*"):
            if path.is_file():
                self.assertNotIn(path.suffix.lower(), forbidden_suffixes, str(path))

    def test_sample_output_matches_readme_verified_example(self):
        readme = (BUNDLE_ROOT / "README.md").read_text(encoding="utf-8")
        sample = self._load("examples/sample-remote-output.json")
        first = sample["jobs"][0]
        for value in (first["title"], first["company"], first["url"]):
            self.assertIn(value, readme)
        self.assertIn('"count": 1', readme)
        german = self._load("examples/sample-german-output.json")
        ref = german["jobs"][0]["reference"]
        self.assertIn(ref, readme)
        self.assertIn("https://www.arbeitsagentur.de/jobsuche/jobdetail/" + ref, readme)


if __name__ == "__main__":
    unittest.main()
