# WFC3 LMC · Errore di ricostruzione lineare su supporto comune

Il calcolo riproduce i banchi della geometria e dei residui già pubblicati. Con la geometria nominale, cinque pose riducono la varianza rispetto al miglior quartetto su tutti i 145 nodi. La riduzione mediana della varianza media delle quattro componenti è del 10,0% sul piano UVIS1 e del 10,4% su UVIS2. Per la sola componente costante, le riduzioni mediane sono dell'8,1% e del 9,0%.

Con i residui misurati applicati a una sola posa per volta, la ricostruzione nominale introduce errore di modello. Il confronto con il miglior quartetto compatibile con la coppia astrometrica dà questi esiti.

| Ampiezza relativa del rumore | Cinque pose con MSE inferiore, componente costante | Cinque pose con MSE inferiore, media delle quattro componenti |
| --- | ---: | ---: |
| 0,05 | 11.367 su 18.705 | 12.342 su 18.705 |
| 0,2 | 13.979 su 18.705 | 15.125 su 18.705 |
| 1 | 18.078 su 18.705 | 18.400 su 18.705 |

I conteggi sono combinazioni ripetute di nodi e vettori, senza significato di intervallo di confidenza. Le ampiezze di rumore e i coefficienti del segnale appartengono al modello. Il miglior condizionamento geometrico può coesistere con un errore di ricostruzione maggiore quando la geometria utilizzata è imprecisa. Restano aperti residui simultanei, dati CFA e confronto nativo a scala comune.

Due esecuzioni hanno riprodotto il JSON. Un controllo con soluzioni esplicite dei minimi quadrati ha confermato il calcolo analitico del MSE alle tre ampiezze. Per riprodurre passare a incertezza.py i percorsi del riscontro astrometrico LMC, delle acquisizioni LMC, del banco geometrico, di pesi.py, delle dipendenze Astropy, della directory di lavoro e del banco dei residui LMC.
