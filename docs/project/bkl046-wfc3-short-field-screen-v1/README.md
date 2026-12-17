# BKL-046 · Verifica delle pose brevi e dei campi stellari WFC3

La preselezione usa le prime tre terne, ove disponibili, di 21 coppie programma/bersaglio del censimento 2009–2025. Sono state verificate 26 terne su 70 esposizioni distinte. L'esito è limitato a questa lista. Per GO-17682 il censimento conta quattro terne TYC compatibili a livello di catalogo e ne conserva tre per l'ispezione di questo lotto.

| Campione | Terne ispezionate | Esito |
|---|---:|---|
| Cefeidi GO-17915 | 18 | Pose con `SCAN_TYP=C` |
| TYC-4212-455-1, GO-17362 e GO-17682 | 5 | Pose con `SCAN_TYP=C` |
| NGC 1850, GO-11923 | 3 | Prodotti FLC assenti per cinque esposizioni distinte |

Le 65 intestazioni FLC lette per le Cefeidi e per TYC riportano `EXPFLAG=TDF-DOWN AT EXPSTART`, oltre a `SCAN_TYP=C`. Il protocollo per sorgenti puntiformi richiede puntamento fisso e `EXPFLAG=NORMAL`. Per NGC 1850, la ricerca dei prodotti per identificatore conferma che sono disponibili i corrispondenti FLT a puntamento fisso con `PCTECORR=OMIT`. Le pose FLT rimangono fuori dal confronto FLC congelato.

Nessuna terna è stata ammessa alla fotometria. Una seconda elaborazione delle stesse intestazioni ha riprodotto la selezione e il rapporto. Le risposte HTTP 404 e le intestazioni delle esposizioni disponibili sono conservate per verifica. I dati di scansione richiedono una procedura di fotometria dedicata.

Fonti [Programma HST GO-17915](https://www.stsci.edu/hst-program-info/visits/?program=17915) · [API MAST e prodotti HST](https://mast.stsci.edu/api/v0/_services.html) · [Censimento BKL-046](../bkl046-wfc3-archive-screen-v1/README.md).

