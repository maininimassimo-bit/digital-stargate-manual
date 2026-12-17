# BKL-050 Q2 — sicurezza e disponibilità del portale

Data 17 dicembre 2026. Assessment in sola lettura del sito pubblico e del repository. La configurazione Pages ottenuta con `gh api repos/maininimassimo-bit/digital-stargate-manual/pages` indica pubblico, build workflow, HTTPS enforced. La richiesta HTTP alla home termina con HTTPS 200 e HSTS max-age=31556952. Il campione precedente di quattro pagine HTML risultava HTTP 200: 182–510 ms elapsed. I valori sono istantanei, senza SLA, misure periodiche o uptime storico attestato.

| Controllo | Evidenza | Disposizione |
|---|---|---|
| HTTPS e redirect | Enforce HTTPS=true e redirect osservato | PASS campionato |
| HSTS | Header max-age=31556952 osservato | PASS campionato |
| CSP | Assente nel campione HTML | Valutare inventario risorse e compatibilità prima di una policy; CSP in meta non consente frame-ancestors |
| X-Frame-Options | Assente | Mitigazione header richiede controllo del livello HTTP; qualificare embedding autorizzato |
| X-Content-Type-Options | Assente | Verificare MIME e livello HTTP |
| Referrer-Policy | Assente | Valutare policy HTML compatibile con flussi e servizi esterni; non equipararla ad header |
| robots.txt | 404 alla radice origin e al sottopercorso progetto | Q7: assenza di direttiva osservata, verificare sitemap e indicizzazione effettiva |
| Dipendenze | pip-audit 2.10.1: 25 dipendenze risolte, 0 vulnerabilita note, 0 skip | PASS per il campione risolto; ripetere sul lock effettivo CI |

Fonti tecniche consultate il 17/12/2026: [GitHub Pages HTTPS](https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https), [MDN CSP frame-ancestors](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors), [MDN referrer meta](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/meta/name/referrer). Nessuna modifica DNS, Pages settings, relay, runtime o policy attivata. Il controllo finale dovrà ripetersi sui percorsi e servizi della baseline integrata.

Audit riproducibile con `python -m pip_audit -r requirements.txt --format json --output <report.json>` usando pip-audit 2.10.1 in un ambiente isolato. [Inventario delle versioni risolte e risultati](evidence/BKL-050-BUILD-DEPENDENCIES-2026-12-17.json). La risoluzione Windows locale delle specifiche non fissate può differire dalla CI Linux e non contiene i runtime scientifici separati o gli asset JavaScript vendorizzati.
