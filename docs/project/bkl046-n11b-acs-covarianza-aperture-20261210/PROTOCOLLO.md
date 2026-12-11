# Protocollo per la trasferibilità della covarianza fra aperture ACS

Usare le quattro bande N11B, le due visite, la traslazione congelata,
i due interpolatori e la stessa maschera del controllo a blocchi
precedente. Riprodurre il rapporto di varianza delle somme 4x4 prima
di introdurre altre forme. Conservare il detrend a piano in ciascun
blocco da 32x32.

Nei blocchi gia' accettati usare i centri (5,15,25) lungo entrambi
gli assi. Richiedere copertura comune del cerchio di raggio 4 per
misurare allo stesso centro anche il raggio 2. Usare almeno quattro
centri per blocco. Confrontare la varianza fra somme disgiunte con
il riferimento da pixel indipendenti stimato nello stesso blocco.

Per ogni banda e interpolatore, tenere fuori un quadrante per volta.
Confrontare la correzione mediana tratta dagli altri tre quadranti
con quella trasferita dalle somme quadrate 4x4 sugli stessi blocchi
di addestramento. Confrontare entrambe col fattore unitario. Sui
blocchi esclusi usare l'errore assoluto del logaritmo della deviazione
standard prevista rispetto alla misurata. Riferire il numero di
blocchi e le statistiche descrittive per ciascun quadrante.

Il confronto riguarda la varianza dei residui fra due visite.
Non calibra il rumore del rivelatore e non tratta i quadranti o le
bande come osservazioni indipendenti del cielo.
