# BKL-046 · Orion ZTF, sensibilità per settore

Con le scale di addestramento congelate, rimuoviamo a turno un settore dalle stelle tenute da parte per la verifica in ognuna delle due parità. Si escludono gli stessi identificativi Gaia dalle due coppie di notti. Gli identificativi mantengono lo stesso settore nelle due coppie. Restano 43–56 stelle nel primo gruppo e 36–45 nel secondo.

Il P90 dell'errore dei momenti PSF scende in tutti i 32 confronti con il kernel nominale e in 30 su 32 con il caso senza convoluzione. Il P90 dell'errore di flusso a raggio 3 pixel scende in 8 su 32 confronti con il kernel nominale e in 2 su 32 con il caso senza convoluzione. Rimangono da zero a una stella con miglioramento su tutte e tre le misure in entrambe le coppie per ciascun confronto.

Le omissioni sono dipendenti e appartengono a un solo campo. I conteggi descrivono la sensibilità spaziale e non sono una stima di significatività. La prova nativa dovrà conservare criteri distinti per PSF e fotometria.

Per riprodurre usare verifica.py con Python 3.12 passando il dossier BKL046-MARS-ZTF-Orion-esito-congiunto-20261206, il file riscontro.json del dossier BKL046-MARS-ZTF-notti-indipendenti-20261206 e un percorso di uscita nuovo.

Il [confronto di riferimento](../bkl046-ztf-orion-joint-metrics-20261206/) documenta la provenienza ZTF/IPAC e Gaia DR3.
