# BKL-046 · NGC 1850 · registrazione MUSE–Gaia v683

La prova offline v682 ha respinto l'estrazione con il WCS originale. Qui si misura una traslazione indipendente dai bersagli usando un ritaglio di campo con raggio 28,8″, banda 517–519 nm e il catalogo Gaia DR3 già archiviato in v667. Si propagano i moti propri all'epoca media approssimata del cubo. Le tre stelle bersaglio sono escluse. Le stelle di campo fino a G = 19 sono ordinate per magnitudine e assegnate alternativamente al fit o alla verifica.

Sugli assi dell'immagine, la traslazione vale +2,199″ in x e +2,525″ in y, circa 3,35″ in totale. Il fit abbina 84 su 140 stelle con soglia 0,26″ e vicinanza reciproca. La migliore traslazione distinta ne abbina 13. Sulle 140 stelle escluse dal fit, gli abbinamenti passano da 9 a 91 e la mediana dei residui dei 91 abbinamenti è 0,096″. Due esecuzioni hanno prodotto JSON identici. La soglia, il campionamento e il residuo non costituiscono una misura di completezza del catalogo né un'incertezza spettrofotometrica.

| Gaia DR3 | Distanza dal picco più vicino dopo la traslazione | Pixel finiti nel centro 5 × 5 |
| --- | ---: | ---: |
| 4661271072268077952 | 0,065″ | 25 |
| 4661271076597871488 | 0,075″ | 25 |
| 4661271076629345152 | 2,652″ | 0 |

Il terzo bersaglio è il riferimento fotometrico del confronto precedente e risulta fuori dalla copertura utile del continuo nel cubo in esame. Le altre due corrispondenze rendono praticabile il controllo della contaminazione dei relativi spettri. Il confronto a tre sorgenti richiede un altro prodotto con copertura comune, oppure un nuovo riferimento motivato e misurato in tutti gli ingressi. Nessun rapporto di flusso calcolato e nessuna chiusura scientifica BKL-046.

## Riproduzione

Passare a registra.py la directory contenente campo.fits, il percorso del catalogo originale v667 e la directory delle dipendenze Python. Lo script verifica le impronte del ritaglio e del catalogo Gaia e produce riscontro.json sullo standard output. Il ritaglio è archiviato su H:. La query SODA usa il prodotto ADP.2021-03-22T08:24:27.277, CIRCLE 77.1675 -68.7608 0.008 e BAND 5.17e-7 5.19e-7 in metri.

[Accesso SODA dell'archivio ESO](https://www.eso.org/cms/eso-data/programmatic-access.html)
