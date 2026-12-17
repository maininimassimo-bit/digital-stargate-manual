# BKL-046 · Isolamento a tre bande con verifica su pose ripetute

Il confronto usa le tre terne originali del programma Hubble GO-11502 nel Quintetto di Stephan. A ciascuna esposizione di misura sono associate due repliche nello stesso filtro e con la stessa durata. Il pacchetto contiene dodici nuove pose F438W e F814W. Le sei pose F606W provengono dal pacchetto precedente. La finestra temporale originale tra bande rimane 0,05 giorni. Per le sole pose ripetute nello stesso filtro, usate per il controllo strumentale, la finestra è 0,16 giorni.

La replica ha riprodotto i contatori originali per chip e banda. Il ramo esplorativo ha consentito di proseguire oltre il solo veto di isolamento se tutti i massimi che lo attivavano erano privi di flag DQ e sotto soglia nelle due pose dello stesso filtro. Una mancata rilevazione conta solo con geometria, rumore, fondo e pixel validi per il confronto. Tutte le altre soglie fotometriche, i controlli DQ delle aperture e la corrispondenza WCS sono quelli originali.

| Banda | Veti originali | Veti che consentono di proseguire grazie alle due repliche |
|---|---:|---:|
| F438W | 9.791 | 567 |
| F606W | 55.445 | 11.625 |
| F814W | 5.701 | 887 |

Il protocollo originale ha zero sorgenti ammesse su 81.585 picchi. La variante produce un solo candidato a tre bande sul chip UVIS1 del puntamento NGC-7318B-UVIS4. I residui assoluti senza correzione sono circa 64, 213 e 277 mmag per F438W−F606W, F438W−F814W e F606W−F814W. Nessun P90 è stimabile con un solo caso. Il confronto con Gaia DR3 non trova una corrispondenza nel raggio fissato di 0,3 secondi d'arco.

Il controllo del centro, svolto dopo la selezione esplorativa, trova un segnale nei fotogrammi originali tra 1.134 e 2.122 elettroni e un massimo locale tra 4 e 14 elettroni nelle sei pose di confronto. Tutte e sei le pose hanno sensibilità sufficiente secondo il criterio diagnostico. Questo attesta la mancata ripetibilità del segnale, mentre l'origine fisica rimane indeterminata. Il candidato non permette di valutare il trasferimento delle correzioni d'apertura.

Le due esecuzioni principali hanno prodotto rapporti identici. Il pacchetto conserva l'acquisizione, il confronto, il controllo Gaia e la verifica del centro. Le impronte dei due pacchetti di ingresso e del riferimento delle stelle standard sono registrate nella ricevuta di custodia. Zero chiusure scientifiche e zero esecuzioni native.

Riferimenti [Pose di ripetibilità F606W](../bkl046-wfc3-f606w-repeatability-v1/README.md) · [Misura originale del Quintetto di Stephan](../bkl046-wfc3-stephan-transfer-v1/README.md) · [Dati Hubble del Quintetto di Stephan, NASA](https://science.nasa.gov/asset/hubble/galactic-wreckage-in-stephans-quintet/).

