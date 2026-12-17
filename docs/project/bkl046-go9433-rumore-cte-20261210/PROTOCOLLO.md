# Effetto CTE sulla dispersione delle pose GO9433 da 340 s

Riprodurre integralmente v489 a 850 px. Usare le corrispondenti
versioni FLC CALACS già fissate in v485. Verificare hash, singola
esposizione, filtro, durata, guadagno, stato PCTECORR e unità SCI.

Applicare la stessa registrazione a entrambe le versioni. Richiedere
che i quattro indici di campionamento coincidano e che la differenza
massima nei pesi del campionamento sia inferiore a 0,00001. Nel
confronto usare i pesi FLT per entrambi i prodotti. Intersecare le
maschere valide FLT e FLC prima di calcolare i residui.

Sottrarre a ciascun prodotto la propria mediana regionale sul medesimo
supporto. Misurare sui blocchi completi 4 × 4 e 8 × 8 le somme e i
contrasti a scacchiera, con ERR e covarianza per pixel riutilizzato.
Usare il vicino più prossimo e la bilineare. Per ogni gruppo riportare
MAD per FLT e FLC, MAD della differenza fra i residui normalizzata
con la sola deviazione FLT, e mediana del rapporto FLC/FLT fra le
deviazioni previste. Conservare conteggi e risultati per regione.

FLT e FLC derivano dagli stessi dati. La differenza fra i loro residui
serve a misurare l'ampiezza del cambiamento dovuto al prodotto, non
costituisce una stima indipendente della varianza.
