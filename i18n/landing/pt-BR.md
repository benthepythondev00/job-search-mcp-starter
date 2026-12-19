# Job Search MCP: Vagas remotas (7 boards) e vagas na Alemanha (Arbeitsagentur)

Busque vagas remotas verificadas por país em 7 boards (Arbeitnow, Jobicy, Himalayas, RemoteOK, Remotive, Working Nomads, We Work Remotely) e no portal federal alemão Arbeitsagentur Jobsuche dentro do Claude ou do Cursor. Filtre por eligibleFrom, exclua vagas híbridas e valide os links de candidatura. Grátis: 50 chamadas/mês; planos de US$ 5 e US$ 9 por mês, sem fidelidade anual.

_Atualizado em: 2026-12-19_

## O que é o Job Search MCP?

O Job Search MCP é um servidor MCP hospedado para pessoas que buscam vagas. Ele conecta Claude, Cursor ou outro cliente MCP a 7 boards de vagas remotas e ao portal federal alemão Arbeitsagentur Jobsuche. Você não precisa instalar Node nem Python localmente e não precisa gerenciar chaves de API dos boards. Cada chamada retorna 15 vagas por padrão (máximo de 30) e inclui nas vagas remotas a frase exata do empregador sobre a região de onde você pode trabalhar.

## Para quem é?

Para pessoas que buscam trabalho remoto no Brasil ou em qualquer país e não querem perder tempo com vagas exclusivas para os EUA ou cargos híbridos. Também para quem procura emprego na Alemanha pela Arbeitsagentur, incluindo Ausbildung, estudo dual, estágio, Minijob e Homeoffice.

## 4 ferramentas enxutas (1 chamada de ferramenta = 1 chamada, 15 vagas por padrão, máximo de 30, saída compacta por padrão)

- `search_remote_jobs`: pesquisa nos 7 boards remotos com `eligible_from` (nome do país ou código ISO-2 como `DE`, `US`, `IN`, `Europe`), `exclude_hybrid`, `visa_sponsorship_only`, `min_salary_usd`, `job_types` e `seniority_levels`. Retorna `remote_scope` (`worldwide`, `restricted`, `unknown`), `eligible_locations` e `eligibility_evidence` (a frase exata do texto do empregador) para que vagas exclusivas para os EUA e cargos híbridos não apareçam em buscas mundiais.
- `search_german_jobs`: pesquisa no portal federal alemão Arbeitsagentur Jobsuche por palavras-chave, cidades ou CEPs alemães, raio (0 a 200 km), tipo de oferta (emprego, trabalho autônomo, Ausbildung/estudo dual, estágio) e jornada de trabalho (`vz`, `tz`, `snw`, `ho` Homeoffice, `mj` Minijob).
- `get_german_job_details`: busca a descrição completa e os e-mails e telefones públicos do empregador para uma referência alemã. Quando a Arbeitsagentur retorna HTTP 404 ou omite campos de detalhe, devolve um fallback elegante com `details_available: false` e a URL canônica `https://www.arbeitsagentur.de/jobsuche/jobdetail/{refnr}` em vez de falhar.
- `search_all_jobs`: pesquisa nos 7 boards remotos e na Arbeitsagentur em paralelo em uma única chamada e isola falhas por fonte em `sources_failed`, para que um board fora do ar nunca derrube a busca inteira.

## Configuração no Claude, Cursor ou Claude Code

Crie uma conta no MCPize e escolha um plano para obter sua chave de API. O endpoint Streamable HTTP do gateway é `https://job-search-remote-german-jobs.mcpize.run/mcp` e é chamado com `Authorization: Bearer YOUR_MCPIZE_API_KEY`.

**Claude Code**

```bash
claude mcp add --transport http job-search https://job-search-remote-german-jobs.mcpize.run/mcp --header "Authorization: Bearer YOUR_MCPIZE_API_KEY"
```

**Configuração JSON para Cursor ou Claude Desktop**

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

Adicione a configuração JSON em `~/.cursor/mcp.json`, `.cursor/mcp.json` ou na configuração MCP do seu cliente.

## Planos simples para pessoas, sem matemática de créditos e sem fidelidade anual

| Plano | Preço | Chamadas por mês | Condições |
|---|---|---|---|
| Grátis | US$ 0/mês | 50 chamadas | Não exige cartão de crédito |
| Individual | US$ 5/mês | 500 chamadas | 1 chamada de ferramenta = 1 chamada, cancele quando quiser |
| Power | US$ 9/mês | 2.000 chamadas | 1 chamada de ferramenta = 1 chamada, cancele quando quiser |

## Perguntas frequentes

### Como filtrar vagas remotas por país no Claude?

Chame `search_remote_jobs` com `eligible_from` definido como nome do país ou código ISO-2 (por exemplo `["DE"]`, `["IN"]` ou `["Europe"]`) e use `exclude_hybrid: true`. Cada vaga retornada inclui `remote_scope`, `eligible_locations` e a citação exata `eligibility_evidence` do anúncio.

### Posso buscar vagas da Arbeitsagentur incluindo Ausbildung, Minijob e Homeoffice?

Sim. Chame `search_german_jobs` com `offer_type: "4"` para Ausbildung ou estudo dual, ou `work_schedules: ["ho"]` para Homeoffice e `["mj"]` para Minijob; depois passe qualquer `reference` para `get_german_job_details`.

### Qual é a diferença em relação a servidores ATS para recrutadores como ats-jobs ou jobs-data-intelligence?

Servidores para recrutadores custam de US$ 9 a US$ 39/mês e focam portais ATS de empresas. O Job Search MCP tem preços para pessoas (US$ 0/US$ 5/US$ 9) e combina 7 boards remotas com verificação por país e a Arbeitsagentur alemã em 4 ferramentas compactas.

### Quantas vagas são retornadas por chamada e quão atualizados são os dados?

Cada busca retorna 15 vagas por padrão (até 30 no máximo) e conta exatamente como 1 chamada, sem matemática de créditos e sem fidelidade anual. Cada chamada consulta os boards ao vivo em vez de usar uma cópia mensal desatualizada.

## Links e atribuição

- [Abrir o listing e obter a chave de API](https://mcpize.com/mcp/job-search-remote-german-jobs?utm_source=localization&utm_medium=landing&utm_campaign=i18n_job_search_mcp&utm_content=pt-BR)
- [CLI Python inicial gratuito (MIT)](https://github.com/benthepythondev00/job-search-mcp-starter)
- [Endpoint de status do servidor de origem](https://job-search-mcp.45-81-7-108.nip.io/health)
