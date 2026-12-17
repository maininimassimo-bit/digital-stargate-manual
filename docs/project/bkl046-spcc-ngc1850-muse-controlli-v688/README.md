# BKL-046 · NGC 1850 · controllo differenziale tra visite MUSE v688

Cinque stelle di confronto sono state selezionate prima di misurarne i colori, a partire dalle 26 corrispondenze Gaia presenti nelle tre visite e tenute fuori dai rispettivi fit astrometrici. I criteri iniziali di luminosità simile non fornivano controlli sufficienti. Si è quindi accettato G da 14,5 a 18,5 e distanza dal bersaglio fino a 36″, conservando separazione minima di 1,35″ da sorgenti Gaia fino a due magnitudini più deboli e scarto astrometrico ≤0,20″ in ogni visita. I cinque controlli scelti hanno G 15,01–16,16 rispetto a G 17,49 del bersaglio. Candidati, soglie e posizioni osservate sono in controlli.json e seleziona.py.

Si estraggono i 15 ritagli con gli stessi cinque modelli a profilo cromatico usati per il bersaglio v687. Per ogni filtro e modello si divide la variazione moltiplicativa del colore del bersaglio per la mediana delle variazioni analoghe dei cinque controlli. Tutti i modelli hanno cinque controlli ammissibili. Si ricalcola inoltre il risultato omettendo una stella di confronto alla volta.

| Visita rispetto al 2021-02-06 | F502N/F656N normalizzato | F673N/F656N normalizzato | F673N/F656N omettendo un controllo |
| --- | ---: | ---: | ---: |
| 2019-01-14 | −13,30% … +0,60% | −12,73% … −7,95% | −13,23% … −7,39% |
| 2020-11-21 | −11,55% … −2,18% | −11,52% … −3,25% | −12,53% … −2,87% |

Per F673N/F656N la differenza del bersaglio persiste dopo la correzione comune e supera la sensibilità all'esclusione di un singolo controllo. Per F502N/F656N la visita 2019 include valori vicini a zero e il fondo quadratico amplia l'intervallo. I controlli sono più luminosi del bersaglio e la loro stabilità individuale non è stata qualificata. Una correzione comune non isola effetti che dipendono da colore, posizione, affollamento o profilo di riga. I risultati documentano una differenza relativa tra visite, senza attribuzione definitiva a variabilità intrinseca e senza chiusure scientifiche BKL-046.

## Riproduzione

Eseguire seleziona.py con la radice dell'archivio BKL-046 e il percorso dei pacchetti Python. Per normalizza.py aggiungere la directory v688 come secondo argomento, prima del percorso dei pacchetti. I tre manifest ritagli contengono le richieste ESO SODA, la dimensione e lo SHA-256 per ciascun FITS conservato su H:. Due esecuzioni della selezione e due della normalizzazione hanno restituito output identici.

[Accesso SODA dell'archivio ESO](https://www.eso.org/cms/eso-data/programmatic-access.html)
