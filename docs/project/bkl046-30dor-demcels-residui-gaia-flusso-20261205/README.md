# 30 Doradus · Residui DeMCELS e luminosità Gaia G

I residui con segno già misurati nelle due tessere sono stati associati per identificativo al catalogo Gaia adottato. Il predittore usa un flusso relativo normalizzato a G = 18. Per ciascuna stella esclusa dal fit, una retta robusta viene stimata sulle altre e confrontata con la previsione costante data dalla loro mediana. Il calcolo conserva anche i residui non negativi.

| Tessera | Stelle | Pendenza negativa nei fit con una stella esclusa | Errore assoluto medio della retta | Errore della costante |
| --- | ---: | ---: | ---: | ---: |
| T09 | 16 | 16/16 | 84,44 DN | 293,06 DN |
| T08 | 28 | 28/28 | 88,30 DN | 145,58 DN |

Le due tessere condividono 15 delle 29 stelle distinte. La verifica fuori campione riguarda le singole stelle nello stesso campo. Il flusso relativo da Gaia G permette di misurare la relazione, senza calibrare il flusso nella banda N662. Restano aperte la PSF del prodotto sottratto, la causa del residuo e la generalizzazione a campi indipendenti.

Due esecuzioni hanno prodotto rapporti byte per byte identici. Il verificatore accetta nell'ordine il rapporto originale sui residui con segno, il catalogo originale e un nuovo percorso di uscita JSON. Entrambi gli ingressi sono vincolati dai rispettivi SHA-256 nel sorgente.
