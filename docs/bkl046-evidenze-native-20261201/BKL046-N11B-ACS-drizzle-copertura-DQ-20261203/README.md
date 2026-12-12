# BKL-046 · Copertura DQ nel drizzle di tre sorgenti ACS di N11B

Il controllo usa gli stessi otto FLC nelle bande F658N e F660N. Confronta la copertura di almeno un'esposizione per visita con la copertura simultanea di entrambe le esposizioni per visita. Quest'ultima è verificata dai bit di contesto del drizzle e dalla presenza di peso positivo. La frazione entro 0,10″ è normalizzata al flusso entro 0,25″.

| Sorgente Gaia DR3 | F658N con entrambe le esposizioni | F660N con entrambe le esposizioni |
|---|---:|---:|
| 4662155977262804480 | 7/16, da +5,78 a +8,13 pp | 2/16, da +8,41 a +8,46 pp |
| 4662155977262805504 | 16/16, da +5,54 a +7,41 pp | 16/16, da +5,32 a +7,40 pp |
| 4662155977299073920 | 8/16, da +4,68 a +7,69 pp | 8/16, da +1,24 a +4,46 pp |

Le differenze indicano la visita 02 meno la visita 01. Tutti i 57 casi con copertura stretta mostrano maggiore concentrazione della visita 02 entro 0,10″. Con copertura di almeno un'esposizione per visita passano 64 casi. I 32 risultati del controllo precedente sulla sorgente 4662155977262805504 sono riprodotti esattamente nella modalità con almeno un'esposizione.

La selezione dei casi utilizzabili dipende dalla copertura e dalla parametrizzazione del drizzle. La conclusione si limita ai profili locali di queste tre sorgenti e alle due bande. Il kernel PSF empirico e la prova scientifica nativa restano aperti.

Ripetere verifica.py per ogni identificatore Gaia della tabella, passando directory di uscita, runtime Astropy/NumPy, pacchetto drizzle, radice dell'archivio e identificatore Gaia.