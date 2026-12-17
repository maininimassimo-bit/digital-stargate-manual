# BKL-046 · Perimetro verificato della prova nativa Variable15

Il programma controlla SHA-256 di archivio, ricevuta, protocollo e riconciliazione. Verifica gli stessi byte della ricevuta dentro e fuori dallo ZIP e riconcilia ciascuna delle 21 esecuzioni con i parametri serializzati di PixInsight build 1706. Il banco usa solo RGGB a scala 2 e otto traslazioni intere o a mezzo pixel, con supporti sintetici, rigetto e pesi immagine disattivati e senza normalizzazione locale o adattiva. Square, Variable15 diretto e Variable15 LUT condividono sette scene.

Nei due casi a impulso isolato, su ciascuna delle tre configurazioni cambiano sopra la soglia quattro pixel nel colore perturbato e zero negli altri canali sul supporto comune. L’impulso rosso dispone di 256 pixel coperti in R e il verde di 252 in G. Il blu ha 196 pixel coperti, ma nessun impulso blu isolato è previsto. Nei due confronti non cambia la classificazione del supporto.

La ricevuta documenta zero campi di rumore indipendenti. Questa prova delimita la selettività cromatica osservata nelle traslazioni RGGB della build 1706. Il nuovo controllo Square proiettivo copre un’altra geometria con riferimento numerico offline. Per Variable15 restano aperti la geometria proiettiva, gli altri pattern, la risposta al rumore empirico e la replica nella build installata con ammissione. [Controllo Square proiettivo](../cfa-fondo-square-proiettivo-20261203/README.md)

Per riprodurre usare verifica.py con la cartella di lavoro storica archiviata e un nuovo output. I campioni nativi rimangono nella custodia originale. Nessuna prova PixInsight è stata avviata in questo incremento.
