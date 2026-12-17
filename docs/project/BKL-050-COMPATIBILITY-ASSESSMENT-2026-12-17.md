# BKL-050 Q6 — matrice browser e dispositivi

Baseline candidata PR #675, Playwright 1.62.1, ambiente Windows, provider esterni bloccati, sei percorsi prioritari (home, Status, Roadmap, Analytics, Mission Control, Observation Planner). Verifica su motori installati e profili emulati; la prova fisica di iOS/Android, Safari e dispositivi tablet resta aperta.

| Browser | Versione | Profili | Casi | Risultato |
|---|---|---|---:|---|
| Chrome | 159.0.8154.58 | desktop, Pixel 7 emulato, tablet portrait e landscape | 48 | 48 HTTP 200, nessun overflow o eccezione osservata |
| Edge | 159.0.4402.55 | desktop, tablet landscape | 24 | 24 HTTP 200, nessun overflow o eccezione osservata |
| Firefox Playwright | 153.0 | desktop e viewport 390 | 24 | 24 HTTP 200, nessun overflow o eccezione osservata |
| WebKit Playwright | 26.5 | desktop, iPhone 13 emulato, iPad Mini landscape emulato | 36 | 36 HTTP 200, nessun overflow, un avviso ResizeObserver |

Entrambi i temi in ciascun profilo; 132/132 con tema previsto e navigazione presente nel DOM, 0 overflow orizzontale, 1 evento pageerror. [Matrice con dati per caso](evidence/BKL-050-BROWSER-EXTENDED-2026-12-17.json). Non è un audit completo UX: presenza DOM non equivale a raggiungibilità o correttezza dell'interazione.

## Difetto Q6-WK-01

Home, WebKit iPhone emulato, tema chiaro: `ResizeObserver loop completed with undelivered notifications`. Ripetizione mirata di tre caricamenti per tema: 1/6 avvisi, nessun overflow. [Retest](evidence/BKL-050-WEBKIT-RETEST-2026-12-17.json). Diagnostica con strumentazione della classe nativa ha osservato callback creati da Material `bundle.d7400e89.min.js` su `md-header` e `md-main` poco prima dell'avviso. Non è attribuita una causa certa a un componente del portale; prova candidata senza `navigation.tabs.sticky`, dato che la barra tab nativa è nascosta dal CSS enterprise, da confrontare prima dell'adozione. Nessuna modifica alle librerie vendorizzate, nessuna soppressione dei pageerror. Severity iniziale Minor per avviso riproducibile, impatto funzionale ancora da qualificare.

Riproduzione: `node .github/scripts/audit-bkl050-compatibility.cjs <site> <output>` con Playwright 1.62.1, Chrome ed Edge disponibili e Firefox/WebKit installati in directory isolata tramite `playwright install firefox webkit`. Opzioni `DSG_COMPATIBILITY_BROWSER`, `DSG_COMPATIBILITY_PROFILE` e liste route CLI permettono retest mirati. Le prove precedenti 320 CSS px e ciclo tastiera sono tracciate nel [protocollo WCAG](BKL-050-WCAG-PROTOCOL-2026-12-17.md). Il wrapper diagnostico resta nel work isolato.

Residui Q6: percorsi completi e tempi task, zoom e text spacing, dispositivi reali, screen reader, verifica menu e ricerca oltre semplice presenza DOM, retest della baseline finale dopo tutte le milestone.

### Esperimento configurazione del tema

Build senza `navigation.tabs.sticky`, 10 caricamenti mirati iPhone WebKit: 7/10 avvisi ResizeObserver, nessun overflow; metadata 16/16 PASS. [Evidenza](evidence/BKL-050-WEBKIT-NO-STICKY-EXPERIMENT-2026-12-17.json). L'esperimento non risolve il difetto, pertanto la configurazione originale è stata ripristinata. Nessuna correzione dichiarata; Q6-WK-01 rimane aperto per ulteriore diagnosi e retest, compresi browser/dispositivi reali.

## Percorsi utente sintetici

Chrome desktop e Pixel 7 emulato, light/dark, quattro percorsi reali mediante click su link visibili: home -> Status, home -> catalogo sessioni, home -> Roadmap, Analytics -> Dashboard. 16/16 PASS con navigazione e destinazione attese. [Evidenza e tempi per caso](evidence/BKL-050-UX-TASKS-2026-12-17.json). Misura click-to-DOMContentLoaded su loopback, non tempo di un utente reale e non INP. Riproduzione `node .github/scripts/audit-bkl050-ux.cjs <site> <output>`. I test non usano API esterne o comandi operativi. Restano task con filtri, ricerca, leggibilità e prove umane su dispositivi fisici.
