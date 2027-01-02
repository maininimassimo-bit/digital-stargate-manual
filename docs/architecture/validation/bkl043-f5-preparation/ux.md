# F5.3 — proposta funzionale e wireframe

Destinazione candidata: Observatory Status, subito dopo EAGLE Health. Il portale mantiene le sezioni attuali, il controllo theme System e la navigazione RC2. Il wireframe è una rappresentazione documentale con dati inventati per il caso di test, non una vista pubblicata.

## Layout desktop (esempio sintetico)

```text
┌─────────────────────────────────────────────────────────────────────┐
│ Affidabilità osservativa                           Solo lettura   │
│ Ultima derivazione: 17 dic 2026 10:10 UTC   Policy: DEMO               │
├───────────────────────┬─────────────────────┬───────────────────────┤
│ Raccolta heartbeat    │ Ultimi esiti task   │ Copertura osservata   │
│ SCADUTA               │ 2 esiti disponibili │ PARZIALE              │
│ Ultima ricezione 10:06│ Ultimo esito 10:08   │ Gap non verificabile  │
├───────────────────────┴─────────────────────┴───────────────────────┤
│ Task monitorati                                     [Dettagli]     │
│ Fonte               Esito       Osservato      Ricevuto   Qualità   │
│ Task dimostrativo A SUCCESS     10:08 UTC      10:09 UTC  Storico   │
│ Task dimostrativo B UNKNOWN     —              —          Mancante  │
├─────────────────────────────────────────────────────────────────────┤
│ Heartbeat e consegne                                                │
│ Testimone demo       STALE      10:04 UTC      10:06 UTC             │
│ Motivo: ultima evidenza scaduta                                     │
├─────────────────────────────────────────────────────────────────────┤
│ Intervalli non verificabili                                         │
│ 10:04–10:10 UTC     UNKNOWN_GAP    Causa sconosciuta                 │
│ Disponibilità / MTBF / MTTR: non calcolabili — copertura incompleta  │
└─────────────────────────────────────────────────────────────────────┘
```

Il riepilogo di copertura mostra solo il perimetro e l'intervallo qualificato. Una consegna recente non riqualifica l'esito di un task precedente. Nelle righe event-driven l'età dell'esito resta visibile senza inventare frequenza attesa. Lo stato EAGLE Health resta visibile nel suo pannello con la propria policy. Un gap non produce icone di guasto dispositivo o incidenti confermati. L'eventuale timeline degli incidenti è sostituita inizialmente da intervalli di evidenza; futuri incidenti richiedono un registro qualificato.

## Layout telefono

```text
Affidabilità osservativa · Solo lettura
Ultima derivazione e policy
[ Raccolta heartbeat — SCADUTA ]
[ Ultimi esiti task — disponibili ]
[ Copertura — PARZIALE ]
Task monitorati
  Task A · SUCCESS (ultimo esito)
  Osservato / ricevuto / qualità
  Task B · UNKNOWN
Heartbeat e consegne
  fonte / stato / tempi / motivo
Intervalli non verificabili
  inizio / fine / qualità / motivo
Indicatori non calcolabili
```

Desktop: tre schede di sintesi, tabella e intervalli, colonna larga. Tablet: due colonne ove disponibile. Telefono: una colonna, righe con etichette leggibili; tabella eventualmente scorrevole dentro regione nominata e accessibile da tastiera, senza overflow di pagina. Il testo dello stato precede l'eventuale colore; non usare un indicatore con il solo colore. Contrasto WCAG AA in temi chiaro e scuro, zoom 200%, reflow a 320 CSS px, focus visibile, lettura screen reader e testo a capo per date e motivi. Tabella con caption e th scope, controlli con nome accessibile, aggiornamento live moderato soltanto a cambi significativi; evitare annunci a ogni refresh. Il refresh non sottrae focus né collassa le righe. Riutilizzare token esistenti e lifecycle di navigazione; un solo timer per consumer, cleanup al cambio pagina. Errori di rete espongono stato UNKNOWN con data dell'ultimo snapshot storico. Nessun controllo di esecuzione, ripetizione task, escalation automatica o modifica apparecchiature.

## Criteri UX e review

- T14 verifica 320, 768, 1280 CSS px, zoom 200%, temi, tastiera e contrasto; test di screen reader documentato.
- T13 verifica navigazione istantanea e pannello EAGLE esistente, concorrente senza regressioni.
- T01–T12 validano la corrispondenza fra stato visualizzato, timestamp, qualità e contratto.
- T15 verifica indicatori non calcolabili e spiegazione dei denominatori.
- Proposta UX da confermare prima di implementazione applicativa, insieme a contratto, sorgenti e policy.
