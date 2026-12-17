# BKL-046 · Trasferimento delle correzioni d'apertura WFC3 su nuove esposizioni

Sono stati selezionati dal catalogo MAST sei prodotti pubblici FLC nelle bande F438W, F606W e F814W. La selezione e le soglie erano fissate prima della lettura delle immagini. Il controllo usa il PAM e i valori di energia racchiusa del chip fisico, il WCS per identificare la stessa sorgente nelle tre immagini, aperture da 5 e 10 pixel e un anello di fondo da 16 a 22 pixel. Il confronto previsto comprendeva correzione zero, valore tabulato e correzione empirica trasferita dalle stelle standard, senza stimarla sui campi in prova.

| Campo | Visita e programma | Pose F438W / F606W / F814W | Intervallo tra inizi esposizione | Picchi F606W UVIS1 / UVIS2 | Sorgenti utilizzabili |
|---|---|---|---:|---:|---:|
| 47 Tucanae (NGC 104) | iaby01 · GO-11452 | 350 / 350 / 350 s | 0,02125 d | 16.108 / 13.837 | 0 |
| Omega Centauri (NGC 5139) | ibc301 · GO-11911 | 350 / 40 / 40 s | 0,03045 d | 58.619 / 55.384 | 0 |

Le pose lunghe di 47 Tucanae sono nuove rispetto alle pose da 35 s già studiate nella stessa visita e nello stesso campo. Omega Centauri è un campo distinto e il programma GO-11911 è diverso. Gli intervalli osservati rientrano nel massimo prescritto di 0,05 giorni per entrambe le terne. Tutti e sei i FITS riportano esposizione normale, puntamento fisso, correzione CTE e calibrazione del flusso completate. Il valore di catalogo e di intestazione per Omega Centauri è `OMEGACEN`.

Il veto più frequente in F606W è la presenza di un vicino nel raggio di isolamento su ciascun chip di entrambi i campi. È registrato per 22.968 dei 29.945 picchi di 47 Tucanae e per 67.013 dei 114.003 picchi di Omega Centauri. I contatori delle varie bande possono sovrapporsi sullo stesso picco. Con zero sorgenti ammissibili nelle tre bande, mediana e P90 dei residui restano senza misura e questo esperimento non stabilisce la trasferibilità delle correzioni. La selezione successiva deve privilegiare campi o puntamenti periferici meno affollati, con una terna pubblica compatibile, mantenendo congelate le soglie di misura.

`protocollo.json` conserva i criteri e la selezione. `acquisizione.json` conserva richieste e impronte dei prodotti. `riscontro.json` riporta il dettaglio per chip e banda. Una seconda esecuzione ha prodotto byte identici. `trasferimento.json` lega la misura e il risultato congelato sulle stelle standard e rappresenta con `null` le metriche senza campione. `custodia.json` registra le impronte dei membri e del pacchetto, verificato sia sul volume O della VM sia sullo storage fisico H.

Riferimento di provenienza [MAST API](https://mast.stsci.edu/api/v0/_services.html). Questa prova offline non chiude criteri scientifici BKL-046 e non ha effettuato esecuzioni native.

