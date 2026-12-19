# Job Search MCP: Remote-Jobs (7 Jobbörsen) & Jobs in Deutschland (Arbeitsagentur)

Durchsuche remote Jobs aus 7 Jobbörsen (Arbeitnow, Jobicy, Himalayas, RemoteOK, Remotive, Working Nomads, We Work Remotely) mit länderbasierter Prüfung der Arbeitsberechtigung und die Jobsuche der deutschen Arbeitsagentur direkt in Claude oder Cursor. Filtere nach eligibleFrom, schließe Hybrid-Stellen aus und prüfe Bewerbungslinks. Kostenlos 50 Aufrufe/Monat, Tarife für 5 $ und 9 $ pro Monat, keine Jahresbindung.

_Stand: 2026-12-19_

## Was ist Job Search MCP?

Job Search MCP ist ein gehosteter MCP-Server für Stellensuchende. Er verbindet Claude, Cursor oder einen anderen MCP-Client mit 7 Remote-Jobbörsen und der Jobsuche der deutschen Arbeitsagentur. Sie benötigen weder Node noch Python lokal und müssen keine API-Schlüssel für die Jobbörsen verwalten. Ein Aufruf liefert standardmäßig 15 Jobs (maximal 30) und liefert bei Remote-Stellen die genaue Arbeitgeberbegründung zur erlaubten Wohnregion mit.

## Für wen ist der Server gedacht?

Für einzelne Stellensuchende, die aus Deutschland, Europa oder einem anderen Land remote arbeiten möchten und dabei keine US-only- oder Hybrid-Stellen übersehen wollen. Ebenso für Menschen, die Stellen über die deutsche Arbeitsagentur suchen, einschließlich Ausbildung, duales Studium, Praktikum, Minijob und Homeoffice.

## 4 schlanke Tools (1 Tool-Aufruf = 1 Aufruf, standardmäßig 15 Jobs, maximal 30 Jobs, standardmäßig kompakte Ausgabe)

- `search_remote_jobs`: durchsucht alle 7 Remote-Jobbörsen mit `eligible_from` (Ländername oder ISO-2-Code wie `DE`, `US`, `IN`, `Europe`), `exclude_hybrid`, `visa_sponsorship_only`, `min_salary_usd`, `job_types` und `seniority_levels`. Liefert `remote_scope` (`worldwide`, `restricted`, `unknown`), `eligible_locations` und `eligibility_evidence` (den exakten Satz aus dem Arbeitgebertext), damit reine US-Stellen und Hybrid-Rollen nicht in weltweiten Suchen erscheinen.
- `search_german_jobs`: durchsucht die Jobsuche der deutschen Arbeitsagentur nach Stichwörtern, deutschen Städten oder Postleitzahlen, Umkreis (0 bis 200 km), Angebotsart (Anstellung, Selbstständigkeit, Ausbildung/duales Studium, Praktikum) und Arbeitszeiten (`vz`, `tz`, `snw`, `ho` Homeoffice, `mj` Minijob).
- `get_german_job_details`: ruft die vollständige Beschreibung sowie öffentliche Kontakt-E-Mails und Telefonnummern von Arbeitgebern zu einer deutschen Referenznummer ab. Bei HTTP 404 oder fehlenden Detailfeldern liefert das Tool einen sauberen Fallback mit `details_available: false` und der kanonischen URL `https://www.arbeitsagentur.de/jobsuche/jobdetail/{refnr}` statt eines Fehlers.
- `search_all_jobs`: durchsucht alle 7 Remote-Jobbörsen und die Arbeitsagentur parallel in einem Aufruf und isoliert Fehler einzelner Quellen in `sources_failed`, sodass eine ausgefallene Jobbörse nie die gesamte Suche scheitern lässt.

## Einrichtung in Claude, Cursor oder Claude Code

Erstellen Sie einen MCPize-Account und wählen Sie einen Tarif, um Ihren API-Schlüssel zu erhalten. Der Streamable-HTTP-Endpunkt des Gateways lautet `https://job-search-remote-german-jobs.mcpize.run/mcp` und wird mit `Authorization: Bearer YOUR_MCPIZE_API_KEY` aufgerufen.

**Claude Code**

```bash
claude mcp add --transport http job-search https://job-search-remote-german-jobs.mcpize.run/mcp --header "Authorization: Bearer YOUR_MCPIZE_API_KEY"
```

**JSON-Konfiguration für Cursor oder Claude Desktop**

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

Tragen Sie die JSON-Konfiguration in `~/.cursor/mcp.json`, `.cursor/mcp.json` oder die MCP-Konfiguration Ihres Clients ein.

## Einfache Tarife für Einzelpersonen, keine komplizierte Credit-Abrechnung, keine Jahresbindung

| Tarif | Preis | Aufrufe pro Monat | Abrechnung |
|---|---|---|---|
| Kostenlos | 0 $/Monat | 50 Aufrufe | Keine Kreditkarte erforderlich |
| Individual | 5 $/Monat | 500 Aufrufe | 1 Tool-Aufruf = 1 Aufruf, jederzeit kündbar |
| Power | 9 $/Monat | 2.000 Aufrufe | 1 Tool-Aufruf = 1 Aufruf, jederzeit kündbar |

## FAQ

### Wie filtere ich Remote-Jobs nach Land in Claude?

Rufen Sie `search_remote_jobs` mit `eligible_from` als Ländername oder ISO-2-Code auf (zum Beispiel `["DE"]`, `["IN"]` oder `["Europe"]`) und setzen Sie `exclude_hybrid: true`. Jedes Ergebnis enthält `remote_scope`, `eligible_locations` und das exakte Zitat `eligibility_evidence` aus der Stellenanzeige.

### Kann ich Arbeitsagentur-Stellen inklusive Ausbildung, Minijob und Homeoffice suchen?

Ja. Rufen Sie `search_german_jobs` mit `offer_type: "4"` für Ausbildung oder duales Studium auf, oder `work_schedules: ["ho"]` für Homeoffice und `["mj"]` für Minijob. Eine beliebige `reference` übergeben Sie danach an `get_german_job_details`.

### Wie unterscheidet sich das von Recruiter-ATS-Servern wie ats-jobs oder jobs-data-intelligence?

Recruiter-Server kosten 9 bis 39 $/Monat und konzentrieren sich auf Unternehmens-ATS-Portale. Job Search MCP ist für Einzelpersonen bepreist (0/5/9 $) und kombiniert 7 ländergeprüfte Remote-Jobbörsen mit der deutschen Arbeitsagentur in 4 kompakten Tools.

### Wie viele Jobs liefert ein Aufruf und wie aktuell sind die Daten?

Jede Suche liefert standardmäßig 15 Jobs (maximal 30) und zählt genau als 1 Aufruf, ohne komplizierte Credit-Abrechnung und ohne Jahresbindung. Jeder Aufruf fragt die Jobbörsen live ab und nutzt keinen veralteten Monatsabzug.

## Links und Zuordnung

- [Listing öffnen und API-Schlüssel holen](https://mcpize.com/mcp/job-search-remote-german-jobs?utm_source=localization&utm_medium=landing&utm_campaign=i18n_job_search_mcp&utm_content=de)
- [Kostenloser Python-CLI-Starter (MIT)](https://github.com/benthepythondev00/job-search-mcp-starter)
- [Status-Endpunkt des Ursprungsservers](https://job-search-mcp.45-81-7-108.nip.io/health)
