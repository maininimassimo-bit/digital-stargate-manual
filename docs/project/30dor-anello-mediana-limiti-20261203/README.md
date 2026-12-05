# 30 Doradus · Quanto dipende il segno dai pixel esclusi dall’anello

La verifica riproduce integralmente i 44 confronti storici tra WFPC2, WFC3, DeMCELS e le mappe di riga ricostruite dalle coppie MUSE di posa breve. Conserva la media dell’apertura sugli stessi pixel comuni e varia solo il completamento dell’anello tra 6″ e 8″. I casi riusano immagini e geometrie e non contano come osservazioni indipendenti. [Confronto storico](../../bkl046-evidenze-native/30dor-muse-contrasto-pose-brevi-20261203/README.md)

Gli estremi della mediana dell’intero anello si ottengono collocando tutti i pixel esclusi al di sotto o al di sopra di quelli osservati. Si leggono i due ranghi centrali nell’ordine così completato. Se un rango necessario cade nella parte ignota, il relativo estremo è illimitato. Questo calcolo usa anche le esclusioni dovute alla maschera stellare e risponde alla domanda sul passaggio dall’anello comune a quello geometrico intero. I limiti sono esatti sotto l’ipotesi dichiarata, che lascia liberi i valori esclusi. La funzione è stata controllata anche enumerando i completamenti estremi in 35 configurazioni finite di prova.

| Prodotto | Contrasti con segno determinato dai soli pixel comuni | Contrasti con anello intero disponibile per controllo |
| --- | ---: | ---: |
| WFPC2 | 0/88 | 0 |
| WFC3 | 0/88 | 0 |
| DeMCELS | 0/88 | 88 |
| MUSE con passabanda N662 | 0/132 | 132 |

L’anello comune conteneva 710–735 campioni sui 1.420 geometrici. In 360 dei 396 contrasti gli estremi erano finiti e includevano zero. Negli altri 36 entrambi erano illimitati. Quando l’anello intero è osservabile nel singolo prodotto, il segno resta uguale a quello sul supporto comune in tutti i 220 confronti DeMCELS e MUSE. Tale controllo include pixel prima esclusi e usa la stessa apertura parziale. Le due serie conservano segni opposti, quindi il semplice passaggio all’anello intero nei due prodotti disponibili non spiega il disaccordo.

La soglia del 50% di supporto ammette il contrasto appaiato definito sul supporto comune. Da sola non identifica il segno che si otterrebbe sull’intero anello. Per attribuire il disaccordo al fondo servono un modello o misure che vincolino i pixel esclusi, oltre a PSF e calibrazione comparabili. Restano aperti DIFFUSE_BACKGROUND/1 e /3. Nessuna prova nativa o chiusura scientifica.

Per riprodurre usare verifica.py con una cartella nuova, il runtime Python 3.12 con NumPy e Astropy, la directory con SciPy e la radice dell’archivio coordinatore. Vengono controllate le impronte del replay storico e dei suoi ingressi.