# BKL-046 · Copertura geometrica del campo RAW di M51

Il controllo riproduce le trasformazioni comuni del confronto sui ritagli stellari e le applica ai 20.170.320 pixel della griglia RAW visibile della prima posa, mantenendo l'orientamento memorizzato. In ogni parità, un canale è coperto se tutti i campioni a peso bilineare positivo ricadono nell'area RAW visibile. Il conteggio congiunto richiede rosso e blu nella stessa posa.

| Trasformazione | Nessuna posa con entrambi i canali | Una posa | Due pose | Tre pose |
| --- | ---: | ---: | ---: | ---: |
| Similarità | 9.737 | 2.307.027 | 1.280.598 | 16.572.958 |
| Affine | 9.737 | 2.307.699 | 1.280.621 | 16.572.263 |

Con entrambe le trasformazioni il 99,95% della griglia ha almeno una posa con entrambi i canali e circa l'82,16% le ha tutte e tre. La differenza fra i conteggi delle tre pose è di 695 pixel. Le mappe sono verificate tramite SHA-256 per due altezze diverse di scansione e con controlli sintetici di identità e traslazione.

La copertura è soltanto geometrica. Saturazione, pixel difettosi, propagazione della varianza e qualità cromatica sull'intera immagine richiedono altre misure. Restano aperti anche il confronto con la copertura nativa PixInsight e la qualificazione astrometrica. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output`. Verifica il programma di registrazione, il rapporto precedente e le dimensioni e la fase CFA tramite SHA-256.
