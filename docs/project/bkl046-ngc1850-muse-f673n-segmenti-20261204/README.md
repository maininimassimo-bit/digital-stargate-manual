# BKL-046 · NGC 1850, controllo dello scarto F673N su cinque segmenti

Il confronto rilegge gli otto ritagli MUSE fissati della coppia 617/61 e riproduce le stime dei cinque modelli. Divide la curva F673N in cinque segmenti di uguale peso, integrando lunghezza d’onda per trasmissione per uno spettro piatto in densità di flusso. I confini interni sono 6728,95, 6754,56, 6778,31 e 6802,47 Å nel vuoto. Le due estremità includono le ali della risposta tabulata. La copertura minima richiesta in ciascun segmento è il 99% del peso del segmento.

Per ogni visita e configurazione confronta il rapporto F673N/F656N della coppia con il riferimento del 6 febbraio 2021. Ripete il calcolo conservando un solo segmento e rimuovendone uno alla volta. F656N e i centri di estrazione restano fissati.

| Visita | Scarto massimo dopo aver escluso un segmento F673N |
| --- | ---: |
| 7 dicembre 2020 | 0,329 punti percentuali |
| 18 dicembre 2020 | 0,309 punti percentuali |
| 20 dicembre 2020 | 0,379 punti percentuali |

Il segno resta negativo in tutti i 15 confronti per ciascuna delle cinque esclusioni. Anche ciascun segmento preso da solo dà tutti e 15 i segni negativi. Nelle estrazioni esaminate il risultato si distribuisce quindi lungo la banda e non dipende da uno dei segmenti. I segmenti condividono ritagli, visite e calibrazione. Questo confronto non attribuisce lo scarto a una stella o a un meccanismo e non sostituisce uno spettro indipendente.

Per riprodurre usare verifica.py con la radice dell’archivio coordinatore, le dipendenze Astropy/NumPy, le dipendenze SciPy e un output nuovo. Il calcolo verifica i conteggi sintetici precedenti e il segno ricostruito. Le due repliche producono lo stesso rapporto. Nessuna prova PixInsight è stata eseguita.

[Scomposizione per banda](../bkl046-ngc1850-muse-scomposizione-bande-20261204/README.md)
