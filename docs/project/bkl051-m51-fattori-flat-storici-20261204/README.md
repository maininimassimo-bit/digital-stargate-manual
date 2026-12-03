# BKL-051 M51 · Riscontro dei fattori flat storici

Due letture verificano via SHA-256 i cinque flat effettivamente citati dal log conservato e decodificano gli interi UInt16. Il confronto usa gli stessi valori normalizzati per 65.535 e verifica la compatibilità con un arrotondamento a sei decimali. Sono state provate media aritmetica, mediana, taglio simmetrico del 5% per coda, winsorizzazione del 5% per coda, e selezione dei valori nell'intervallo normalizzato 0,05–0,95. Queste sono cinque ipotesi distinte sul supporto del calcolo.

Nessuna delle cinque riproduce un fattore pubblicato entro mezzo milionesimo. La media aritmetica è più alta in tutti i casi, con differenza da 0,0001170 a 0,0004013. Il taglio per rango si avvicina maggiormente, con differenze assolute da 0,000001410 a 0,00006701. Rimangono da attestare algoritmo nativo, supporto dei pixel e comportamento della versione storica. L'analisi non ricostruisce l'esecuzione originale.

Il file L-Pro `CAL-019` della coppia `CAL-018 / CAL-019` coincide per SHA-256 con un flat usato dalla calibrazione storica. La coppia resta utilizzabile per il quesito descrittivo sui flat grezzi. Un confronto che la usa come controllo indipendente dei prodotti storici condivide un ingresso. Le altre coppie non acquisiscono indipendenza scientifica da questo solo riscontro.

Le repliche sono identiche sullo storage K:. Nessuna richiesta R4, esecuzione PixInsight o chiusura scientifica.
