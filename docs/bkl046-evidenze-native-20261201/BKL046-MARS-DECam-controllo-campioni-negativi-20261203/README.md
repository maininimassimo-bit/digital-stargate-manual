# BKL-046 · Controllo dei campioni con segno prima di MGC

Il caso DECam usa i due FITS già fissati dal piano candidato. Il controllo verifica impronte, dimensione, checksum FITS e sentinelle prima della misura. La prova applica una soglia sintetica a zero per misurare quanto un’eventuale perdita dei campioni negativi durante l’importazione potrebbe alterare il fondo. Il confronto usa le mediane di 128 tasselli e un piano stimato in coordinate normalizzate del rivelatore. Quattro esclusioni a scacchiera conservano i risultati sui tasselli tenuti fuori dalla stima.

| Campo | Campioni negativi | Tasselli con mediana cambiata | Ampiezza del gradiente planare dopo la soglia |
| --- | ---: | ---: | ---: |
| Orione | 3.971.731 / 8.376.324 | 61 / 128 | 24,19% del valore in ingresso |
| M20 | 0 / 8.376.324 | 0 / 128 | 100% del valore in ingresso |

La mediana globale di Orione resta 114,78 anche dopo la soglia. Una verifica limitata a quel valore perderebbe l’alterazione. Il riscontro conserva la posizione e la mediana dei singoli tasselli e i vettori del piano. Le intensità sono espresse nella scala numerica dei file.

Il risultato giustifica un controllo della conservazione del segno durante la rilettura nativa prima della calibrazione di flusso. Il controllo riguarda un’alterazione sintetica, quindi non implica che PixInsight abbia eliminato i valori negativi. La validazione fotometrica del modello MGC richiede ancora l’uscita nativa e un riferimento quantitativo indipendente. [Introduzione ufficiale PixInsight a MGC e calibrazione di flusso](https://www.youtube.com/watch?v=BHE3J069NCo)

Per riprodurre, usare Python 3.12 con Astropy 7.2.0 e NumPy 2.3.5. Passare a verifica.py una cartella di uscita esistente, la cartella dei pacchetti e la radice dell’archivio fisico H:.
