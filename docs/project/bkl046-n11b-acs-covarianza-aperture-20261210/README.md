# BKL-046 N11B — trasferibilità della correzione di covarianza

Il calcolo riproduce le otto distribuzioni congelate delle somme 4x4.
Per ogni banda e interpolatore, la correzione di varianza e' stimata
in tre quadranti e verificata nel quarto. Si confrontano il riferimento
senza correzione, la correzione trasferita dalle aperture 4x4 e quella
misurata su cerchi dello stesso raggio. I punteggi sotto sono mediane
descrittive degli errori assoluti logaritmici sulla deviazione standard.

| Raggio | Nessuna correzione | Trasferimento dal quadrato | Cerchio dello stesso raggio |
| --- | ---: | ---: | ---: |
| 2 px | 0,356 | 0,315 | 0,266 |
| 4 px | 0,387 | 0,309 | 0,326 |

La correzione del cerchio migliora rispetto a quella del quadrato in
18 di 24 confronti a 2 px e in 7 di 24 a 4 px. Otto confronti per raggio
sono rimasti insufficienti per copertura e sono riportati come tali.
F660N e F814W perdono piu' blocchi quando si impone la copertura
dell'intera apertura circolare.

Il controllo ha verificato e copiato su O: i 16 ritagli ACS SCI e WHT
fissati. I due rapporti H: e O: coincidono byte per byte. Il file di
conoscenza e il registro v448 riconciliano il controllo sull'asse
NOISE_FLUX/3 e mantengono tutti i 25 assi aperti. Le misure riguardano
residui fra visite e non identificano il rumore puro del rivelatore.
