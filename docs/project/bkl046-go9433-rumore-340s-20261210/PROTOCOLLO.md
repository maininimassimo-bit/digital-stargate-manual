# Replica GO9433 con le esposizioni da 340 secondi

Sostituire la coppia da 10 s di v488 con i due FLT F606W indipendenti
j6mf01b1q e j6mf95l4q da 340 s. Usare il riferimento A8 da 1 s, i 25 centri
v488, PAM, trattamento DQ, maschera delle sorgenti e geometrie v488.

Stimare di nuovo le due traslazioni dai centroidi misurati nelle pose da
340 s e in A8. Il catalogo delle pose brevi fornisce solo le coordinate
iniziali. Usare il partizionamento v471 per la verifica fuori campione,
almeno 20 controlli di stima, 20 inlier e 10 controlli esclusi, con p90
massimo 0,75 px. I punti saturi o incoerenti con la procedura v471 non
sono accettati. Se una registrazione fallisce o cade su un altro chip in
A8, conservare il rifiuto senza applicare le traslazioni delle pose brevi.

Confrontare per forma e stimatore la MAD e il fattore mediano previsto,
includendo le strisce su identico supporto 4 × 4. Esporre copertura,
conteggi e scarti prima di interpretare i fattori. Le due coppie usano
quattro immagini SCI distinte e condividono campo e riferimento A8.
Le differenze includono tempo di posa, segnale astronomico residuo e
supporto DQ. La replica è circoscritta a GO9433 e non chiude l'asse.
