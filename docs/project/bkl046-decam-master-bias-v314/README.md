# BKL-046 — Provenienza e geometria del master bias storico S12

La ricerca per intervallo di date di calibrazione ha individuato in NOIRLab il master zero c4d_140715_190008_zci_v1. Il suo identificativo interno coincide con BIASFIL nelle tre pose InstCal storiche di M83. Sono stati acquisiti l'HDU primario e quello del CCD S12 del master e di due letture zero distinte della stessa sequenza.

Dopo la correzione di overscan per riga e per amplificatore, entrambe le letture zero e le due fasce fissate scelgono fra 324 candidati lo stesso inserimento del master rispetto all'area attiva: (4,4) a base zero, senza ribaltamenti. Le correlazioni vanno da 0,195 a 0,212; il margine minimo è 0,164. La geometria coincide con quella verificata per il master flat v310. I controlli zero possono aver contribuito alla costruzione del master.

I DATASUM degli estratti sono validi, mentre i CHECKSUM combinati restano difformi. Gli estratti sono conservati con SHA-256 e identificatore d'archivio. La verifica riguarda provenienza e geometria nel dominio provato. Restano da verificare la scala numerica e il contributo fotometrico del bias. Nessuna correzione è stata applicata alle pose scientifiche. Replica identica byte per byte.
