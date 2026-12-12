# BKL-046 — Rapporti fra conteggi WFC3 osservati e spettri Gaia XP in NGC 1850

Il confronto v668 usa tutte e tre le sorgenti che avevano passato i controlli in v667. I coefficienti BP e RP sono stati estratti da una partizione Gaia DR3 con dimensione ed ETag verificati. Il replay legge la partizione fino in fondo per verificare lo stream gzip, controlla il suo SHA-256 e preserva gli hash delle tre righe con intestazione. GaiaXPy 2.2.0 ricostruisce i flussi e li proietta sulle curve F502N, F656N e F673N di UVIS2, con campionamento di 0,2 nm. Il risultato è riproducibile offline. [Partizione ESA Gaia DR3](https://cdn.gea.esac.esa.int/Gaia/gdr3/Spectroscopy/xp_continuous_mean_spectrum/XpContinuousMeanSpectrum_529922-529933.csv.gz) · [Curve WFC3 STScI](https://www.stsci.edu/hst/instrumentation/wfc3/performance/throughputs)

| Rapporto | Tassi osservati / predetti, raggio 3 px | Tassi osservati / predetti, raggio 5 px |
| --- | ---: | ---: |
| F502N / F656N | 1,071–1,261 | 1,059–1,243 |
| F673N / F656N | 1,065–1,186 | 1,068–1,140 |

La sorgente più luminosa in F656N è fissata come riferimento per il doppio rapporto, che elide un fattore moltiplicativo per filtro comune alle tre stelle. A 3 pixel, le altre due conservano scarti relativi fra +5,6% e +17,8% nei due colori. Il passaggio alla griglia Gaia densa cambia i rapporti di al massimo 0,32%. L'incertezza formale Gaia descrive la propagazione dei coefficienti sulla griglia standard e conserva l'ipotesi di covarianza incrociata BP–RP nulla. Non comprende incertezza WFC3 o sistematiche.

Le pose FLT del 14 luglio 2010 riportano PCTECORR=OMIT. La risposta di riferimento è del 26 giugno 2009 e i tassi sono quelli dei due raggi di apertura. Restano da verificare la correzione di apertura, l'epoca della risposta, la CTE, le contaminazioni e l'indipendenza della calibrazione. Questi rapporti dicono quanto differiscono le predizioni e le misure preliminari, senza attribuire la causa dello scarto o fissare una soglia di accettazione.

Il DataLink ESA non ha restituito dati nel tempo di attesa. La partizione CDN conferma tutte e tre le identità ed è custodita su H:. Il ramo DataFrame di GaiaXPy segnala una scrittura su una vista. Due esecuzioni hanno prodotto lo stesso JSON. Nessun avvio PixInsight o chiusura scientifica è attribuito alla prova.