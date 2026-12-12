# BKL-046 · N11B F660N · Nucleo, apertura di riferimento e fondo locale

Il controllo usa sulle due sorgenti la stessa copertura in tutte le pose. Riproduce le frazioni delle singole esposizioni e mantiene fisso il centro ricavato con il fondo piano. Sulla medesima griglia confronta fondo costante, piano e quadratico con corona 0,30–0,50″, oltre al piano con corona 0,40–0,60″. Scompone la variazione della frazione tra le due pose in variazione logaritmica del flusso entro 0,10″ e di quello entro 0,25″.

Nella sorgente 4662155977299073920, con il piano nominale, fra le due pose della visita 01 il tasso nel nucleo aumenta di circa il 5–6%, mentre il tasso nell'apertura di riferimento scende di circa il 13–14%. La frazione aumenta di 11,97–13,30 punti percentuali. Nella visita 02 crescono entrambi i tassi, ma cresce di più il riferimento e la frazione diminuisce di 5,63–7,36 punti.

I quattro modelli del fondo conservano il segno della differenza interna a ciascuna visita su tutte le geometrie esaminate per questa sorgente. Nella visita 01 l'aumento della frazione spazia però da 8,26 a 29,05 punti. La variazione dell'apertura di riferimento pesa più della variazione del nucleo in queste misure. Sulla sorgente con copertura completa, la differenza nella visita 01 resta fra −1,51 e −1,18 punti.

La prova non attribuisce l'effetto alla PSF o a una componente fisica del fondo. La misura del nucleo è condizionata alla sottrazione del fondo e alla geometria fissata. Restano da qualificare la fotometria assoluta e il confronto nativo. [Propagazione degli ERR](../bkl046-n11b-acs-drizzle-incertezza-err-20261203/README.md)

Riproduzione con verifica.py, archivio H:, dipendenze Python, motore drizzle fissato, scratch locale, protocollo.json e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256. Nessuna prova nativa eseguita.
