# BKL-046 — Dati per la prova PJSR di riparazione della saturazione

Il pacchetto contiene 32 confronti CAL-9560 e 49 piani monocanale 64 × 64 Float32 little-endian, deduplicati per SHA-256. `fixture.json` registra l’ordine dei piani, la finestra utile, la trasformazione inversa per i valori fotometrici, i riferimenti indipendenti e le metriche attese. Conserva anche i due casi respinti per supporto DQ con il raccordo da 3 pixel.

La serializzazione e la ricostruzione delle metriche sono state verificate offline con confronto sui valori attesi del rapporto precedente. La tolleranza qui riguarda la sola serializzazione. La prova dell’ABI PJSR e del supervisore richiede un ingresso nativo revisionato e l’ammissione R4. Nessun avvio o chiusura scientifica è attribuito a questo pacchetto.
