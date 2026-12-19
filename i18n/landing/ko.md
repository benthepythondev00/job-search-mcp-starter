# Job Search MCP: 원격 채용(7개 사이트) 및 독일 채용(Arbeitsagentur)

7개 원격 채용 사이트(Arbeitnow, Jobicy, Himalayas, RemoteOK, Remotive, Working Nomads, We Work Remotely)의 국가별 원격 근무 자격을 확인하고 독일 연방고용청(Arbeitsagentur)의 채용 정보를 Claude 또는 Cursor에서 검색하세요. eligibleFrom으로 국가를 필터링하고 하이브리드 공고를 제외하며 지원 URL을 검증합니다. 무료 월 50회, 월 5달러 및 9달러 요금제, 연간 약정 없음.

_업데이트: 2026-12-19_

## Job Search MCP란 무엇인가요?

Job Search MCP는 구직자를 위한 호스팅 MCP 서버입니다. Claude, Cursor 또는 다른 MCP 클라이언트를 7개 원격 채용 사이트와 독일 연방고용청(Arbeitsagentur) 채용 검색에 연결합니다. 로컬에 Node나 Python을 설치할 필요가 없고 각 채용 사이트의 API 키를 관리할 필요도 없습니다. 호출당 기본 15개(최대 30개)의 채용을 반환하며, 원격 채용에는 근무 가능한 지역에 대한 고용주의 정확한 문구가 포함됩니다.

## 누구를 위한 서버인가요?

한국이나 다른 국가에서 원격 근무를 찾으면서 미국 전용 공고나 하이브리드 공고에 시간을 낭비하고 싶지 않은 개인 구직자에게 적합합니다. Ausbildung, 듀얼 학습, 인턴십, Minijob, Homeoffice를 포함해 독일 Arbeitsagentur에서 채용을 찾는 분에게도 유용합니다.

## 4개의 간결한 도구(도구 호출 1회 = 1회, 기본 15개, 최대 30개, 기본 컴팩트 출력)

- `search_remote_jobs`: `eligible_from`(국가명 또는 `DE`, `US`, `IN`, `Europe` 같은 ISO-2 코드), `exclude_hybrid`, `visa_sponsorship_only`, `min_salary_usd`, `job_types`, `seniority_levels`로 7개 원격 채용 사이트를 검색합니다. `remote_scope`(`worldwide`, `restricted`, `unknown`), `eligible_locations`, `eligibility_evidence`(고용주의 문구에서 그대로 인용한 문장)를 반환해 미국 전용 공고와 하이브리드 공고가 전 세계 검색에 섞이지 않게 합니다.
- `search_german_jobs`: 독일 연방고용청(Arbeitsagentur)의 채용 검색을 키워드, 독일 도시 또는 우편번호, 반경(0~200km), 모집 유형(고용, 자영업, Ausbildung/듀얼 학습, 인턴십), 근무 형태(`vz`, `tz`, `snw`, `ho` 재택근무, `mj` 미니잡)로 검색합니다.
- `get_german_job_details`: 독일 채용 참조 번호로 전체 설명과 고용주의 공개 이메일·전화번호를 가져옵니다. Arbeitsagentur가 HTTP 404를 반환하거나 상세 항목이 빠진 경우 실패하지 않고 `details_available: false`와 정규 URL `https://www.arbeitsagentur.de/jobsuche/jobdetail/{refnr}`을 반환하는 우아한 폴백을 수행합니다.
- `search_all_jobs`: 7개 원격 채용 사이트와 Arbeitsagentur를 한 번의 호출로 병렬 검색하고 소스별 오류를 `sources_failed`로 분리해, 사이트 하나가 중단되어도 전체 검색이 실패하지 않습니다.

## Claude, Cursor 또는 Claude Code 설정

MCPize 계정을 만들고 요금제를 선택해 API 키를 받으세요. 게이트웨이의 Streamable HTTP 엔드포인트는 `https://job-search-remote-german-jobs.mcpize.run/mcp`이며 `Authorization: Bearer YOUR_MCPIZE_API_KEY`로 호출합니다.

**Claude Code**

```bash
claude mcp add --transport http job-search https://job-search-remote-german-jobs.mcpize.run/mcp --header "Authorization: Bearer YOUR_MCPIZE_API_KEY"
```

**Cursor 또는 Claude Desktop용 JSON 설정**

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

JSON 설정을 `~/.cursor/mcp.json`, `.cursor/mcp.json` 또는 사용 중인 클라이언트의 MCP 설정에 추가하세요.

## 개인을 위한 단순한 요금제, 복잡한 크레딧 계산 없음, 연간 약정 없음

| 요금제 | 가격 | 월간 호출 | 결제 조건 |
|---|---|---|---|
| 무료 | 월 0달러 | 50회 | 신용카드 불필요 |
| Individual | 월 5달러 | 500회 | 도구 호출 1회 = 1회, 언제든 해지 가능 |
| Power | 월 9달러 | 2,000회 | 도구 호출 1회 = 1회, 언제든 해지 가능 |

## 자주 묻는 질문

### Claude에서 국가별로 원격 채용을 필터링하려면 어떻게 하나요?

`search_remote_jobs`를 호출할 때 `eligible_from`에 국가명 또는 ISO-2 코드(예: `["DE"]`, `["IN"]`, `["Europe"]`)를 넣고 `exclude_hybrid: true`를 설정하세요. 반환되는 각 채용에는 `remote_scope`, `eligible_locations`, 그리고 공고문의 정확한 인용인 `eligibility_evidence`가 포함됩니다.

### Arbeitsagentur 채용을 Ausbildung, Minijob, Homeoffice까지 검색할 수 있나요?

네. `search_german_jobs`에서 Ausbildung 또는 듀얼 학습은 `offer_type: "4"`, Homeoffice는 `work_schedules: ["ho"]`, Minijob은 `["mj"]`로 지정한 뒤, 받은 `reference`를 `get_german_job_details`에 전달하세요.

### ats-jobs나 jobs-data-intelligence 같은 채용 담당자용 ATS 서버와 무엇이 다른가요?

채용 담당자용 서버는 월 9~39달러이고 기업 ATS 포털에 집중합니다. Job Search MCP는 개인을 위한 요금(0/5/9달러)으로 국가별로 확인된 7개 원격 채용 사이트와 독일 Arbeitsagentur를 4개의 간결한 도구로 결합합니다.

### 호출당 몇 개의 채용이 반환되며 데이터는 얼마나 최신인가요?

각 검색은 기본 15개(최대 30개)의 채용을 반환하고 복잡한 크레딧 계산이나 연간 약정 없이 정확히 1회로 계산됩니다. 각 호출은 오래된 월간 스냅샷이 아니라 채용 사이트를 실시간으로 조회합니다.

## 링크 및 출처 표기

- [Listing을 열고 API 키 받기](https://mcpize.com/mcp/job-search-remote-german-jobs?utm_source=localization&utm_medium=landing&utm_campaign=i18n_job_search_mcp&utm_content=ko)
- [무료 Python CLI 스타터(MIT)](https://github.com/benthepythondev00/job-search-mcp-starter)
- [오리진 서버 상태 엔드포인트](https://job-search-mcp.45-81-7-108.nip.io/health)
