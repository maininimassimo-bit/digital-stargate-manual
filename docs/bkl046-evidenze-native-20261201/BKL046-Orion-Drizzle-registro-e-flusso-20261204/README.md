# BKL-046 · Orione F658N · Registrazione e flusso Drizzle

Il calcolo riusa i 17 casi della coppia da 150 s e i cinque della coppia da 509 s, con le correzioni leave-one-out già fissate. Per ogni esposizione successiva confronta tre misure sulla stessa sorgente. La prima sposta l'apertura sul rivelatore, la seconda sposta l'apertura su una ricostruzione Drizzle lasciata invariata, la terza trasla la mappa dei pixel in ingresso e ricostruisce mantenendo fisso il centro dell'apertura di uscita. Le sottrazioni usano la misura al centro misurato e la stessa normalizzazione al rateo sul rivelatore. Il confronto mantiene fondo, PAM, DQ, raggio, pixfrac e scala entro ciascun caso. [Descrizione del mapping Drizzle di STScI](https://spacetelescope-drizzle.readthedocs.io/en/latest/api/drizzle.resample.Drizzle.html)

Tutti i 352 confronti hanno supporto ai centri provati. Gli scarti assoluti mediani nell'insieme sono 0,179 punti percentuali sul rivelatore, 0,174 sulla griglia Drizzle fissa e 0,213 dopo nuova ricostruzione. Le configurazioni riusano le stesse sorgenti e pose. I conteggi per configurazione descrivono la sensibilità del campione.

| Coppia e raggio | Mediana dello spostamento su griglia fissa, WCS / leave-one-out | Mediana della nuova ricostruzione, WCS / leave-one-out |
| --- | ---: | ---: |
| 150 s · 0,10″ | 0,246 / 0,188 pp | 0,225 / 0,201 pp |
| 150 s · 0,25″ | 0,120 / 0,100 pp | 0,199 / 0,157 pp |
| 509 s · 0,10″ | 0,988 / 0,107 pp | 0,842 / 0,085 pp |
| 509 s · 0,25″ | 0,649 / 0,177 pp | 1,449 / 0,517 pp |

Il caso più sensibile è il ritaglio di ancoraggio [2, 3580, 585] nella posa j8oc01sxq, a 0,025″ per pixel, raggio 0,25″, pixfrac 0,7 e fase zero. La traslazione nominale cambia la misura sul rivelatore di −0,084 pp, sulla griglia fissa di −0,072 pp e dopo ricostruzione di −3,80 pp. Il confronto tra le due ricostruzioni attribuisce −3,73 pp alla differenza tra traslare l'apertura e ricostruire sulla nuova griglia. Il massimo scarto passando da 48 a 96 suddivisioni è 0,0594 pp nell'insieme e 0,00032 pp nel caso estremo.

Il risultato distingue la sensibilità alla scelta della griglia dalla misura a griglia fissa entro le coppie già selezionate. La covarianza dell'errore del centro, la replicazione in altri campi e la verifica nativa PixInsight con la griglia equivalente restano aperte. Gli ingressi e il runtime verificato sono archiviati su H:. Il calcolo usa Drizzle 2.2.0 offline. [Pacchetto STScI](https://pypi.org/project/drizzle/2.2.0/)