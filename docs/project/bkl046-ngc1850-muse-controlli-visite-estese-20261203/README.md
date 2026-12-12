# BKL-046 · NGC 1850, controlli a luminosità comparabile nelle quattro visite di coppia

La verifica applica i criteri congelati di v746 alle tre visite di dicembre 2020 con copertura comune delle sorgenti 617 e 61 e al riferimento del 6 febbraio 2021. Dalle 4.700 righe Gaia, 211 oggetti rispettano raggio e differenza di magnitudine G entro 1. Dopo l’esclusione di sorgenti affollate e di quelle usate nei fit astrometrici restano 86 oggetti. La registrazione delle tre visite nuove è stata riprodotta con gli stessi risultati. La selezione è indipendente dai colori misurati. [Misure della coppia nelle nuove visite](../bkl046-ngc1850-muse-visite-estese-20261203/README.md)

| Visita UTC | Candidati nel ritaglio | Con 25 pixel finiti centrali | Superano anche associazione al picco entro 0,20″ |
| --- | ---: | ---: | ---: |
| 7 dicembre 2020 | 19 | 1 | 0 |
| 18 dicembre 2020 | 20 | 1 | 0 |
| 20 dicembre 2020 | 20 | 0 | 0 |
| 6 febbraio 2021 | 21 | 2 | 1 |

Nessuna stella di luminosità comparabile è utilizzabile in due o più visite. Una nuova query ESO con raggio di 36″ centrato sulla sorgente 617 ha restituito gli stessi 20 identificativi del precedente indice centrato sulla stella di riferimento. Per ciascuna delle quattro date è presente un solo prodotto singola visita in quell’indice. Questo riscontro riguarda i prodotti MUSE ridotti indicizzati da quella query. Non esclude dati grezzi, altri archivi o prodotti pubblicati dagli autori. [Accesso TAP e SODA ESO](https://www.eso.org/cms/eso-data/programmatic-access.html)

La verifica riguarda soltanto la copertura del continuo a 517–519 nm. Due esecuzioni hanno prodotto lo stesso rapporto. Per riprodurre usare seleziona.py con la radice dell’archivio coordinatore, questa directory e i due percorsi dei pacchetti Astropy e SciPy. I quattro FITS e i dati Gaia rimangono nei fascicoli di origine su H. L’incertezza del confronto temporale di colore resta aperta. Nessuna prova nativa.