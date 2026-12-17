# BKL-046 | Verifica anticipata ARB e RQ per IGAPS v7

Il controllo lega le ricevute al pacchetto v7 verificandone
lo SHA-256 prima di leggere le firme. Accetta l'impronta di
fiducia ottenuta tramite il canale autenticato. La modalità
`arb` verifica `trust.json` e `arb.json`. La modalità `both`
verifica anche `rq.json` e richiede che questa ricevuta
vincoli i byte esatti della ricevuta ARB.

```powershell
& $node $verifica arb $cartellaRicevute $improntaAttestata $candidataV7
& $node $verifica both $cartellaRicevute $improntaAttestata $candidataV7
```

Il collaudo ha usato chiavi effimere e ha eseguito entrambe
le modalità della CLI. Sono respinti una radice diversa,
il soggetto v6, una firma RQ estranea o senza il legame ARB,
una chiave riutilizzata e una ricevuta RQ mancante.

Il riscontro permette di iniziare la verifica quando arriva
la sola ricevuta ARB. Distribuzione, iscrizione e ammissione
restano fasi successive del launcher. Nei commenti e nelle
revisioni delle PR #627 e #659 esaminati non compare ancora
l'impronta del soggetto v7.
