# BKL-046 | Offset per visita e contributo dei termini spaziali

La prova mantiene invariati i campioni in coordinate celesti, la normalizzazione fotometrica, le sei coppie e i quattro settori esclusi a turno. Aggiunge un fit congiunto con un solo offset per visita e somma zero. I P90 dei modelli a piano e delle differenze non corrette sono verificati contro i riscontri pubblicati.

| Campo | Rapporto mediano P90 costante / non corretto | Confronti migliorati, piano OLS rispetto a costante | Rapporto mediano P90 piano OLS / costante | Minimo trattenuto con costante a 1 e 2 DN |
| --- | ---: | ---: | ---: | ---: |
| Orione | 0,01572 | 23/24 | 0,16278 | 97,06% |
| Cigno | 0,00831 | 17/24 | 0,60905 | 95,21% |
| M20 | 0,00842 | 20/24 | 0,69859 | 86,28% |

La sola costante riduce il P90 in 24/24 confronti in ciascun campo. I termini spaziali riducono ulteriormente il P90 mediano, ma alcuni confronti peggiorano. Sul campione M20 il modello a sola costante migliora la conservazione del segnale debole rispetto al precedente piano, fermandosi comunque sotto il 90% in quattro delle otto iniezioni per ampiezza. Orione e Cigno rispettano le soglie di conservazione e trasferimento in tutti questi casi. I risultati riguardano il fondo relativo e profili iniettati. Restano aperti la risposta a sorgenti reali, il fondo assoluto e il guadagno strumentale.

Per riprodurre, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con Python -I -S -B passando, in ordine, la radice della custodia H, le directory Filamenti-Campo-Indipendente, Trasferimento, Correlati, M20-1800, M20-DQ-Sky, M20-Previsione-Cielo, Orione-Trasferimento-Differenziale, Cigno-Trasferimento-Differenziale, M20-Modello-Differenziale, M20-Modello-Robusto, Controllo-Non-Corretto, il runtime scientifico NumPy/Astropy e un percorso JSON assente. [Metadati ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)
