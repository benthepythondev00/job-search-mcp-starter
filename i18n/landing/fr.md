# Job Search MCP : emplois à distance (7 plateformes) et emplois allemands (Arbeitsagentur)

Recherchez des emplois à distance vérifiés par pays sur 7 plateformes (Arbeitnow, Jobicy, Himalayas, RemoteOK, Remotive, Working Nomads, We Work Remotely) et sur le portail fédéral allemand Arbeitsagentur Jobsuche dans Claude ou Cursor. Filtrez par eligibleFrom, excluez les postes hybrides et validez les URL de candidature. Gratuit : 50 appels/mois ; forfaits à 5 $ et 9 $ par mois, sans engagement annuel.

_Mise à jour : 2026-12-19_

## Qu'est-ce que Job Search MCP ?

Job Search MCP est un serveur MCP hébergé pour les personnes en recherche d'emploi. Il relie Claude, Cursor ou un autre client MCP à 7 plateformes d'emploi à distance et au portail fédéral allemand Arbeitsagentur Jobsuche. Aucun Node ni Python local n'est nécessaire, et vous n'avez aucune clé API des plateformes à gérer. Chaque appel renvoie 15 emplois par défaut (maximum 30) et joint aux offres distantes la phrase exacte de l'employeur sur la région depuis laquelle vous pouvez travailler.

## À qui s'adresse le serveur ?

Aux particuliers qui cherchent un emploi à distance depuis la France, le Canada, le Maroc ou un autre pays et qui veulent éviter les offres réservées aux États-Unis ou les postes hybrides. Également aux personnes qui cherchent un emploi en Allemagne via Arbeitsagentur, y compris Ausbildung, études en alternance, stages, Minijob et Homeoffice.

## 4 outils légers (1 appel d'outil = 1 appel, 15 emplois par défaut, maximum 30, sortie compacte par défaut)

- `search_remote_jobs`: interroge les 7 plateformes distantes avec `eligible_from` (nom de pays ou code ISO-2 comme `DE`, `US`, `IN`, `Europe`), `exclude_hybrid`, `visa_sponsorship_only`, `min_salary_usd`, `job_types` et `seniority_levels`. Renvoie `remote_scope` (`worldwide`, `restricted`, `unknown`), `eligible_locations` et `eligibility_evidence` (la phrase exacte du texte de l'employeur) pour que les postes réservés aux États-Unis et les postes hybrides n'apparaissent pas dans les recherches mondiales.
- `search_german_jobs`: interroge le portail fédéral allemand Arbeitsagentur Jobsuche par mots-clés, villes ou codes postaux allemands, rayon (0 à 200 km), type d'offre (emploi salarié, travail indépendant, Ausbildung/études en alternance, stage) et horaires de travail (`vz`, `tz`, `snw`, `ho` Homeoffice, `mj` Minijob).
- `get_german_job_details`: récupère la description complète ainsi que les e-mails et téléphones publics de l'employeur pour une référence allemande. Si Arbeitsagentur renvoie HTTP 404 ou omet des champs de détail, l'outil renvoie un repli propre avec `details_available: false` et l'URL canonique `https://www.arbeitsagentur.de/jobsuche/jobdetail/{refnr}` au lieu d'échouer.
- `search_all_jobs`: interroge les 7 plateformes distantes et Arbeitsagentur en parallèle en un seul appel et isole les erreurs par source dans `sources_failed`, pour qu'une plateforme en panne ne fasse jamais échouer toute la recherche.

## Configuration dans Claude, Cursor ou Claude Code

Créez un compte MCPize et choisissez un forfait pour obtenir votre clé API. Le point d'accès Streamable HTTP de la passerelle est `https://job-search-remote-german-jobs.mcpize.run/mcp` et s'appelle avec `Authorization: Bearer YOUR_MCPIZE_API_KEY`.

**Claude Code**

```bash
claude mcp add --transport http job-search https://job-search-remote-german-jobs.mcpize.run/mcp --header "Authorization: Bearer YOUR_MCPIZE_API_KEY"
```

**Configuration JSON pour Cursor ou Claude Desktop**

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

Ajoutez la configuration JSON dans `~/.cursor/mcp.json`, `.cursor/mcp.json` ou la configuration MCP de votre client.

## Forfaits simples pour les particuliers, sans calcul de crédits et sans engagement annuel

| Forfait | Prix | Appels par mois | Conditions |
|---|---|---|---|
| Gratuit | 0 $/mois | 50 appels | Aucune carte bancaire requise |
| Individual | 5 $/mois | 500 appels | 1 appel d'outil = 1 appel, résiliable à tout moment |
| Power | 9 $/mois | 2 000 appels | 1 appel d'outil = 1 appel, résiliable à tout moment |

## FAQ

### Comment filtrer les emplois à distance par pays dans Claude ?

Appelez `search_remote_jobs` avec `eligible_from` défini sur un nom de pays ou un code ISO-2 (par exemple `["DE"]`, `["IN"]` ou `["Europe"]`) et activez `exclude_hybrid: true`. Chaque emploi renvoyé contient `remote_scope`, `eligible_locations` et la citation exacte `eligibility_evidence` de l'annonce.

### Puis-je rechercher des offres Arbeitsagentur avec Ausbildung, Minijob et Homeoffice ?

Oui. Appelez `search_german_jobs` avec `offer_type: "4"` pour Ausbildung ou les études en alternance, ou `work_schedules: ["ho"]` pour Homeoffice et `["mj"]` pour Minijob, puis passez n'importe quelle `reference` à `get_german_job_details`.

### Quelle est la différence avec les serveurs ATS pour recruteurs comme ats-jobs ou jobs-data-intelligence ?

Les serveurs pour recruteurs coûtent 9 à 39 $/mois et se concentrent sur les portails ATS d'entreprises. Job Search MCP cible les particuliers (0/5/9 $) et combine 7 plateformes distantes vérifiées par pays avec Arbeitsagentur dans 4 outils compacts.

### Combien d'emplois sont renvoyés par appel et à quel point les données sont-elles fraîches ?

Chaque recherche renvoie 15 emplois par défaut (jusqu'à 30 maximum) et compte exactement comme 1 appel, sans calcul de crédits et sans engagement annuel. Chaque appel interroge les plateformes en direct plutôt qu'une copie mensuelle obsolète.

## Liens et attribution

- [Ouvrir le listing et obtenir la clé API](https://mcpize.com/mcp/job-search-remote-german-jobs?utm_source=localization&utm_medium=landing&utm_campaign=i18n_job_search_mcp&utm_content=fr)
- [CLI Python de démarrage gratuit (MIT)](https://github.com/benthepythondev00/job-search-mcp-starter)
- [Point d'accès d'état du serveur d'origine](https://job-search-mcp.45-81-7-108.nip.io/health)
