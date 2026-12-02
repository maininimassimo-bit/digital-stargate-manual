# BKL-046 · NGC 1850 · separazione MUSE con posizioni HST v692

Si aggiungono al fit MUSE le tre sorgenti ricorrenti nelle immagini HST v691. Per ciascuna si usa la posizione media delle rilevazioni F502N e F673N. Gli offset est/nord sono trasformati con il WCS del singolo ritaglio MUSE e applicati al centroide del bersaglio in ciascuna banda. Il picco isolato F656N del 2010 non entra nel modello.

Il fit a raggio 2,85″ riproduce le integrazioni v690 con i tre picchi MUSE entro 1e-12 relativo. Si aggiungono poi i tre profili HST a pixel, fondo e forma del bersaglio invariati. Ogni confronto conserva lo stesso vincolo sulle ampiezze nei due membri, mediante minimi quadrati liberi oppure ampiezze stellari non negative e fondo libero. Il test di posizione sposta la sorgente più vicina radialmente di ±0,10″ rispetto al bersaglio. Si usano tre modelli cromatici e le stesse correzioni mediane dei controlli v688.

| Visita rispetto al 2021-02-06 | F673N/F656N dopo aggiunta delle sorgenti HST | Effetto dell'aggiunta a parità di metodo |
| --- | ---: | ---: |
| 2019-01-14 | −8,17% … −5,96% | −0,36 … +0,32 punti percentuali |
| 2020-11-21 | −6,76% … −3,98% | −0,19 … +0,30 punti percentuali |

L'ampiezza dello scarto persiste in tutti i modelli. In queste condizioni le sorgenti risolte da HST e MUSE considerate nel fit spiegano solo una parte limitata del cambiamento tra visite. Il test assume profili circolari con la stessa FWHM del bersaglio per le sorgenti adiacenti e non copre sorgenti più deboli del limite HST o all'interno di 0,17″. Restano da verificare la risposta strumentale cromatica locale e la variabilità intrinseca. Nessuna chiusura scientifica BKL-046.

## Riproduzione

Passare a fit-vicine-hst.py la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy, Astropy e SciPy. Lo script verifica le impronte del rapporto HST, degli ingressi MUSE e delle evidenze precedenti e riproduce il fit v690 nel caso di controllo. Due esecuzioni hanno prodotto JSON identici.
