# BKL-046 · Geometria dither di Orione con scarti stellari osservati

Si riusano le stesse quattro visite ZTF, le stesse 83 posizioni e gli stessi pesi di rumore del banco precedente. La geometria completa WFC3/ZTF di riferimento è riprodotta byte per byte dopo la decodifica JSON. Nel campo di Orione, 79 sorgenti hanno centri stimati in tutte e quattro le visite. Per ogni sorgente si mantengono insieme gli scarti delle quattro visite, si trasportano dai piani del sensore tramite le WCS e si applica al banco lo spostamento relativo alla prima immagine. Questo modifica il modello di campionamento, senza ricampionare le intensità osservate.

Il rapporto fra minimo e massimo valore singolare raggiunge 0,10 in 21 posizioni nominali su 83. Il numero di posizioni sopra soglia varia come segue.

| Profilo dei centri | Stelle considerate | Minimo / mediana / massimo | Posizioni sopra soglia in tutti gli scenari |
| --- | ---: | ---: | ---: |
| Empirico, tutte | 79 | 3 / 31 / 60 | 0 |
| Empirico, senza stime al bordo della griglia | 73 | 3 / 31 / 55 | 0 |
| Gaussiano, tutte | 79 | 0 / 21 / 57 | 0 |
| Gaussiano, senza stime al bordo della griglia | 74 | 1 / 21 / 57 | 0 |

Il risultato mostra che anche gli scarti misurati possono cambiare quali posizioni superano la soglia. Le stime sono quantizzate alla griglia del fit stellare e includono gli effetti del profilo e del centraggio. Applicare uno scarto stellare alle altre posizioni è una prova di sensibilità. Non si stima una distribuzione di errore astrometrico indipendente, una probabilità di copertura o la validità di Drizzle nativo. Due esecuzioni hanno prodotto byte identici.

Riprodurre con misura.py, passando la directory delle immagini WFC3 GO 11444, la directory fonti del banco Orione Poisson GLS, la directory della geometria di fase, il banco dei pesi di rumore, il banco del centro libero di Orione e un nuovo output. Impostare OPENBLAS_NUM_THREADS=1. Nessuna prova nativa o chiusura scientifica.
