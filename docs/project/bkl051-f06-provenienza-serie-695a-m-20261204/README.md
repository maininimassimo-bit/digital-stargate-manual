# BKL-051 F06 · Provenienza delle serie storiche 695A-M

Sono stati riletti 38 header XISF vincolati all'indice originale o al contratto di calibrazione. Il campione comprende 20 dark e 16 flat del 16 settembre, più CAL-074 e CAL-075 di ottobre. Tutti dichiarano 695A-M. Nessun header espone un campo riconoscibile per il seriale o il monitor fotometrico. Nei genitori immediati dei file non sono stati rilevati file associati con estensione di log, sequenza, telemetria o metadati. La ricerca riguarda questi header e queste directory.

Sui 20 dark e sulle due pose di ottobre, i payload integrali sono stati riletti e legati agli SHA‑256 precedenti. Dopo aver sottratto le mediane per riga e colonna, il confronto seleziona 96 residui alti per ognuna di 12 regioni interne. I pareggi sono gestiti con ordine deterministico e con limiti conservativi a prescindere dallo spareggio. Ogni confronto include quattro controlli con coordinate traslate.

- Fra le quattro mediane di settembre si ritrovano 142–214 coordinate comuni su 1.152 per confronto, con limiti conservativi 138–217.
- Fra le mediane di settembre e CAL-074 o CAL-075 si ritrovano 7–11 coordinate comuni per confronto, con lo stesso intervallo conservativo complessivo. I rispettivi controlli traslati restano al massimo a due.
- CAL-074 e CAL-075 condividono cinque coordinate. I controlli traslati ne trovano al massimo una.

Il confronto mostra una persistenza spaziale più forte all'interno di settembre. L'associazione tra mesi resta un riscontro indiretto limitato a queste serie, esposizioni e coordinate. Restano necessari il seriale attestato, acquisizioni controllate e registri originali sincronizzati del monitor. Nessun avvio PixInsight o ammissione R4 richiesti.

[Header e file associati](riscontro.json) · [Confronti e limiti per pareggi](riscontro-pixel-persistenti-limiti.json) · [Dossier F06](../bkl051-f06-dossier-ingressi-qualifica-20261204/README.md)