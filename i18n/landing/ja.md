# Job Search MCP: リモートワーク求人（7サイト）＆ドイツ求人（Arbeitsagentur）

7つのリモート求人サイト（Arbeitnow、Jobicy、Himalayas、RemoteOK、Remotive、Working Nomads、We Work Remotely）の国別リモート勤務条件を確認できる求人検索と、ドイツ連邦雇用庁（Arbeitsagentur）の求人検索をClaudeやCursorで利用できます。eligibleFromで国を絞り込み、ハイブリッド求人を除外し、応募URLを検証できます。無料50回/月、月額5ドルと9ドルのプラン、年契約なし。

_更新日: 2026-12-19_

## Job Search MCPとは？

Job Search MCPは求職者向けのホスト型MCPサーバーです。Claude、Cursor、その他のMCPクライアントを7つのリモート求人サイトとドイツ連邦雇用庁（Arbeitsagentur）の求人検索につなぎます。ローカルにNodeやPythonを用意する必要はなく、各求人サイトのAPIキーを管理する必要もありません。1回の呼び出しで標準15件（最大30件）の求人を返し、リモート求人には勤務可能な地域に関する雇用主の正確な文言を含めます。

## 誰向けですか？

日本やその他の国からリモートワークを探していて、米国限定の求人やハイブリッド求人に時間を取られたくない個人の方向けです。また、Ausbildung、デュアル学習、インターンシップ、Minijob、Homeofficeを含めてドイツのArbeitsagenturで求人を探したい方にも適しています。

## 4つのシンプルなツール（1ツール呼び出し＝1回、標準15件、最大30件、標準でコンパクト出力）

- `search_remote_jobs`: 7つのリモート求人サイトを `eligible_from`（国名または `DE`、`US`、`IN`、`Europe` などのISO-2コード）、`exclude_hybrid`、`visa_sponsorship_only`、`min_salary_usd`、`job_types`、`seniority_levels` で検索します。`remote_scope`（`worldwide`、`restricted`、`unknown`）、`eligible_locations`、`eligibility_evidence`（雇用主の文章からの正確な引用）を返すため、米国限定の求人やハイブリッド求人が世界向け検索に混ざりません。
- `search_german_jobs`: ドイツ連邦雇用庁（Arbeitsagentur）の求人検索を、キーワード、ドイツの都市・郵便番号、検索半径（0〜200 km）、募集種別（雇用、自営業、Ausbildung/デュアル学習、インターンシップ）、勤務形態（`vz`、`tz`、`snw`、`ho` 在宅勤務、`mj` ミニジョブ）で検索します。
- `get_german_job_details`: ドイツの求人参照番号から詳細な説明と雇用主の公開メールアドレス・電話番号を取得します。ArbeitsagenturがHTTP 404を返した場合や詳細項目が欠けている場合は、エラーにせず `details_available: false` と正規URL `https://www.arbeitsagentur.de/jobsuche/jobdetail/{refnr}` を返すフォールバックを実行します。
- `search_all_jobs`: 7つのリモート求人サイトとArbeitsagenturを1回の呼び出しで並列検索し、ソースごとのエラーを `sources_failed` に分離するため、1つのサイトが停止しても検索全体が失敗しません。

## Claude、Cursor、Claude Codeでの設定

MCPizeのアカウントを作成し、プランを選んでAPIキーを取得します。ゲートウェイのStreamable HTTPエンドポイントは `https://job-search-remote-german-jobs.mcpize.run/mcp` で、`Authorization: Bearer YOUR_MCPIZE_API_KEY` を付けて呼び出します。

**Claude Code**

```bash
claude mcp add --transport http job-search https://job-search-remote-german-jobs.mcpize.run/mcp --header "Authorization: Bearer YOUR_MCPIZE_API_KEY"
```

**CursorまたはClaude Desktop用のJSON設定**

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

JSON設定を `~/.cursor/mcp.json`、`.cursor/mcp.json`、またはお使いのクライアントのMCP設定に追加してください。

## 個人向けのシンプルな料金体系（複雑なクレジット計算なし、年契約なし）

| プラン | 料金 | 月間呼び出し回数 | 課金条件 |
|---|---|---|---|
| 無料 | 月額0ドル | 50回 | クレジットカード不要 |
| Individual | 月額5ドル | 500回 | 1ツール呼び出し＝1回、いつでも解約可能 |
| Power | 月額9ドル | 2,000回 | 1ツール呼び出し＝1回、いつでも解約可能 |

## よくある質問

### Claudeで国別にリモート求人を絞り込むには？

`search_remote_jobs` を呼び出し、`eligible_from` に国名またはISO-2コード（例: `["DE"]`、`["IN"]`、`["Europe"]`）を指定して `exclude_hybrid: true` を設定します。返される各求人には `remote_scope`、`eligible_locations`、そして求人広告からの正確な引用である `eligibility_evidence` が含まれます。

### Arbeitsagenturの求人をAusbildung、Minijob、Homeoffice込みで検索できますか？

はい。`search_german_jobs` でAusbildungやデュアル学習には `offer_type: "4"`、Homeofficeには `work_schedules: ["ho"]`、Minijobには `["mj"]` を指定し、得られた任意の `reference` を `get_german_job_details` に渡してください。

### ats-jobsやjobs-data-intelligenceのような採用担当者向けATSサーバーとの違いは？

採用担当者向けサーバーは月額9〜39ドルで企業のATSポータルに特化しています。Job Search MCPは個人向けの料金（0/5/9ドル）で、7つの国別確認済みリモート求人サイトとドイツのArbeitsagenturを4つのコンパクトなツールにまとめています。

### 1回の呼び出しで何件の求人が返り、データはどの程度新しいですか？

各検索は標準で15件（最大30件）の求人を返し、複雑なクレジット計算や年契約なしでちょうど1回として数えられます。各呼び出しは古い月次データではなく求人サイトをライブで問い合わせます。

## リンクと帰属表示

- [Listingを開いてAPIキーを取得](https://mcpize.com/mcp/job-search-remote-german-jobs?utm_source=localization&utm_medium=landing&utm_campaign=i18n_job_search_mcp&utm_content=ja)
- [無料のPython CLIスターター（MIT）](https://github.com/benthepythondev00/job-search-mcp-starter)
- [オリジンサーバーのヘルスエンドポイント](https://job-search-mcp.45-81-7-108.nip.io/health)
