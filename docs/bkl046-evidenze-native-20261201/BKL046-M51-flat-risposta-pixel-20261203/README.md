# BKL-046 · Risposta per pixel e ripetibilità dei flat M51

Dai tre flat RAW Canon EOS 6D a ISO 800 si rimuove la risposta a grande scala del precedente controllo e un piano locale in ciascuna regione. L'analisi usa 173 regioni per stimare il peso della correzione e 172 regioni distinte per verificarla, con circa 176.000 campioni di verifica per canale. A turno la mappa è ricavata da due flat e verificata sul terzo.

| Canale | Correlazione dei residui fra coppie | Peso stimato della correzione | Riduzione dell'errore quadratico medio in verifica |
| --- | ---: | ---: | ---: |
| Rosso | 0,025–0,030 | 0,046–0,055 | 0,14–0,17% |
| Blu | 0,037–0,043 | 0,063–0,080 | 0,27–0,32% |

Applicare pienamente la mappa ottenuta da due flat aumenta l'RMS sul terzo in tutti e sei i confronti. La correzione attenuata aiuta nella maggior parte delle regioni, ma la riduzione totale dell'errore quadratico resta sotto lo 0,32%. L'effetto osservato riguarda questi flat e i livelli di segnale acquisiti. Una mappa del sensore per uso scientifico richiede ulteriori flat indipendenti e la verifica sulle stelle e sulla propagazione dell'incertezza. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output` e verifica i cinque RAW, il decoder e il modello di risposta a grande scala tramite SHA-256.
