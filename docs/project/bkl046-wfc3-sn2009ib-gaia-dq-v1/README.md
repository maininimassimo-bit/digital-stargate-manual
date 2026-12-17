# BKL-046 · Terzo campo Gaia WFC3, SN 2009ib

Ho verificato le nove pose FLC della visita icxd01, programma 14253. I nove file completi sono custoditi in due copie per un totale di 1.523.255.040 byte per copia. La prova usa UVIS2, la stessa selezione Gaia DR3 e gli stessi veto fotometrici dei due campi del programma 13392. I 123.054 punti coperti in comune sui 123.994 della griglia interna corrispondono al 99,24%. [Acquisizione](acquisizione.json) · [Protocollo](protocollo.json)

Delle 22 sorgenti Gaia estratte, 7 restano nell’area comune con margine di 40 pixel. Nessuna supera la selezione in una delle nove pose. Il primo veto nelle 63 valutazioni è stato la qualità del nucleo in 53 casi, l’isolamento in 9 e lo spostamento del picco in 1. Fra i 53 veti DQ del nucleo, 2 includono il bit 4096, nessuno lo riporta sul picco e solo 1 lo riporta senza altri bit nella finestra 7 × 7. [Esiti per sorgente](riscontro.json) · [Diagnostica del nucleo](dq-SN2009IB.json)

| Campo | Sorgenti nella copertura comune | Veti DQ del nucleo | Nuclei con bit 16 | Nuclei con bit 4096 | Nuclei con solo bit 4096 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SN 2002hh | 38 | 269 | 186 | 18 | 4 |
| SN 2004et | 26 | 173 | 125 | 9 | 4 |
| SN 2009ib | 7 | 53 | 31 | 2 | 1 |
| Totale | 71 | 495 | 342 | 29 | 9 |

Il bit 16 segnala pixel caldi. I bit possono coesistere e le valutazioni ripetono le stesse sorgenti, quindi i conteggi descrivono le finestre esaminate. Dei 495 veti, almeno 486 resterebbero con lo stesso centro e la stessa finestra anche sopprimendo il solo bit 4096. I file di ingresso e il protocollo conservano i veto originali. Resta da verificare il criterio dei picchi su un campione ammesso. I rapporti fotometrico e DQ sono stati riprodotti byte per byte. [Confronto dei primi due campi](../bkl046-wfc3-sn2004et-gaia-dq-v1/README.md) · [Definizioni dei flag UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)

Le coordinate Gaia DR3 sono state acquisite dal servizio ARI Heidelberg. Questo lavoro usa dati della missione Gaia dell’ESA, elaborati dal Data Processing and Analysis Consortium (DPAC). I finanziamenti per il DPAC sono stati forniti dalle istituzioni nazionali, in particolare dalle partecipanti al Gaia Multilateral Agreement.
