# Job Search MCP: Empleos remotos (7 bolsas) y empleos alemanes (Arbeitsagentur)

Busca empleos remotos verificados por país en 7 bolsas (Arbeitnow, Jobicy, Himalayas, RemoteOK, Remotive, Working Nomads, We Work Remotely) y en la bolsa federal alemana Arbeitsagentur Jobsuche desde Claude o Cursor. Filtra por eligibleFrom, excluye puestos híbridos y valida las URL de solicitud. Gratis: 50 llamadas/mes; planes de 5 $ y 9 $ al mes, sin contrato anual.

_Actualizado: 2026-12-19_

## ¿Qué es Job Search MCP?

Job Search MCP es un servidor MCP alojado para personas que buscan empleo. Conecta Claude, Cursor u otro cliente MCP con 7 bolsas de empleo remoto y con la bolsa federal alemana Arbeitsagentur Jobsuche. No necesitas Node ni Python en local y no tienes que gestionar claves API de las bolsas. Cada llamada devuelve 15 empleos por defecto (máximo 30) e incluye en las vacantes remotas la frase exacta del empleador sobre la región desde la que puedes trabajar.

## ¿Para quién es?

Para personas que buscan trabajo remoto desde España, Latinoamérica o cualquier país y no quieren perder tiempo con vacantes solo para EE. UU. o puestos híbridos. También para quienes buscan empleo en Alemania a través de la Arbeitsagentur, incluyendo Ausbildung, estudios duales, prácticas, Minijob y Homeoffice.

## 4 herramientas ligeras (1 llamada a herramienta = 1 llamada, 15 empleos por defecto, máximo 30, salida compacta por defecto)

- `search_remote_jobs`: busca en las 7 bolsas remotas con `eligible_from` (nombre de país o código ISO-2 como `DE`, `US`, `IN`, `Europe`), `exclude_hybrid`, `visa_sponsorship_only`, `min_salary_usd`, `job_types` y `seniority_levels`. Devuelve `remote_scope` (`worldwide`, `restricted`, `unknown`), `eligible_locations` y `eligibility_evidence` (la frase exacta del texto del empleador) para que las vacantes solo para EE. UU. y los puestos híbridos no entren en búsquedas mundiales.
- `search_german_jobs`: busca en la bolsa federal alemana Arbeitsagentur Jobsuche por palabras clave, ciudades o códigos postales alemanes, radio (0 a 200 km), tipo de oferta (empleo, trabajo por cuenta propia, Ausbildung/estudios duales, prácticas) y horarios laborales (`vz`, `tz`, `snw`, `ho` Homeoffice, `mj` Minijob).
- `get_german_job_details`: obtiene la descripción completa y los correos y teléfonos públicos del empleador para una referencia alemana. Si Arbeitsagentur devuelve HTTP 404 o faltan campos de detalle, aplica un fallback ordenado con `details_available: false` y la URL canónica `https://www.arbeitsagentur.de/jobsuche/jobdetail/{refnr}` en lugar de fallar.
- `search_all_jobs`: busca en las 7 bolsas remotas y en Arbeitsagentur en paralelo en una sola llamada y aísla los errores por fuente en `sources_failed`, para que una bolsa caída nunca haga fallar toda la búsqueda.

## Configuración en Claude, Cursor o Claude Code

Crea una cuenta de MCPize y elige un plan para obtener tu clave API. El endpoint Streamable HTTP del gateway es `https://job-search-remote-german-jobs.mcpize.run/mcp` y se llama con `Authorization: Bearer YOUR_MCPIZE_API_KEY`.

**Claude Code**

```bash
claude mcp add --transport http job-search https://job-search-remote-german-jobs.mcpize.run/mcp --header "Authorization: Bearer YOUR_MCPIZE_API_KEY"
```

**Configuración JSON para Cursor o Claude Desktop**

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

Añade la configuración JSON a `~/.cursor/mcp.json`, `.cursor/mcp.json` o la configuración MCP de tu cliente.

## Planes simples para personas, sin matemáticas de créditos y sin contrato anual

| Plan | Precio | Llamadas al mes | Condiciones |
|---|---|---|---|
| Gratis | 0 $/mes | 50 llamadas | No requiere tarjeta de crédito |
| Individual | 5 $/mes | 500 llamadas | 1 llamada a herramienta = 1 llamada, cancela cuando quieras |
| Power | 9 $/mes | 2.000 llamadas | 1 llamada a herramienta = 1 llamada, cancela cuando quieras |

## Preguntas frecuentes

### ¿Cómo filtro empleos remotos por país dentro de Claude?

Llama a `search_remote_jobs` con `eligible_from` como nombre de país o código ISO-2 (por ejemplo `["DE"]`, `["IN"]` o `["Europe"]`) y activa `exclude_hybrid: true`. Cada empleo devuelto incluye `remote_scope`, `eligible_locations` y la cita exacta `eligibility_evidence` del anuncio.

### ¿Puedo buscar ofertas de Arbeitsagentur con Ausbildung, Minijob y Homeoffice?

Sí. Llama a `search_german_jobs` con `offer_type: "4"` para Ausbildung o estudios duales, o `work_schedules: ["ho"]` para Homeoffice y `["mj"]` para Minijob; después pasa cualquier `reference` a `get_german_job_details`.

### ¿En qué se diferencia de servidores ATS para reclutadores como ats-jobs o jobs-data-intelligence?

Los servidores para reclutadores cuestan 9 a 39 $/mes y se centran en portales ATS de empresas. Job Search MCP tiene precios para personas (0/5/9 $) y combina 7 bolsas remotas con verificación por país y la Arbeitsagentur alemana en 4 herramientas compactas.

### ¿Cuántos empleos devuelve cada llamada y qué tan actualizados están los datos?

Cada búsqueda devuelve 15 empleos por defecto (hasta 30 como máximo) y cuenta exactamente como 1 llamada, sin matemáticas de créditos y sin contrato anual. Cada llamada consulta las bolsas en vivo en lugar de usar una copia mensual desactualizada.

## Enlaces y atribución

- [Abrir el listing y obtener la clave API](https://mcpize.com/mcp/job-search-remote-german-jobs?utm_source=localization&utm_medium=landing&utm_campaign=i18n_job_search_mcp&utm_content=es)
- [CLI inicial de Python gratuito (MIT)](https://github.com/benthepythondev00/job-search-mcp-starter)
- [Endpoint de estado del servidor de origen](https://job-search-mcp.45-81-7-108.nip.io/health)
