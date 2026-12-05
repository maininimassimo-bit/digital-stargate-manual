# BKL-046 · Orion, effetto dei bias e dome flat effettivi

La registrazione usa 24 grezzi elencati nelle intestazioni HISTORY dei master. Per ogni notte sono stati selezionati dieci ingressi per il bias e due per il dome flat prima di leggere i pixel. Sugli otto settori di ogni coppia master–CCD, tutti i 64 confronti selezionano un ritaglio di quattro pixel per lato nell'area attiva RAW, senza ribaltamenti. Il margine sotto il miglior candidato è almeno 0,28. Il controllo RAW–InstCal già verificato usa un ritaglio di un pixel per lato. Ne segue una traslazione di tre pixel per lato per collocare questi master nella griglia InstCal.

Sono stati confrontati RAW corretto per overscan, solo bias, solo dome flat e bias più dome flat sulle medesime quattro esposizioni e sugli stessi punti. Il bias viene sottratto prima della divisione per il flat, convertendo gli ADU con il guadagno del relativo amplificatore. L'analisi riproduce i valori agli estremi RAW e InstCal della verifica precedente.

| Regione | Punti / sottotessere | Direzione RAW dopo bias e dome flat | Scarto da InstCal | Spearman con InstCal |
| --- | ---: | ---: | ---: | ---: |
| Centro, N5 | 402 / 16 | 210,6–214,0° | 164,9–167,1° | −0,915–−0,856 |
| Periferia [2,0], N17 | 203 / 8 | 346,6–347,3° | 22,8–26,6° | +0,786–+0,857 |

Bias e dome flat, applicati come sopra, non riproducono l'inversione centrale. Il risultato lascia aperti star flat, illuminazione, correzioni addizionali e stima del cielo. Il controllo di registrazione usa ingressi che hanno contribuito al master e qualifica la geometria. Nessuna prova nativa o chiusura scientifica.

I grezzi sono conservati su H:. Su O: sono disponibili codice, manifest e riscontri. I master esatti e i sottoinsiemi RAW delle esposizioni scientifiche sono nei due fascicoli precedenti.

## Riproduzione

`acquisisci.py` consulta il catalogo NOIRLab e fissa gli ingressi selezionati. `registra.py` cerca posizione e orientamento sui settori, verificando le impronte delle sorgenti. `confronta-master.py` legge il fascicolo scientifico RAW–InstCal, i master e il catalogo Gaia già archiviati, quindi registra i risultati sui punti comuni.

