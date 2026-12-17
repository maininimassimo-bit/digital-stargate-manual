# BKL-046 — Propagazione formale Gaia XP nel confronto CFA e debayer

Le covarianze formali sono proiettate sulle bande B e R mediante gli stessi
pesi di risposta già fissati. La simulazione applica la stessa perturbazione
a entrambi i metodi, alle calibrazioni A e B e alle due politiche di zero.
Ogni zero è ricalcolato soltanto sulle stelle di stima. I risultati GAVO
nominali restano distinti dal riferimento formale.

Con covarianza completa il debayer ha P90 più basso in M8–M20 e il CFA
diretto in IC 1805, in tutte le 8.192 realizzazioni per configurazione.
Per M8–M20, Sony QE e calibrazione A con zero condiviso, i quantili
2,5–97,5% del delta debayer meno CFA sono −0,02666 e −0,00888 mag. Lo
stesso scenario con la sola diagonale produce 62 preferenze CFA su
8.192 e una sigma cromatica lineare mediana di 0,00685 mag, contro
0,00302 mag con le correlazioni formali.

Il risultato è condizionato al modello gaussiano e all'indipendenza
tra sorgenti. Non copre sistematiche o incertezza della risposta
ottica. Il precedente stress deterministico ammetteva perturbazioni
diverse, con una inversione esplicita nella configurazione Sony.
Le due esecuzioni hanno prodotto byte identici. Nessuna prova nativa
o chiusura scientifica è attribuita a questo controllo.
