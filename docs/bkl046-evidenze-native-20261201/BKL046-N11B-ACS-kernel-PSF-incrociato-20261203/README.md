# BKL-046 · Verifica incrociata di un kernel PSF su N11B

Gli stessi FLC ACS sono ricampionati con Square, pixfrac 1,0 e scala 0,05″. Si conservano solo i pixel con contributi validi da entrambe le esposizioni per visita. Su ciascuna banda e per due centraggi, un kernel simmetrico non negativo è stimato su due sorgenti e applicato alla terza, esclusa dal fit. Il kernel conserva la normalizzazione e usa quattro classi radiali nel raggio di due pixel. I controlli sintetici recuperano l'identità e un kernel di riferimento.

La metrica misura il residuo relativo in una regione di raggio tre pixel, con normalizzazione del flusso entro cinque pixel. Il criterio diagnostico richiede un miglioramento di almeno il 5% rispetto al confronto senza convoluzione.

| Banda | Miglioramenti sulle sorgenti escluse | Esiti che peggiorano |
|---|---:|---:|
| F658N | 4/6 | 2/6 |
| F660N | 6/6 | 0/6 |

In F658N il risultato dipende dalla sorgente e dal centraggio. In F660N il kernel candidato migliora tutti i confronti locali, con un campione di tre sorgenti. Non si può ancora approvare un kernel comune per la misura del contrasto Hα. Restano da verificare la trasferibilità fuori dal campione, un supporto PSF più ampio e l'effetto sul flusso scientifico.

Riproduzione con prepara.py per ciascun identificatore Gaia del rapporto e verifica.py sui tre file NPZ. Le matrici dei profili e le maschere sono in H: e O: con le impronte riportate nel JSON. Nessuna prova nativa eseguita.