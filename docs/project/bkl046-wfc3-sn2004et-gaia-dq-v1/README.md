# BKL-046 · Selezione Gaia DR3 nel campo di SN 2004et

Ho acquisito le nove esposizioni FLC della visita ic8s01 del programma WFC3 13392. Hanno durate di 692 s in F438W e 436 s in F606W e F814W, su un intervallo di 0,12652 giorni. I prodotti completi, per 1.523.946.240 byte, sono stati verificati in due copie. [Ricevuta dei FITS](acquisizione.json) · [Custodia](custodia-fits.json)

Ho proiettato le coordinate Gaia DR3 all’epoca di ciascuna posa con il moto proprio e mantenuto i criteri fotometrici già applicati su UVIS2 al campo di SN 2002hh. Delle 99 sorgenti Gaia estratte, 26 ricadono nella copertura comune con il margine di 40 pixel. Le 234 valutazioni non ammettono alcuna sorgente. Il primo veto risulta dovuto alla qualità del nucleo in 173 casi, all’isolamento in 56, alla qualità dell’apertura in 3, allo spostamento del picco in 1 e al segnale insufficiente in 1. [Protocollo](protocollo.json) · [Esiti per sorgente](riscontro.json)

Ho riprodotto i primi veti di entrambi i campi e letto i bit della finestra 7 × 7 del nucleo attorno al picco. Le colonne che riguardano il bit 4096 possono sovrapporsi. I conteggi descrivono valutazioni ripetute su sorgenti e pose, senza assumere indipendenza statistica. [Definizioni dei flag UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)

| Campo | Veti DQ del nucleo | Bit 4096 nel nucleo | Bit 4096 al picco | Solo bit 4096 nel nucleo |
| --- | ---: | ---: | ---: | ---: |
| SN 2002hh | 269 | 18 | 2 | 4 |
| SN 2004et | 173 | 9 | 2 | 4 |
| Totale | 442 | 27 | 4 | 8 |

A centri e finestre fissati, almeno 434 veti resterebbero in presenza di una soppressione del solo bit 4096. Nessun flag è stato modificato. La replica ha restituito gli stessi byte per tutti i rapporti. Il trasferimento del criterio dei picchi resta da verificare su un campo con sorgenti fotometriche ammesse. [Diagnostica SN 2002hh](dq-SN2002HH.json) · [Diagnostica SN 2004et](dq-SN2004ET.json)

La query è stata eseguita con il servizio Gaia presso ARI Heidelberg. Questo lavoro usa dati della missione Gaia dell’ESA, elaborati dal Data Processing and Analysis Consortium (DPAC). I finanziamenti per il DPAC sono stati forniti dalle istituzioni nazionali, in particolare quelle partecipanti al Gaia Multilateral Agreement.
