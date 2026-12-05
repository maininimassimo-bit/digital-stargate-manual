# Kernel ZTF compatti a varianza discreta controllata

Il test conserva i FITS IRSA verificati, gli ingressi stellari, i centroidi e la ricetta fotometrica del precedente controllo del seeing. Sostituisce il kernel con due filtri separabili, simmetrici, normalizzati e non negativi. Entrambi realizzano sul reticolo la stessa varianza nominale per asse, entro 10^-13 pixel quadrati. Il terzo caso usa il kernel più compatto ma impone lo stesso supporto valido del secondo.

| Campo ed epoca | Stelle nel riferimento | Raggio 1, guardia 1 | Raggio 2, guardia 2 | Gaussiano precedente |
| --- | ---: | ---: | ---: | ---: |
| Orion 2018-09-19 | 131 | 106 | 45 | 45 |
| Orion 2018-11-12 | 133 | 115 | 50 | 115 |
| Orion 2018-11-15 | 137 | 116 | 59 | 0 |
| M20 2018-05-08 | 16 | 8 | 2 | 2 |
| M20 2018-06-08 | 18 | 11 | 4 | 4 |
| M20 2018-06-14 | 18 | 9 | 3 | 3 |

Nella terza notte Orion, con il kernel più compatto e guardia 1, il P90 del residuo di flusso a raggio 7 px scende da 1,44% a 1,33% e da 1,13% a 1,01% nelle due metà. A 3 px aumenta da 3,08% a 3,10% e da 3,47% a 3,61%. Su tutto Orion non c'è un miglioramento uniforme. A guardia 2 i due kernel conservano esattamente le stesse sorgenti con lo stesso fondo prima del filtro. Il P90 dopo il filtro differisce di meno di 0,04 punti percentuali fra i due kernel a parità di supporto. M20 resta privo di due metà disgiunte con almeno cinque stelle per metà.

Il test misura la sensibilità a supporto e varianza. Non dimostra che le PSF empiriche coincidano e non qualifica i kernel per elaborazione nativa PixInsight o MARS.

Per riprodurre usare l'ambiente e i dossier del test seeing precedente. Passare alla riga di comando la radice dei dossier e un file di uscita nuovo. Due esecuzioni hanno prodotto lo stesso SHA-256 3afdaf696e7e2ee39f8cfaecfd8e04bbdce50fa16ffd8f165a3fdedcacf21e6b.
