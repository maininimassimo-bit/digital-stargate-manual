# DECam S12 · separabilità sui livelli osservati

Riprodurre integralmente il controllo v521 dei sei dome flat r da 12 s.
Usare gli stessi pixel, la sottrazione dell'overscan per riga e le stesse
mediane dei blocchi da 16 × 16 pixel. Trattare separatamente i due
amplificatori. Limitare la misura alla regione centrale, sulla
intersezione dei blocchi validi in tutte e sei le immagini. Richiedere
almeno l'80% di copertura in ogni amplificatore.

Per ciascun amplificatore misurare l'intervallo di livello e il
condizionamento delle due colonne del modello additivo più
moltiplicativo, con illuminazione espressa in unità del livello
medio del training. Calcolare il condizionamento per le sei pose
insieme e per le coppie della stessa notte. Il massimo errore
amplificato di ogni coefficiente, sotto un errore per posa di
ampiezza al più 1 ADU, è la norma L1 della riga della pseudoinversa
corrispondente. Riportare il dato come sensibilità deterministica.

Escludere a turno entrambe le immagini di una notte. Confrontare
tre previsioni sugli stessi blocchi della notte esclusa. Usare il
solo livello centrale, il livello più un termine spaziale
moltiplicativo, oppure livello più termini spaziali additivo e
moltiplicativo. Riportare il P95 dell'errore assoluto in frazione
del livello osservato, per immagine e amplificatore. Calcolare
anche la stabilità del termine additivo fra i tre fit.

Il livello centrale è misurato dall'immagine di verifica e serve
come ingresso a tutti e tre i modelli. La prova misura il trasferimento
relativo della struttura a livello noto. Illuminazione di cupola,
residui elettronici e risposta fisica restano potenzialmente
confusi. Nessuna elaborazione nativa e nessuna correzione applicata.
