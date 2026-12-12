# BKL-046 · NGC 1850 · Sensibilità alla tabella CTE di hst1pass

La tabella fotometrica della versione 2026.03.24_v2b usa un fondo minimo di 4 e⁻/pixel. Sei misure su nove risultano sotto quel minimo nella stima locale v670. Il codice Fortran le valuterebbe alla stessa soglia anche se i fondi stimati fossero differenti. Questo trattamento riduce la capacità del modello di discriminare una perdita differenziale nella visita.

| Gaia DR3 | Rapporto | Scarto in magnitudini richiesto | Scarto simulato con la tabella |
| --- | --- | ---: | ---: |
| 4661271072268077952 | F502N/F656N | +0,05598 | +0,00220 |
| 4661271072268077952 | F673N/F656N | +0,06851 | +0,00013 |
| 4661271076597871488 | F502N/F656N | +0,17405 | +0,00736 |
| 4661271076597871488 | F673N/F656N | +0,12250 | +0,00130 |
| 4661271076629345152 | F502N/F656N | −0,00351 | +0,00057 |
| 4661271076629345152 | F673N/F656N | +0,00505 | −0,00004 |

## Metodo e limiti

Il replay legge direttamente la tabella fotometrica attiva dal sorgente Fortran verificato, riproduce le interpolazioni e sei iterazioni in doppia precisione. Usa la distanza UVIS2 e l'epoca approssimata dai FITS v670. Come input utilizza i conteggi d'apertura da 3 pixel e la ricostruzione locale del fondo v670. hst1pass usa un proprio fit PSF su 5 × 5 pixel e un proprio calcolo del fondo. La presente esecuzione non compila né avvia hst1pass e non sostituisce le colonne m/M ricavate dai FITS originali. Nel JSON sono disponibili anche le risposte separate ai nodi del fondo e l'alternativa DARKTIME.

In queste condizioni il modello tabellare dà, per le due sorgenti più deboli, scarti molto inferiori a quelli osservati. Il risultato lascia aperta l'entità della CTE reale a fondi inferiori a 4 e⁻/pixel e la trasferibilità della correzione fra filtri. Un confronto osservativo a diverse distanze dall'amplificatore o la misura PSF con modelli verificati per i tre filtri rimane necessario.

Due replay su DSG-Shared hanno dato JSON identico. Il sorgente Fortran originale è archiviato sul disco H e reperibile tramite il riferimento immutabile. Per ripetere usare Python 3 e passare a verifica.py il sorgente Fortran e il riscontro v670. Nessun criterio scientifico chiuso.

[Sorgente STScI fissato](https://github.com/spacetelescope/hst_notebooks/blob/a797e9f000dec7cac9b66bc0ab982cc95fcf1fab/notebooks/WFC3/point_spread_function/hst1pass.2026.03.24_v2b.F) · [Manuale hst1pass, appendice C](https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/wfc3/documentation/instrument-science-reports-isrs/_documents/2022/WFC3-ISR-2022-05.pdf#page=33) · [Misure d'ingresso v670](../bkl046-spcc-ngc1850-cte-v670/)
