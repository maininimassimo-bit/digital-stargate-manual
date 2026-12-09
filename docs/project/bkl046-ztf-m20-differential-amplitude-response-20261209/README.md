# BKL-046 | Risposta del modello differenziale M20 al picco del segnale

I risultati pubblicati per il modello Huber e la regressione ai minimi quadrati sono stati riprodotti prima della nuova misura. Con le stesse 154 celle e quattro visite si confrontano picchi di 1, 2, 4 e 8 DN normalizzati. Per ogni ampiezza si iniettano i due profili congelati, ciascuno in una visita alla volta e in un controllo comune a tutte le visite. Per ogni settore escluso, la scala Huber usa solo i residui dei settori di addestramento. Le soglie 0,75 e 0,5 sono esplorative, scelte dopo il risultato precedente.

| Metodo | Massimo aumento P90 | Minimo trattenuto a 1 DN | 2 DN | 4 DN | 8 DN | Ampiezze che rispettano tutte le soglie |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Minimi quadrati | 0,00% | 79,05% | 79,10% | 79,14% | 79,16% | nessuna |
| Huber 1× | 7,16% | 80,28% | 85,27% | 89,81% | 92,95% | 8 DN |
| Huber 0,75× | 9,07% | 80,91% | 85,93% | 90,20% | 93,58% | 4 e 8 DN |
| Huber 0,5× | 10,91% | 82,00% | 86,20% | 90,34% | 93,74% | nessuna |

Il criterio richiede almeno il 90% nella visita originale, al massimo il 5% in ogni altra visita e un aumento del P90 entro il 10% in ogni confronto osservato. A 4 e 8 DN il trasferimento massimo per Huber 0,75× è rispettivamente il 3,45% e il 2,24%. A 1 e 2 DN nessuna variante supera l'intera verifica. I controlli a segnale comune e della somma tra visite conservano il flusso. Il risultato stabilisce un limite sul campione M20 utilizzato. Restano aperti la verifica indipendente a bassa ampiezza, il fondo assoluto e il guadagno strumentale.

Per riprodurre, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con Python -I -S -B passando, nell'ordine, la radice della custodia H, le directory Trasferimento, Correlati, M20-1800, M20-DQ-Sky, M20-Previsione-Cielo, M20-Modello-Differenziale, M20-Modello-Robusto, il runtime NumPy/Astropy e un nuovo percorso JSON. I sorgenti e i riscontri storici sono vincolati tramite SHA-256. Nessuna esecuzione nativa o chiusura scientifica.
