# 30 Doradus · Quanto devono variare i pixel esclusi per annullare il contrasto

Rielaborazione offline di 396 contrasti da 44 confronti appaiati. La media nell’apertura e i pixel osservati nell’anello restano fissi. I valori esclusi possono variare simmetricamente attorno alla mediana osservata. L’ampiezza è espressa in deviazioni assolute mediane osservate (MAD, senza fattore di scala). [Calcolo precedente dei limiti](../30dor-anello-mediana-limiti-20261203/README.md)

La mediana è monotona in ciascun pixel escluso. Gli estremi del contrasto si ottengono completando l’anello con tutti i mancanti a uno dei due estremi ammessi. La soglia è il più piccolo semintervallo che rende possibile un contrasto nullo. La mediana è stata confrontata con il calcolo esplicito in 28 configurazioni finite. Prima di registrare le nuove soglie lo script verifica integralmente la riproduzione del rapporto precedente.

| Prodotto | Contrasti | Soglia mediana in MAD | P10–P90 in MAD | Segno garantito entro 0,5 MAD | Segno garantito entro 1 MAD |
| --- | ---: | ---: | ---: | ---: | ---: |
| WFPC2 | 88 | 0,586 | 0,553–0,665 | 88/88 | 0/88 |
| WFC3 | 88 | 0,507 | 0,413–0,587 | 52/88 | 0/88 |
| DeMCELS | 88 | 0,305 | 0,049–0,791 | 44/88 | 0/88 |
| MUSE con passabanda N662 | 132 | 0,479 | 0,381–0,608 | 46/132 | 0/132 |

Nei 220 contrasti DeMCELS e MUSE con anello intero osservabile, tutti i casi hanno almeno un pixel escluso oltre 1 MAD. La mediana dei P90 delle distanze dei pixel esclusi è 2,396 MAD per DeMCELS e 4,164 MAD per MUSE. I completamenti misurati conservano comunque il segno in ciascuno dei 220 casi. Le soglie esprimono la sensibilità a completamenti ammessi dall’ipotesi. I casi condividono immagini e geometrie e non rappresentano campioni indipendenti.

La replica separata ha prodotto lo stesso SHA-256 del riscontro. Restano aperti DIFFUSE_BACKGROUND/1 e /3. Per la comparabilità scientifica servono un modello del fondo verificato e la valutazione di PSF e calibrazione.

Per riprodurre usare verifica.py con una directory di destinazione vuota, il runtime Python 3.12 con NumPy e Astropy, la directory con SciPy e la radice dell’archivio coordinatore. Il dossier precedente rimane nella directory adiacente BKL046-30Dor-anello-mediana-limiti-20261203, con script e rapporto originali.