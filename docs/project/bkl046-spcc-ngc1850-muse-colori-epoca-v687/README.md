# BKL-046 · NGC 1850 · colori MUSE per singola visita v687

Prova offline su quattro spettri della campagna v686, distribuiti su tre finestre osservative disgiunte. L'estrazione usa i cinque modelli a profilo cromatico v685, tutti ammissibili per ciascuno dei quattro spettri. Le date sono le date medie UTC di osservazione, distinte dalle date di pubblicazione degli identificativi ESO.

## Confronto della coppia

Nella visita 2021-02-06 il colore della stella 4661271076597871488 è diviso per quello di 4661271072268077952.

| Colore | MUSE, singola visita | HST/MUSE − 1 | Singola visita / cubo combinato − 1, stesso modello |
| --- | ---: | ---: | ---: |
| F502N/F656N | 0,9424–0,9800 | −8,31% … −3,34% | +1,85% … +4,60% |
| F673N/F656N | 1,1137–1,1885 | −13,59% … −6,65% | +1,82% … +4,88% |

Il segno dello scarto HST–MUSE resta lo stesso. L'intervallo usa tutti i dodici scenari HST v681 e tutti i cinque modelli MUSE ammissibili. Il confronto con il cubo combinato è correlato per possibile condivisione di esposizioni.

## Dipendenza dalla visita per la stella 4661271076597871488

Variazione del colore rispetto alla visita 2021-02-06, accoppiando gli stessi modelli di estrazione.

| Visita UTC | F502N/F656N | F673N/F656N |
| --- | ---: | ---: |
| 2019-01-14 | −4,17% … +2,95% | −9,69% … −4,48% |
| 2020-11-21 | −3,66% … −0,97% | −9,47% … −2,18% |

F673N/F656N mostra una differenza fra visite confrontabile con parte del residuo HST–MUSE. Le ampiezze sono sensibilità osservate e non intervalli di confidenza. Il dato non separa variabilità stellare, calibrazione relativa delle visite e contaminazione residua. Il controllo successivo richiede sorgenti stabili presenti nelle stesse visite, con estrazione identica e confronto differenziale. L'ancora originale non è disponibile nelle quattro visite di v686. Nessuna chiusura scientifica BKL-046.

## Riproduzione

Eseguire misura.py con la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy, Astropy e SciPy. Lo script verifica le impronte delle evidenze v684–v686, dei quattro FITS e delle risposte dei filtri. I ritagli sono nell'archivio H:. Due esecuzioni hanno prodotto lo stesso JSON byte per byte.
