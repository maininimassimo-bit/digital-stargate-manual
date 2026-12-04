# BKL-046 · NGC 1850 · Iniezioni appaiate nelle immagini SOAR Goodman

Il test inietta una coppia con rapporto 617/61 pari a 0,145 in ogni banda, alle stesse coordinate celesti in tutte le pose. Tra 100 posizioni predefinite, 62 sono utilizzabili in tutte e sette le pose con tutte le quattro combinazioni di PSF e fondo. Il sottoinsieme di 20 posizioni con fondo simile a quello del bersaglio è selezionato dalle sole immagini originali. Lo script verifica le impronte del fit precedente e ripete il fit del bersaglio prima delle iniezioni.

| Confronto | Sotto il 5° percentile delle iniezioni appaiate | Sotto il 5° percentile nel sottoinsieme con fondo simile |
| --- | ---: | ---: |
| Hα / continuo rosso | 18 su 24 | 21 su 24 |
| Hα / [S II] | 3 su 16 | 10 su 16 |

I conteggi riutilizzano le stesse pose e gli stessi controlli. Descrivono la sensibilità del doppio rapporto alla scelta di PSF, fondo e banda di confronto. L'iniezione usa il fondo reale senza simulare il rumore di conteggio delle sorgenti aggiunte. Restano da verificare la risposta strumentale esatta dei filtri e il riscontro spettroscopico indipendente. Esecuzioni native e chiusure scientifiche in questo incremento: zero.

[Script](verifica.py) · [Riscontro completo](riscontro.json) · [Fit precedente](../bkl046-ngc1850-goodman-fit-congiunto-20261204/)
