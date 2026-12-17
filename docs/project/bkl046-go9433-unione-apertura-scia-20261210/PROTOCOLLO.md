# Unione dell'apertura e della scia nella posa lunga GO9433

Trasferire il picco A8 all'immagine lunga attraverso la traslazione v471, il WCS e la registrazione locale ricostruita per v468. Misurare la distanza dalla componente connessa già congelata. Rifiutare l'abbinamento se la distanza minima supera tre pixel o se l'apertura esce dal chip.

Per un abbinamento valido, unire senza duplicazioni la maschera della scia e il disco di raggio cinque pixel intorno al picco trasferito arrotondato. Riportare separatamente i pixel della scia, i pixel aggiunti a DQ zero e quelli aggiunti con flag. Fra i pixel aggiunti, solo DQ zero contribuisce al conteggio che esclude i flag esterni. Conservare anche il conteggio diagnostico che li include.

Stimare il fondo riga per riga con fianchi di dieci pixel a distanza dieci dagli estremi orizzontali della maschera unita. Richiedere almeno cinque pixel DQ zero e finiti per fianco. Riportare separatamente mediana combinata e interpolazione fra le mediane dei due fianchi. Riprodurre il conteggio preesistente con i soli pixel della scia e i suoi fianchi originali come controllo della coorte.

Confrontare con A8 entro cinque pixel scalata per 340 solo dopo il superamento dei controlli geometrici e di fondo. Il confronto non costituisce una calibrazione della linearità o un'approvazione del recupero di flusso.
