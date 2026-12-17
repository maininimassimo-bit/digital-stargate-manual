# BKL-051 F06 · Profilo da pixel e contrasti a 336 pose

La misura rilegge l'identità di tutte le pose dalla ricevuta del
collaudo di acquisizione e dalla telemetria, usando un'impronta della
ricevuta fornita a parte. Prima dell'analisi dei pixel verifica il
legame agli originali, e durante la lettura controlla ogni hash di
contenitore e header. Il calcolo usa la prima posa meno la mediana delle
quattro successive e il profilo storico CAL-074 meno CAL-075. I controlli
di riconnessione sono separati dai fit connessi e conservano la
differenza fra le pause osservate.

Due prove sintetiche su 56 blocchi, con immagini 256×256 e una sezione
del profilo storico, hanno riprodotto i 32 contrasti connessi e i quattro
controlli di riconnessione. Lo scarto massimo simulato è 0,001390
in unità di ampiezza del profilo nei contrasti connessi e 0,000589
nei controlli di riconnessione. Sono stati respinti telemetria
slegata, blocco mancante, originale sostituito e ricevuta sintetica
sul percorso riservato ai dati reali. I rapporti coincidono, con SHA-256
36294199bc81b3837b924fc4d98c3fdf42d6477a33e218edc7ce9ce60dc9c856.

Il banco esercita la stima e l'associazione dei record con una sorgente
pixel sintetica. La lettura end-to-end degli originali della camera e
l'autenticazione del canale che consegna la ricevuta sono ancora da
qualificare. Nessuna chiusura scientifica o ammissione R4.
